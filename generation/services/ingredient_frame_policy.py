"""Listing 成分图：整帧只展示原料/质地，禁止出现产品本体。

规则：
- 有明确成分（用户/识图/包装）→ 必须出成分帧
- 无成分 → 可按任务种子随机是否出成分帧（不出则走其它主题）
- 只要是成分帧 → 画面禁止出现管/瓶/盒等可售卖 SKU
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from generation.services.listing_bundle import is_listing_ecommerce_plan

INGREDIENT_NO_PRODUCT_NEGATIVE = (
    "product bottle, pump bottle, toothpaste tube, tube packaging, cap, SKU packshot, "
    "brand label, hero product unit, hand holding product, barcode, price tag, "
    "full product silhouette, sellable pack"
)

_INGREDIENT_NO_PRODUCT_PIN = (
    "【INGREDIENT NO-PRODUCT PIN】 "
    "INGREDIENT COMPOSITION ONLY — Fill ≥75% of the frame with ingredients / actives / textures. "
    "FORBIDDEN on this frame: the sellable product, tube, bottle, pump, carton, box, cap, "
    "brand packaging, SKU packshot, hand holding the product, barcode. "
    "Do NOT attach or copy the product reference silhouette. "
    "Tiny Spanish labels may name visible ingredients only. "
    "【/INGREDIENT NO-PRODUCT PIN】"
)

# 包装/卖点上可识别的「已给出成分」关键词（非空泛功效）
_NAMED_ACTIVE_RE = re.compile(
    r"probiotic|probi[oó]tico|益生菌|fluoride|fl[uú]or|"
    r"niacinamide|hyaluronic|retinol|ceramide|collagen|"
    r"menthol|xylitol|hydroxyapatite|维生素|烟酰胺|玻尿酸|胶原|薄荷醇",
    re.I,
)


def _text_list(val) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def collect_ingredient_names(analysis: dict | None, user_prompt: str = "") -> list[str]:
    """收集已给出的成分名（列表优先，其次包装/提示里的具名活性物）。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    names: list[str] = []
    for key in (
        "key_ingredients",
        "ingredients",
        "ingredients_en",
        "ingredient_list_en",
        "key_ingredients_en",
        "verified_ingredients",
        "active_ingredients",
    ):
        for item in _text_list(analysis.get(key)):
            if item not in names:
                names.append(item)
    blob = " ".join(
        [
            user_prompt or "",
            str(analysis.get("label_text_exact") or ""),
            str(analysis.get("package_ocr_text") or ""),
            " ".join(str(p) for p in (analysis.get("key_selling_points") or [])[:10]),
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("product_name_es") or ""),
        ]
    )
    # 用户显式「成分：…」
    for m in re.finditer(
        r"(?:ingredients?|ingredientes?|成分|主要成分)\s*[:：]\s*([^\n;；]{2,120})",
        blob,
        re.I,
    ):
        chunk = m.group(1).strip()
        for part in re.split(r"[,，、/|]+", chunk):
            part = part.strip()
            if len(part) >= 2 and part not in names:
                names.append(part)
    # 具名活性物
    for m in _NAMED_ACTIVE_RE.finditer(blob):
        token = m.group(0).strip()
        # 规范化常见词
        low = token.casefold()
        if "probi" in low or "益生菌" in token:
            pretty = "Probióticos"
        elif "fluor" in low or "flúor" in low or "fluor" in low:
            pretty = "Flúor"
        elif "niacin" in low or "烟酰胺" in token:
            pretty = "Niacinamida"
        elif "hyaluron" in low or "玻尿酸" in token:
            pretty = "Ácido hialurónico"
        else:
            pretty = token[:40]
        if pretty not in names and pretty.casefold() not in {n.casefold() for n in names}:
            names.append(pretty)
    return names[:8]


def has_provided_ingredients(analysis: dict | None, user_prompt: str = "") -> bool:
    return bool(collect_ingredient_names(analysis, user_prompt))


