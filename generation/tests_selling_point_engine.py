"""卖点先行：品类检测、证据分级、按图分发、营销任务单与提示词。"""

from generation.services.ecommerce_strategy import TK_MX_NINE_FRAME_MATRIX
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.selling_point_engine import (
    apply_selling_point_engine,
    build_selling_point_pool,
    coverage_report,
    detect_selling_point_category,
    distribute_selling_points,
)


def _plan(analysis: dict | None = None, user_prompt: str = "帮我做女士拖鞋九张图") -> dict:
    analysis = analysis or {
        "category": "women's house slippers",
        "product_name_en": "women's slide slippers",
        "key_selling_points": ["clean design"],
        "primary_colors": ["beige"],
        "model_cast_gender": "female",
    }
    shots = []
    for f in TK_MX_NINE_FRAME_MATRIX:
        shots.append(
            {
                "index": f["index"],
                "role": f["role"],
                "human_cast_mode": "none",
                "frame3_variant": "benefit_solve_visual" if f["index"] == 3 else "",
            }
        )
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": user_prompt,
        "locale": "es-MX",
        "on_image_language": "Spanish (Mexico)",
        "product_analysis": analysis,
        "shots": shots,
    }


def test_detect_categories():
    assert detect_selling_point_category({"category": "house slippers"}, "") == "slippers"
    assert detect_selling_point_category({"category": "crossbody bag"}, "") == "bags"
    assert detect_selling_point_category({"category": "low-top sneakers"}, "") == "shoes"
    assert detect_selling_point_category({"category": "toothpaste"}, "") == "generic"
    assert detect_selling_point_category({"category": "bag sealer clamp"}, "") == "generic"


def test_evidence_gating():
    base = {"category": "house slippers", "product_name_en": "slippers", "key_selling_points": []}
    pool = build_selling_point_pool(base, "女士拖鞋")
    ids = {p["id"] for p in pool["points"]}
    assert "anti_slip" not in ids and "soft_comfort" not in ids
    assert {e["id"] for e in pool["excluded"]} >= {"anti_slip", "soft_comfort"}

    pool2 = build_selling_point_pool(base, "女士拖鞋，防滑鞋底")
    lvl = {p["id"]: p["evidence_level"] for p in pool2["points"]}
    assert lvl.get("anti_slip") == "confirmed"

    soft = dict(base, key_selling_points=["soft comfortable sole"])
    pool3 = build_selling_point_pool(soft, "女士拖鞋")
    lvl3 = {p["id"]: p["evidence_level"] for p in pool3["points"]}
    assert lvl3.get("soft_comfort") == "supported"


def test_distribution_fits_roles_without_duplicates():
    plan = _plan()
    pool = build_selling_point_pool(plan["product_analysis"], plan["user_prompt"])
    assign = distribute_selling_points(plan, pool)
    assert set(assign) == {1, 3, 4, 5, 6, 7, 8, 9}
    assert assign[6]["kind"] in ("experience", "function_demo")
    assert assign[7]["kind"] == "lifestyle"
    assert assign[8]["kind"] == "spec"
    cov = coverage_report(pool, assign)
    assert not cov["repeated_ids"]


def test_engine_writes_tasks_and_rich_prompts():
    plan = apply_selling_point_engine(_plan())
    assert plan["selling_point_engine"]["category"] == "slippers"
    by = {s["index"]: s for s in plan["shots"]}
    assert "marketing_task" not in by[2]
    for i in (1, 3, 4, 5, 6, 7, 8, 9):
        assert by[i]["marketing_task"]["point_id"]
    assert by[6]["marketing_task"]["point_id"] != by[7]["marketing_task"]["point_id"]
    assert by[6]["headline_es"] and by[6]["headline_es"] != by[7]["headline_es"]

    p6 = build_shot_generation_prompt(by[6], plan, attach_reference=True)
    p7 = build_shot_generation_prompt(by[7], plan, attach_reference=True)
    for p in (p6, p7):
        assert "MARKETING TASK" in p
        assert "THE ONE SELLING POINT" in p
        assert "Read the words printed on the attached package" not in p
    assert p6 != p7
    assert by[6]["marketing_task"]["scene_en"] in p6
    assert by[7]["marketing_task"]["scene_en"] in p7
    assert "NOT frame 7" in p6 or "frame 7" in p6.lower()
    assert by[7]["human_cast_mandatory"] is True
    assert by[1].get("human_cast_mode") == "none"


def test_preview_lists_points_and_excluded():
    plan = apply_selling_point_engine(_plan())
    text = plan["selling_point_preview_zh"]
    assert "卖点挖掘与分发" in text
    assert "未采用" in text
    assert "覆盖检查" in text and "重复检查" in text
    prof = plan["product_analysis"].get("product_function_profile")
    if prof:
        assert prof["category_l2"].startswith("拖鞋")


def test_generic_category_gets_marketing_tasks():
    plan = _plan(
        {
            "category": "toothpaste",
            "product_name_en": "whitening toothpaste",
            "key_selling_points": ["whitening", "fresh breath"],
            "model_cast_gender": "any",
        },
        "美白牙膏九张图，主打：清新口气",
    )
    out = apply_selling_point_engine(plan)
    assert out["selling_point_engine"]["category"] == "generic"
    assert "牙膏" in out["selling_point_engine"]["category_label_zh"] or "toothpaste" in (
        out["selling_point_engine"]["category_label_zh"] or ""
    ).lower()
    by = {s["index"]: s for s in out["shots"]}
    assert "marketing_task" not in by[2]
    for i in (1, 3, 4, 5, 6, 7, 8, 9):
        assert by[i]["marketing_task"]["point_id"]
    assert by[6]["marketing_task"]["point_id"] != by[7]["marketing_task"]["point_id"]
    p6 = build_shot_generation_prompt(by[6], out, attach_reference=True)
    assert "MARKETING TASK" in p6
    assert "CONSUMER TAKEAWAY" in p6
    assert "toothpaste" in p6.lower() or "whitening" in p6.lower()
    pool_ids = {p["id"] for p in out["selling_point_engine"]["points"]}
    assert any(i.startswith("stated_claim") for i in pool_ids)
    # 牙膏主图不应再以「看得清」当唯一卖点；图8应是规格决策而非配色
    assert "hero_look" not in pool_ids
    assert "purchase_support" in pool_ids
    assert "colorway" not in pool_ids
    assert by[1]["marketing_task"]["point_id"] in (
        "core_benefit_hero",
        "stated_claim_1",
        "stated_claim_2",
    )
    assert by[8]["marketing_task"]["point_id"] == "purchase_support"
    hero_hl = (by[1]["marketing_task"].get("headline_es") or "").casefold()
    assert "lo que promete" not in hero_hl
    assert "lo esencial de un vistazo" not in hero_hl


def test_hero_headline_varies_by_claim():
    from generation.services.selling_point_engine import _headline_es_from_claim

    a, _, _, _ = _headline_es_from_claim("whitening toothpaste", index=1)
    b, _, _, _ = _headline_es_from_claim("fresh breath mint", index=1)
    c, _, _, _ = _headline_es_from_claim("large capacity tote", index=1)
    assert "lo que promete" not in a.casefold()
    assert a != b or b != c
    # 关键词路由
    assert "blanquea" in a.casefold() or "se ve" in a.casefold()
    assert "fresco" in b.casefold() or "aliento" in b.casefold()
    assert "cabe" in c.casefold() or "esencial" in c.casefold()
