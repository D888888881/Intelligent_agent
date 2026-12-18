"""Product Consistency Engine（最小可用版）。

优先级：产品结构准确性 > 产品身份一致性 > 创意 > 美观 > 营销效果。
本阶段落地：
1) Product DNA 一次建档、全套复用
2) 不可变特征硬锁（提示词最高优先级）
3) 分镜 Generation Router（标注生成方式 + 强制参考图策略）
尚未落地：真抠图合成像素管线（路由先占位，后续可接）。
"""

from __future__ import annotations

import re
from typing import Any

DNA_VERSION = "pce-v1"

# 生成方式路由（后续可接真实抠图/局部重绘实现）
GEN_MODE_IDENTITY_STRICT = "identity_strict"  # 白底/主图/SKU：强复刻
GEN_MODE_DETAIL_LOCK = "detail_lock"  # 细节/结构特写
GEN_MODE_STRUCTURE_LOCK = "structure_lock"  # 使用/演示：可动手，不可改结构
GEN_MODE_SCENE_PROTECTED = "scene_protected"  # 场景：可变环境，不可改产品
GEN_MODE_CREATIVE_PROTECTED = "creative_protected"  # 营销创意：可变排版，不可改产品

IMMUTABLE_PRIORITY_EN = (
    "PRODUCT CONSISTENCY ENGINE — HIGHEST PRIORITY (overrides creative beauty): "
    "Product structural accuracy > product identity > creative > aesthetics > marketing. "
    "Do NOT redesign the sellable SKU to look prettier."
)

GEOMETRY_DRIFT_NEGATIVE = (
    "redesigned product geometry, changed screw count, missing screws, extra screws, "
    "altered curvature, wrong thickness, wrong length proportions, reshaped clamp, "
    "moved joint position, invented connectors, glossy plastic when matte, "
    "matte when glossy, smoothed away real texture, different parting lines, "
    "morphed silhouette between frames, inconsistent SKU across the set"
)


def _text_list(val: Any) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def _clip(text: str, n: int) -> str:
    t = re.sub(r"\s+", " ", (text or "").strip())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def _infer_immutable_structure(analysis: dict, user_prompt: str) -> list[str]:
    """从识图/用户说明提炼不可变结构要点（启发式，后续可换更强视觉结构模型）。"""
    blob = " ".join(
        [
            str(analysis.get("identity_lock_en") or ""),
            str(analysis.get("product_structure_en") or ""),
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("primary_function") or ""),
            str(analysis.get("label_text_exact") or "")[:400],
            (user_prompt or "")[:1200],
        ]
    )
    low = blob.lower()
    points: list[str] = []

    # 包装消费品：管/盒 DNA，禁止鞋包结构词
    try:
        from generation.services.selling_point_engine import _is_packaged_consumable
        from generation.services.packaged_surface_gate import packaged_dna_immutable_points

        if _is_packaged_consumable(analysis, user_prompt):
            return packaged_dna_immutable_points(analysis, user_prompt)
    except Exception:  # noqa: BLE001
        pass

    # 鞋类：鞋带/袢带条数优先进入不可变结构
    try:
        from generation.services.footwear_structure import (
            build_footwear_structure,
            footwear_immutable_points,
        )

        fw = build_footwear_structure(analysis, user_prompt)
        points.extend(footwear_immutable_points(fw))
    except Exception:  # noqa: BLE001
        pass

    parts_en = str(analysis.get("immutable_part_counts_en") or "").strip()
    if parts_en:
        points.insert(0, f"IMMUTABLE PART COUNTS — {parts_en[:220]}")
    structure_en = str(analysis.get("product_structure_en") or "").strip()
    if structure_en and not any("Visible structure" in p for p in points):
        points.append(f"Keep visible structure facts: {structure_en[:200]}")

    m = re.search(r"(\d+)\s*(?:颗|枚)?\s*螺丝|(\d+)\s*screws?", blob, re.I)
    if m:
        n = m.group(1) or m.group(2)
        points.append(f"Exact screw/fastener count must remain {n}; never add or remove.")

    if re.search(r"上下夹|夹持|clamp|clip", blob, re.I):
        points.append("Keep the real clamp/clip geometry and contact edges; no redesigned jaws.")
    if re.search(r"交叉|espalda cruzada|cross[- ]?back|x[-\s]?shape", blob, re.I):
        points.append("Preserve the exact X / cross-back strap topology; never switch to parallel straps.")
    if re.search(r"可调节|调节扣|ajustable|adjustable", blob, re.I):
        points.append("Keep adjustable hardware positions and strap routing identical to reference.")
    if re.search(r"磨砂|matte|frosted", low):
        points.append("Surface finish is matte/frosted — do not convert to glossy/shiny plastic.")
    if re.search(r"亮面|glossy|shiny|镜面", low) and "matte" not in low:
        points.append("Surface finish is glossy/shiny — do not convert to matte.")
    if re.search(r"3\s*件|三件|set de\s*3|3\s*piezas|three[- ]piece", low):
        points.append("Fixed multi-unit set count must match the sellable pack; do not invent extra units.")

    # 颜色组合
    colors = _text_list(analysis.get("primary_colors"))
    if colors:
        points.append("Keep exact sellable colorways: " + "; ".join(colors[:6]) + ".")

    variants = analysis.get("product_variants") or []
    if isinstance(variants, list) and len(variants) > 1:
        colorways = []
        for v in variants[:8]:
            if not isinstance(v, dict):
                continue
            cw = (v.get("colorway_en") or v.get("label_zh") or v.get("product_name_en") or "").strip()
            if cw:
                colorways.append(cw[:80])
        if colorways:
            points.append("Variant colorways in this listing: " + " | ".join(colorways) + ".")

    if not points:
        points.append(
            "Silhouette, part count, joint/connector positions, thickness and surface finish "
            "must match the reference SKU exactly."
        )
    return points[:12]


