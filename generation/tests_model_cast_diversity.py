"""跨套图模特换脸换衣 + 图8单色防发明配色。"""

from generation.services.fashion_accessories import apply_fashion_accessories_diversity
from generation.services.model_cast_diversity import apply_model_cast_diversity, pick_cast_card
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.selling_point_engine import (
    _sellable_colorway_count,
    apply_selling_point_engine,
    build_selling_point_pool,
)


def _shoe_plan(batch: int = 0) -> dict:
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "女士高跟鞋九张图 TikTok México",
        "visual_batch_index": batch,
        "cast_skin_preset": "caucasian",
        "talent_cast_gender": "female",
        "category_strategy": {"category_bucket": "fashion_accessories"},
        "product_analysis": {
            "category": "women's high heels",
            "product_name_en": "black stiletto heels",
            "primary_colors": ["black", "gold"],  # 零件色，不应算多配色
            "model_cast_gender": "female",
            "key_selling_points": ["elegant silhouette"],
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


def test_primary_colors_do_not_count_as_multi_colorway():
    assert _sellable_colorway_count({"primary_colors": ["black", "gold"]}) == 1
    assert (
        _sellable_colorway_count(
            {
                "product_variants": [
                    {"variant_label": "Black"},
                    {"variant_label": "Red"},
                ]
            }
        )
        == 2
    )


def test_single_colorway_visual_forbids_invented_colours():
    pool = build_selling_point_pool(
        {
            "category": "women's heels",
            "primary_colors": ["black", "gold"],
            "key_selling_points": [],
        },
        "高跟鞋",
    )
    cw = next(p for p in pool["points"] if p["id"] == "colorway")
    assert cw["multi_colorway"] is False
    assert "never invent" in cw["visual_en"].lower() or "ONLY the uploaded" in cw["visual_en"]


def test_frame8_locks_reject_colorways_wording():
    plan = apply_fashion_accessories_diversity(_shoe_plan())
    s8 = next(s for s in plan["shots"] if s["index"] == 8)
    assert "colorways" not in (s8.get("placement_lock") or "").lower() or "NOT" in (
        s8.get("placement_lock") or ""
    )
    assert "invented colorways" in (s8.get("negative_extra") or "").lower()
    assert s8.get("sku_single_colorway_lock_en")


def test_batch_changes_face_and_outfit_especially_frame7():
    a = apply_model_cast_diversity(_shoe_plan(batch=0))
    b = apply_model_cast_diversity(_shoe_plan(batch=1))
    c7a = next(s for s in a["shots"] if s["index"] == 7)["model_cast_card"]
    c7b = next(s for s in b["shots"] if s["index"] == 7)["model_cast_card"]
    assert c7a["face_id"] != c7b["face_id"] or c7a["outfit_id"] != c7b["outfit_id"]
    assert c7a["top_en"] != c7b["top_en"] or c7a["bottom_en"] != c7b["bottom_en"]
    # 图7必须同时换上衣和下装意图写进锁
    lock7 = next(s for s in b["shots"] if s["index"] == 7)["model_cast_lock_en"]
    assert "TOP =" in lock7 and "BOTTOM / PANTS" in lock7
    assert "FRAME 7 OUTFIT RULE" in lock7
    assert "different pants" in lock7.lower() or "PANTS/BOTTOM" in lock7


def test_same_batch_frames_6_7_9_differ():
    plan = apply_model_cast_diversity(_shoe_plan(batch=2))
    cards = {
        s["index"]: s["model_cast_card"]
        for s in plan["shots"]
        if s.get("model_cast_card")
    }
    assert cards[6]["id"] != cards[7]["id"]
    assert cards[7]["id"] != cards[9]["id"]


def test_frame7_prompt_contains_wardrobe():
    plan = apply_fashion_accessories_diversity(_shoe_plan(batch=3))
    plan = apply_selling_point_engine(plan)
    plan = apply_fashion_accessories_diversity(plan)  # 卖点后再刷身份卡
    s7 = next(s for s in plan["shots"] if s["index"] == 7)
    assert s7.get("model_cast_lock_en")
    text = build_shot_generation_prompt(s7, plan)
    assert "MODEL CAST CARD" in text
    assert s7["model_cast_card"]["top_en"].split()[0].lower() in text.lower() or "TOP =" in text
    assert "BOTTOM / PANTS" in text or s7["model_cast_card"]["bottom_en"].split()[0].lower() in text.lower()


def test_pick_cast_stable_for_batch():
    plan = _shoe_plan(batch=4)
    c1 = pick_cast_card(plan, 7)
    c2 = pick_cast_card(plan, 7)
    assert c1["face"]["id"] == c2["face"]["id"]
    assert c1["outfit"]["top_en"] == c2["outfit"]["top_en"]
