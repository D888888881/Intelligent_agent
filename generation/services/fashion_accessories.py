"""鞋包/时尚配件：材质无整品帧 + 机位/摆放/模特动作去雷同。"""

from __future__ import annotations

import re

from generation.services.listing_bundle import is_listing_ecommerce_plan

FASHION_CATEGORY_BUCKET = "fashion_accessories"

_FASHION_KW = re.compile(
    r"("
    r"shoe|shoes|sneaker|sneakers|boot|boots|heel|heels|loafer|sandal|sandals|"
    r"footwear|slipper|slippers|oxford|pump|pumps|"
    r"handbag|handbags|purse|purses|tote|clutch|backpack|crossbody|shoulder\s*bag|"
    r"messenger\s*bag|wallet|briefcase|luggage|"
    r"鞋|鞋子|运动鞋|跑鞋|板鞋|靴子|短靴|长靴|高跟鞋|凉鞋|拖鞋|帆布鞋|皮鞋|"
    r"包|包包|手提包|单肩包|斜挎包|双肩包|背包|托特|手拿包|钱包|箱包"
    r")",
    re.I,
)

MATERIAL_NO_PRODUCT_NEGATIVE = (
    "full sellable SKU packshot, complete product silhouette centered, "
    "model wearing full outfit as hero, catalog front 3/4 full unit, upright product on table packshot, "
    "nine identical standing model poses, same three-quarter product angle repeated"
)

FRAME8_INVENTED_COLORWAY_NEGATIVE = (
    "invented colorways, extra shoes in other colours, rainbow shoe grid, "
    "multi-colour lineup not in the reference, duplicate pairs in different colours, "
    "fake colour variants, staggered colorways that were not uploaded"
)

# 鞋包专属产品摆放（替换瓶罐 upright/tube 话术）
FASHION_PRODUCT_POSE_BY_INDEX: dict[int, str] = {
    1: (
        "PRODUCT PHYSICAL POSE — Footwear/bag at a dynamic diagonal (~30–40°); "
        "show depth and one signature edge (toe box, sole edge, flap, or hardware). "
        "NOT a centered straight catalog twin of the reference photo."
    ),
    2: (
        "PRODUCT PHYSICAL POSE — Straight catalog on white ONLY: full pair or bag front readable; "
        "this index alone may use the compliance upright/front view."
    ),
    3: (
        "PRODUCT PHYSICAL POSE — If product appears: reclined/side profile OR single unit cropped; "
        "prefer material/structure subject. FORBIDDEN: same 3/4 standing pair as frame 1."
    ),
    4: (
        "PRODUCT PHYSICAL POSE — Asymmetric staging; shoe sole or bag interior/hardware angled toward lens; "
        "NOT identical front 3/4 hero pose."
    ),
    5: (
        "PRODUCT PHYSICAL POSE — Prefer NO full SKU. If any product edge appears, keep it under 15% of frame. "
        "Subject is material/texture/stitching/hardware only."
    ),
    6: (
        "PRODUCT PHYSICAL POSE — Lifestyle: shoe on foot mid-stride OR bag worn on shoulder at natural scale; "
        "product is secondary to the scene. NOT floating centered packshot."
    ),
    7: (
        "PRODUCT PHYSICAL POSE — In-use / try-on moment: hands adjusting strap, tying lace, opening flap, "
        "or feet only close crop — vary vs frame 6. NOT static model standing facing camera with bag at hip."
    ),
    8: (
        "PRODUCT PHYSICAL POSE — Flat lay from above of the ONE uploaded SKU only "
        "(same colour, same pair/unit — may show front/side/sole angles of THAT unit). "
        "Units staggered, not all parallel 3/4. ONLY overhead/near-overhead. "
        "FORBIDDEN: inventing extra colourways or extra pairs in other colours."
    ),
    9: (
        "PRODUCT PHYSICAL POSE — Environment-first payoff: product small in lower third or worn naturally; "
        "NOT large centered catalog shoe/bag."
    ),
}