def _reference_roles_from_attachments(ref_ids: list[int]) -> list[dict]:
    roles: list[dict] = []
    labels = ("primary_packshot", "angle_or_side", "detail_or_back", "usage_or_extra")
    for i, att_id in enumerate(ref_ids[:8]):
        roles.append(
            {
                "attachment_id": att_id,
                "index": i,
                "role": labels[i] if i < len(labels) else "extra_reference",
                "purpose": (
                    "identity_structure"
                    if i == 0
                    else ("detail_structure" if i >= 2 else "identity_angle")
                ),
            }
        )
    return roles


def build_product_dna(
    analysis: dict | None,
    user_prompt: str = "",
    *,
    reference_attachment_ids: list[int] | None = None,
) -> dict[str, Any]:
    analysis = dict(analysis or {})
    ref_ids = [int(x) for x in (reference_attachment_ids or []) if x is not None]
    name = (
        (analysis.get("product_name_en") or "").strip()
        or (analysis.get("product_name_es") or "").strip()
        or (analysis.get("product_name_zh") or "").strip()
        or "hero SKU from reference"
    )
    identity = (analysis.get("identity_lock_en") or "").strip()
    label = (analysis.get("label_text_exact") or "").strip()
    colors = _text_list(analysis.get("primary_colors"))
    immutable = _infer_immutable_structure(analysis, user_prompt)
    packaged_dna = False
    try:
        from generation.services.selling_point_engine import _is_packaged_consumable

        packaged_dna = _is_packaged_consumable(analysis, user_prompt)
    except Exception:  # noqa: BLE001
        packaged_dna = False
    fw_struct: dict = {}
    if not packaged_dna:
        try:
            from generation.services.footwear_structure import build_footwear_structure

            fw_struct = build_footwear_structure(analysis, user_prompt) or {}
            if fw_struct:
                analysis.setdefault("footwear_structure", fw_struct)
        except Exception:  # noqa: BLE001
            fw_struct = {}
    mutable = [
        "camera angle and crop",
        "background and environment",
        "lighting mood",
        "composition and props that do not alter the SKU",
        "human model / mannequin / hands when required",
        "on-image marketing typography (not packaging print)",
    ]
    dna = {
        "version": DNA_VERSION,
        "sku_name": name[:200],
        "category": (analysis.get("category") or "").strip()[:120],
        "profile": "packaged" if packaged_dna else "general",
        "identity_lock_en": identity[:1200],
        "label_text_exact": label[:800],
        "primary_colors": colors[:12],
        "immutable_structure": immutable,
        "immutable_appearance": [
            "Do not change product color, surface texture, material read, or part relative positions.",
            "Packaging/print artwork must match reference when visible on the SKU.",
        ],
        "mutable_elements": mutable,
        "footwear_structure": fw_struct or analysis.get("footwear_structure") or {},
        "reference_roles": _reference_roles_from_attachments(ref_ids),
        "reference_attachment_ids": ref_ids,
        "priority_rule_en": IMMUTABLE_PRIORITY_EN,
        "fingerprint_en": "",
    }
    dna["fingerprint_en"] = render_dna_fingerprint(dna)
    return dna


