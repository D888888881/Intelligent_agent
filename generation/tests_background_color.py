"""用户指定背景色：解析、取色、全模板注入、白底图豁免。"""

import io
from types import SimpleNamespace

import pytest
from PIL import Image

from generation.services.background_color import (
    background_color_prompt_block,
    carry_background_color,
    parse_background_directive,
    resolve_job_background,
    sample_background_hex,
)
from generation.services.intent import wants_reference_guided
from generation.services.prompt_builder import build_shot_generation_prompt

BRIEF = (
    "这是一款女士高跟鞋，模仿图二的背景颜色进行生图，分析该商品的作用，帮我制作9张商品主图，"
    "包括1张商品主图、1张商品白底图、7张商品详情图；面向 TikTok Shop 墨西哥站点，图中文字使用西班牙语"
)


def _png_with_border(color, center=(30, 30, 30)) -> bytes:
    img = Image.new("RGB", (120, 120), color)
    for x in range(40, 80):
        for y in range(40, 80):
            img.putpixel((x, y), center)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class _FakeFile:
    def __init__(self, raw):
        self.raw = raw

    def open(self, mode="rb"):
        return io.BytesIO(self.raw)


def _att(i, raw):
    return SimpleNamespace(id=i, file=_FakeFile(raw))


def test_parse_named_hex_reference():
    d = parse_background_directive("我想要红色背景")
    assert d["mode"] == "named" and d["family"] == "red"
    assert parse_background_directive("背景改成浅粉色")["family"] == "pink"
    assert parse_background_directive("背景颜色用 #FF3366")["hex"] == "#FF3366"
    assert parse_background_directive("pink background")["family"] == "pink"
    ref = parse_background_directive(BRIEF)
    assert ref["mode"] == "reference" and ref["ref_index"] == 2


def test_white_bg_catalog_phrase_is_not_a_directive():
    assert parse_background_directive("商品白底图，黑色高跟鞋") is None


def test_relaxed_ui_input():
    assert parse_background_directive("红色", relaxed=True)["family"] == "red"
    assert parse_background_directive("#f36", relaxed=True)["hex"] == "#FF3366"
    assert parse_background_directive("图2", relaxed=True)["ref_index"] == 2


def test_bg_reference_does_not_trigger_reference_guided():
    assert not wants_reference_guided(BRIEF, reference_attachment_count=2)
    # 真正的参考图导演仍然生效
    assert wants_reference_guided("图1是产品，图2是首图，模仿图2的版式", reference_attachment_count=2)


def test_sample_background_from_border():
    hex_ = sample_background_hex(io.BytesIO(_png_with_border((244, 166, 192))))
    r, g, b = (int(hex_[i : i + 2], 16) for i in (1, 3, 5))
    assert abs(r - 244) < 16 and abs(g - 166) < 16 and abs(b - 192) < 16


def test_resolve_reference_removes_bg_image_from_product_refs():
    job = SimpleNamespace(prompt=BRIEF)
    atts = [_att(1, _png_with_border((255, 255, 255))), _att(2, _png_with_border((200, 30, 40)))]
    d, kept = resolve_job_background(job, atts, {})
    assert d["mode"] == "reference" and d["ref_attachment_id"] == 2 and d["family"] == "red"
    assert [a.id for a in kept] == [1]
    # 已解析过则复用，不再因图数量变化而丢失
    d2, kept2 = resolve_job_background(job, kept, {"background_color": d})
    assert d2 == d and kept2 == kept


def test_resolve_ui_input_overrides_prompt():
    job = SimpleNamespace(prompt=BRIEF)
    atts = [_att(1, _png_with_border((255, 255, 255))), _att(2, _png_with_border((200, 30, 40)))]
    d, kept = resolve_job_background(job, atts, {"background_color_input": "粉色"})
    assert d["mode"] == "named" and d["family"] == "pink" and len(kept) == 2


def _plan(tpl):
    return {
        "plan_template": tpl,
        "user_prompt": "做图",
        "background_color": parse_background_directive("红色背景"),
        "shots": [
            {"index": 1, "role": "hero_hook", "prompt_en": "hero shot of heels"},
            {"index": 2, "role": "white_bg_catalog", "prompt_en": "white catalog"},
            {"index": 6, "role": "lifestyle_payoff", "prompt_en": "walking in a living room"},
        ],
    }


@pytest.mark.parametrize("tpl", ["tk_mx_ecommerce_9", "amazon_listing_7", "reference_guided", "user_brief_direct", "generic"])
def test_every_template_gets_lock_except_white_catalog(tpl):
    plan = carry_background_color(_plan(tpl), None)
    hero = build_shot_generation_prompt(plan["shots"][0], plan)
    scene = build_shot_generation_prompt(plan["shots"][2], plan)
    for text in (hero, scene):
        assert "BACKGROUND COLOR LOCK" in text and "#D91E2A" in text
        assert text.count("BACKGROUND COLOR LOCK") == 1
    white = background_color_prompt_block(plan["shots"][1], plan)
    if tpl in ("tk_mx_ecommerce_9", "amazon_listing_7"):
        assert white == ("", "")
    assert "background not vivid red" in plan["shots"][0]["negative_extra"]


def test_cohesion_theme_becomes_user_color():
    from generation.services.listing_visual_cohesion import apply_listing_visual_cohesion

    plan = _plan("tk_mx_ecommerce_9")
    plan["product_analysis"] = {"primary_colors": ["black"], "category": "high heels"}
    plan = apply_listing_visual_cohesion(plan)
    assert "vivid red" in plan["listing_theme_color_en"]
    assert "USER BACKDROP COLOUR" in plan["listing_unified_palette_en"]
    assert "black" not in plan["listing_theme_color_en"]
