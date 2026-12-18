"""成分帧：有成分必出、无成分可随机、画面禁止出现产品。"""

from generation.services.ingredient_frame_policy import (
    collect_ingredient_names,
    finalize_ingredient_frame_route,
    has_provided_ingredients,
    shot_is_ingredient_composition_frame,
    should_schedule_ingredient_frame,
)
from generation.services.listing_info_matrix import apply_listing_info_matrix
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.prompt_compiler import compile_prompt_for_api


def _shots():
    return [{"index": i, "role": "detail"} for i in range(1, 10)]


def _oral_plan(**extra):
    analysis = {
        "category": "toothpaste",
        "product_name_en": "SP-6 Probiotic Brightening White Toothpaste",
        "label_text_exact": "SP-6 PROBIOTIC BRIGHTENING WHITE TOOTHPASTE",
        "key_selling_points": ["Probiotic toothpaste", "Brightening white"],
        **extra,
    }
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "job_id": 7701,
        "user_prompt": "SP-6 probiotic toothpaste 牙膏",
        "product_analysis": analysis,
        "shots": _shots(),
    }


def test_detects_probiotic_as_provided_ingredient():
    names = collect_ingredient_names(
        {"product_name_en": "SP-6 Probiotic Toothpaste", "label_text_exact": "PROBIOTIC"},
        "益生菌牙膏",
    )
    assert names
    assert has_provided_ingredients(
        {"product_name_en": "SP-6 Probiotic Toothpaste"},
        "益生菌牙膏",
    )


def test_must_schedule_when_ingredients_provided():
    plan = _oral_plan(ingredients_en=["Probiotics", "Mint"])
    want, reason = should_schedule_ingredient_frame(plan)
    assert want is True
    assert reason == "ingredients_provided"


def test_finalize_forces_ingredient_frame_and_no_product():
    plan = apply_listing_info_matrix(_oral_plan(ingredients_en=["Probiotics"]), phase="pre")
    plan = finalize_ingredient_frame_route(plan)
    assert plan.get("ingredient_frame_route_version") == "ingredient_no_product_v2"
    assert plan.get("ingredient_frame_decision") == "ingredients_provided"
    ing = next(s for s in plan["shots"] if shot_is_ingredient_composition_frame(s))
    assert ing.get("ingredient_composition_only") is True
    assert ing.get("reference_mode") == "none"
    assert int(ing["index"]) in (3, 5)

    prompt = build_shot_generation_prompt(ing, plan, attach_reference=True)
    compiled, meta = compile_prompt_for_api(prompt)
    assert "【INGREDIENT NO-PRODUCT PIN】" in compiled
    assert meta.get("ingredient_pin_preserved") is True
    assert "NO sellable product" in compiled or "FORBIDDEN" in compiled
    # 不应再强迫挂产品 DNA / 参考复刻管体
    assert "PRODUCT CONSISTENCY ENGINE" not in compiled[:400]


def test_no_ingredient_list_can_skip():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "job_id": 1,
        "user_prompt": "普通护肤霜",
        "product_analysis": {"category": "skincare", "product_name_en": "daily cream", "application_zone": "skin_face"},
        "shots": _shots(),
    }
    # 护肤无成分：多次不同 job_id，至少出现 skip 与 random 之一
    decisions = set()
    for jid in range(20, 40):
        plan["job_id"] = jid
        want, reason = should_schedule_ingredient_frame(plan)
        decisions.add((want, reason.split("_")[0]))
    assert (False, "skipped") in decisions or any(r == "random" for _, r in decisions)


def test_fascia_massager_never_ingredient_frame():
    """筋膜按摩器不得出奶油/精油成分静物；模板「美妆」套话不得改类目。"""
    from generation.services.listing_v2_purchase_path import resolve_category_route_id

    user = (
        "这是【便携式双环筋膜按摩器】。按商品实际特点动态规划9张图，"
        "不得强制套用不适合该类目的图片类型（如无确认成分则不做成分图；美妆个护在有依据时可成分/质地）。"
    )
    analysis = {
        "application_zone": "body_care_device",
        "product_category_route": "beauty_makeup",  # 错误遗留也不应盖过身份
        "key_selling_points": ["双握孔好握", "屏显模式可见", "贴身震动护理"],
        "spanish_headlines": ["Doble agarre", "Pantalla visible"],
        "primary_function": "双手握住设备，把震动接触面贴在身体软组织上护理",
        "product_function_profile": {"form": "双环手持震动护理器", "zone": "body_care_device"},
    }
    assert resolve_category_route_id(analysis, user) == "tools"
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "job_id": 4021,
        "user_prompt": user,
        "product_analysis": analysis,
        "shots": [
            {
                "index": i,
                "role": "detail",
                "info_theme_id": "verified_ingredient" if i in (3, 5) else "core_benefit",
                "frame5_variant": "ingredient_composition" if i == 5 else None,
                "frame3_variant": "ingredient_composition" if i == 3 else None,
                "ingredient_composition_only": True if i in (3, 5) else False,
            }
            for i in range(1, 10)
        ],
    }
    want, reason = should_schedule_ingredient_frame(plan)
    assert want is False
    assert "category" in reason
    plan = finalize_ingredient_frame_route(plan)
    for s in plan["shots"]:
        if int(s["index"]) in (3, 5):
            assert not shot_is_ingredient_composition_frame(s), s
            assert s.get("ingredient_composition_only") is False