def render_dna_fingerprint(dna: dict | None) -> str:
    dna = dna or {}
    lines = [
        IMMUTABLE_PRIORITY_EN,
        f"PRODUCT DNA ({dna.get('version') or DNA_VERSION}) — SAME SKU ON EVERY FRAME.",
        f"SKU: {dna.get('sku_name') or 'hero product'}",
    ]
    if dna.get("category"):
        lines.append(f"Category: {dna['category']}")
    if dna.get("identity_lock_en"):
        lines.append("Identity: " + _clip(str(dna["identity_lock_en"]), 420))
    if dna.get("label_text_exact"):
        lines.append("Label text exact: " + _clip(str(dna["label_text_exact"]), 220))
    colors = dna.get("primary_colors") or []
    if colors:
        lines.append("Colors: " + "; ".join(str(c) for c in colors[:8]))
    immut = dna.get("immutable_structure") or []
    if immut:
        lines.append("IMMUTABLE STRUCTURE:")
        for p in immut[:10]:
            lines.append(f"- {p}")
    for p in dna.get("immutable_appearance") or []:
        lines.append(f"- {p}")
    if (dna.get("profile") or "") == "packaged":
        lines.append(
            "FORBIDDEN: inventing leather/fabric/shoe parts, reshaping the pack silhouette, "
            "changing matte/gloss laminate, moving logo/label, or drifting the SKU across frames."
        )
    else:
        lines.append(
            "FORBIDDEN: inventing parts, changing screw/joint counts, reshaping silhouette, "
            "changing matte/gloss finish, or drifting the SKU across frames."
        )
    return "\n".join(lines)


def classify_generation_mode(shot: dict, plan: dict) -> str:
    """按镜头任务选择生成方式（MVP：策略标注 + 强参考；合成管线后续接入）。"""
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    role = (shot.get("role") or "").strip()
    tpl = (plan.get("plan_template") or "").strip()
    v3 = (shot.get("frame3_variant") or shot.get("layout_subtype") or "").strip()
    v5 = (shot.get("frame5_variant") or "").strip()

    if role == "white_bg_catalog" or idx == 2:
        return GEN_MODE_IDENTITY_STRICT
    if role in ("hero_hook", "hero", "main_hero") or idx == 1:
        return GEN_MODE_IDENTITY_STRICT
    if v3 == "product_detail_macro" or v3 == "material_composition" or "detail" in role:
        return GEN_MODE_DETAIL_LOCK
    if (shot.get("frame5_variant") or "") == "material_composition" or shot.get(
        "material_composition_only"
    ):
        return GEN_MODE_DETAIL_LOCK
    if v5 in ("usage_steps", "core_functions") or role in ("how_to", "usage_demo"):
        return GEN_MODE_STRUCTURE_LOCK
    if role in ("lifestyle_payoff", "lifestyle", "scene_immersion") or idx in (7, 8, 9):
        # 场景/穿搭：环境可变，产品受保护（未来优先走合成）
        return GEN_MODE_SCENE_PROTECTED
    if tpl == "user_brief_direct":
        title = (shot.get("intent_zh") or "").lower()
        if idx == 1 or "主图" in title:
            return GEN_MODE_IDENTITY_STRICT
        if any(k in title for k in ("细节", "质感", "微距", "结构", "肩带", "螺丝")):
            return GEN_MODE_DETAIL_LOCK
        if any(k in title for k in ("穿搭", "场景", "生活", "使用")):
            return GEN_MODE_SCENE_PROTECTED
        return GEN_MODE_CREATIVE_PROTECTED
    if role in ("usp_primary", "usp_secondary", "pain_empathy", "trust_proof"):
        return GEN_MODE_CREATIVE_PROTECTED
    return GEN_MODE_STRUCTURE_LOCK


