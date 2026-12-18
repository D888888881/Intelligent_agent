"""图4：转化区走 before/after；鞋包/通用走价值证明。"""

from generation.services.frame4_flex import (
    apply_frame4_flex_variant,
    enrich_frame4_from_marketing_task,
    frame4_supports_before_after,
)
from generation.services.selling_point_engine import apply_selling_point_engine


def _base_shots():
    return [
        {"index": i, "role": r, "human_cast_mode": "none"}
        for i, r in [
            (1, "hero_hook"),
            (2, "white_bg_catalog"),
            (3, "pain_empathy"),
            (4, "usp_primary"),
            (5, "usp_secondary"),
            (6, "trust_proof"),
            (7, "ease_objection"),
            (8, "value_stack"),
            (9, "lifestyle_payoff"),
        ]
    ]


def test_supports_before_after_illustrative_defaults():
    """护肤/护发等高收益区：无先验权威文案也默认示意前后对比。"""
    assert not frame4_supports_before_after({"application_zone": "generic"})
    # hair：自动注入 illustrative auth → True
    hair = {"application_zone": "hair", "product_name_en": "hair spray"}
    assert frame4_supports_before_after(hair)
    assert "ILLUSTRATIVE" in (hair.get("frame4_authoritative_en") or "")
    assert frame4_supports_before_after(
        {
            "application_zone": "hair",
            "frame4_authoritative_en": "LEFT dull hair. RIGHT smoother hair with this spray.",
        }
    )


def test_skincare_and_body_wash_route_to_before_after():
    skin = apply_frame4_flex_variant(
        {
            "plan_template": "tk_mx_ecommerce_9",
            "user_prompt": "保湿面霜九张图",
            "product_analysis": {
                "category": "face cream",
                "product_name_en": "hydrating face cream",
                "key_selling_points": ["moisturizing"],
            },
            "shots": _base_shots(),
        }
    )
    assert skin["frame4_variant_id"] == "before_after_visual"
    bath = apply_frame4_flex_variant(
        {
            "plan_template": "tk_mx_ecommerce_9",
            "user_prompt": "香氛沐浴露九张图",
            "product_analysis": {
                "category": "body wash",
                "product_name_en": "moisturizing body wash shower gel",
                "key_selling_points": ["soft skin"],
            },
            "shots": _base_shots(),
        }
    )
    assert bath["frame4_variant_id"] == "before_after_visual"
    assert bath["product_analysis"].get("frame4_illustrative_ba") is True


def test_slipper_routes_to_value_demonstration():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "女士拖鞋九张图",
        "product_analysis": {
            "category": "house slippers",
            "product_name_en": "women's slides",
            "application_zone": "generic",
            "key_selling_points": ["soft sole"],
            "frame4_authoritative_en": "LEFT: dull. RIGHT: better.",
        },
        "shots": _base_shots(),
    }
    out = apply_frame4_flex_variant(plan)
    assert out["frame4_variant_id"] == "value_demonstration"
    assert "价值证明" in out["frame4_variant_label_zh"]
    shot4 = next(s for s in out["shots"] if s["index"] == 4)
    assert shot4["frame4_variant"] == "value_demonstration"
    assert "before/after" not in (shot4.get("frame4_output_contract_en") or "").lower() or "not a before" in (
        shot4.get("frame4_output_contract_en") or ""
    ).lower()
    assert "VALUE DEMONSTRATION" in (shot4.get("composition_mandate") or "")
    assert not shot4.get("frame4_authoritative_en")
    assert "LEFT:" not in (shot4.get("composition_mandate") or "")


def test_toothpaste_auto_uses_illustrative_before_after():
    """牙膏自动模式：示意前后对比（可虚假示意）；value_demo 才关对比。"""
    from generation.services.frame4_flex import finalize_frame4_route

    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "frame4_mode": "auto",
        "user_prompt": "牙膏九张图",
        "locale": "es-MX",
        "background_mode": "random",
        "product_analysis": {
            "category": "toothpaste",
            "product_name_en": "toothpaste",
            "application_zone": "oral",
            "key_selling_points": ["fresh breath"],
        },
        "shots": _base_shots(),
    }
    # 先误设成 value_demo，末尾硬闸应拉回 before_after
    plan["frame4_variant_id"] = "value_demonstration"
    plan["shots"][3]["frame4_variant"] = "value_demonstration"
    plan = finalize_frame4_route(plan)
    assert plan["frame4_variant_id"] == "before_after_visual"
    assert plan["shots"][3]["frame4_variant"] == "before_after_visual"
    assert plan.get("frame4_route_version") == "oral_ba_rich_copy_v4"
    assert plan["product_analysis"].get("frame4_illustrative_ba") is True


