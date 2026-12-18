"""包装消费品图3/5 材质门闸：禁止鞋包 leather/grain/weave 路径。"""

from __future__ import annotations

import re
from typing import Any

_LEATHER_GRAIN = re.compile(
    r"\b(?:"
    r"leather|suede|nubuck|patent\s*leather|cowhide|calfskin|"
    r"grain|weave|woven|stitching|outsole|tread|zipper\s*pull|"
    r"shoe\s*upper|handbag\s*leather|pebbled"
    r")\b|"
    r"真皮|皮革|牛皮|羊皮|绒面|翻毛|麂皮|漆皮|网面|飞织|鞋面|鞋底",
    re.I,
)

_PACKAGED_SURFACE_LOCK = (
    "PACKAGED SURFACE FRAME — SUBJECT is the real packaging surface of THIS SKU only. "
    "Show one verified zone: glossy/matte laminated tube body, printed carton face, "
    "cap/nozzle seam, crimp seal, or label print finish. "
    "Fill ≥70% with THAT packaging surface from the reference photo. "
    "FORBIDDEN: leather, suede, fabric weave, shoe grain, wood grain, textile, "
    "handbag material, inventing a different material than the uploaded pack. "
    "The sellable unit may appear as a thin edge identity anchor only. "
    "Designed commercial still-life; single photo; no lifestyle room; no face."
)

_PACKAGED_STRUCT_LOCK = (
    "PACKAGED STRUCTURE FRAME — SUBJECT is one construction detail of THIS pack: "
    "cap geometry, flip-top hinge, nozzle opening, tube shoulder, carton flap, or seal crimp. "
    "Keep proportions identical to reference. "
    "FORBIDDEN: leather/fabric craft close-ups, shoe hardware, unrelated materials."
)

_PACKAGED_NEGATIVE = (
    "leather texture, black leather, suede, nubuck, patent leather, fabric weave, "
    "textile grain, shoe upper, handbag leather, wood grain, invented material, "
    "full lifestyle room, face portrait"
)


def is_packaged_consumable_plan(plan: dict) -> bool:
    from generation.services.selling_point_engine import _is_packaged_consumable

    analysis = plan.get("product_analysis") or {}
    user = plan.get("user_prompt") or ""
    return _is_packaged_consumable(analysis, user)


def packaged_surface_focus_en(analysis: dict) -> str:
    """优先用识图表面描述；过滤皮革词后给管/盒默认。"""
    for key in (
        "material_surface_en",
        "material_texture_en",
        "texture_description",
        "product_structure_en",
    ):
        raw = str(analysis.get(key) or "").strip()
        if not raw:
            continue
        if _LEATHER_GRAIN.search(raw):
            continue
        return raw[:160]
    zone = (analysis.get("application_zone") or "").strip()
    noun = str(analysis.get("product_name_en") or analysis.get("category") or "the pack").strip()[:60]
    if zone == "oral" or re.search(r"tooth|oral|牙膏", noun, re.I):
        return (
            f"the laminated toothpaste tube body and printed label finish of {noun} "
            "(gloss/matte plastic laminate — NOT leather, NOT fabric)"
        )
    return (
        f"the real packaging surface of {noun}: laminate, print, cap edge or carton face "
        "(NOT leather, NOT weave, NOT shoe material)"
    )


def build_packaged_material_contract(plan: dict) -> dict:
    analysis = plan.get("product_analysis") or {}
    focus = packaged_surface_focus_en(analysis)
    lock = (
        f"{_PACKAGED_SURFACE_LOCK} "
        f"Verified surface focus: {focus}."
    )
    return {
        "visual_subject": "pack_surface",
        "background_id": "clean_studio",
        "lock_en": lock,
        "preview_zh": "包装表面：管身/印刷/盖口质感；禁止皮料织物",
        "negative": _PACKAGED_NEGATIVE,
    }


def scrub_leather_language(text: str) -> str:
    if not text:
        return text
    out = _LEATHER_GRAIN.sub("packaging surface", text)
    out = re.sub(
        r"(?:weave,\s*)?grain,\s*coating,\s*stitching",
        "coating, print finish, cap edge",
        out,
        flags=re.I,
    )
    out = re.sub(
        r"grain,\s*weave,\s*stitching,\s*tread,\s*lining,\s*zipper,\s*hardware",
        "laminate, print, cap, seal, label finish",
        out,
        flags=re.I,
    )
    return re.sub(r"\s{2,}", " ", out).strip()