SCENE_PRODUCT_FIDELITY_EN = (
    "SCENE PRODUCT FIDELITY (the scene serves the product, never the reverse): "
    "(1) Render the product as an exact copy of the reference photo — same silhouette, proportions, "
    "part count, colour blocking, material finish and logo placement. "
    "For fashion only, also keep strap/handle/sole/hardware layout; "
    "for packaged goods, keep cap/tube/carton geometry — never invent shoe parts. "
    "(2) Keep the product large, sharp and fully readable (at least ~30% of the frame area), with no "
    "wide-angle stretch or extreme foreshortening — use a natural 50-85mm perspective. "
    "(3) Hands, legs, clothing, props, shadows and text must never cover or bend the key structural parts. "
    "(4) Never simplify, beautify, restyle, re-colour or re-model the product to match the scene mood; "
    "if the scene conflicts with the product, change the scene. "
    "(5) Holding/use poses must be anatomically natural and must not deform the product "
    "(no warped packs, melted tubes, twisted caps, merged or missing parts)."
)

SCENE_PRODUCT_FIDELITY_PACKAGED_EN = (
    "SCENE PRODUCT FIDELITY (packaged SKU): "
    "Exact copy of the reference tube/bottle/carton — silhouette, cap, seal, label artwork, colours. "
    "FORBIDDEN: leather, fabric weave, shoe soles, straps, screws, or reinvented packaging geometry. "
    "Product stays large, sharp, readable; scene never overrides pack identity."
)

SCENE_DISTORTION_NEGATIVE = (
    "warped product, deformed product, melted straps, twisted handles, bent sole, "
    "distorted proportions, stretched product, tiny product barely visible, "
    "product hidden by hand or leg, wrong number of straps, wrong number of handles, "
    "changed colour blocking, redrawn logo, extra product parts, missing product parts, "
    "product merged with background, different style from reference photo"
)

_SCENE_FIDELITY_MODES = frozenset(
    {GEN_MODE_STRUCTURE_LOCK, GEN_MODE_SCENE_PROTECTED, GEN_MODE_CREATIVE_PROTECTED}
)


def _mode_lock_en(mode: str, *, packaged: bool = False) -> str:
    base = _mode_lock_core_en(mode, packaged=packaged)
    if mode in _SCENE_FIDELITY_MODES:
        fidelity = SCENE_PRODUCT_FIDELITY_PACKAGED_EN if packaged else SCENE_PRODUCT_FIDELITY_EN
        return f"{base} {fidelity}"
    return base


