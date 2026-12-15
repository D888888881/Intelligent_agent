"""首图冲击力 + 材质/成分主体置换：视觉任务合同与孤立提示。"""

from __future__ import annotations

import hashlib

from generation.services.listing_bundle import is_listing_ecommerce_plan

_HERO_METHODS = (
    {
        "id": "giant_product",
        "label_zh": "巨物压迫",
        "en": (
            "HERO IMPACT — Giant product: the SKU fills 55–70% of the frame at a bold 35–50° angle. "
            "Hard rim light and commercial key light carve the silhouette. "
            "Thumbnail must read the product outline first."
        ),
    },
    {
        "id": "color_stage",
        "label_zh": "色块舞台",
        "en": (
            "HERO IMPACT — Color stage: a large geometric color-block or gradient stage behind the product. "
            "Product sits off-center with breathing room. "
            "FORBIDDEN: busy kitchen clutter or tiny packshot floating in a lifestyle room."
        ),
    },
    {
        "id": "motion_moment",
        "label_zh": "动势瞬间",
        "en": (
            "HERO IMPACT — Motion moment: freeze one dramatic instant tied to this product's real use "
            "(splash, foam burst, fabric sweep, tool contact, pour). "
            "The product stays sharp and dominant; motion is secondary energy."
        ),
    },
    {
        "id": "light_sculpture",
        "label_zh": "光影雕塑",
        "en": (
            "HERO IMPACT — Light sculpture: strong side/rim contrast, deep shadows, shallow depth of field. "
            "Background is only tone and shape, not a readable room. "
            "The SKU looks carved by light."
        ),
    },
)

_BG_RECIPES = (
    {
        "id": "velvet_stage",
        "en": "deep matte velvet or stone still-life stage with soft falloff",
    },
    {
        "id": "color_field",
        "en": "saturated single-color geometric field with gentle gradient",
    },
    {
        "id": "material_extend",
        "en": "shallow-DOF continuation of the same material or texture filling the background",
    },
)

_ING_COMPOSITIONS = (
    {
        "id": "stacked_still",
        "en": "stacked still-life pile, large overlapping ingredients filling the frame",
    },
    {
        "id": "diagonal_pour",
        "en": "diagonal pour or cascade of textures from corner to corner",
    },
    {
        "id": "center_macro",
        "en": "centered extreme macro of one hero texture with supporting ingredients around it",
    },
)


def _seed(plan: dict) -> int:
    blob = "|".join(
        [
            str(plan.get("job_id") or ""),
            str((plan.get("product_analysis") or {}).get("label_text_exact") or "")[:80],
            str(plan.get("user_prompt") or "")[:120],
            str(plan.get("visual_batch_pack_name") or ""),
        ]
    )
    return int(hashlib.md5(blob.encode("utf-8", errors="ignore")).hexdigest()[:8], 16)


def _pick(items: tuple | list, seed: int, salt: int = 0):
    if not items:
        return None
    return items[(seed + salt) % len(items)]


def _text_list(val) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def _ingredient_names(analysis: dict) -> list[str]:
    return (
        _text_list(analysis.get("key_ingredients"))
        or _text_list(analysis.get("ingredients"))
        or _text_list(analysis.get("active_ingredients"))
    )[:6]


def _material_focus(analysis: dict) -> str:
    texture = (
        analysis.get("material_texture_en")
        or analysis.get("texture_description")
        or analysis.get("visual_identity")
        or ""
    )
    texture = str(texture).strip()
    if texture:
        return texture[:280]
    zone = (analysis.get("application_zone") or "").strip()
    defaults = {
        "callus_care": "the grinding head surface and hard-skin contact texture",
        "handheld_tool": "the grip, tip, and metal or plastic craft surface",
        "wearable": "the fabric weave and surface finish",
        "sofa": "the upholstery weave and cushion surface",
        "body_bath": "gel sheen, foam, and bottle surface finish",
        "skin_face": "cream/serum texture and package surface finish",
    }
    return defaults.get(zone, "one authentic craft zone: texture, seam, weave, cap edge, or surface finish")