def test_hair_care_keeps_before_after():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "护发喷雾九张图",
        "product_analysis": {
            "category": "hair spray",
            "product_name_en": "anti-frizz hair spray",
            "application_zone": "hair",
            "frame4_authoritative_en": (
                "LEFT: frizzy dull hair. RIGHT: the same hair smoother after this spray."
            ),
            "frame4_visual_split_en": "LEFT frizzy. RIGHT smoother.",
        },
        "shots": _base_shots(),
    }
    out = apply_frame4_flex_variant(plan)
    assert out["frame4_variant_id"] == "before_after_visual"
    shot4 = next(s for s in out["shots"] if s["index"] == 4)
    assert "before/after" in (shot4.get("action_lock") or "").lower() or "before→after" in (
        shot4.get("transformation_story_lock") or ""
    )


def test_whitening_toothpaste_can_use_before_after():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "美白牙膏九张图",
        "product_analysis": {
            "category": "toothpaste",
            "product_name_en": "brightening white toothpaste",
            "application_zone": "oral",
            "key_selling_points": ["whitening", "brightening white"],
        },
        "shots": _base_shots(),
    }
    out = apply_frame4_flex_variant(plan)
    assert out["frame4_variant_id"] == "before_after_visual"


def test_toothpaste_user_force_before_after():
    """牙膏自动=示意对比；value_demo 强制真实使用。"""
    auto = apply_frame4_flex_variant(
        {
            "plan_template": "tk_mx_ecommerce_9",
            "frame4_mode": "auto",
            "user_prompt": "普通牙膏九张图",
            "product_analysis": {
                "category": "toothpaste",
                "product_name_en": "toothpaste",
                "application_zone": "oral",
                "key_selling_points": ["fresh breath"],
            },
            "shots": _base_shots(),
        }
    )
    assert auto["frame4_variant_id"] == "before_after_visual"

    forced_off = apply_frame4_flex_variant(
        {
            "plan_template": "tk_mx_ecommerce_9",
            "frame4_mode": "value_demo",
            "user_prompt": "美白牙膏九张图",
            "product_analysis": {
                "category": "toothpaste",
                "product_name_en": "whitening toothpaste",
                "application_zone": "oral",
                "key_selling_points": ["whitening"],
            },
            "shots": _base_shots(),
        }
    )
    assert forced_off["frame4_variant_id"] == "value_demonstration"


def test_enrich_pulls_marketing_task_visual():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "女士手提包",
        "frame4_variant_id": "value_demonstration",
        "frame4_value_demo_kind": "capacity",
        "product_analysis": {
            "category": "crossbody bag",
            "product_name_en": "leather crossbody",
            "application_zone": "generic",
        },
        "shots": _base_shots(),
    }
    shot4 = next(s for s in plan["shots"] if s["index"] == 4)
    shot4["frame4_variant"] = "value_demonstration"
    shot4["marketing_task"] = {
        "visual_en": "bag open with phone and wallet sized correctly inside",
        "benefit_en": "daily items fit in one place",
        "headline_en": "room for the essentials",
        "headline_es": "Todo lo esencial",
    }
    out = enrich_frame4_from_marketing_task(plan)
    mandate = next(s for s in out["shots"] if s["index"] == 4)["composition_mandate"]
    assert "phone and wallet" in mandate.lower()
    assert "daily items fit" in mandate.lower()


def test_bag_engine_then_value_demo_label():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "locale": "es-MX",
        "on_image_language": "Spanish (Mexico)",
        "user_prompt": "女士斜挎包九张图",
        "product_analysis": {
            "category": "crossbody bag",
            "product_name_en": "crossbody bag",
            "key_selling_points": ["roomy interior"],
            "model_cast_gender": "female",
            "application_zone": "generic",
        },
        "shots": _base_shots(),
    }
    plan = apply_frame4_flex_variant(plan)
    plan = apply_selling_point_engine(plan)
    plan = enrich_frame4_from_marketing_task(plan)
    assert plan["frame4_variant_id"] == "value_demonstration"
    assert plan.get("selling_point_engine", {}).get("category") == "bags"
