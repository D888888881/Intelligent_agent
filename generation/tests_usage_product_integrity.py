"""全品类使用/场景镜产品保真。"""

from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.usage_product_integrity import (
    apply_usage_product_integrity,
    shot_is_usage_or_scene,
    shot_needs_usage_product_qa,
)
from generation.services.product_fidelity import shot_needs_fidelity_check


def _bottle_plan():
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "沐浴露九张图",
        "reference_attachment_ids": [1],
        "product_analysis": {
            "category": "body wash",
            "product_name_en": "shower gel bottle",
            "product_structure_en": "tall oval bottle with pump dispenser and front label panel",
            "immutable_part_counts_en": "1 pump + 1 bottle body + 1 front label",
            "primary_colors": ["green"],
        },
        "product_dna": {
            "immutable_structure": ["Keep exact pump and bottle silhouette."],
        },
        "shots": [
            {"index": 1, "role": "hero_hook", "human_cast_mode": "none"},
            {"index": 2, "role": "white_bg_catalog", "human_cast_mode": "none"},
            {"index": 6, "role": "trust_proof", "human_cast_mode": "hands"},
            {"index": 7, "role": "ease_objection", "human_cast_mode": "full"},
            {
                "index": 5,
                "role": "usp_secondary",
                "human_cast_mode": "none",
                "material_composition_only": True,
            },
        ],
    }


def test_usage_frames_locked_for_non_shoe_product():
    plan = apply_usage_product_integrity(_bottle_plan())
    assert "使用场景保真" in (plan.get("usage_product_integrity_preview_zh") or "")
    s6 = next(s for s in plan["shots"] if s["index"] == 6)
    s7 = next(s for s in plan["shots"] if s["index"] == 7)
    for s in (s6, s7):
        assert s.get("usage_product_qa") is True
        assert "USAGE PRODUCT INTEGRITY LOCK" in (s.get("usage_product_integrity_lock_en") or "")
        assert "pump" in (s.get("usage_product_integrity_lock_en") or "").lower() or "STRUCTURE" in (
            s.get("usage_product_integrity_lock_en") or ""
        )
        assert "warped product" in (s.get("negative_extra") or "").lower()
        assert s.get("reference_mode") == "identity"
    # 材质图不上使用保真
    s5 = next(s for s in plan["shots"] if s["index"] == 5)
    assert not s5.get("usage_product_qa")
    # 白底不上
    s2 = next(s for s in plan["shots"] if s["index"] == 2)
    assert not s2.get("usage_product_qa")


def test_usage_lock_in_prompt():
    plan = apply_usage_product_integrity(_bottle_plan())
    s6 = next(s for s in plan["shots"] if s["index"] == 6)
    s6["prompt_en"] = "hand holding bottle in shower"
    text = build_shot_generation_prompt(s6, plan)
    assert "USAGE PRODUCT INTEGRITY LOCK" in text


def test_auto_qa_when_global_fidelity_off(monkeypatch):
    monkeypatch.setattr(
        "generation.services.product_fidelity.fidelity_config",
        lambda: {"enabled": False, "threshold": 80, "max_retries": 2, "scene_ref_images": 3},
    )
    plan = apply_usage_product_integrity(_bottle_plan())
    s6 = next(s for s in plan["shots"] if s["index"] == 6)
    assert shot_needs_usage_product_qa(s6, plan, has_reference=True)
    assert shot_needs_fidelity_check(s6, plan, has_reference=True)
    assert not shot_needs_fidelity_check(
        {"index": 1, "role": "hero_hook", "human_cast_mode": "none"},
        plan,
        has_reference=True,
    )


def test_shot_is_usage_detection():
    assert shot_is_usage_or_scene({"index": 6, "role": "trust_proof", "human_cast_mode": "hands"})
    assert shot_is_usage_or_scene(
        {"index": 3, "role": "x", "marketing_task": {"person_en": "hands holding the bottle"}}
    )