def choose_hero_impact(plan: dict) -> dict:
    method = _pick(_HERO_METHODS, _seed(plan), 1)
    return {
        "id": method["id"],
        "label_zh": method["label_zh"],
        "lock_en": (
            f"{method['en']} "
            "Copy panel is secondary (about 20–25% of the frame) and must not overpower the visual hit. "
            "FORBIDDEN: centered flat packshot, dull catalog light, face larger than the product."
        ),
        "preview_zh": f"首图手法：{method['label_zh']}（强对比、产品主导，文案次要）",
    }


def build_material_contract(plan: dict) -> dict:
    analysis = plan.get("product_analysis") or {}
    bg = _pick(_BG_RECIPES, _seed(plan), 3)
    focus = _material_focus(analysis)
    lock = (
        "MATERIAL SUBJECT FRAME — The SUBJECT is the material/texture itself, not a packshot. "
        f"Material focus (≥70% of frame): {focus}. "
        "Show one zone only: weave, grain, coating, stitching, grinding head, metal brush, gel surface, or craft edge. "
        "The sellable product may appear only as a thin edge/corner identity anchor, or not at all. "
        f"Background recipe: {bg['en']}. "
        "Designed commercial still-life with strong light falloff and visual punch. "
        "One short on-image craft word (2–5 words) at the edge is allowed. "
        "FORBIDDEN: full bottle/pack hero, lifestyle room, face, before/after split."
    )
    return {
        "visual_subject": "material",
        "background_id": bg["id"],
        "lock_en": lock,
        "preview_zh": f"材质主体：纹理占画幅七成以上；背景·{bg['id']}；产品最多露边角",
        "negative": (
            "full product packshot hero, centered bottle, lifestyle room, face portrait, "
            "before after split, busy kitchen clutter"
        ),
    }


def build_ingredient_contract(plan: dict) -> dict:
    analysis = plan.get("product_analysis") or {}
    names = _ingredient_names(analysis)
    bg = _pick(_BG_RECIPES, _seed(plan), 5)
    comp = _pick(_ING_COMPOSITIONS, _seed(plan), 7)
    subject = "; ".join(names) if names else (
        "the product's visible material textures only: gel, foam, oil, powder, botanicals — "
        "do not invent branded ingredient names"
    )
    lock = (
        "INGREDIENT SUBJECT FRAME — The SUBJECT is ingredients and textures, edge to edge. "
        f"Fill ≥75% of the frame with: {subject}. "
        f"Composition recipe: {comp['en']}. "
        f"Background recipe: {bg['en']}. "
        "Premium art-directed still-life with rich texture, soft specular highlights, and punchy color. "
        "NO sellable product, NO bottle, NO pump, NO box, NO brand packaging, NO hands holding the SKU. "
        "Optional tiny labels (2–6 words) name only what is visible."
    )
    return {
        "visual_subject": "ingredient",
        "background_id": bg["id"],
        "composition_id": comp["id"],
        "lock_en": lock,
        "preview_zh": (
            f"成分主体：原料/质地占满画面；构图·{comp['id']}；背景·{bg['id']}；禁止出瓶"
        ),
        "negative": (
            "product bottle, pump bottle, tube packaging, SKU packshot, brand box, "
            "hand holding product, barcode, face"
        ),
    }


def _is_material_shot(shot: dict) -> bool:
    vid = (shot.get("frame3_variant") or shot.get("layout_subtype") or "").strip()
    return vid == "product_detail_macro"


def _is_ingredient_shot(shot: dict) -> bool:
    if shot.get("ingredient_composition_only"):
        return True
    for key in ("frame3_variant", "frame5_variant", "layout_subtype"):
        if (shot.get(key) or "").strip() == "ingredient_composition":
            return True
    return False


