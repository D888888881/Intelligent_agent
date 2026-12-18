"""LLM 可见文案：拒绝万能句；白底必须空。"""

from __future__ import annotations

from generation.services.listing_llm_display_copy import (
    _sanitize_frame_copy,
    is_universal_filler,
)


def test_universal_filler_blocked():
    assert is_universal_filler("Beneficio real")
    assert is_universal_filler("Dato concreto")
    assert is_universal_filler("Resultado del uso")
    assert is_universal_filler("Calidad visible")
    assert not is_universal_filler("Doble agarre")
    assert not is_universal_filler("Pantalla visible")


def test_sanitize_rejects_filler_and_accepts_concrete():
    bad = _sanitize_frame_copy(
        {
            "index": 1,
            "headline_es": "Beneficio real",
            "subhead_es": "Cuida tu cuerpo en cualquier momento con este producto.",
            "icon_bullets_es": ["Seguro de usar", "Mejora tu bienestar", "Cuida tu cuerpo"],
        },
        family="tools",
        idx=1,
    )
    assert bad is None

    good = _sanitize_frame_copy(
        {
            "index": 1,
            "headline_es": "Doble agarre",
            "subhead_es": "Sujeta el masajeador con ambas manos gracias a la estructura de doble anillo.",
            "icon_bullets_es": ["Anillo ergonómico", "Control estable", "Cuerpo compacto"],
        },
        family="tools",
        idx=1,
    )
    assert good is not None
    assert good["headline_es"] == "Doble agarre"
    assert len(good["icon_bullets_es"]) == 3


def test_sanitize_index2_always_empty():
    out = _sanitize_frame_copy(
        {
            "index": 2,
            "headline_es": "Beneficio real",
            "subhead_es": "No debería aparecer",
            "icon_bullets_es": ["A", "B", "C"],
        },
        family="tools",
        idx=2,
    )
    assert out is not None
    assert out["headline_es"] == ""
    assert out["icon_bullets_es"] == []
