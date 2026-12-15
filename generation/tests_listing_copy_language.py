"""图上文案语言：只跟输入框，不跟模板默认。"""

from generation.services.listing_copy_language import (
    apply_prompt_on_image_language,
    on_image_language_label,
    on_image_language_lock_clause,
    parse_on_image_language_from_prompt,
)
from generation.services.marketplace_profiles import apply_marketplace_profile


def test_parse_spanish_from_prompt():
    spec = parse_on_image_language_from_prompt(
        "面向 TikTok Shop 墨西哥站点，图中文字使用西班牙语，多视角展示商品，不要拼图。"
    )
    assert spec is not None
    assert spec["locale"] == "es-MX"
    assert "Spanish" in spec["on_image_language"]


def test_parse_portuguese_brazil_from_prompt():
    spec = parse_on_image_language_from_prompt(
        "面向 TikTok Shop 巴西站点，图中文字使用葡萄牙语（巴西），多视角展示商品，不要拼图。"
    )
    assert spec is not None
    assert spec["locale"] == "pt-BR"
    assert "Portuguese" in spec["on_image_language"]


def test_parse_english_from_prompt():
    spec = parse_on_image_language_from_prompt("美国站，英文图上文案，多视角，不要拼图。")
    # 「英文图上文案」走宽松/文字模式
    assert spec is not None
    assert spec["locale"].startswith("en")


def test_prompt_overrides_marketplace_default():
    plan = apply_marketplace_profile({}, "tk_shop_mx")
    assert "locale" not in plan
    assert "on_image_language" not in plan
    assert plan.get("marketplace_on_image_language_hint") == "Spanish (Mexico)"
    plan = apply_prompt_on_image_language(
        plan,
        "面向 TikTok Shop 墨西哥站点，图中文字使用英语，不要拼图。",
    )
    assert plan["locale"].startswith("en")
    assert "English" in plan["on_image_language"]
    assert plan["on_image_language_source"] == "user_prompt"
    assert "English" in plan["on_image_text_mandate_en"]
    assert "Spanish (Mexico)" not in plan["on_image_text_mandate_en"]


def test_unspecified_language_clears_template_default():
    plan = apply_marketplace_profile({}, "tk_shop_mx")
    plan = apply_prompt_on_image_language(plan, "帮我做9张主图，多视角，不要拼图。")
    assert plan.get("on_image_language_source") == "unspecified"
    assert not plan.get("on_image_language")
    assert not plan.get("locale")
    lock = on_image_language_lock_clause(plan)
    assert "图中文字使用" in lock


def test_language_lock_forbids_other_scripts():
    plan = apply_prompt_on_image_language(
        {},
        "图中文字使用西班牙语，不要拼图。",
    )
    lock = plan["on_image_language_lock_en"]
    assert "Spanish" in lock
    assert "Japanese" in lock
    assert "Indonesian" in lock
    assert on_image_language_label(plan) == "Spanish (Mexico)"


def test_frame4_keeps_spanish_caption_not_english():
    from generation.services.listing_copy_language import frame4_caption_lock_en
    from generation.services.listing_usp_distribution import apply_listing_usp_distribution
    from generation.services.prompt_builder import _build_frame4_isolated_prompt

    prompt = "面向 TikTok Shop 墨西哥站点，图中文字使用西班牙语，多视角展示商品，不要拼图。"
    plan = apply_marketplace_profile({"plan_template": "tk_mx_ecommerce_9"}, "tk_shop_mx")
    plan = apply_prompt_on_image_language(plan, prompt)
    plan["user_prompt"] = prompt
    plan["product_analysis"] = {
        "application_zone": "hair",
        "spanish_headlines": ["Cabello suave sin frizz", "Brillo sano"],
        "key_selling_points": ["柔顺防毛躁"],
    }
    plan["shots"] = [{"index": i, "role": "detail"} for i in range(1, 10)]
    plan["shots"][3]["role"] = "usp_primary"
    plan = apply_listing_usp_distribution(plan)
    shot4 = next(s for s in plan["shots"] if int(s["index"]) == 4)
    assert (shot4.get("headline_es") or "").strip()
    lock = frame4_caption_lock_en(plan, shot4["headline_es"])
    assert "Spanish" in lock
    assert "English marketing" in lock
    assert shot4["headline_es"] in lock
    out = _build_frame4_isolated_prompt(shot4, plan)
    assert shot4["headline_es"] in out
    assert "Spanish" in out
    assert "FORBIDDEN: English marketing" in out
