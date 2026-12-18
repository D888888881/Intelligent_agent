"""鞋类穿着态结构锁：鞋带条数解析、提示词硬锁、质检一票否决。"""

from generation.services.footwear_structure import (
    apply_footwear_structure_locks,
    build_footwear_structure,
    fidelity_structure_hint,
    parse_strap_count,
)
from generation.services.product_consistency import apply_product_consistency_engine, build_product_dna
from generation.services.product_fidelity import evaluate_fidelity
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.selling_point_engine import apply_selling_point_engine


def _plan(strap_count=4, batch=0):
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "女士四条带凉鞋九张图",
        "visual_batch_index": batch,
        "category_strategy": {"category_bucket": "fashion_accessories"},
        "product_analysis": {
            "category": "women's strappy sandals",
            "product_name_en": "four-strap flat sandals",
            "product_structure_en": f"{strap_count} parallel instep straps with small buckles, open square toe",
            "footwear_structure": {
                "strap_count": strap_count,
                "strap_layout_en": f"{strap_count} parallel instep straps",
                "buckle_count": strap_count,
                "closure_type_en": "buckle straps",
                "toe_shape_en": "open square toe",
            },
            "primary_colors": ["black"],
            "model_cast_gender": "female",
            "key_selling_points": ["elegant straps"],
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


def test_parse_strap_count_from_structure_and_text():
    assert parse_strap_count({"footwear_structure": {"strap_count": 4}}) == 4
    assert parse_strap_count({}, "这款鞋有4条鞋带") == 4
    assert parse_strap_count({"product_structure_en": "three parallel straps across the foot"}) == 3
    assert parse_strap_count({"product_structure_en": "four strap sandal with buckles"}) == 4


def test_dna_includes_strap_immutable():
    dna = build_product_dna(
        {
            "category": "sandals",
            "product_name_en": "strappy sandals",
            "footwear_structure": {"strap_count": 4, "strap_layout_en": "four parallel straps"},
        },
        "四条带凉鞋",
    )
    joined = " ".join(dna["immutable_structure"])
    assert "Exactly 4 straps" in joined
    assert dna["footwear_structure"]["strap_count"] == 4


def test_wearing_frames_get_structure_lock_in_prompt():
    plan = apply_product_consistency_engine(_plan())
    plan = apply_selling_point_engine(plan)
    plan = apply_footwear_structure_locks(plan)
    assert plan.get("footwear_structure_preview_zh")
    s6 = next(s for s in plan["shots"] if s["index"] == 6)
    s7 = next(s for s in plan["shots"] if s["index"] == 7)
    for s in (s6, s7):
        lock = s.get("footwear_structure_lock_en") or ""
        assert "FOOTWEAR STRUCTURE LOCK" in lock
        assert "EXACTLY 4" in lock
        assert "NO ANKLE STRAP" in lock
        assert "5 straps" in lock or "FORBIDDEN" in lock
        assert s.get("footwear_strap_qa") is True
        assert "invented ankle strap" in (s.get("negative_extra") or "").lower()
        assert "5 straps when 4 required" in (s.get("negative_extra") or "").lower()
        pose = (s.get("fashion_model_pose_lock_en") or "").lower()
        assert "structure-safe" in pose
        assert "not a flying mid-stride" in pose or "planted" in pose or "resting" in pose
        task = s.get("marketing_task") or {}
        assert "EXACTLY 4" in (task.get("visual_en") or "") or "exactly 4" in (
            task.get("visual_en") or ""
        ).lower()
    text = build_shot_generation_prompt(s7, plan)
    assert "FOOTWEAR STRUCTURE LOCK" in text
    assert "EXACTLY 4" in text
    assert "NO ANKLE STRAP" in text
    assert text.index("FOOTWEAR STRUCTURE LOCK") < text.index("MARKETING TASK") or text.startswith(
        "PRODUCT CONSISTENCY"
    )


def test_fidelity_structure_hint_mentions_count():
    hint = fidelity_structure_hint({"strap_count": 4})
    assert "exactly 4" in hint.lower()


def test_fidelity_strap_mismatch_logic():
    """不走真实图片优化，直接测条数否决分支。"""
    from generation.services import product_fidelity as pf

    good_png = None
    try:
        import io

        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (32, 32), (10, 10, 10)).save(buf, format="PNG")
        good_png = buf.getvalue()
    except Exception:
        return

    def vision_wrong(*_a, **_k):
        return (
            '{"same_product": true, "score": 90, "product_visible": true, '
            '"observed_strap_count": 2, "distortions": [], "fix_en": ""}'
        )

    r = pf.evaluate_fidelity(
        ["data:image/png;base64,xx"],
        good_png,
        structure_hint="exactly 4 straps",
        footwear_structure={"strap_count": 4},
        vision_call=vision_wrong,
    )
    assert r.checked and not r.passed
    assert any(d.get("type") == "part_count" for d in r.distortions)
    assert "exactly 4" in r.fix_en.lower() or "4 separate" in r.fix_en.lower()


def test_build_structure_from_chinese_prompt():
    s = build_footwear_structure({"category": "凉鞋"}, "黑色四条带平底凉鞋")
    assert s.get("strap_count") == 4
