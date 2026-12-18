"""使用/场景镜产品保真（全品类）：人用手持、穿着、生活场景时，禁止把 SKU 画歪、加件、少件、改结构。

鞋类会在 footwear_structure 里再叠一层鞋带条数锁；本模块覆盖瓶罐、包、服饰、工具等所有品类。
"""

from __future__ import annotations

import re
from typing import Any

# 使用/场景高发畸变镜（TK 九图 + 通用 role）
_USAGE_INDEXES = frozenset({4, 6, 7, 9})
_USAGE_ROLES = frozenset(
    {
        "trust_proof",
        "ease_objection",
        "lifestyle_payoff",
        "lifestyle",
        "scene_immersion",
        "usp_primary",
        "how_to",
        "usage_demo",
    }
)

USAGE_DISTORTION_NEGATIVE = (
    "warped product, deformed product, redesigned product, morphing product, "
    "extra product parts, missing product parts, merged parts, melted edges, "
    "wrong part count, invented handle, invented strap, invented spout, invented pump, "
    "twisted packaging, stretched logo, wrong proportions vs reference, "
    "product reshaped to fit the hand or foot, beautified redesign of the SKU"
)

USAGE_INTEGRITY_LOCK_TEMPLATE = (
    "USAGE PRODUCT INTEGRITY LOCK (frame {idx}) — HIGHEST PRIORITY OVER SCENE / MODEL / FASHION: "
    "Hands, feet, body and lifestyle may change, but the sellable product must be an EXACT copy of the "
    "reference SKU. Same silhouette, proportions, part count, part layout, colours, material finish and "
    "logos. FORBIDDEN: adding parts, removing parts, merging parts, melting edges, stretching the body, "
    "or redesigning the product so it 'fits' the pose better. If the pose would distort the product, "
    "simplify the pose — never the product. "
    "{structure_bits}"
    "Keep the product large and readable (≥30% of frame when it is a hero object). "
    "Natural 50–85mm perspective; no extreme foreshortening of the SKU."
)


def _shot_index(shot: dict) -> int:
    try:
        return int(shot.get("index") or 0)
    except (TypeError, ValueError):
        return 0


def shot_is_usage_or_scene(shot: dict, plan: dict | None = None) -> bool:
    """是否为「人/手/脚介入或生活场景」高畸变镜。"""
    idx = _shot_index(shot)
    role = (shot.get("role") or "").strip()
    if idx in _USAGE_INDEXES or role in _USAGE_ROLES:
        return True
    mode = (shot.get("human_cast_mode") or "").strip().lower()
    if mode in ("full", "face", "hands", "hair") or shot.get("human_cast_mandatory"):
        return True
    gen = (shot.get("consistency_generation_mode") or "").strip()
    if gen in ("scene_protected", "structure_lock"):
        return True
    task = shot.get("marketing_task") or {}
    blob = f"{task.get('person_en') or ''} {task.get('visual_en') or ''}"
    if re.search(r"\b(hand|hands|foot|feet|wear|worn|hold|holding|model|person|arm)\b", blob, re.I):
        return True
    return False


def _structure_bits_from_plan(plan: dict) -> str:
    bits: list[str] = []
    dna = plan.get("product_dna") or {}
    for p in (dna.get("immutable_structure") or [])[:6]:
        t = str(p).strip()
        if t:
            bits.append(t)
    analysis = plan.get("product_analysis") or {}
    structure = str(analysis.get("product_structure_en") or "").strip()
    if structure:
        bits.append(f"Visible structure: {structure[:220]}")
    fw = plan.get("footwear_structure") or dna.get("footwear_structure") or {}
    if isinstance(fw, dict) and fw.get("strap_count"):
        bits.append(
            f"If footwear: exactly {fw['strap_count']} straps/bands — never add or drop one."
        )
    # 包类启发式
    blob = " ".join(
        [
            str(analysis.get("category") or ""),
            str(analysis.get("product_name_en") or ""),
            structure,
        ]
    ).lower()
    if re.search(r"\b(bag|handbag|tote|backpack|crossbody|purse|包)\b", blob):
        bits.append(
            "If a bag: keep the same handle/strap count and attachment points as the reference; "
            "do not invent a second strap or delete a handle."
        )
    if re.search(r"pump|喷头|泵头|瓶|bottle|jar|tube|管", blob):
        bits.append(
            "If packaging: keep pump/cap/spout geometry and label layout identical; "
            "do not reshape the bottle to fit the hand."
        )
    if not bits:
        bits.append(
            "Match part count and topology from the reference photo exactly "
            "(handles, straps, caps, buttons, seams, screws)."
        )
    # 去重保序
    seen = set()
    out = []
    for b in bits:
        if b not in seen:
            seen.add(b)
            out.append(b)
    return "STRUCTURE FACTS: " + " ".join(out[:8]) + " "


def build_usage_integrity_lock_en(shot: dict, plan: dict) -> str:
    idx = _shot_index(shot)
    return USAGE_INTEGRITY_LOCK_TEMPLATE.format(
        idx=idx or "usage",
        structure_bits=_structure_bits_from_plan(plan),
    )


