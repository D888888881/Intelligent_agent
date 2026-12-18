"""纯颜色虚拟背景硬执行 + 材质图必须贴合参考材质。"""

from generation.services.background_mode_enforce import (
    apply_background_mode_enforcement,
    resolve_solid_virtual_theme,
    rewrite_scene_for_solid_virtual,
    solid_virtual_prompt_block,
)
from generation.services.fashion_accessories import (
    apply_material_composition_shot_flags,
    build_fashion_material_focus,
    build_material_composition_lock_en,
)
from generation.services.product_consistency import apply_product_consistency_engine
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.selling_point_engine import apply_selling_point_engine
from generation.services.shot_reference_policy import resolve_shot_reference_mode


def test_material_focus_prefers_real_surface_not_generic_leather():
    analysis = {
        "category": "sneakers",
        "material_surface_en": "breathable white knit mesh upper with rubber gum outsole",
        "primary_colors": ["white"],
    }
    focus = build_fashion_material_focus(analysis)
    assert "knit mesh" in focus.lower()
    lock = build_material_composition_lock_en({"product_analysis": analysis, "user_prompt": ""})
    assert "REFERENCE TEXTURE TRUTH" in lock
    assert "leather" not in lock.lower() or "invent" in lock.lower()


def test_material_focus_does_not_default_leather_for_mesh_in_structure():
    analysis = {
        "category": "running shoes",
        "product_structure_en": "low-top runner with engineered mesh upper and foam midsole",
    }
    focus = build_fashion_material_focus(analysis).lower()
    assert "mesh" in focus
    assert "generic leather" not in focus


def test_material_frame_keeps_identity_reference():
    plan = {
        "reference_attachment_ids": [1],
        "product_analysis": {
            "category": "heels",
            "material_surface_en": "smooth black patent leather with stiletto heel",
        },
        "shots": [{"index": 5, "role": "usp_secondary", "frame5_variant": "material_composition"}],
    }
    shot = plan["shots"][0]
    apply_material_composition_shot_flags(shot, plan)
    assert shot["reference_mode"] == "identity"
    plan = apply_product_consistency_engine(plan)
    shot = plan["shots"][0]
    assert shot["reference_mode"] == "identity"
    assert (
        resolve_shot_reference_mode(shot, plan, family="banana", has_reference=True) == "identity"
    )


def test_solid_virtual_rewrites_bedroom_scene():
    scene = rewrite_scene_for_solid_virtual(
        "sunlit Mexican bedroom in the morning; tiled floor beside the bed",
        "vivid red (#D91E2A)",
    )
    assert "bedroom" not in scene.lower() or "studio" in scene.lower()
    assert "virtual seamless studio" in scene.lower()
    assert "furniture" in scene.lower() or "no furniture" in scene.lower() or "gradient" in scene.lower()


def test_solid_virtual_overrides_selling_point_real_rooms():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "background_mode": "solid_virtual",
        "listing_theme_color_en": "soft pink",
        "user_prompt": "女士高跟鞋九张图",
        "category_strategy": {"category_bucket": "fashion_accessories"},
        "product_analysis": {
            "category": "women's high heels",
            "product_name_en": "pink heels",
            "primary_colors": ["pink"],
            "model_cast_gender": "female",
            "key_selling_points": ["elegant"],
            "material_surface_en": "matte faux leather upper",
        },
        "shots": [
            {"index": i, "role": r, "human_cast_mode": m}
            for i, r, m in [
                (1, "hero_hook", "none"),
                (2, "white_bg_catalog", "none"),
                (3, "pain_empathy", "none"),
                (4, "usp_primary", "none"),
                (5, "usp_secondary", "none"),
                (6, "trust_proof", "full"),
                (7, "ease_objection", "full"),
                (8, "value_stack", "none"),
                (9, "lifestyle_payoff", "face"),
            ]
        ],
    }
    plan = apply_selling_point_engine(plan)
    plan = apply_background_mode_enforcement(plan)
    assert plan.get("background_mode_lock_en")
    assert "solid_virtual" in plan["background_mode_lock_en"]
    for shot in plan["shots"]:
        if shot["index"] == 2:
            continue
        strat = (shot.get("listing_background_strategy_en") or "").lower()
        assert "virtual studio" in strat
        assert "real bedroom" in (shot.get("negative_extra") or "").lower()
        task = shot.get("marketing_task") or {}
        if task.get("scene_en"):
            assert "virtual seamless studio" in task["scene_en"].lower() or "studio color field" in (
                task["scene_en"] or ""
            ).lower()
    s6 = next(s for s in plan["shots"] if s["index"] == 6)
    text = build_shot_generation_prompt(s6, plan)
    assert "BACKGROUND MODE LOCK" in text or "solid_virtual" in text
    assert "SOLID VIRTUAL BACKGROUND LOCK" in text
    assert "real bedroom" in text.lower() or "FORBIDDEN" in text
    # 未填背景色：仍应用产品/主题色做全套虚拟色底
    assert plan.get("solid_virtual_theme_en")
    assert "pink" in (plan.get("solid_virtual_theme_en") or "").lower()
    lead, tail = solid_virtual_prompt_block(s6, plan)
    assert "SOLID VIRTUAL BACKGROUND LOCK" in lead
    assert "no UI colour" in lead.lower() or "did not pick" in lead.lower()
    assert "studio" in tail.lower()


def test_resolve_solid_virtual_theme_falls_back_to_product_color():
    plan = {
        "background_mode": "solid_virtual",
        "product_analysis": {"primary_colors": ["coral"]},
    }
    assert "coral" in resolve_solid_virtual_theme(plan).lower()


def test_solid_virtual_with_user_color_still_types_lock():
    plan = {
        "background_mode": "solid_virtual",
        "background_color": {
            "hex": "#E91E63",
            "name_en": "vivid pink",
            "family": "pink",
            "mode": "named",
        },
        "listing_theme_color_en": "ignored-when-user-color",
        "shots": [{"index": 1, "role": "hero_hook"}],
    }
    theme = resolve_solid_virtual_theme(plan)
    assert "pink" in theme.lower() or "#E91E63" in theme
    lead, _ = solid_virtual_prompt_block(plan["shots"][0], plan)
    assert "BACKGROUND TYPE" in lead
    plan = apply_background_mode_enforcement(plan)
    assert "vivid pink" in (plan.get("solid_virtual_theme_en") or "").lower() or "#E91E63" in (
        plan.get("solid_virtual_theme_en") or ""
    )