def listing_has_ingredient_story(plan: dict) -> bool:
    """兼容旧调用：有美容动作池且有成分名。"""
    from generation.services.beauty_personal_care import plan_uses_beauty_action_pool

    if not is_listing_ecommerce_plan(plan):
        return False
    # 放宽：不限美容池；有成分名即可
    analysis = plan.get("product_analysis") or {}
    user = plan.get("user_prompt") or ""
    return has_provided_ingredients(analysis, user)


def _job_salt(plan: dict, job=None) -> int:
    blob = "|".join(
        [
            str(getattr(job, "id", "") or plan.get("job_id") or ""),
            str((plan.get("product_analysis") or {}).get("label_text_exact") or "")[:60],
            str(plan.get("user_prompt") or "")[:80],
        ]
    )
    return int(hashlib.md5(blob.encode("utf-8", errors="ignore")).hexdigest()[:8], 16)


_INGREDIENT_ELIGIBLE_CATS = frozenset(
    {"oral_care", "skincare", "beauty_makeup", "hair", "body_bath", "bath"}
)
_INGREDIENT_BLOCKED_ZONES = frozenset(
    {"body_care_device", "handheld_tool", "device", "tool", "oral"}  # oral 另按类目放行
)


def category_allows_ingredient_frame(plan: dict, *, job=None) -> bool:
    """工具/电器/按摩器等非配方消费品：禁止成分奶油静物图。"""
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user = (plan.get("user_prompt") or "")[:2000]
    if job is not None and not user:
        user = (getattr(job, "prompt", None) or "")[:2000]
    zone = str(analysis.get("application_zone") or "").strip().lower()
    if zone in ("body_care_device", "handheld_tool", "device", "tool"):
        return False
    try:
        from generation.services.listing_v2_purchase_path import resolve_category_route_id

        cat = resolve_category_route_id(analysis, user)
    except Exception:
        cat = str(analysis.get("category") or "").lower()
    if cat in ("tools", "small_appliance", "bags", "shoes", "apparel", "toys", "home"):
        return False
    if cat in _INGREDIENT_ELIGIBLE_CATS:
        return True
    # 未识别类目：仅当已给出成分名才允许
    return has_provided_ingredients(analysis, user)


def should_schedule_ingredient_frame(plan: dict, *, job=None) -> tuple[bool, str]:
    """返回 (是否安排成分帧, 原因)。有成分必出；无成分约 40% 随机；工具类永不安排。"""
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user = (plan.get("user_prompt") or "")[:2000]
    if job is not None and not user:
        user = (getattr(job, "prompt", None) or "")[:2000]
    if not category_allows_ingredient_frame(plan, job=job):
        return False, "skipped_category_no_ingredient"
    if has_provided_ingredients(analysis, user):
        return True, "ingredients_provided"
    # 无成分：仅美妆个护等可随机（约 40%）
    if _job_salt(plan, job) % 10 < 4:
        return True, "random_no_ingredient_list"
    return False, "skipped_no_ingredients"


def _clear_ingredient_markers(shot: dict, *, fallback_theme: str = "structure_macro") -> None:
    """彻底清掉成分帧标记，防止 policy 再打回奶油静物。"""
    shot["ingredient_composition_only"] = False
    shot.pop("ingredient_frame_lock_en", None)
    shot.pop("ingredient_subject_lock_en", None)
    shot.pop("ingredient_frame_reason", None)
    if (shot.get("info_theme_id") or "") == "verified_ingredient":
        shot["info_theme_id"] = fallback_theme
    if (shot.get("frame3_variant") or "") == "ingredient_composition":
        shot["frame3_variant"] = "benefit_solve_visual"
    if (shot.get("frame5_variant") or "") == "ingredient_composition":
        shot["frame5_variant"] = "detail_macro"
    if (shot.get("layout_subtype") or "") == "ingredient_composition":
        shot["layout_subtype"] = "detail_macro"
    if (shot.get("visual_subject") or "") == "ingredient":
        shot["visual_subject"] = "structure"
    if (shot.get("primary_action_id") or "") == "B07":
        shot.pop("primary_action_id", None)