def build_usage_pose_safe_en(shot: dict, plan: dict) -> str:
    """降低导致产品重画的剧烈动作。"""
    idx = _shot_index(shot)
    analysis = plan.get("product_analysis") or {}
    cat = f"{analysis.get('category') or ''} {analysis.get('product_name_en') or ''}".lower()
    if re.search(r"shoe|sandal|heel|slipper|sneaker|boot|鞋|凉鞋|拖鞋", cat):
        return (
            f"USAGE POSE (product-safe, frame {idx}) — Keep contact calm: planted foot or gentle hold. "
            "No extreme kick/twist that forces the model to reinvent the product."
        )
    if re.search(r"bag|handbag|tote|backpack|包", cat):
        return (
            f"USAGE POSE (product-safe, frame {idx}) — Hold or wear the bag naturally without "
            "stretching straps or inventing hardware; bag body stays rigid like the reference."
        )
    return (
        f"USAGE POSE (product-safe, frame {idx}) — Hands/body may demonstrate use, but keep a stable "
        "grip/angle so the product geometry stays identical to the reference. "
        "Prefer a clear 3/4 product view over a dramatic motion blur."
    )


def apply_usage_product_integrity(plan: dict) -> dict:
    """全品类：给使用/场景镜写入保真锁，并标记自动质检。"""
    if not isinstance(plan, dict):
        return plan
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    # 套图 + 有参考的直出/导演模板都适用
    tpl = (plan.get("plan_template") or "").strip()
    if not is_listing_ecommerce_plan(plan) and tpl not in (
        "user_brief_direct",
        "reference_guided",
        "amazon_listing_7",
    ):
        # 仍尝试：只要有 shots + 参考
        if not plan.get("shots"):
            return plan

    has_ref = bool(plan.get("reference_attachment_ids") or plan.get("reference_attachment_present"))
    locked = 0
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        if not shot_is_usage_or_scene(shot, plan):
            continue
        # 白底/材质/成分整图不走「使用保真」叙事
        if (shot.get("role") or "") == "white_bg_catalog" or _shot_index(shot) == 2:
            continue
        if shot.get("material_composition_only") or shot.get("ingredient_composition_only"):
            continue

        lock = build_usage_integrity_lock_en(shot, plan)
        shot["usage_product_integrity_lock_en"] = lock
        shot["usage_product_qa"] = True
        pose = build_usage_pose_safe_en(shot, plan)
        # 不覆盖鞋类更具体的 structure-safe pose；否则追加
        existing_pose = (shot.get("fashion_model_pose_lock_en") or "").strip()
        if "structure-safe" not in existing_pose.lower() and "product-safe" not in existing_pose.lower():
            shot["fashion_model_pose_lock_en"] = f"{existing_pose} {pose}".strip()
        elif "product-safe" not in existing_pose.lower() and "USAGE POSE" not in existing_pose:
            shot["fashion_model_pose_lock_en"] = f"{existing_pose} {pose}".strip()

        neg = (shot.get("negative_extra") or "").strip()
        if "warped product" not in neg.lower() or "redesigned product" not in neg.lower():
            shot["negative_extra"] = f"{neg}, {USAGE_DISTORTION_NEGATIVE}".strip(", ")

        if has_ref:
            shot["reference_mode"] = "identity"
            shot.setdefault("reference_attachment_indices", [0])
            shot.setdefault("reference_modes", ["identity"])
            hint = (shot.get("reference_purpose_hint_en") or "").strip()
            base_hint = (
                "Attached reference = product structure truth (part count, silhouette, colours). "
                "Copy the product exactly into the usage scene; do not redesign it for the pose."
            )
            if "structure truth" not in hint.lower():
                shot["reference_purpose_hint_en"] = f"{hint} {base_hint}".strip()

        # 营销任务单：前置保真句，避免场景文案盖掉
        task_lock = (shot.get("marketing_task_lock_en") or "").strip()
        if task_lock and "USAGE PRODUCT INTEGRITY LOCK" not in task_lock:
            shot["marketing_task_lock_en"] = f"{lock} {task_lock}".strip()
        locked += 1

    if locked:
        plan["usage_product_integrity_en"] = (
            "USAGE PRODUCT INTEGRITY — On every hand/foot/lifestyle frame, the SKU must match the "
            "reference exactly (part count and geometry). Pose yields to product structure."
        )
        plan["usage_product_integrity_preview_zh"] = (
            f"**【使用场景保真】** 已对 {locked} 张使用/场景图加产品结构锁"
            "（禁止加件/少件/拉变形；姿势迁就产品）。"
        )
    return plan


def shot_needs_usage_product_qa(shot: dict, plan: dict, *, has_reference: bool) -> bool:
    """总质检关闭时，使用/场景镜仍自动做产品保真质检。"""
    if not has_reference:
        return False
    if not shot.get("usage_product_qa") and not shot.get("footwear_strap_qa"):
        return False
    if shot.get("material_composition_only") or shot.get("ingredient_composition_only"):
        return False
    if str(shot.get("reference_mode") or "identity").strip().lower() == "none":
        return False
    return shot_is_usage_or_scene(shot, plan) or bool(shot.get("footwear_strap_qa"))
