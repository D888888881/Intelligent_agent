"""Product Consistency Engine：DNA 建档、分镜路由、提示词前置。"""

from generation.services.product_consistency import (
    GEN_MODE_DETAIL_LOCK,
    GEN_MODE_IDENTITY_STRICT,
    GEN_MODE_SCENE_PROTECTED,
    apply_product_consistency_engine,
    build_product_dna,
    classify_generation_mode,
    product_dna_prompt_block,
)
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.user_brief_direct import build_user_brief_direct_plan


def test_build_dna_extracts_immutable_structure():
    analysis = {
        "product_name_en": "matte plastic bag sealer clamp",
        "identity_lock_en": "上下夹持结构，可见4颗螺丝，磨砂表面",
        "primary_colors": ["black", "gray"],
        "category": "kitchen sealer",
        "label_text_exact": "SEAL-PRO",
    }
    dna = build_product_dna(analysis, "4螺丝磨砂夹子", reference_attachment_ids=[11, 22])
    assert dna["version"] == "pce-v1"
    assert dna["sku_name"].startswith("matte")
    assert any("screw" in p.lower() for p in dna["immutable_structure"])
    assert any("matte" in p.lower() for p in dna["immutable_structure"])
    assert "PRODUCT CONSISTENCY ENGINE" in dna["fingerprint_en"]
    assert len(dna["reference_roles"]) == 2


def test_router_modes_for_listing_roles():
    plan = {"plan_template": "tk_mx_ecommerce_9"}
    assert classify_generation_mode({"index": 1, "role": "hero_hook"}, plan) == GEN_MODE_IDENTITY_STRICT
    assert classify_generation_mode({"index": 2, "role": "white_bg_catalog"}, plan) == GEN_MODE_IDENTITY_STRICT
    assert (
        classify_generation_mode(
            {"index": 3, "role": "detail", "frame3_variant": "product_detail_macro"},
            plan,
        )
        == GEN_MODE_DETAIL_LOCK
    )
    assert (
        classify_generation_mode({"index": 8, "role": "lifestyle_payoff"}, plan)
        == GEN_MODE_SCENE_PROTECTED
    )


def test_apply_engine_routes_and_forces_identity_refs():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "磨砂夹子 4螺丝",
        "reference_attachment_ids": [101],
        "product_analysis": {
            "product_name_en": "bag sealer",
            "identity_lock_en": "4 screws matte clamp",
            "primary_colors": ["black"],
        },
        "shots": [
            {"index": 1, "role": "hero_hook"},
            {"index": 2, "role": "white_bg_catalog"},
            {"index": 8, "role": "lifestyle_payoff"},
        ],
        "negative_prompt": "blurry",
    }
    out = apply_product_consistency_engine(plan)
    assert out["consistency_engine_version"] == "pce-v1"
    assert out["product_dna"]["fingerprint_en"]
    assert out["shots"][0]["consistency_generation_mode"] == GEN_MODE_IDENTITY_STRICT
    assert out["shots"][2]["consistency_generation_mode"] == GEN_MODE_SCENE_PROTECTED
    assert out["shots"][2]["preferred_render_pipeline"] == "reference_edit_or_product_composite"
    for s in out["shots"]:
        assert s.get("reference_mode") == "identity"
        assert "redesigned product geometry" in (s.get("negative_extra") or "")
    assert "redesigned product geometry" in (out.get("negative_prompt") or "")


def test_prompt_builder_prepends_dna_block():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "identity_lock": "hero clamp",
        "product_analysis": {"product_name_en": "clamp"},
        "shots": [{"index": 1, "role": "hero_hook", "consistency_generation_mode": GEN_MODE_IDENTITY_STRICT}],
        "product_dna": build_product_dna(
            {"product_name_en": "clamp", "identity_lock_en": "4 screws matte"},
            "夹子",
            reference_attachment_ids=[1],
        ),
    }
    plan = apply_product_consistency_engine(plan)
    block = product_dna_prompt_block(plan, plan["shots"][0])
    assert "PRODUCT DNA" in block
    assert "identity_strict" in block

    text = build_shot_generation_prompt(plan["shots"][0], plan, attach_reference=True)
    assert text.startswith("PRODUCT CONSISTENCY ENGINE")
    assert "PRODUCT DNA" in text


def test_user_brief_direct_gets_consistency_routes():
    brief = (
        "请为一款3件装女士交叉美背文胸做完整产品营销图，TikTok Shop México。\n"
        "共需输出3张图片，包括1张主图和2张附图。\n"
        "1:1正方形。不要九宫格。文案用墨西哥西班牙语。\n"
        "一、主图要求\n只展示3件文胸。主文案：BRASIER\n"
        "二、附图\n1. X形交叉美背设计展示图\n主文案：Elegancia\n"
        "2. 日常穿搭与多场景生活方式展示图\n主文案：Tu básico\n"
        "严格保持交叉结构不变。\n"
    )
    plan = build_user_brief_direct_plan(
        brief,
        3,
        "3-pack cross-back bras",
        {
            "product_name_en": "cross-back bra 3-pack",
            "identity_lock_en": "espalda cruzada adjustable straps",
            "primary_colors": ["Negro", "Beige", "Blanco"],
        },
        reference_attachment_count=1,
    )
    assert plan.get("product_dna")
    assert plan["shots"][0]["consistency_generation_mode"] == GEN_MODE_IDENTITY_STRICT
    modes = [s.get("consistency_generation_mode") for s in plan["shots"]]
    assert GEN_MODE_SCENE_PROTECTED in modes or GEN_MODE_DETAIL_LOCK in modes
    prompt = build_shot_generation_prompt(plan["shots"][0], plan, attach_reference=True)
    assert "PRODUCT CONSISTENCY ENGINE" in prompt
    assert any("cross" in p.lower() or "X" in p for p in plan["product_dna"]["immutable_structure"])