def apply_packaged_surface_gate(plan: dict) -> dict:
    """包装品：改写图3/5材质合同，注入禁皮料锁，纠正 Registry 文案。"""
    if not isinstance(plan, dict) or not is_packaged_consumable_plan(plan):
        return plan

    contract = build_packaged_material_contract(plan)
    plan["material_subject_contract"] = contract
    plan["packaged_surface_gate"] = True

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue

        # 清掉误开的鞋包材质整图
        if shot.get("material_composition_only") and idx in (3, 5):
            shot["material_composition_only"] = False
            shot.pop("material_composition_variant", None)

        vid = (
            shot.get("frame3_variant")
            or shot.get("frame5_variant")
            or shot.get("layout_subtype")
            or ""
        ).strip()
        is_mat = vid in ("product_detail_macro", "material_composition") or shot.get(
            "visual_subject"
        ) in ("material", "pack_surface")

        theme3 = (shot.get("info_theme_id") or "").strip()
        # 图3 若已规划为核心卖点/成分，禁止改写成「包装表面特写」（否则与 V2 购买理由冲突）
        if idx == 3 and theme3 in (
            "core_benefit",
            "verified_ingredient",
            "felt_benefit",
            "purchase_reason",
        ):
            for key in (
                "material_subject_lock_en",
                "composition_mandate",
                "frame3_content_lock",
                "creative_visual_director_en",
            ):
                val = shot.get(key)
                if isinstance(val, str) and _LEATHER_GRAIN.search(val):
                    shot[key] = scrub_leather_language(val)
            shot["visual_subject"] = "benefit_visual"
            shot["frame_registry_role"] = "core_purchase_reason"
            shot["frame_mission_en"] = (
                "Show ONE verified purchase reason with Spanish headline — not a packaging-surface craft macro"
            )
            shot["frame_visual_story_en"] = (
                "Benefit-led still life naming the concrete claim; no mint/herbs unless verified"
            )
            shot["consumer_takeaway_en"] = "I understand the key reason to buy this SKU"
            neg = (shot.get("negative_extra") or "").strip()
            if "leather texture" not in neg.lower():
                shot["negative_extra"] = f"{neg}, {_PACKAGED_NEGATIVE}".strip(", ")
        elif idx == 3 and (is_mat or vid == "product_detail_macro"):
            shot["visual_subject"] = "pack_surface"
            shot["material_subject_lock_en"] = contract["lock_en"]
            shot["frame3_content_lock"] = contract["lock_en"]
            shot["composition_mandate"] = scrub_leather_language(
                f"{contract['lock_en']} {shot.get('composition_mandate') or ''}"
            )
            shot["creative_visual_task_zh"] = contract["preview_zh"]
            shot["story_beat_lock"] = (
                "PACK SURFACE BEAT — Packaging laminate/print/cap only; never leather or fabric."
            )
            neg = (shot.get("negative_extra") or "").strip()
            if "leather texture" not in neg.lower():
                shot["negative_extra"] = f"{neg}, {_PACKAGED_NEGATIVE}".strip(", ")
            # Registry 身份：印刷表面而非通用材质
            shot["frame_registry_role"] = "pack_print_surface"
            shot["frame_mission_en"] = "Show verified packaging print / laminate surface"
            shot["frame_visual_story_en"] = "Close look at tube/carton print finish or laminate"
            shot["consumer_takeaway_en"] = "I already see the real packaging surface quality"

        if idx == 5:
            # 结构特写：盖子/管口，不是皮料
            struct = _PACKAGED_STRUCT_LOCK
            if vid in ("material_composition", "product_detail_macro") or shot.get(
                "material_composition_only"
            ):
                shot["material_composition_only"] = False
                shot["visual_subject"] = "pack_structure"
                shot["material_subject_lock_en"] = struct
                shot["frame_content_lock"] = struct
            # 清洗已有锁文里的皮革词
            for key in (
                "material_subject_lock_en",
                "composition_mandate",
                "action_lock",
                "frame_single_focus_en",
                "creative_detail_direction_en",
                "creative_visual_director_en",
                "marketing_task_lock_en",
            ):
                val = shot.get(key)
                if isinstance(val, str) and _LEATHER_GRAIN.search(val):
                    shot[key] = scrub_leather_language(val)
            neg = (shot.get("negative_extra") or "").strip()
            if "leather texture" not in neg.lower():
                shot["negative_extra"] = f"{neg}, {_PACKAGED_NEGATIVE}".strip(", ")

        # 任意镜：清洗 marketing visual 里的 oral care 当品名以外的皮革泄漏
        task = shot.get("marketing_task")
        if isinstance(task, dict):
            for tk in ("visual_en", "scene_en", "benefit_en", "name_en"):
                if isinstance(task.get(tk), str) and _LEATHER_GRAIN.search(task[tk]):
                    task[tk] = scrub_leather_language(task[tk])
            shot["marketing_task"] = task

    return plan


def packaged_dna_immutable_points(analysis: dict, user_prompt: str = "") -> list[str]:
    """包装类专属不可变结构（替代 screw/strap/sole）。"""
    noun = str(analysis.get("product_name_en") or analysis.get("category") or "pack").strip()[:80]
    points = [
        f"Keep exact outer silhouette and proportions of {noun} from the reference packshot.",
        "Preserve cap/closure geometry, tube shoulder or carton edges, and seal/crimp shape.",
        "Keep label artwork layout, logo placement, and printed colour blocks identical.",
        "Do not invent straps, screws, soles, handles, zippers, or footwear hardware.",
        "Surface finish (gloss/matte laminate) must match reference — never convert to leather or fabric.",
    ]
    colors = analysis.get("primary_colors") or []
    if isinstance(colors, list) and colors:
        points.append("Keep exact packaging colours: " + "; ".join(str(c) for c in colors[:6]) + ".")
    label = str(analysis.get("label_text_exact") or "").strip()
    if label:
        points.append(f"Visible packaging text must match reference when readable: {label[:120]}")
    return points[:10]
