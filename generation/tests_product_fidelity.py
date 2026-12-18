"""场景图产品畸变防护：场景保真条款、多参考、质检重试闭环。"""

import io

import pytest
from PIL import Image

from generation.services.product_consistency import (
    SCENE_PRODUCT_FIDELITY_EN,
    apply_product_consistency_engine,
    product_dna_prompt_block,
)
from generation.services.product_fidelity import (
    FidelityResult,
    build_fidelity_correction_block,
    evaluate_fidelity,
    run_with_fidelity_loop,
    shot_needs_fidelity_check,
)
from generation.services.shot_reference_policy import resolve_shot_reference_mode


def _png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 180, 160)).save(buf, format="PNG")
    return buf.getvalue()


def _plan_with_scene_shot() -> dict:
    return {
        "reference_attachment_ids": [1, 2],
        "product_analysis": {"category": "women's slippers", "product_name_en": "slippers"},
        "shots": [
            {"index": 1, "role": "hero_hook"},
            {"index": 6, "role": "lifestyle_payoff"},
            {"index": 7, "role": "lifestyle_payoff"},
        ],
    }


def test_scene_shot_carries_fidelity_clause_once():
    plan = apply_product_consistency_engine(_plan_with_scene_shot())
    shot = plan["shots"][1]
    assert shot["consistency_generation_mode"] == "scene_protected"
    block = product_dna_prompt_block(plan, shot)
    assert block.count(SCENE_PRODUCT_FIDELITY_EN) == 1
    assert "warped product" in shot["negative_extra"]


def test_hero_has_no_scene_clause():
    plan = apply_product_consistency_engine(_plan_with_scene_shot())
    assert SCENE_PRODUCT_FIDELITY_EN not in product_dna_prompt_block(plan, plan["shots"][0])


def test_material_frame_gets_identity_reference_for_texture():
    shot = {"index": 5, "role": "usp_secondary", "material_composition_only": True}
    assert resolve_shot_reference_mode(shot, {}, family="banana", has_reference=True) == "identity"


def _fid_cfg(monkeypatch, **over):
    cfg = {"enabled": True, "threshold": 80, "max_retries": 2, "scene_ref_images": 3}
    cfg.update(over)
    monkeypatch.setattr("generation.services.product_fidelity.fidelity_config", lambda: cfg)


def test_default_config_is_off():
    from Intelligent_agent.model_catalog import FIDELITY_DEFAULTS

    assert FIDELITY_DEFAULTS["enabled"] is False


def test_disabled_skips_check(monkeypatch):
    _fid_cfg(monkeypatch, enabled=False)
    assert not shot_needs_fidelity_check({"index": 6}, has_reference=True)
    # 鞋类穿着镜有 strap QA 标记时，总开关关闭仍质检
    assert shot_needs_fidelity_check(
        {"index": 6, "footwear_strap_qa": True},
        {"footwear_structure": {"strap_count": 4}},
        has_reference=True,
    )


def test_admin_config_drives_threshold_and_retries(monkeypatch):
    _fid_cfg(monkeypatch, threshold=95, max_retries=0)
    good = '{"same_product": true, "score": 90, "product_visible": true, "distortions": []}'
    assert not evaluate_fidelity(["r"], _png(), vision_call=lambda *_: good).passed
    calls = []
    run_with_fidelity_loop(
        generate=lambda p: calls.append(p) or "x",
        prompt="P",
        check=lambda _o: FidelityResult(passed=False, score=10, checked=True),
    )
    assert len(calls) == 1  # max_retries=0


def test_needs_check_only_with_ref_and_full_product(monkeypatch):
    _fid_cfg(monkeypatch)
    assert shot_needs_fidelity_check({"index": 6}, has_reference=True)
    assert not shot_needs_fidelity_check({"index": 6}, has_reference=False)
    assert not shot_needs_fidelity_check(
        {"index": 5, "material_composition_only": True}, has_reference=True
    )
    assert not shot_needs_fidelity_check({"index": 3, "reference_mode": "none"}, has_reference=True)


def test_evaluate_pass_and_fail():
    good = '{"same_product": true, "score": 92, "product_visible": true, "distortions": []}'
    r = evaluate_fidelity(["ref"], _png(), vision_call=lambda *_: good)
    assert r.checked and r.passed and r.score == 92

    bad = (
        '```json\n{"same_product": true, "score": 90, "product_visible": true, '
        '"distortions": [{"type": "part_count", "severity": "critical", "detail": "3 straps instead of 2"}],'
        ' "fix_en": "Use exactly two straps."}\n```'
    )
    r = evaluate_fidelity(["ref"], _png(), vision_call=lambda *_: bad)
    assert r.checked and not r.passed  # critical 一票否决
    assert "two straps" in build_fidelity_correction_block(r, 1)


def test_evaluate_fails_open_on_error():
    def boom(*_):
        raise RuntimeError("network")

    r = evaluate_fidelity(["ref"], _png(), vision_call=boom)
    assert not r.checked and r.passed


def test_loop_retries_and_returns_pass():
    prompts = []
    results = iter(
        [
            FidelityResult(passed=False, score=50, checked=True, fix_en="fix it"),
            FidelityResult(passed=True, score=88, checked=True),
        ]
    )

    def gen(p):
        prompts.append(p)
        return f"img{len(prompts)}"

    out, res, hist = run_with_fidelity_loop(
        generate=gen, prompt="BASE", check=lambda _o: next(results), max_retries=2
    )
    assert out == "img2" and res.passed and len(hist) == 2
    assert prompts[0] == "BASE"
    assert prompts[1].startswith("QA CORRECTION") and prompts[1].endswith("BASE")


def test_loop_keeps_best_when_all_fail():
    scores = iter([40, 70, 55])

    def check(_o):
        return FidelityResult(passed=False, score=next(scores), checked=True)

    n = {"i": 0}

    def gen(_p):
        n["i"] += 1
        return f"img{n['i']}"

    out, res, _ = run_with_fidelity_loop(generate=gen, prompt="P", check=check, max_retries=2)
    assert out == "img2" and res.score == 70


def test_loop_keeps_best_when_regeneration_raises():
    calls = {"n": 0}

    def gen(_p):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("relay down")
        return "img1"

    out, res, _ = run_with_fidelity_loop(
        generate=gen,
        prompt="P",
        check=lambda _o: FidelityResult(passed=False, score=60, checked=True),
        max_retries=2,
    )
    assert out == "img1" and res.score == 60


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