def apply_visual_impact_direction(plan: dict) -> dict:
    """写入首图冲击力手法，并把材质/成分镜换成主体合同。"""
    if not is_listing_ecommerce_plan(plan):
        return plan

    hero = choose_hero_impact(plan)
    plan["hero_impact_method"] = hero["id"]
    plan["hero_impact_label_zh"] = hero["label_zh"]
    plan["hero_impact_preview_zh"] = hero["preview_zh"]
    plan["hero_impact_lock_en"] = hero["lock_en"]

    material = build_material_contract(plan)
    ingredient = build_ingredient_contract(plan)
    plan["material_subject_contract"] = material
    plan["ingredient_subject_contract"] = ingredient

    for shot in plan.get("shots") or []:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            idx = 0
        role = (shot.get("role") or "").strip()

        if role == "hero_hook" or idx == 1:
            shot["hero_impact_method"] = hero["id"]
            shot["hero_impact_label_zh"] = hero["label_zh"]
            shot["visual_subject"] = "product"
            shot["creative_visual_task_zh"] = hero["preview_zh"]
            prev = (shot.get("hero_visual_impact_lock") or "").strip()
            # 手法段放最前，避免被长文案冲掉
            if hero["lock_en"] not in prev:
                shot["hero_visual_impact_lock"] = f"{hero['lock_en']} {prev}".strip()
            comp = (shot.get("composition_mandate") or "").strip()
            if hero["id"] not in comp:
                shot["composition_mandate"] = f"{hero['lock_en']} {comp}".strip()

        if _is_material_shot(shot):
            shot["visual_subject"] = "material"
            shot["material_subject_lock_en"] = material["lock_en"]
            shot["creative_visual_task_zh"] = material["preview_zh"]
            shot["frame3_content_lock"] = material["lock_en"]
            shot["story_beat_lock"] = (
                "MATERIAL BEAT — Texture/material is the hero subject; packshot is not."
            )
            shot["composition_density_lock"] = (
                "COMPOSITION DENSITY — Material fills ≥70%; designed background; tiny edge label only."
            )
            neg = (shot.get("negative_extra") or "").strip()
            shot["negative_extra"] = f"{neg}, {material['negative']}".strip(", ")

        if _is_ingredient_shot(shot):
            shot["visual_subject"] = "ingredient"
            shot["ingredient_composition_only"] = True
            shot["ingredient_subject_lock_en"] = ingredient["lock_en"]
            shot["ingredient_frame_lock_en"] = ingredient["lock_en"]
            shot["creative_visual_task_zh"] = ingredient["preview_zh"]
            shot["frame3_content_lock"] = ingredient["lock_en"]
            shot["story_beat_lock"] = (
                "INGREDIENT BEAT — Ingredients/textures only; designed still-life; no SKU unit."
            )
            shot["composition_density_lock"] = (
                "COMPOSITION DENSITY — Ingredients ≥75% edge-to-edge; art-directed background."
            )
            neg = (shot.get("negative_extra") or "").strip()
            shot["negative_extra"] = f"{neg}, {ingredient['negative']}".strip(", ")

    return plan


def build_material_isolated_prompt(plan: dict, shot: dict) -> str:
    contract = shot.get("material_subject_lock_en") or (plan.get("material_subject_contract") or {}).get(
        "lock_en"
    )
    if not contract:
        contract = build_material_contract(plan)["lock_en"]
    from generation.services.listing_copy_language import is_portuguese_listing

    lang = "Portuguese (Brazil)" if is_portuguese_listing(plan) else "Spanish (Mexico)"
    return (
        f"{contract} "
        f"Optional edge label in {lang} names the craft or texture only. "
        "Single photograph, square 1:1, not a collage."
    )


def build_ingredient_isolated_prompt(plan: dict, shot: dict) -> str:
    contract = shot.get("ingredient_subject_lock_en") or shot.get("ingredient_frame_lock_en")
    if not contract:
        contract = build_ingredient_contract(plan)["lock_en"]
    from generation.services.listing_copy_language import is_portuguese_listing

    lang = "Portuguese (Brazil)" if is_portuguese_listing(plan) else "Spanish (Mexico)"
    return (
        f"{contract} "
        f"Tiny labels in {lang} only if needed. "
        "Single photograph, square 1:1, not a collage grid."
    )


def build_hero_isolated_lead(plan: dict, shot: dict) -> str:
    lock = (shot.get("hero_visual_impact_lock") or plan.get("hero_impact_lock_en") or "").strip()
    if not lock:
        lock = choose_hero_impact(plan)["lock_en"]
    return (
        f"{lock} "
        "INDEX 1 must win the mobile thumbnail with contrast, scale, and light before any copy is read."
    )