FASHION_PLACEMENT_BY_INDEX: dict[int, str] = {
    1: (
        "PLACEMENT — Off-center hero with bold negative space for headline; "
        "diagonal long axis; NOT dead-center twin of white catalog."
    ),
    2: "PLACEMENT — Dead-center seamless white compliance only.",
    3: (
        "PLACEMENT — Material/texture fills most of frame; product edge optional at border. "
        "NOT full pair centered."
    ),
    4: "PLACEMENT — Asymmetric thirds; avoid repeating frame-1 hero silhouette.",
    5: (
        "PLACEMENT — Full-bleed material/structure still-life; designed stage; "
        "NO full sellable SKU unit."
    ),
    6: (
        "PLACEMENT — Street/cafe/home depth; model or prop in rule-of-thirds; "
        "product integrated, not pasted center."
    ),
    7: (
        "PLACEMENT — Interaction crop (hands/feet/strap) OR candid 3/4 walking; "
        "FORBIDDEN: same standing face-camera pose as every other fashion listing."
    ),
    8: (
        "PLACEMENT — Overhead flat lay of the single sellable SKU only. "
        "You may rearrange the same pair/unit (one flipped to sole, one side view) — "
        "NOT a multi-colour grid and NOT staggered invented colorways."
    ),
    9: "PLACEMENT — Wide aspirational scene; product small or worn; environment dominates.",
}

# 有人镜：强制互斥模特动作，打破「站立 3/4 + 同侧放鞋」
FASHION_MODEL_POSE_BY_INDEX: dict[int, str] = {
    6: (
        "MODEL POSE DIVERSITY — Walking mid-stride OR seated with crossed legs showing footwear; "
        "camera at knee or hip height. Bag: worn crossbody/shoulder naturally while moving. "
        "FORBIDDEN: static standing face-on with feet parallel and bag hanging still at the hip."
    ),
    7: (
        "MODEL POSE DIVERSITY — Different from frame 6: lace-tying / strap adjust / opening zipper close-up, "
        "OR mirror check from side/back, OR feet-only try-on crop. "
        "FORBIDDEN: copy frame-6 standing pose or identical shoe 3/4 angle."
    ),
    9: (
        "MODEL POSE DIVERSITY — Lifestyle payoff: sitting cafe edge, leaning on wall, OR candid back/side view "
        "walking away. Product visible but not catalog-centered. "
        "FORBIDDEN: same standing front 3/4 as frames 6–7."
    ),
}

MATERIAL_COMPOSITION_VARIANT_FRAME3 = {
    "id": "material_composition",
    "label_zh": "材质结构整图",
    "action_code": "frame3_material_only",
    "density": "balanced",
    "human": "none",
    "archetype": "material_full_bleed",
    "scene_family": "material_still_life",
    "mandate_en": (
        "FRAME 3 — DETAIL & CRAFTSMANSHIP: the verified material/structure from the product reference "
        "(grain, weave, stitching, tread, lining, zipper, hardware, or key functional part) "
        "dominates the frame on an art-directed stage. NO full sellable SKU unit, NO model. "
        "Premium still-life; single photo, not collage."
    ),
}

MATERIAL_COMPOSITION_VARIANT_FRAME5 = {
    "id": "material_composition",
    "label_zh": "材质结构整图",
    "action_code": "frame5_material_only",
    "density": "balanced",
    "human": "none",
    "archetype": "material_full_bleed",
    "scene_family": "material_still_life",
    "mandate_en": (
        "FRAME 5 — Material/structure still life. Texture and craft occupy about three quarters of the picture, "
        "large and overlapping, with soft studio light. No full product unit and no person."
    ),
}


def text_matches_fashion_accessories(text: str) -> bool:
    return bool(_FASHION_KW.search(text or ""))


