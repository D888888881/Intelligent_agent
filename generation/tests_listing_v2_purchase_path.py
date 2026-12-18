"""V2.0 购买路径：类目路由、主图五路、顾虑、职责互斥。"""

from generation.services.frame_registry import apply_frame_registry, get_frame_identity
from generation.services.listing_v2_purchase_path import (
    HERO_ROUTES,
    MARKETING_JOBS,
    analyze_purchase_path,
    apply_listing_v2_purchase_path,
    resolve_category_route_id,
    resolve_hero_route,
)


def _base_plan(**analysis_extra):
    analysis = {
        "category": "handbag",
        "product_name_en": "large capacity tote bag",
        "key_selling_points": ["holds laptop and bottles", "sturdy straps", "water-resistant"],
        "pain_points": ["not enough space"],
        **analysis_extra,
    }
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "大容量通勤托特包 能装电脑",
        "product_analysis": analysis,
        "ecommerce_strategy": {"objections": ["尺寸是否够用"]},
        "shots": [
            {"index": i, "role": "x", "scene_family": f"scene_{i}", "orientation_lock": f"cam_{i}"}
            for i in range(1, 10)
        ],
    }


def test_marketing_jobs_cover_nine_frames():
    assert set(MARKETING_JOBS) == set(range(1, 10))
    ids = [j["job_id"] for j in MARKETING_JOBS.values()]
    assert len(ids) == len(set(ids))


def test_category_route_bags_vs_toothpaste():
    assert resolve_category_route_id({"category": "tote bag"}, "手提包 大容量") == "bags"
    assert resolve_category_route_id({"category": "toothpaste"}, "牙膏 美白") == "oral_care"
    assert resolve_category_route_id({"category": "lipstick"}, "口红") == "beauty_makeup"


def test_hero_route_bags_default_white_marketing():
    analysis = {"category": "handbag", "key_selling_points": ["capacity"]}
    assert resolve_hero_route(analysis, "bags", "箱包") == "white_bg_marketing"
    assert resolve_hero_route(analysis, "bags", "子母包 三件套") == "quantity_value"


def test_analyze_purchase_path_fields():
    path = analyze_purchase_path(
        {"category": "handbag", "key_selling_points": ["capacity", "style"]},
        "大容量手提包",
        {},
    )
    assert path["product_category"] == "bags"
    assert path["hero_image_route"] in HERO_ROUTES
    assert path["purchase_objections"]
    assert path["category_route"]["frame4_kind"] == "capacity"
    assert path["frame_jobs"][8]["job_id"] == "objection_clearance"


def test_apply_stamps_jobs_and_hero():
    plan = apply_listing_v2_purchase_path(_base_plan())
    assert plan["listing_v2_purchase_path"]["product_category"] == "bags"
    assert plan["hero_image_route"] == "white_bg_marketing"
    shot1 = next(s for s in plan["shots"] if s["index"] == 1)
    assert shot1["marketing_job_id"] == "click_attraction"
    assert "white_bg_marketing" in (shot1.get("hero_route_lock_en") or shot1.get("composition_mandate") or "")
    shot8 = next(s for s in plan["shots"] if s["index"] == 8)
    assert "V2 PURCHASE OBJECTION" in (shot8.get("v2_purchase_objection_lock_en") or "")
    shot4 = next(s for s in plan["shots"] if s["index"] == 4)
    assert shot4.get("frame4_value_demo_kind") == "capacity"
    assert plan["product_analysis"]["purchase_objections"]


def test_underarm_bag_sub_intent():
    plan = _base_plan(category="bag", product_name_en="mini underarm bag")
    plan["user_prompt"] = "法式腋下包"
    plan = apply_listing_v2_purchase_path(plan)
    assert plan["listing_v2_purchase_path"]["product_category"] == "bags"
    assert plan["listing_v2_purchase_path"]["sub_intent"] == "fashion_underarm"


def test_frame_registry_v2_roles():
    assert get_frame_identity(3)["role"] == "core_purchase_reason"
    assert get_frame_identity(5)["role"] == "credibility_quality"
    assert get_frame_identity(8)["role"] == "objection_clearance"
    plan = apply_frame_registry(_base_plan())
    assert plan["shots"][2]["frame_registry_role"] == "core_purchase_reason"


def test_tools_hero_function_demo():
    plan = _base_plan(category="cordless drill", product_name_en="power drill")
    plan["user_prompt"] = "手电钻 五金工具"
    plan["product_analysis"]["key_selling_points"] = ["torque", "battery"]
    plan = apply_listing_v2_purchase_path(plan)
    assert plan["listing_v2_purchase_path"]["product_category"] == "tools"
    assert plan["hero_image_route"] == "function_demo"
    shot7 = next(s for s in plan["shots"] if s["index"] == 7)
    assert shot7.get("human_cast_mode") == "hands"
    assert "HANDS-ONLY" in (shot7.get("v2_category_frame7_en") or "")


def test_bags_never_force_ingredient_frame5():
    plan = apply_listing_v2_purchase_path(_base_plan())
    shot5 = next(s for s in plan["shots"] if s["index"] == 5)
    assert shot5.get("frame5_variant") != "ingredient_composition"
    assert "fake ingredient" in (shot5.get("v2_category_frame5_en") or "").lower() or "FORBIDDEN" in (
        shot5.get("v2_category_frame5_en") or ""
    )


def test_skincare_ingredient_demoted_without_evidence():
    plan = _base_plan(category="face cream", product_name_en="moisturizing cream")
    plan["user_prompt"] = "护肤面霜"
    plan["product_analysis"]["key_selling_points"] = ["hydrating"]
    plan = apply_listing_v2_purchase_path(plan)
    assert plan["listing_v2_purchase_path"]["product_category"] == "skincare"
    shot5 = next(s for s in plan["shots"] if s["index"] == 5)
    assert shot5.get("frame5_variant") == "core_functions"
    assert plan["listing_v2_purchase_path"].get("ingredient_frame_demoted") is True


def test_listing_prompt_presets_are_all_category():
    from generation.services.marketplace_profiles import listing_prompt_presets

    presets = {p["marketplace_id"]: p["prompt_zh"] for p in listing_prompt_presets()}
    mx = presets["tk_shop_mx"]
    br = presets["tk_shop_br"]
    assert "【请填写产品名称/套装说明】" in mx
    assert "不得强制套用不适合该类目" in mx
    assert "眼线笔" not in mx
    assert "无确认成分" in mx
    assert "九图购买路径" in mx
    assert "葡萄牙语" in br
    assert "【请填写产品名称/套装说明】" in br
