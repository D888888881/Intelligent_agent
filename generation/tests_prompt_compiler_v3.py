"""P0/P1 Prompt Compiler：截断、变量、背景路由、图4双路由、审查器。"""

from generation.services.background_router import (
    BG_REAL_LIFESTYLE,
    BG_STUDIO,
    apply_background_router,
    resolve_frame_background_mode,
    strip_background_conflicts,
)
from generation.services.frame4_flex import (
    apply_frame4_flex_variant,
    frame4_before_after_preferred,
    frame4_supports_before_after,
)
from generation.services.frame_registry import apply_frame_registry, get_frame_identity
from generation.services.prompt_compiler import (
    compile_prompt_for_api,
    looks_truncated_mid_sentence,
)
from generation.services.prompt_reviewer import review_shot_prompt, should_block_generation
from generation.services.prompt_variables import (
    looks_like_asset_id,
    safe_product_noun_en,
    scrub_asset_ids_in_text,
)


def test_scrub_img_v3_asset_id():
    text = "mid-action use of the hero SKU img_v3_0218f_a12e1c54-128d on a sink"
    out, hits = scrub_asset_ids_in_text(text)
    assert "img_v3_" not in out
    assert hits
    assert "hero SKU" in out


def test_safe_noun_skips_filename():
    assert looks_like_asset_id("img_v3_0218f_a12e1c54-128d")
    noun = safe_product_noun_en(
        {
            "product_name_en": "img_v3_0218f_a12e1c54-128d",
            "category": "toothpaste",
        }
    )
    assert noun == "toothpaste"


def test_compiler_dedupes_and_fits_budget():
    block = "PRODUCT CONSISTENCY ENGINE — Keep the SKU identical. " * 40
    text = f"{block} Mid story. {block} Tail sentence ends here."
    out, meta = compile_prompt_for_api(text, max_chars=500, target_chars=400)
    assert len(out) <= 500
    assert out.lower().count("product consistency engine") <= 2
    assert meta["output_len"] == len(out)


def test_looks_truncated_mid_sentence():
    assert looks_truncated_mid_sentence("Prefer a")
    assert looks_truncated_mid_sentence("No real roo")
    assert looks_truncated_mid_sentence("DESI")
    assert not looks_truncated_mid_sentence("Keep the product sharp.")
    # 正常句尾无句号也不应误杀（否则整套不发中转站）
    assert not looks_truncated_mid_sentence("Polished commercial photography")
    assert not looks_truncated_mid_sentence("Avoid: clutter")


def test_background_router_lifestyle_vs_solid():
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "background_mode": "random",
        "shots": [{"index": i, "role": "x"} for i in range(1, 10)],
    }
    assert resolve_frame_background_mode(4, plan) == BG_REAL_LIFESTYLE
    plan["background_mode"] = "solid_virtual"
    assert resolve_frame_background_mode(4, plan) == BG_STUDIO
    plan = apply_background_router(plan)
    assert plan["shots"][3]["background_route"] == BG_STUDIO


def test_strip_lifestyle_when_studio():
    text = (
        "SCENE: believable everyday place bathroom. "
        "SOLID VIRTUAL: no furniture, no windows, no real room."
    )
    out, warns = strip_background_conflicts(
        text,
        {"index": 4, "background_route": BG_STUDIO},
        {"background_mode": "solid_virtual"},
    )
    assert warns
    assert "believable everyday place" not in out.lower() or "studio color field" in out.lower()


def test_strip_studio_ban_on_lifestyle():
    text = (
        "SCENE: clean bathroom sink. "
        "FORBIDDEN: no furniture, no windows, no real room."
    )
    out, warns = strip_background_conflicts(
        text,
        {"index": 4, "background_route": BG_REAL_LIFESTYLE},
        {"background_mode": "random"},
    )
    assert "no furniture, no windows, no real room" not in out.lower()


def test_frame_registry_takeaway():
    identity = get_frame_identity(6)
    assert "benefit" in identity["consumer_takeaway"].lower() or "offers" in identity[
        "consumer_takeaway"
    ].lower()
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "shots": [
            {
                "index": 6,
                "role": "trust_proof",
                "marketing_task": {
                    "benefit_en": "fresh breath",
                    "consumer_takeaway_en": "fresh breath",
                    "goal_en": "Make the buyer feel",
                },
            }
        ],
    }
    out = apply_frame_registry(plan)
    assert out["shots"][0]["consumer_takeaway_en"] != "fresh breath"
    assert "I know" in out["shots"][0]["consumer_takeaway_en"] or "benefit" in out["shots"][0][
        "consumer_takeaway_en"
    ].lower()


def test_toothpaste_default_value_demo_whitening_before_after():
    base = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "牙膏九张图",
        "product_analysis": {
            "category": "toothpaste",
            "product_name_en": "toothpaste",
            "application_zone": "oral",
            "key_selling_points": ["fresh breath"],
        },
        "shots": [
            {"index": i, "role": r}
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
        ],
    }
    out = apply_frame4_flex_variant(dict(base))
    assert out["frame4_variant_id"] == "value_demonstration"

    whitening = dict(base)
    whitening["product_analysis"] = {
        **base["product_analysis"],
        "key_selling_points": ["whitening toothpaste", "removes stains"],
    }
    whitening["user_prompt"] = "美白牙膏前后对比九张图"
    assert frame4_before_after_preferred(whitening["product_analysis"], whitening)
    assert frame4_supports_before_after(whitening["product_analysis"], whitening)
    out2 = apply_frame4_flex_variant(whitening)
    assert out2["frame4_variant_id"] == "before_after_visual"
    shot4 = next(s for s in out2["shots"] if s["index"] == 4)
    assert "ILLUSTRATIVE" in (shot4.get("composition_mandate") or "") or "COMPLIANCE" in (
        shot4.get("frame4_compliance_en") or ""
    )


def test_reviewer_blocks_empty_claim_on_frame6():
    review = review_shot_prompt(
        "FRAME 6 benefit. THE ONE SELLING POINT: «». Product DNA ok. REFERENCE attached.",
        {
            "index": 6,
            "role": "trust_proof",
            "frame_registry_role": "usage_benefit",
            "marketing_task": {"name_en": "", "evidence_level": "inferred"},
            "marketing_task_owns_prompt": True,
        },
        {"background_mode": "random", "product_dna": {"ok": True}},
    )
    assert should_block_generation(review)
    assert "empty_verified_claim" in review["block_reasons"]


def test_task_block_en_tolerates_missing_name_en():
    from generation.services.selling_point_engine import _task_block_en

    text = _task_block_en(
        {"index": 7, "person_en": "woman", "visual_en": "hold product"},
        {"background_mode": "random"},
        {"index": 7},
        {6: {"benefit_en": "x"}, 7: {"person_en": "woman"}},
    )
    assert "MARKETING TASK" in text
    assert "«verified product point»" in text or "verified product point" in text


def test_reviewer_warns_but_does_not_block_truncation():
    """截断只告警，不硬拦——避免误杀导致中转站零请求。"""
    review = review_shot_prompt(
        "PRODUCT CONSISTENCY ENGINE — DNA. Prefer a",
        {"index": 5, "role": "usp_secondary", "frame_registry_role": "detail_and_structure"},
        {"background_mode": "random", "product_dna": {}},
    )
    assert "prompt_truncated_mid_sentence" in (review.get("reasons") or [])
    assert not should_block_generation(review)