def plan_is_fashion_accessories(plan: dict) -> bool:
    cs = plan.get("category_strategy") or {}
    if (cs.get("category_bucket") or "").strip() == FASHION_CATEGORY_BUCKET:
        return True
    analysis = plan.get("product_analysis") or {}
    blob = " ".join(
        [
            str(analysis.get("category") or ""),
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("product_name_es") or ""),
            str(analysis.get("product_name_zh") or ""),
            str(analysis.get("primary_function") or ""),
            str(plan.get("user_prompt") or "")[:500],
        ]
    )
    return text_matches_fashion_accessories(blob)


def listing_has_material_story(plan: dict) -> bool:
    """鞋包等：允许「材质/结构整图」无整品帧。"""
    if not plan_is_fashion_accessories(plan):
        return False
    return True


_MATERIAL_TOKENS = (
    "patent", "leather", "suede", "nubuck", "mesh", "knit", "canvas", "denim", "rubber",
    "pvc", "pu ", " polyurethane", "plastic", "satin", "silk", "velvet", "corduroy",
    "raffia", "straw", "woven", "nylon", "polyester", "cotton", "wool", "fleece",
    "glossy", "matte", "pebbled", "grain", "fabric", "textile", "foam", "eva",
    "metal", "hardware", "stitch", "outsole", "tread", "upper",
    "漆皮", "真皮", "皮革", "牛皮", "羊皮", "绒面", "翻毛皮", "麂皮", "网面", "飞织",
    "帆布", "橡胶", "缎面", "草编", "编织",
)


def _analysis_material_blob(analysis: dict, user_prompt: str = "") -> str:
    parts = [
        analysis.get("material_surface_en"),
        analysis.get("material_texture_en"),
        analysis.get("texture_description"),
        analysis.get("product_structure_en"),
        analysis.get("identity_lock_en"),
        analysis.get("visual_identity"),
        user_prompt[:300],
    ]
    return " ".join(str(p or "").strip() for p in parts if p)


def _extract_mentioned_materials(blob: str) -> list[str]:
    low = (blob or "").lower()
    found: list[str] = []
    rules = [
        ("patent leather", r"patent|漆皮"),
        ("smooth leather", r"\bleather\b|真皮|牛皮|羊皮|皮革"),
        ("suede / nubuck", r"suede|nubuck|绒面|翻毛|麂皮"),
        ("knit / mesh textile", r"\bmesh\b|knit|飞织|网面"),
        ("canvas fabric", r"canvas|帆布"),
        ("rubber outsole", r"rubber|橡胶|outsole|tread"),
        ("woven raffia/straw", r"raffia|straw|草编|编织"),
        ("satin / silk", r"satin|silk|缎面"),
        ("glossy PU / synthetic", r"\bpu\b|polyurethane|pvc|synthetic|人造"),
        ("metal hardware", r"hardware|zipper|buckle|五金|拉链"),
        ("visible stitching", r"stitch|缝线|车线"),
    ]
    for label, pat in rules:
        if re.search(pat, low, re.I) and label not in found:
            found.append(label)
    return found


def build_fashion_material_focus(analysis: dict, user_prompt: str = "") -> str:
    """优先用识图给出的真实材质；禁止无证据时默认写成皮革。"""
    dedicated = str(
        analysis.get("material_surface_en")
        or analysis.get("material_texture_en")
        or analysis.get("texture_description")
        or ""
    ).strip()
    if dedicated:
        return dedicated[:320]

    blob = _analysis_material_blob(analysis, user_prompt)
    mentioned = _extract_mentioned_materials(blob)
    structure = str(analysis.get("product_structure_en") or "").strip()
    if mentioned:
        focus = (
            f"EXACT materials from the product reference: {', '.join(mentioned)}. "
            f"{structure[:160] if structure else ''} "
            "Macro of THESE surfaces only — grain/weave/finish must match the reference photo."
        )
        return re.sub(r"\s+", " ", focus).strip()[:360]

    # 结构描述里若完全没有材质词，仍用结构事实，而不是编造皮革
    if structure and any(t in structure.lower() for t in ("upper", "sole", "strap", "heel", "toe", "stitch")):
        return (
            f"Macro of the REAL product surface from reference: {structure[:220]}. "
            "Copy the visible finish exactly; do not invent leather/suede/mesh that is not on the product."
        )[:360]

    identity = str(analysis.get("visual_identity") or analysis.get("identity_lock_en") or "").strip()
    if identity and any(t in identity.lower() for t in _MATERIAL_TOKENS):
        return (
            f"Macro matching the reference product surface: {identity[:220]}. "
            "Only materials visible on the SKU."
        )[:360]

    # 无类目硬编码：一律按参考图真实表面；结构/品名仅作辅助，不写成 bag/shoe
    noun = str(analysis.get("product_name_en") or analysis.get("category") or "product").strip()[:80]
    if structure:
        return (
            f"Macro of the REAL product surface from reference ({noun}): {structure[:200]}. "
            "Copy the visible finish exactly; do not invent materials not on the SKU; "
            "NOT a full sellable unit packshot."
        )[:360]
    return (
        f"Macro of the REAL product surface from the reference photo only ({noun}): "
        "whatever grain, weave, gloss/matte, stitching or hardware is actually visible — "
        "NOT a generic stock texture, NOT the full sellable SKU silhouette."
    )[:360]


