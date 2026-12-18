"""鞋包多样性：材质无整品帧、品类桶、机位/模特动作锁。"""

from generation.services.fashion_accessories import (
    FASHION_CATEGORY_BUCKET,
    apply_fashion_accessories_diversity,
    plan_is_fashion_accessories,
)
from generation.services.frame3_flex import _active_frame3_variants, apply_frame3_flex_variant
from generation.services.frame5_flex import _active_frame5_variants, apply_frame5_flex_variant
from generation.services.product_consistency import apply_product_consistency_engine
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.visual_batch_variance import _normalize_category_bucket


def _shoe_plan(*, batch: int = 0) -> dict:
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "帮我做9张运动鞋 TikTok Shop México 套图",
        "visual_batch_index": batch,
        "reference_attachment_ids": [1],
        "category_strategy": {"category_bucket": FASHION_CATEGORY_BUCKET},
        "product_analysis": {
            "category": "sneakers footwear",
            "product_name_en": "leather sneakers",
            "identity_lock_en": "white leather sneaker with gum sole",
            "primary_colors": ["white"],
        },
        "shots": [
            {"index": 1, "role": "hero_hook", "human_cast_mode": "none"},
            {"index": 2, "role": "white_bg_catalog", "human_cast_mode": "none"},
            {"index": 3, "role": "pain_empathy", "human_cast_mode": "none"},
            {"index": 4, "role": "usp_primary", "human_cast_mode": "none"},
            {"index": 5, "role": "usp_secondary", "human_cast_mode": "none"},
            {"index": 6, "role": "trust_proof", "human_cast_mode": "full"},
            {"index": 7, "role": "ease_objection", "human_cast_mode": "full"},
            {"index": 8, "role": "value_stack", "human_cast_mode": "none"},
            {"index": 9, "role": "lifestyle_payoff", "human_cast_mode": "face"},
        ],
    }


def test_normalize_bucket_and_detect():
    assert _normalize_category_bucket("Women's sneakers") == FASHION_CATEGORY_BUCKET
    assert _normalize_category_bucket("手提包") == FASHION_CATEGORY_BUCKET
    assert plan_is_fashion_accessories(_shoe_plan())


def test_frame5_fashion_pool_prefers_material():
    plan = _shoe_plan(batch=0)
    variants = _active_frame5_variants(plan)
    assert variants[0]["id"] == "material_composition"
    assert all(v["id"] != "ingredient_composition" for v in variants)
    out = apply_frame5_flex_variant(plan)
    assert out["frame5_variant_id"] == "material_composition"
    shot5 = next(s for s in out["shots"] if s["index"] == 5)
    assert shot5.get("material_composition_only") is True
    # 材质图必须挂参考图锁真实纹理（提示词约束为裁切材质）
    assert shot5.get("reference_mode") == "identity"
    prompt = build_shot_generation_prompt(shot5, out, attach_reference=True)
    assert "MATERIAL COMPOSITION" in prompt or "material" in prompt.lower()
    assert "REFERENCE TEXTURE TRUTH" in prompt or "reference photo" in prompt.lower()
    assert (
        "full sellable" in (shot5.get("negative_extra") or "").lower()
        or "full shoe" in (shot5.get("negative_extra") or "").lower()
        or "NO full" in prompt
        or "no full sellable" in prompt.lower()
    )


def test_material_focus_never_hardcodes_bag_for_shoes():
    from generation.services.fashion_accessories import build_fashion_material_focus, build_material_composition_lock_en

    analysis = {
        "category": "women's slides",
        "product_name_en": "house slippers",
        "product_structure_en": "open mule upper with molded footbed",
    }
    focus = build_fashion_material_focus(analysis, "女士拖鞋").lower()
    assert "bag surface" not in focus
    assert "handbag" not in focus
    lock = build_material_composition_lock_en(
        {"product_analysis": analysis, "user_prompt": "女士拖鞋"}
    ).lower()
    assert "handbag" not in lock
    assert "full sellable sku" in lock or "no full sellable" in lock


def test_frame3_fashion_includes_material_variant():
    plan = _shoe_plan(batch=2)
    ids = [v["id"] for v in _active_frame3_variants(plan)]
    assert "material_composition" in ids
    out = apply_frame3_flex_variant(plan)
    assert out.get("frame3_variant_id") in {
        "benefit_solve_visual",
        "product_detail_macro",
        "material_composition",
    }


def test_fashion_model_pose_locks_differ():
    plan = apply_fashion_accessories_diversity(_shoe_plan())
    s6 = next(s for s in plan["shots"] if s["index"] == 6)
    s7 = next(s for s in plan["shots"] if s["index"] == 7)
    assert s6.get("fashion_model_pose_lock_en")
    assert s7.get("fashion_model_pose_lock_en")
    assert s6["fashion_model_pose_lock_en"] != s7["fashion_model_pose_lock_en"]
    assert "tube" not in (s6.get("product_pose_lock_en") or "").lower()


def test_consistency_keeps_identity_on_material_frame_for_texture():
    plan = apply_frame5_flex_variant(_shoe_plan(batch=0))
    plan = apply_product_consistency_engine(plan)
    shot5 = next(s for s in plan["shots"] if s["index"] == 5)
    assert shot5.get("material_composition_only")
    assert shot5.get("reference_mode") == "identity"
    hero = next(s for s in plan["shots"] if s["index"] == 1)
    assert hero.get("reference_mode") == "identity"