def build_ingredient_frame_lock_en(plan: dict) -> str:
    from generation.services.visual_impact_direction import build_ingredient_contract

    return build_ingredient_contract(plan)["lock_en"]


def ingredient_no_product_pin_en() -> str:
    return _INGREDIENT_NO_PRODUCT_PIN


def shot_is_ingredient_composition_frame(shot: dict) -> bool:
    if shot.get("ingredient_composition_only"):
        return True
    if (shot.get("info_theme_id") or "").strip() == "verified_ingredient":
        return True
    if (shot.get("primary_action_id") or "").strip() == "B07":
        return True
    vid3 = (shot.get("frame3_variant") or "").strip()
    vid5 = (shot.get("frame5_variant") or "").strip()
    sub = (shot.get("layout_subtype") or "").strip()
    return (
        vid3 == "ingredient_composition"
        or vid5 == "ingredient_composition"
        or sub == "ingredient_composition"
    )


def _stamp_ingredient_shot(shot: dict, plan: dict, *, names: list[str], reason: str) -> None:
    from generation.services.action_planning.catalog import action_by_id, display_label_zh
    from generation.services.beauty_personal_care import plan_uses_beauty_action_pool

    lock = build_ingredient_frame_lock_en(plan)
    beauty = plan_uses_beauty_action_pool(plan)
    b07 = action_by_id("B07") or {}
    b07_lock = (b07.get("lock_en") or lock).strip()

    shot["info_theme_id"] = "verified_ingredient"
    shot["info_theme_zh"] = "已确认成分" if names else "成分质地示意"
    shot["ingredient_composition_only"] = True
    shot["visual_subject"] = "ingredient"
    shot["ingredient_frame_lock_en"] = lock
    shot["ingredient_subject_lock_en"] = lock
    shot["ingredient_frame_reason"] = reason
    shot["primary_action_id"] = "B07"
    shot["action_master_zh"] = display_label_zh("B07", beauty=beauty)
    shot["product_action_lock_en"] = b07_lock
    shot["human_budget"] = "none"
    shot["human_cast_mode"] = "none"
    shot["human_cast_mandatory"] = False
    shot.pop("human_cast_mandatory_en", None)
    shot["reference_mode"] = "none"
    shot.pop("reference_attachment_indices", None)
    shot.pop("reference_modes", None)
    shot["material_composition_only"] = False
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    if idx == 5:
        shot["frame5_variant"] = "ingredient_composition"
        shot["layout_subtype"] = "ingredient_composition"
    elif idx == 3:
        shot["frame3_variant"] = "ingredient_composition"
        shot["layout_subtype"] = "ingredient_composition"
    else:
        shot["frame5_variant"] = "ingredient_composition"
        shot["layout_subtype"] = "ingredient_composition"
    shot["story_beat_lock"] = (
        "INGREDIENT BEAT — Ingredients/textures only; designed still-life; NO SKU unit on frame."
    )
    shot["composition_density_lock"] = (
        "COMPOSITION DENSITY — Ingredients ≥75% edge-to-edge; art-directed background; no product pack."
    )
    shot["creative_visual_task_zh"] = (
        "成分主体：原料/质地占满画面；禁止出现产品管/瓶/盒"
    )
    neg = (shot.get("negative_extra") or "").strip()
    shot["negative_extra"] = (
        f"{neg}, {INGREDIENT_NO_PRODUCT_NEGATIVE}".strip(", ")
        if neg
        else INGREDIENT_NO_PRODUCT_NEGATIVE
    )
    # 文案：成分名作要点
    if names:
        shot.setdefault("headline_es", "Ingredientes clave")
        if not (shot.get("display_copy_es_MX") or "").strip():
            shot["display_copy_es_MX"] = "Ingredientes clave"
            shot["headline_es"] = "Ingredientes clave"
        shot["subhead_es"] = (
            shot.get("subhead_es")
            or "Los activos destacados se muestran aquí con claridad, sin el envase."
        )
        chips = [n[:28] for n in names[:3]]
        while len(chips) < 3:
            chips.append(["Textura real", "Activo visible", "Sin inventar"][len(chips)])
        shot["icon_bullets_es"] = chips
    else:
        shot.setdefault("headline_es", "Textura e ingredientes")
        shot.setdefault(
            "subhead_es",
            "Solo texturas y activos visibles — sin el producto empaquetado.",
        )
        shot.setdefault(
            "icon_bullets_es",
            ["Textura real", "Activo visual", "Sin envase"],
        )


