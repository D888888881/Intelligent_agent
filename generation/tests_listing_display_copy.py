"""V3.1：可见文案隔离、claim 占用、usage_steps/spec 主题绑定。"""

from generation.services.listing_display_copy import (
    apply_listing_display_copy,
    extract_differentiator_claims,
    extract_net_content_label,
    is_meta_headline,
)
from generation.services.listing_frame_plan import apply_frame_plan_authority
from generation.services.listing_info_matrix import apply_listing_info_matrix
from generation.services.selling_point_engine import apply_selling_point_engine, distribute_selling_points, build_selling_point_pool


def _shots():
    return [
        {
            "index": i,
            "role": "hero_hook" if i == 1 else ("white_bg_catalog" if i == 2 else "detail"),
        }
        for i in range(1, 10)
    ]


def _oral_plan(**extra):
    analysis = {
        "category": "toothpaste",
        "product_name_en": "SP-6 Probiotic Brightening White Toothpaste",
        "key_selling_points": ["Probiotic toothpaste", "Brightening white"],
        "label_text_exact": "SP-6 PROBIOTIC BRIGHTENING WHITE TOOTHPASTE Contenido neto 140 g",
        "package_ocr_text": "PROBIOTIC BRIGHTENING WHITE 140 g",
        **extra,
    }
    return {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "SP-6 probiotic brightening white toothpaste 牙膏 140g",
        "product_analysis": analysis,
        "shots": _shots(),
    }


def test_meta_headlines_banned():
    assert is_meta_headline("Lo esencial para decidir")
    assert is_meta_headline("Detalle que se nota")
    assert is_meta_headline("Así se usa de verdad")
    assert not is_meta_headline("Pasta con probióticos")
    assert not is_meta_headline("Modo de uso")
    assert not is_meta_headline("Contenido neto: 140 g")


def test_net_content_from_label():
    label = extract_net_content_label(
        {"label_text_exact": "Contenido neto 140 g"},
        "toothpaste",
    )
    assert "140" in label
    assert "contenido neto" in label.casefold()


def test_probiotic_differentiator_first():
    diffs = extract_differentiator_claims(
        {"product_name_en": "SP-6 Probiotic Brightening White Toothpaste"},
        "益生菌牙膏",
    )
    assert diffs
    assert diffs[0]["cluster"] == "probiotic"
    assert "probi" in diffs[0]["display_es"].casefold()


def test_display_copy_binds_themes_like_392():
    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    plan = apply_selling_point_engine(plan)
    plan = apply_listing_display_copy(plan)
    by = {int(s["index"]): s for s in plan["shots"]}

    assert by[1]["human_budget"] == "none" or by[1].get("human_cast_mode") == "none"
    hl1 = (by[1].get("display_copy_es_MX") or by[1].get("headline_es") or "").casefold()
    # 有包装证据时才出现益生菌/美白；本夹具含 probiotic + brightening
    assert "probi" in hl1 or "blanque" in hl1
    assert not is_meta_headline(by[1].get("headline_es") or "")

    assert by[7]["info_theme_id"] == "usage_steps"
    hl7 = (by[7].get("display_copy_es_MX") or "").casefold()
    assert any(k in hl7 for k in ("modo de uso", "paso", "aplicarlo", "tres pasos"))
    assert by[7].get("frame5_variant") == "usage_steps"

    assert by[8]["info_theme_id"] == "spec_decision"
    hl8 = (by[8].get("display_copy_es_MX") or "").casefold()
    assert "contenido" in hl8
    assert "140" in hl8

    # 清新簇不得同时占图3与图9
    headlines = [
        (by[i].get("display_copy_es_MX") or by[i].get("headline_es") or "")
        for i in range(1, 10)
        if i != 2
    ]
    fresh = [h for h in headlines if "aliento" in h.casefold() or "fresc" in h.casefold()]
    assert len(fresh) <= 1

    # 禁止元文案
    for i, h in enumerate(headlines, 1):
        assert not is_meta_headline(h), f"frame meta headline: {h}"

    # 标题不完全相同
    norms = [h.strip().casefold() for h in headlines if h.strip()]
    assert len(norms) == len(set(norms))


