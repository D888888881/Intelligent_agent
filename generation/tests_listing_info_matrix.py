"""全类目信息矩阵：主题唯一、模特配额、类目物证、英文化案扫尾。"""

from generation.services.listing_copy_language import (
    apply_listing_es_copy_sweep,
    scrub_english_marketing_line,
)
from generation.services.listing_info_matrix import (
    BRUSHING_SMILE_THEMES,
    apply_listing_info_matrix,
    build_info_matrix,
)


def _shots():
    return [
        {"index": i, "role": "x", "scene_family": f"s{i}", "orientation_lock": f"c{i}"}
        for i in range(1, 10)
    ]


def _plan(category: str, name: str, prompt: str, **extra):
    analysis = {
        "category": category,
        "product_name_en": name,
        "key_selling_points": extra.pop("usps", ["benefit a", "benefit b", "benefit c"]),
        **extra,
    }
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": prompt,
        "product_analysis": analysis,
        "shots": _shots(),
    }


def test_themes_unique_across_nine_frames():
    plan = build_info_matrix(_plan("toothpaste", "whitening toothpaste", "美白牙膏"))
    themes = [f["info_theme_id"] for f in plan["listing_info_matrix"]["frames"]]
    assert len(themes) == 9
    assert len(set(themes)) == 9
    assert themes[1] == "product_truth"


def test_oral_care_limits_brushing_smile_and_full_models():
    plan = apply_listing_info_matrix(
        _plan("toothpaste", "probiotic toothpaste", "益生菌牙膏 清新"),
        phase="pre",
    )
    frames = plan["listing_info_matrix"]["frames"]
    smileish = [
        f
        for f in frames
        if f["info_theme_id"] in BRUSHING_SMILE_THEMES and int(f["index"]) not in (1, 2)
    ]
    assert len(smileish) <= 2
    fulls = [f for f in frames if f.get("human_budget") == "full"]
    assert len(fulls) <= 2
    # 无成分依据 → 不应是 verified_ingredient，应有膏体/结构类
    themes = {f["info_theme_id"] for f in frames}
    assert "verified_ingredient" not in themes or plan["product_analysis"].get("ingredients_en")
    assert "paste_orifice" in themes or "structure_macro" in themes or "texture_macro" in themes
    assert plan["shots"][3].get("frame4_variant") == "before_after_visual"


def test_oral_with_ingredients_keeps_ingredient_theme():
    plan = build_info_matrix(
        _plan(
            "toothpaste",
            "probiotic toothpaste",
            "益生菌牙膏",
            ingredients_en=["probiotics", "fluoride"],
            usps=["probiotic oral care", "fresh breath"],
        )
    )
    themes = {f["info_theme_id"] for f in plan["listing_info_matrix"]["frames"]}
    assert "verified_ingredient" in themes


def test_bags_has_capacity_and_bans_ingredient():
    plan = build_info_matrix(_plan("handbag", "tote bag", "大容量手提包 通勤"))
    assert plan["listing_info_matrix"]["category"] == "bags"
    themes = {f["info_theme_id"] for f in plan["listing_info_matrix"]["frames"]}
    assert "capacity_load" in themes
    assert "spec_decision" in themes
    assert "verified_ingredient" not in themes
    assert "paste_orifice" not in themes


def test_tools_hands_not_full_model_required():
    plan = build_info_matrix(_plan("cordless drill", "power drill", "手电钻 五金工具"))
    assert plan["listing_info_matrix"]["category"] == "tools"
    shot7 = next(s for s in plan["shots"] if s["index"] == 7)
    assert shot7.get("human_budget") == "hands"
    fulls = [f for f in plan["listing_info_matrix"]["frames"] if f.get("human_budget") == "full"]
    assert len(fulls) <= 1
    themes = {f["info_theme_id"] for f in plan["listing_info_matrix"]["frames"]}
    assert "operate_hands" in themes
    assert "verified_ingredient" not in themes


def test_pose_themes_diverse():
    plan = build_info_matrix(_plan("toothpaste", "toothpaste", "牙膏"))
    poses = {
        f["product_pose_theme"]
        for f in plan["listing_info_matrix"]["frames"]
        if int(f["index"]) != 2
    }
    assert len(poses) >= 4


def test_es_copy_sweep_net_content_and_before_after():
    assert "Contenido neto" in scrub_english_marketing_line("NET CONTENT 140g")
    assert "Antes" in scrub_english_marketing_line("Before / After")
    plan = _plan("toothpaste", "tp", "牙膏")
    plan["shots"][0]["headline_es"] = "Fresh & Clean Feel"
    plan["shots"][7]["headline_es"] = "NET CONTENT"
    plan = apply_listing_es_copy_sweep(plan)
    assert "Fresh" not in plan["shots"][0]["headline_es"] or "Sensación" in plan["shots"][0]["headline_es"]
    assert "NET CONTENT" not in plan["shots"][7]["headline_es"].upper()
    assert "Contenido" in plan["shots"][7]["headline_es"]
    assert "NO ENGLISH MARKETING" in (plan["shots"][0].get("no_english_marketing_lock_en") or "")


def test_preset_contains_semantic_diversity_rule():
    from generation.services.marketplace_profiles import listing_prompt_presets

    mx = next(p for p in listing_prompt_presets() if p["marketplace_id"] == "tk_shop_mx")
    assert "信息矩阵" in mx["prompt_zh"] or "信息差异化" in mx["prompt_zh"]
    assert "完整模特场景" in mx["prompt_zh"]