def apply_ingredient_frame_policy(plan: dict, *, allow: bool | None = None) -> dict:
    """给已标记的成分镜写入禁品锁（兼容旧管线）。不允许时彻底清除。"""
    if not is_listing_ecommerce_plan(plan):
        return plan

    if allow is None:
        allow = category_allows_ingredient_frame(plan)
    if not allow:
        for shot in plan.get("shots") or []:
            if isinstance(shot, dict) and shot_is_ingredient_composition_frame(shot):
                _clear_ingredient_markers(shot, fallback_theme="structure_macro")
        plan["ingredient_composition_doctrine_en"] = (
            "NO INGREDIENT FRAME — this SKU is not a formula/consumable category."
        )
        return plan

    lock = build_ingredient_frame_lock_en(plan)
    plan["ingredient_composition_doctrine_en"] = lock

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        if not shot_is_ingredient_composition_frame(shot):
            continue
        analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
        names = collect_ingredient_names(analysis, plan.get("user_prompt") or "")
        _stamp_ingredient_shot(
            shot,
            plan,
            names=names,
            reason=shot.get("ingredient_frame_reason") or "policy_stamp",
        )

    return plan


def finalize_ingredient_frame_route(plan: dict, *, job=None) -> dict:
    """准备链末尾硬闸：有成分必出成分帧；无成分可随机；工具类禁止；成分帧禁止出产品。"""
    if not isinstance(plan, dict):
        return plan
    if (plan.get("plan_template") or "").strip() not in ("tk_mx_ecommerce_9", "tk_br_ecommerce_9"):
        return plan

    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user = (plan.get("user_prompt") or "")[:2000]
    if job is not None and not user:
        user = (getattr(job, "prompt", None) or "")[:2000]
    names = collect_ingredient_names(analysis, user)
    should, reason = should_schedule_ingredient_frame(plan, job=job)
    plan["ingredient_frame_route_version"] = "ingredient_no_product_v2"
    plan["ingredient_frame_decision"] = reason
    plan["ingredient_names_detected"] = names

    shots = [s for s in (plan.get("shots") or []) if isinstance(s, dict)]
    by_idx = {}
    for s in shots:
        try:
            by_idx[int(s.get("index") or 0)] = s
        except (TypeError, ValueError):
            continue

    # 已有成分帧？
    existing = next(
        (s for s in shots if shot_is_ingredient_composition_frame(s) and int(s.get("index") or 0) not in (0, 2)),
        None,
    )

    if should:
        target = existing or by_idx.get(5) or by_idx.get(3)
        if target is not None:
            _stamp_ingredient_shot(target, plan, names=names, reason=reason)
            # 矩阵行同步
            matrix = plan.get("listing_info_matrix")
            if isinstance(matrix, dict):
                for row in matrix.get("frames") or []:
                    if isinstance(row, dict) and int(row.get("index") or 0) == int(target.get("index") or 0):
                        row["info_theme_id"] = "verified_ingredient"
                        row["info_theme_zh"] = target.get("info_theme_zh") or "已确认成分"
                        break
        plan = apply_ingredient_frame_policy(plan, allow=True)
    else:
        # 彻底清掉所有成分标记（含 frame3/5 variant），禁止再被 policy 打回
        for s in shots:
            if shot_is_ingredient_composition_frame(s) or (s.get("info_theme_id") or "") == "verified_ingredient":
                _clear_ingredient_markers(s, fallback_theme="structure_macro")
        plan = apply_ingredient_frame_policy(plan, allow=False)
    return plan