def _mode_lock_core_en(mode: str, *, packaged: bool = False) -> str:
    if mode == GEN_MODE_IDENTITY_STRICT:
        return (
            "GENERATION ROUTE: identity_strict — Treat this as product-identity photography. "
            "Copy the reference SKU outline, parts, finish and proportions first; styling is secondary. "
            "Prefer faithful packshot geometry over dramatic redesign."
        )
    if mode == GEN_MODE_DETAIL_LOCK:
        if packaged:
            return (
                "GENERATION ROUTE: detail_lock — Macro/detail of the REAL pack only. "
                "Keep cap, laminate, print, seal and label identical to reference close-ups. "
                "Never invent leather, fabric, screws or footwear parts."
            )
        return (
            "GENERATION ROUTE: detail_lock — Macro/detail of the REAL product only. "
            "Keep seams, texture and hardware identical to reference close-ups."
        )
    if mode == GEN_MODE_STRUCTURE_LOCK:
        return (
            "GENERATION ROUTE: structure_lock — Hands/use may appear, but the product mechanism "
            "and part layout must stay identical to Product DNA / reference."
        )
    if mode == GEN_MODE_SCENE_PROTECTED:
        return (
            "GENERATION ROUTE: scene_protected — You may invent background/lifestyle, "
            "but the product pixels/geometry must remain the same SKU. "
            "Do not restyle the product to match the scene mood."
        )
    return (
        "GENERATION ROUTE: creative_protected — Marketing layout may vary, "
        "but the hero product must match Product DNA exactly."
    )


def product_dna_prompt_block(plan: dict, shot: dict | None = None) -> str:
    dna = plan.get("product_dna") or {}
    if not dna:
        return ""
    fp = (plan.get("product_dna_fingerprint_en") or dna.get("fingerprint_en") or "").strip()
    if not fp:
        fp = render_dna_fingerprint(dna)
    mode = (shot or {}).get("consistency_generation_mode") or plan.get("consistency_default_mode") or ""
    packaged = bool(plan.get("product_dna_packaged"))
    mode_lock = _mode_lock_en(mode, packaged=packaged) if mode else ""
    shot_lock = ((shot or {}).get("product_consistency_lock_en") or "").strip()
    parts = [fp]
    # shot_lock 已含 mode_lock，避免同一段约束重复两遍撑爆 prompt
    if shot_lock and mode_lock and mode_lock in shot_lock:
        parts.append(shot_lock)
    else:
        if mode_lock:
            parts.append(mode_lock)
        if shot_lock:
            parts.append(shot_lock)
    return "\n".join(parts)


