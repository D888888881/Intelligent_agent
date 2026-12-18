"""Frame Plan SSOT：任务隔离、首图无人、西语文案、口腔职责去重。"""

from generation.services.listing_frame_plan import (
    apply_frame_plan_authority,
    build_frame_plans,
    isolate_listing_plan_sku,
)
from generation.services.listing_info_matrix import apply_listing_info_matrix
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.prompt_conflict_resolver import resolve_prompt_conflicts


def _shots():
    return [{"index": i, "role": "hero_hook" if i == 1 else ("white_bg_catalog" if i == 2 else "detail")} for i in range(1, 10)]


def _oral_plan(**extra):
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "SP-6 probiotic brightening white toothpaste 牙膏",
        "product_analysis": {
            "category": "toothpaste",
            "product_name_en": "SP-6 Probiotic Brightening White Toothpaste",
            "key_selling_points": ["Probiotic toothpaste", "Brightening white"],
            **extra,
        },
        "shots": _shots(),
    }


def test_oral_frame7_is_usage_steps_not_smile_twin():
    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    by = {int(f["index"]): f for f in plan["listing_info_matrix"]["frames"]}
    assert by[1]["human_budget"] == "none"
    assert by[7]["info_theme_id"] == "usage_steps"
    assert by[9]["info_theme_id"] == "conversion_close"
    assert by[6]["info_theme_id"] != by[7]["info_theme_id"]
    assert by[4]["info_theme_id"] != by[5]["info_theme_id"]


def test_hero_frame_plan_forces_no_human():
    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    plan = build_frame_plans(plan)
    s1 = next(s for s in plan["shots"] if s["index"] == 1)
    assert s1["frame_plan"]["human_budget"] == "none"
    assert s1["human_budget"] == "none"
    prompt = build_shot_generation_prompt(s1, plan)
    assert "NO HUMAN" in prompt or "PRODUCT-DOMINANT" in prompt or "HERO PRODUCT" in prompt or "product-only" in prompt.lower()
    assert "MODEL GENDER" not in prompt


def test_detail_frames_have_spanish_headline():
    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    plan = build_frame_plans(plan)
    for shot in plan["shots"]:
        if shot["index"] == 2:
            continue
        fp = shot["frame_plan"]
        assert (fp.get("headline_es") or "").strip(), f"frame {shot['index']} missing headline"
        prompt = build_shot_generation_prompt(shot, plan)
        assert "MANDATORY ON-IMAGE" in prompt or fp["headline_es"] in prompt


def test_sku_isolation_clears_lingerie_pollution():
    plan = _oral_plan()
    plan["shots"][2]["creative_visual_director_en"] = (
        "PUSH UP SIN VARILLAS Encaje Floral bustier Paris boutique lifestyle"
    )
    plan["shots"][2]["composition_zh"] = "内衣模特文胸"
    cleaned = isolate_listing_plan_sku(plan)
    assert cleaned.get("sku_isolation_cleared", 0) >= 1
    assert "bustier" not in (cleaned["shots"][2].get("creative_visual_director_en") or "").lower()


def test_conflict_resolver_strips_fashion_and_pins_hero():
    plan = apply_frame_plan_authority(_oral_plan())
    s1 = next(s for s in plan["shots"] if s["index"] == 1)
    dirty = (
        "CREATIVE: waist-up lifestyle brushing teeth female model. "
        "PUSH UP SIN VARILLAS lace bustier. leather straps zippers soles."
    )
    out, warnings = resolve_prompt_conflicts(dirty, s1, plan)
    assert "HERO PRODUCT AUTHORITY" in out
    assert "bustier" not in out.lower()
    assert any("hero_stripped" in w or "fashion" in w for w in warnings)