def _material_evidence_strong(analysis: dict, user_prompt: str = "") -> bool:
    if str(analysis.get("material_surface_en") or analysis.get("material_texture_en") or "").strip():
        return True
    blob = _analysis_material_blob(analysis, user_prompt)
    return bool(_extract_mentioned_materials(blob))


def build_material_composition_lock_en(plan: dict) -> str:
    analysis = plan.get("product_analysis") or {}
    user_prompt = plan.get("user_prompt") or ""
    focus = build_fashion_material_focus(analysis, user_prompt)
    mentioned = _extract_mentioned_materials(_analysis_material_blob(analysis, user_prompt))
    strong = _material_evidence_strong(analysis, user_prompt)
    forbid = (
        "Do NOT invent materials that are not on the reference "
        "(no fake leather/mesh/suede/metal finish that the SKU does not have). "
    )
    if mentioned:
        forbid += f"Allowed material vocabulary for this SKU: {', '.join(mentioned)}. "
    if strong:
        density = f"Fill ≥75% of the frame with: {focus}."
        subject = "DETAIL & CRAFTSMANSHIP — material/texture is the subject, edge to edge."
    else:
        density = (
            f"Key functional part / structure close-up dominates the frame: {focus}. "
            "Prefer a readable craft/structure crop over an arbitrary full-bleed texture fill."
        )
        subject = "DETAIL & CRAFTSMANSHIP — structure or key component is the subject, not a packshot."
    return (
        f"MATERIAL COMPOSITION FRAME — {subject} "
        f"{density} "
        "REFERENCE TEXTURE TRUTH — The attached product photo is the ONLY authority for material, "
        "grain, weave, gloss/matte and colour of the surface; crop into that real surface. "
        f"{forbid}"
        "Art-directed still-life stage: seamless color field or soft gradient only (no bedroom/street). "
        "NO full sellable SKU unit, NO complete product silhouette packshot, NO model, NO white catalog. "
        "Optional tiny craft labels (2–5 words) name what is visible."
    )


def shot_is_material_composition_frame(shot: dict) -> bool:
    if shot.get("material_composition_only"):
        return True
    for key in ("frame3_variant", "frame5_variant", "layout_subtype"):
        if (shot.get(key) or "").strip() == "material_composition":
            return True
    return False


MATERIAL_WRONG_SURFACE_NEGATIVE = (
    "wrong material vs reference, invented leather texture, invented suede, invented mesh, "
    "stock leather background, generic fabric that does not match the product, "
    "different grain than the reference, different gloss than the product"
)