def test_no_probiotic_copy_without_evidence():
    plan = apply_listing_info_matrix(
        {
            "plan_template": "tk_mx_ecommerce_9",
            "job_id": 501,
            "user_prompt": "普通牙膏九张图",
            "product_analysis": {
                "category": "toothpaste",
                "product_name_en": "daily toothpaste",
                "key_selling_points": ["口气清新", "牙齿看起来更干净"],
            },
            "shots": [{"index": i, "role": "detail"} for i in range(1, 10)],
        },
        phase="pre",
    )
    plan = apply_listing_display_copy(plan)
    texts = " ".join(
        (s.get("display_copy_es_MX") or s.get("headline_es") or "")
        for s in plan["shots"]
    ).casefold()
    assert "probi" not in texts


def test_usage_steps_not_assigned_purchase_support():
    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    pool = build_selling_point_pool(plan["product_analysis"], plan["user_prompt"])
    assign = distribute_selling_points(plan, pool)
    # 图7 主题 usage_steps → 不应是 purchase_support
    if 7 in assign:
        assert assign[7]["id"] != "purchase_support"
        assert assign[7]["id"] in ("in_use_demo",) or assign[7].get("kind") in (
            "function",
            "function_demo",
            "experience",
        )
    if 8 in assign:
        assert assign[8]["id"] == "purchase_support"


def test_frame_plan_authority_keeps_display_copy():
    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    plan = apply_selling_point_engine(plan)
    plan = apply_listing_display_copy(plan)
    plan = apply_frame_plan_authority(plan)
    s7 = next(s for s in plan["shots"] if s["index"] == 7)
    assert s7["frame_plan"]["info_theme_id"] == "usage_steps"
    hl7 = (s7["frame_plan"].get("headline_es") or "").casefold()
    assert any(k in hl7 for k in ("modo de uso", "paso", "aplicarlo", "tres pasos"))
    s8 = next(s for s in plan["shots"] if s["index"] == 8)
    assert "contenido" in (s8["frame_plan"].get("headline_es") or "").casefold() or "cantidad" in (
        s8["frame_plan"].get("headline_es") or ""
    ).casefold()


def test_rich_copy_pack_not_sparse():
    """每帧必须有完整副句 + ≥2 条具体要点，禁止 Beneficio/Claro/Real。"""
    plan = apply_listing_info_matrix(_oral_plan(job_id=8801), phase="pre")
    plan["job_id"] = 8801
    plan = apply_selling_point_engine(plan)
    plan = apply_listing_display_copy(plan)
    banned = {"beneficio", "claro", "real", "útil", "util"}
    for s in plan["shots"]:
        idx = int(s["index"])
        if idx == 2:
            continue
        sub = (s.get("subhead_es") or "").strip()
        bullets = [str(b).strip() for b in (s.get("icon_bullets_es") or []) if str(b).strip()]
        assert len(sub) >= 24, f"frame{idx} sparse subhead: {sub!r}"
        assert len(bullets) >= 2, f"frame{idx} sparse bullets: {bullets}"
        for b in bullets:
            assert b.casefold() not in banned, f"frame{idx} placeholder bullet: {b}"
        assert "beneficio principal de este producto" not in sub.casefold()


def test_vision_short_headlines_rewritten():
    from generation.services.listing_display_copy import extract_differentiator_claims

    diffs = extract_differentiator_claims(
        {
            "product_name_en": "SP-6 Probiotic Brightening White Toothpaste",
            "spanish_headlines": ["Sonrisa blanca", "Aliento fresco", "Textura real"],
        },
        "益生菌美白牙膏",
        salt=3,
    )
    displays = [d["display_es"].casefold() for d in diffs]
    # 短滥句应被改写，不应原样保留 Sonrisa blanca / Aliento fresco 占满
    assert "sonrisa blanca" not in displays
    assert "aliento fresco" not in displays


def test_cross_job_headline_diversity():
    """不同 job_id 的首帧标题不应总是同一句。"""
    headlines = []
    for jid in (9101, 9102, 9103, 9104, 9105):
        plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
        plan["job_id"] = jid
        plan = apply_listing_display_copy(plan)
        s1 = next(s for s in plan["shots"] if s["index"] == 1)
        headlines.append((s1.get("display_copy_es_MX") or s1.get("headline_es") or "").strip())
    assert len(set(headlines)) >= 2, headlines


