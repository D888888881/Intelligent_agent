"""Prompt 冲突清洗：中文占位、白底角度冲突、材质段去重、主图文案压缩。"""

from generation.services.prompt_conflict_resolver import resolve_prompt_conflicts


def test_strips_chinese_placeholders():
    text = (
        "CORE FUNCTION — 完成包装或外形所对应的用途. "
        "Show the product clearly."
    )
    out, warnings = resolve_prompt_conflicts(text, {"index": 6}, {})
    assert "完成包装" not in out
    assert "verified product purpose" in out.lower()
    assert any("cn_placeholder" in w for w in warnings)


def test_white_catalog_removes_angle_ban():
    text = (
        "Pure white catalog. NEVER copy reference angle, upright standing placement, or orientation. "
        "Also change the angle from the reference."
    )
    out, warnings = resolve_prompt_conflicts(
        text,
        {"index": 2, "role": "white_bg_catalog"},
        {"plan_template": "tk_mx_ecommerce_9"},
    )
    assert "NEVER copy reference angle" not in out
    assert any("white_catalog" in w for w in warnings)
    assert "POSE LOCK" in out or "upright" in out.lower()


def test_dedupes_material_composition_blocks():
    block = (
        "MATERIAL COMPOSITION FRAME — The SUBJECT is material only. "
        "Fill ≥75% with real surface. "
    )
    text = f"{block} Extra filler. {block} Tail."
    out, warnings = resolve_prompt_conflicts(
        text,
        {"index": 5, "material_composition_only": True},
        {},
    )
    assert out.lower().count("material composition frame") == 1
    assert any("deduped_material" in w for w in warnings)


def test_compacts_hero_copy_when_claim_present():
    text = (
        "HERO LISTING — bold headline, a two-line introduction, and three short proof lines about the same benefit. "
        "Product large."
    )
    out, warnings = resolve_prompt_conflicts(
        text,
        {
            "index": 1,
            "role": "hero_hook",
            "headline_es": "Diseño que se nota",
            "marketing_task": {"headline_es": "Diseño que se nota"},
        },
        {},
    )
    assert "three short proof lines" not in out.lower()
    assert "2–3 short proof tags" in out or "VERIFIED HERO CLAIM" in out
    assert any("hero_copy" in w for w in warnings)


def test_value_demo_strips_left_right_teeth():
    text = (
        "VALUE DEMONSTRATION mid-use. "
        "COMPARISON SUBJECT: the teeth. LEFT: dull teeth. RIGHT: cleaner teeth."
    )
    out, warnings = resolve_prompt_conflicts(
        text,
        {"index": 4, "frame4_variant": "value_demonstration", "role": "usp_primary"},
        {"frame4_variant_id": "value_demonstration", "background_mode": "random"},
    )
    assert "LEFT: dull teeth" not in out
    assert "COMPARISON SUBJECT" not in out
    assert any("before_after" in w for w in warnings)


def test_strips_solid_virtual_when_user_did_not_select():
    text = (
        "SOLID VIRTUAL BACKGROUND LOCK — TOP PRIORITY FOR BACKGROUND TYPE AND COLOUR: "
        "seamless studio only. Show a cozy bathroom scene."
    )
    out, warnings = resolve_prompt_conflicts(
        text,
        {"index": 7},
        {"background_mode": "random"},
    )
    assert "SOLID VIRTUAL BACKGROUND LOCK" not in out
    assert any("solid_virtual_without_user" in w for w in warnings)


def test_keeps_solid_virtual_when_user_selected():
    text = "SOLID VIRTUAL BACKGROUND LOCK — seamless studio in soft pink. Product sharp."
    out, warnings = resolve_prompt_conflicts(
        text,
        {"index": 1},
        {"background_mode": "solid_virtual"},
    )
    assert "SOLID VIRTUAL BACKGROUND LOCK" in out