def apply_material_composition_shot_flags(shot: dict, plan: dict) -> None:
    lock = build_material_composition_lock_en(plan)
    shot["material_composition_only"] = True
    shot["visual_subject"] = "material"
    shot["material_subject_lock_en"] = lock
    shot["frame_content_lock"] = lock
    shot["creative_visual_task_zh"] = "细节与工艺：必须与参考图真实材质/结构一致，禁止完整可售 SKU 外形"
    shot["story_beat_lock"] = (
        "MATERIAL COMPOSITION BEAT — Real product texture/structure only; designed still-life; no full SKU unit."
    )
    shot["human_cast_mode"] = "none"
    # 必须挂参考图锁真实材质；用途是纹理/结构真相，不是复刻整件商品
    shot["reference_mode"] = "identity"
    shot["reference_attachment_indices"] = [0]
    shot["reference_modes"] = ["identity"]
    shot["reference_purpose_hint_en"] = (
        "Attached image = texture/material/structure truth only. Crop into the real surface; "
        "do not redraw a full sellable SKU packshot."
    )
    neg = (shot.get("negative_extra") or "").strip()
    shot["negative_extra"] = (
        f"{neg}, {MATERIAL_NO_PRODUCT_NEGATIVE}, {MATERIAL_WRONG_SURFACE_NEGATIVE}".strip(", ")
        if neg
        else f"{MATERIAL_NO_PRODUCT_NEGATIVE}, {MATERIAL_WRONG_SURFACE_NEGATIVE}"
    )


def apply_fashion_accessories_diversity(plan: dict) -> dict:
    """鞋包套图：替换摆放/机位话术，互斥模特动作，并标记材质帧。"""
    if not is_listing_ecommerce_plan(plan) or not plan_is_fashion_accessories(plan):
        return plan

    plan["fashion_accessories"] = True
    plan["listing_fashion_diversity_en"] = (
        "FASHION ACCESSORIES DIVERSITY — Shoes/bags must NOT look like nine copies of the same "
        "standing model + same 3/4 product angle. Vary camera height, product rotation, "
        "crop (full / detail / feet-only / material), and model action across frames. "
        "Prefer material/structure frames without a full SKU when the variant allows it."
    )

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue

        task_locked = bool(shot.get("marketing_task_camera_locked"))
        pose = FASHION_PRODUCT_POSE_BY_INDEX.get(idx)
        if pose and not task_locked:
            shot["product_pose_lock_en"] = pose
        place = FASHION_PLACEMENT_BY_INDEX.get(idx)
        if place and not task_locked:
            shot["placement_lock"] = place

        model_pose = FASHION_MODEL_POSE_BY_INDEX.get(idx)
        if (
            model_pose
            and not shot.get("marketing_task_person_locked")
            and (shot.get("human_cast_mode") or "none") != "none"
        ):
            shot["fashion_model_pose_lock_en"] = model_pose
            existing = (shot.get("human_cast_mandatory_en") or "").strip()
            if model_pose not in existing:
                shot["human_cast_mandatory_en"] = f"{existing} {model_pose}".strip()
            encourage = (shot.get("human_cast_encourage_en") or "").strip()
            if encourage and model_pose not in encourage:
                shot["human_cast_encourage_en"] = f"{encourage} {model_pose}".strip()

        if shot_is_material_composition_frame(shot):
            apply_material_composition_shot_flags(shot, plan)

        if idx == 8:
            shot["sku_single_colorway_lock_en"] = (
                "SINGLE SKU ONLY — Show only the uploaded product colour(s). "
                "Do not invent extra shoes/bags in other colours. "
                "If only one colour was uploaded, every unit in this frame is that same colour."
            )
            extra8 = (shot.get("negative_extra") or "").strip()
            if "invented colorways" not in extra8.lower():
                shot["negative_extra"] = (
                    f"{extra8}, {FRAME8_INVENTED_COLORWAY_NEGATIVE}".strip(", ")
                )

        extra = (shot.get("negative_extra") or "").strip()
        if "same shoe three-quarter" not in extra.lower():
            shot["negative_extra"] = f"{extra}, {MATERIAL_NO_PRODUCT_NEGATIVE}".strip(", ")

    from generation.services.model_cast_diversity import apply_model_cast_diversity

    return apply_model_cast_diversity(plan)