def test_usage_and_spec_rich_content():
    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    plan["job_id"] = 9201
    plan = apply_listing_display_copy(plan)
    by = {int(s["index"]): s for s in plan["shots"]}
    bullets7 = " ".join(by[7].get("icon_bullets_es") or []).casefold()
    assert "paso" in bullets7 or "extruir" in bullets7 or "cepillar" in bullets7
    hl8 = (by[8].get("display_copy_es_MX") or "").casefold()
    assert "140" in hl8 and "contenido" in hl8
    hl6 = (by[6].get("display_copy_es_MX") or "").casefold()
    assert "detalle del envase" not in hl6


def test_hair_conditioner_no_oral_leak():
    """护发素不得出现 dientes / aliento / cepillar 等牙膏文案。"""
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "job_id": 9901,
        "user_prompt": "UTOG RU hair oil capsule acondicionador 护发素",
        "product_analysis": {
            "category": "hair",
            "application_zone": "hair",
            "product_name_en": "Hair Oil Capsule Conditioner",
            "key_selling_points": ["soft hair", "healthy shine"],
        },
        "shots": [{"index": i, "role": "detail"} for i in range(1, 10)],
    }
    plan = apply_listing_info_matrix(plan, phase="pre")
    plan = apply_listing_display_copy(plan)
    assert plan.get("copy_family") == "hair"
    blob = " ".join(
        " ".join(
            [
                str(s.get("headline_es") or ""),
                str(s.get("subhead_es") or ""),
                " ".join(str(b) for b in (s.get("icon_bullets_es") or [])),
            ]
        )
        for s in plan["shots"]
    ).casefold()
    for bad in ("dientes", "aliento", "cepillar", "cepillado", "boca ", "sonrisa", "probiótico", "pasta"):
        assert bad not in blob, f"oral leak «{bad}» in hair plan: {blob[:200]}"


def test_prompt_pin_on_sparse_frames():
    """图3/5/6/7/8 生图提示必须钉住三层西语（抗截断）。"""
    from generation.services.frame4_flex import finalize_frame4_route
    from generation.services.listing_frame_plan import apply_frame_plan_authority
    from generation.services.prompt_builder import build_shot_generation_prompt
    from generation.services.prompt_compiler import compile_prompt_for_api

    plan = apply_listing_info_matrix(_oral_plan(), phase="pre")
    plan["job_id"] = 9301
    # 模拟错误路由：材质/duty 抢占
    for s in plan["shots"]:
        if int(s["index"]) == 3:
            s["material_composition_only"] = True
            s["layout_subtype"] = "material_composition"
        if int(s["index"]) == 5:
            s["frame5_variant"] = "core_functions"
    plan = apply_selling_point_engine(plan)
    plan = finalize_frame4_route(plan)
    plan = apply_listing_display_copy(plan)
    plan = apply_frame_plan_authority(plan)

    for idx in (3, 5, 6, 7, 8, 9):
        shot = next(s for s in plan["shots"] if s["index"] == idx)
        raw = build_shot_generation_prompt(shot, plan, attach_reference=True)
        compiled, meta = compile_prompt_for_api(raw)
        is_ing = bool(shot.get("ingredient_composition_only")) or (
            shot.get("info_theme_id") or ""
        ) == "verified_ingredient"
        if is_ing:
            assert "【INGREDIENT NO-PRODUCT PIN】" in compiled, f"frame{idx} missing ingredient pin"
            assert compiled.strip().startswith("【INGREDIENT NO-PRODUCT PIN】")
        else:
            assert "【RICH COPY PIN】" in compiled, f"frame{idx} missing pin"
            assert meta.get("rich_pin_preserved") is True
            assert "Headline «" in compiled
            assert "Subhead «" in compiled or "Subhead" in compiled
            assert compiled.strip().startswith("【RICH COPY PIN】")
        s3 = next(s for s in plan["shots"] if s["index"] == 3)
        assert not s3.get("material_composition_only")
