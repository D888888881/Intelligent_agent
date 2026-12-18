"""LLM/卖点文案：禁止万能句；白底零文案；frame_plan 不得强制 Beneficio real。"""

from __future__ import annotations

import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Intelligent_agent.settings")
django.setup()

from generation.services.listing_display_copy import apply_listing_display_copy  # noqa: E402
from generation.services.listing_frame_plan import build_frame_plans, frame_plan_lock_en  # noqa: E402
from generation.services.listing_llm_display_copy import (  # noqa: E402
    is_universal_filler,
    _usp_grounded_fallback_frames,
)


def _tools_plan():
    shots = []
    themes = {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "operate_hands",
        5: "structure_macro",
        6: "job_result",
        7: "audience_scene",
        8: "spec_decision",
        9: "conversion_close",
    }
    for i in range(1, 10):
        shots.append(
            {
                "index": i,
                "role": "white_bg_catalog" if i == 2 else "detail",
                "info_theme_id": themes[i],
            }
        )
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "便携式双环筋膜按摩器 双握孔 屏显模式",
        "product_analysis": {
            "application_zone": "body_care_device",
            "product_category_route": "tools",
            "primary_function": "双手握住设备贴在软组织上护理",
            "key_selling_points": ["双握孔好握", "屏显模式可见", "贴身震动护理"],
            "spanish_headlines": ["Doble agarre", "Pantalla visible", "Uso sobre el cuerpo"],
        },
        "shots": shots,
    }


def test_universal_filler_detects_beneficio_real():
    assert is_universal_filler("Beneficio real")
    assert is_universal_filler("Dato concreto")
    assert is_universal_filler("Demuestra cómo sujetarlo al cuerpo")
    assert not is_universal_filler("Pantalla con indicador de modo")


def test_white_frame_plan_lock_has_zero_text_not_must_render_filler():
    fp = {
        "frame_index": 2,
        "info_theme_id": "product_truth",
        "info_theme_zh": "白底",
        "marketing_goal": "catalog",
        "selling_point": "white catalog",
        "evidence_source": "packshot",
        "headline_es": "Beneficio real",
        "proof_method": "white_catalog",
        "human_budget": "none",
        "product_pose_theme": "upright",
        "forbidden": [],
    }
    shot = {"index": 2, "role": "white_bg_catalog", "headline_es": "", "display_copy_es_MX": ""}
    lock = frame_plan_lock_en(fp, shot)
    assert "ZERO marketing" in lock or "ZERO" in lock
    assert "MUST render: «Beneficio real»" not in lock
    assert "MUST render ALL three" not in lock or "Beneficio real" not in lock.split("FORBIDDEN")[0]


def test_tools_display_copy_no_beneficio_on_frames():
    plan = _tools_plan()
    # 不依赖 LLM：先塞 usp fallback
    plan["llm_display_copy"] = {
        "ok": True,
        "family": "tools",
        "frames": {
            str(k): v
            for k, v in _usp_grounded_fallback_frames(plan, family="tools").items()
        },
    }
    plan = apply_listing_display_copy(plan)
    plan = build_frame_plans(plan)
    by = {int(s["index"]): s for s in plan["shots"]}
    assert (by[2].get("headline_es") or "") == ""
    assert (by[2].get("frame_plan") or {}).get("headline_es") == ""
    lock2 = by[2].get("frame_plan_lock_en") or ""
    assert "MUST render: «Beneficio real»" not in lock2
    for i in (1, 3, 4, 5):
        hl = (by[i].get("headline_es") or "").strip()
        assert hl
        assert not is_universal_filler(hl)
        assert "Beneficio real" not in hl
        assert "Acabado del tubo" not in hl
        assert "Contenido neto" not in (hl + (by[i].get("subhead_es") or ""))