def apply_product_consistency_engine(plan: dict) -> dict:
    """写入 Product DNA，并为每镜路由生成方式 + 强制一致性字段。"""
    if not isinstance(plan, dict):
        return plan

    analysis = dict(plan.get("product_analysis") or {})
    user = (plan.get("user_prompt") or plan.get("subject_lock") or "")[:2000]
    ref_ids = plan.get("reference_attachment_ids") or []
    if not isinstance(ref_ids, list):
        ref_ids = []

    existing = plan.get("product_dna")
    if isinstance(existing, dict) and existing.get("fingerprint_en") and existing.get("version") == DNA_VERSION:
        dna = existing
        # 参考图列表若后来补齐，刷新 roles
        if ref_ids and not dna.get("reference_attachment_ids"):
            dna["reference_attachment_ids"] = ref_ids
            dna["reference_roles"] = _reference_roles_from_attachments(ref_ids)
            dna["fingerprint_en"] = render_dna_fingerprint(dna)
    else:
        dna = build_product_dna(analysis, user, reference_attachment_ids=ref_ids)

    plan["product_dna"] = dna
    plan["product_dna_fingerprint_en"] = dna.get("fingerprint_en") or render_dna_fingerprint(dna)
    plan["product_consistency_priority_en"] = IMMUTABLE_PRIORITY_EN
    plan["consistency_engine_version"] = DNA_VERSION

    # identity_lock 只挂优先级指针；完整指纹由 prompt_builder 前置注入，避免双倍膨胀
    base_identity = (plan.get("identity_lock") or analysis.get("identity_lock_en") or "").strip()
    if base_identity and IMMUTABLE_PRIORITY_EN not in base_identity:
        plan["identity_lock"] = f"{IMMUTABLE_PRIORITY_EN} {base_identity}".strip()
    elif not base_identity:
        plan["identity_lock"] = (
            f"{IMMUTABLE_PRIORITY_EN} Match Product DNA fingerprint / reference SKU exactly."
        )

    neg = (plan.get("negative_prompt") or "").strip()
    if "redesigned product geometry" not in neg.lower():
        plan["negative_prompt"] = f"{neg}, {GEOMETRY_DRIFT_NEGATIVE}".strip(", ")

    has_ref = bool(ref_ids) or bool(plan.get("reference_attachment_present"))
    packaged = False
    try:
        from generation.services.selling_point_engine import _is_packaged_consumable

        packaged = _is_packaged_consumable(analysis, user)
    except Exception:  # noqa: BLE001
        packaged = False
    plan["product_dna_packaged"] = packaged
    mode_counts: dict[str, int] = {}
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        mode = classify_generation_mode(shot, plan)
        shot["consistency_generation_mode"] = mode
        mode_counts[mode] = mode_counts.get(mode, 0) + 1
        shot["product_consistency_lock_en"] = (
            f"{_mode_lock_en(mode, packaged=packaged)} "
            "Reuse the same Product DNA on this frame; no cross-frame SKU drift."
        )
        # 成分整图：无整品、不挂参考。材质整图：挂参考锁真实纹理（仍不出完整 SKU）
        is_ingredient = bool(
            shot.get("ingredient_composition_only")
            or (shot.get("visual_subject") or "") == "ingredient"
            or (shot.get("frame3_variant") or shot.get("frame5_variant") or "")
            == "ingredient_composition"
        )
        is_material = bool(
            shot.get("material_composition_only")
            or (shot.get("visual_subject") or "") == "material"
            or (shot.get("frame3_variant") or shot.get("frame5_variant") or "")
            == "material_composition"
        )
        if has_ref and is_ingredient:
            shot["reference_mode"] = "none"
            shot.pop("reference_attachment_indices", None)
            shot.pop("reference_modes", None)
        elif has_ref:
            shot["reference_mode"] = "identity"
            shot.setdefault("reference_attachment_indices", [0])
            shot.setdefault("reference_modes", ["identity"])
            if is_material or (shot.get("visual_subject") or "") in ("pack_surface", "pack_structure"):
                if packaged:
                    shot["reference_purpose_hint_en"] = (
                        "Attached image = packaging surface/structure truth only. "
                        "Crop into laminate/print/cap; never invent leather or fabric; "
                        "do not redraw a shoe/bag."
                    )
                else:
                    shot["reference_purpose_hint_en"] = (
                        "Attached image = texture/material truth only. Crop into the real surface; "
                        "do not redraw a full shoe/bag packshot."
                    )
        extra = (shot.get("negative_extra") or "").strip()
        if "redesigned product geometry" not in extra.lower():
            shot["negative_extra"] = f"{extra}, {GEOMETRY_DRIFT_NEGATIVE}".strip(", ")
        if mode in _SCENE_FIDELITY_MODES and not (is_ingredient or is_material):
            extra = (shot.get("negative_extra") or "").strip()
            if "warped product" not in extra.lower():
                shot["negative_extra"] = f"{extra}, {SCENE_DISTORTION_NEGATIVE}".strip(", ")

        # 路由意图：场景类标记可走合成（实现层可读取）
        if mode == GEN_MODE_SCENE_PROTECTED:
            shot["preferred_render_pipeline"] = "reference_edit_or_product_composite"
        elif mode == GEN_MODE_IDENTITY_STRICT:
            shot["preferred_render_pipeline"] = "identity_reference_first"
        elif mode == GEN_MODE_DETAIL_LOCK:
            shot["preferred_render_pipeline"] = "detail_reference_edit"
        else:
            shot["preferred_render_pipeline"] = "reference_protected_generation"

    plan["consistency_route_summary"] = mode_counts
    plan["sku_strict_guard_en"] = plan.get("product_dna_fingerprint_en")
    return plan


def ensure_product_consistency_on_plan(plan: dict) -> dict:
    """幂等入口：无 DNA 则建档并路由。"""
    return apply_product_consistency_engine(plan)
