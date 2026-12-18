"""tools/筋膜按摩器：禁止口腔包装文案污染；白底零文案；类目桶不为美妆。"""

from __future__ import annotations

from generation.services.beauty_personal_care import plan_uses_beauty_action_pool
from generation.services.listing_display_copy import (
    apply_listing_display_copy,
    contains_packaging_consumable_leak,
    extract_net_content_label,
    is_meta_headline,
    resolve_copy_family,
)
from generation.services.listing_info_matrix import apply_listing_info_matrix
from generation.services.pipeline.layer2_category import run_layer2_category_strategy


def _massager_analysis(**extra):
    return {
        "application_zone": "body_care_device",
        "product_category_route": "tools",
        "primary_function": "双手握住设备，把震动接触面贴在身体软组织上护理",
        "key_selling_points": ["双握孔好握", "屏显模式可见", "贴身震动护理"],
        "spanish_headlines": ["Doble agarre", "Pantalla visible", "Uso sobre el cuerpo"],
        "vision_failed": True,
        **extra,
    }


def _massager_plan():
    shots = [
        {
            "index": i,
            "role": "hero_hook" if i == 1 else ("white_bg_catalog" if i == 2 else "detail"),
        }
        for i in range(1, 10)
    ]
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "job_id": 403,
        "user_prompt": "便携式双环筋膜按摩器 portable dual-ring fascia massager",
        "product_analysis": _massager_analysis(),
        "shots": shots,
    }


def test_resolve_copy_family_tools_for_massager():
    assert resolve_copy_family(_massager_analysis(), "便携式双环筋膜按摩器") == "tools"


def test_meta_and_packaging_gate():
    assert is_meta_headline("Beneficio real")
    assert is_meta_headline("Resultado del uso")
    assert is_meta_headline("Elige con claridad")
    assert is_meta_headline("Dato concreto")
    assert contains_packaging_consumable_leak("Acabado del tubo")
    assert contains_packaging_consumable_leak("Contenido neto")
    assert not is_meta_headline("Doble agarre")
    assert not is_meta_headline("Especificaciones")


def test_tools_spec_label_not_contenido_neto():
    label = extract_net_content_label(_massager_analysis(), "筋膜按摩器", family="tools")
    assert "contenido" not in label.casefold()
    assert "especificaciones" in label.casefold() or "medida" in label.casefold()


def test_massager_display_copy_no_tube_or_net_content():
    plan = apply_listing_info_matrix(_massager_plan(), phase="pre")
    plan = apply_listing_display_copy(plan)
    assert plan.get("copy_family") == "tools"
    by = {int(s["index"]): s for s in plan["shots"]}

    # 白底零文案
    assert (by[2].get("headline_es") or "") == ""
    assert (by[2].get("subhead_es") or "") == ""
    assert not (by[2].get("icon_bullets_es") or [])

    for i in range(1, 10):
        if i == 2:
            continue
        blob = " ".join(
            [
                str(by[i].get("headline_es") or ""),
                str(by[i].get("subhead_es") or ""),
                " ".join(str(b) for b in (by[i].get("icon_bullets_es") or [])),
            ]
        )
        assert not contains_packaging_consumable_leak(blob), f"frame {i}: {blob}"
        assert not is_meta_headline(by[i].get("headline_es") or ""), f"meta on {i}"

    hl5 = (by[5].get("headline_es") or "").casefold()
    assert "tubo" not in hl5
    hl8 = (by[8].get("headline_es") or "").casefold()
    assert "contenido neto" not in hl8
    assert any(k in hl8 for k in ("especific", "incluye", "dato", "formato", "medida", "peso"))


def test_layer2_bucket_tools_not_beauty():
    cs, _ = run_layer2_category_strategy(
        _massager_analysis(),
        "便携式双环筋膜按摩器",
        marketplace_id="tk_shop_mx",
    )
    assert cs.get("category_bucket") == "tools"
    assert cs.get("visual_style") != "beauty_clean_premium"
    plan = {
        "category_strategy": cs,
        "product_analysis": _massager_analysis(),
        "user_prompt": "便携式双环筋膜按摩器",
    }
    assert plan_uses_beauty_action_pool(plan) is False
