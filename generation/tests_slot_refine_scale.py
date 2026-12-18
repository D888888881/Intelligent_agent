"""slot_refine / retouch engine：放大/缩小方向不得反向编译。"""

from __future__ import annotations

import io
import os

import django
from PIL import Image

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Intelligent_agent.settings")
django.setup()

from generation.services.image_retouch_engine import (  # noqa: E402
    MODE_PRODUCT_FIX,
    MODE_SCALE,
    accept_retouch_result,
    boost_intent_for_retry,
    compile_retouch_prompt,
    parse_edit_intent,
    parse_scale_ops,
    scale_magnitude_phrase,
    scrub_identity_noise,
)
from generation.services.slot_refine import (  # noqa: E402
    _identity_snippet,
    _scale_edit_directive,
)


def _png_bytes(color: tuple[int, int, int], size: int = 64) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (size, size), color).save(buf, format="PNG")
    return buf.getvalue()


def test_enlarge_magnitude_is_above_100_percent():
    phrase = scale_magnitude_phrase("enlarge", strength="subtle")
    assert "120–130%" in phrase
    assert "larger" in phrase
    assert "75–82%" not in phrase


def test_shrink_magnitude_stays_below_100_percent():
    phrase = scale_magnitude_phrase("shrink", strength="subtle")
    assert "75–82%" in phrase
    assert "smaller" in phrase


def test_parse_fascia_massager_dual_scale_ops():
    prompt = (
        "这个便携式双环筋膜按摩器与模特手的比例不协调，"
        "将便携式双环筋膜按摩器放大一些，模特手缩小一点，帮我重塑一下"
    )
    ops = parse_scale_ops(prompt)
    assert len(ops) >= 2
    directions = {op.direction for op in ops}
    assert "enlarge" in directions
    assert "shrink" in directions
    enlarge = next(op for op in ops if op.direction == "enlarge")
    shrink = next(op for op in ops if op.direction == "shrink")
    assert "按摩器" in enlarge.object or "筋膜" in enlarge.object
    assert "手" in shrink.object


def test_intent_routes_scale_and_not_product_fix():
    prompt = "将便携式双环筋膜按摩器放大一些，使其与模特手部比例协调"
    intent = parse_edit_intent(prompt)
    assert intent.mode == MODE_SCALE
    assert intent.intensity == "L3"
    assert "EDITABLE REGION" in compile_retouch_prompt(intent)
    directive = _scale_edit_directive(prompt)
    assert "Enlarge" in directive
    assert "120–130%" in directive or "125–135%" in directive
    assert "75–82%" not in directive


def test_scale_directive_dual_targets():
    prompt = "产品放大一些，模特手缩小一点"
    directive = compile_retouch_prompt(parse_edit_intent(prompt))
    assert "Enlarge" in directive
    assert "Shrink" in directive
    assert ("120–130%" in directive) or ("125–135%" in directive)
    assert ("75–82%" in directive) or ("70–80%" in directive)
    assert "35–50%" not in directive
    # Lean retouch prompt: no full listing title-treatment dump.
    assert "TITLE TREATMENT" not in directive
    assert "成分" not in directive


def test_product_fix_mode():
    intent = parse_edit_intent("图中手持产品和实物不一致，按参考图纠正")
    assert intent.mode == MODE_PRODUCT_FIX
    text = compile_retouch_prompt(intent)
    assert "PRODUCT IDENTITY CORRECTION" in text
    assert "Replace the wrong in-scene product" in text


def test_scrub_identity_noise_drops_vision_failure():
    noisy = (
        "PRODUCT CONSISTENCY ENGINE — HIGHEST PRIORITY. "
        "识图返回缺少可用商品信息（品名/包装文字/卖点为空或无法解析）。 raw_head=''"
    )
    cleaned = scrub_identity_noise(noisy)
    assert "识图返回" not in cleaned
    assert "raw_head" not in cleaned
    assert "PRODUCT CONSISTENCY ENGINE" in cleaned


def test_identity_snippet_omits_pure_noise():
    plan = {
        "identity_lock": "识图返回缺少可用商品信息（品名/包装文字/卖点为空或无法解析）。 raw_head=''"
    }
    assert _identity_snippet(plan) == ""


def test_accept_rejects_identical_and_accepts_changed():
    intent = parse_edit_intent("产品放大一些")
    same = _png_bytes((120, 120, 120))
    verdict_same = accept_retouch_result(same, same, intent)
    assert not verdict_same.ok

    different = _png_bytes((20, 200, 40))
    verdict_diff = accept_retouch_result(same, different, intent)
    assert verdict_diff.ok


def test_boost_retry_raises_strength_not_scope():
    intent = parse_edit_intent("产品放大一些")
    preserve_before = list(intent.preserve_regions)
    boosted = boost_intent_for_retry(intent)
    assert boosted.retry_count == 1
    assert boosted.preserve_regions == preserve_before
    assert boosted.scale_ops[0].strength in ("default", "strong")
    assert "RETRY" in boosted.boost_note
