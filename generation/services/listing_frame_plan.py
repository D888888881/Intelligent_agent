"""Frame Plan：单张图唯一职责源（SSOT）。

规划层产出 frame_plan 后，CREATIVE / Registry / Matrix 文案只能服从，不得重定义主题/人物/姿态。
"""

from __future__ import annotations

import re
from typing import Any

from generation.services.listing_info_matrix import THEME_META, apply_listing_info_matrix


def _idx(shot: dict) -> int:
    try:
        return int(shot.get("index") or 0)
    except (TypeError, ValueError):
        return 0


_THEME_HEADLINE_ES: dict[str, str] = {
    "hero_click": "Producto real",
    "core_benefit": "Función principal",
    "correct_use": "Uso correcto",
    "verified_ingredient": "Ingredientes clave",
    "paste_orifice": "Textura real",
    "texture_macro": "Textura real",
    "structure_macro": "Detalle estructural",
    "felt_benefit": "En el uso diario",
    "audience_scene": "En tu rutina",
    "spec_decision": "Especificaciones",
    "usage_steps": "Modo de uso",
    "conversion_close": "Listo para el carrito",
    "operate_hands": "Agarre a dos manos",
    "capacity_load": "Capacidad real",
    "kit_contents": "Lo que recibes",
    "job_result": "Uso sobre el cuerpo",
    "ports_controls": "Pantalla y controles",
}


def _concrete_claim(shot: dict, plan: dict) -> dict[str, Any]:
    """把抽象卖点落成可渲染的具体 claim + 西语。"""
    task = shot.get("marketing_task") if isinstance(shot.get("marketing_task"), dict) else {}
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    theme = (shot.get("info_theme_id") or "").strip()
    idx = _idx(shot)
    # V3.1：优先 display_copy_es_MX（已与内部职责隔离）
    headline = (
        (shot.get("display_copy_es_MX") or "").strip()
        or (shot.get("headline_es") or "").strip()
        or (task.get("headline_es") or "").strip()
    )
    from generation.services.listing_display_copy import (
        _fallback_for_family,
        extract_net_content_label,
        is_meta_headline,
        resolve_copy_family,
    )
    from generation.services.listing_llm_display_copy import is_universal_filler

    if headline and (is_meta_headline(headline) or is_universal_filler(headline)):
        headline = ""
    # 白底合规图：永远无营销标题
    if idx == 2 or theme == "product_truth" or (shot.get("role") or "") == "white_bg_catalog":
        return {
            "claim": "white catalog identity only",
            "claim_id": (shot.get("selling_point_id") or task.get("point_id") or "").strip(),
            "headline_es": "",
            "evidence_source": "packshot",
            "allow_medical_claim": False,
            "allow_quantified_result": False,
        }
    feature = (task.get("feature_zh") or task.get("point_name_zh") or "").strip()
    usps = analysis.get("key_selling_points") or []
    primary = ""
    if isinstance(usps, list) and usps:
        primary = str(usps[0]).strip()
    claim = feature or primary or (task.get("benefit_zh") or "").strip()
    family = resolve_copy_family(analysis, plan.get("user_prompt") or "")
    if not headline:
        # 无卖点引擎标题时：用包装可见卖点或类目兜底（禁止 Beneficio real）
        if theme == "usage_steps":
            headline = "Modo de uso"
        elif theme == "spec_decision":
            headline = extract_net_content_label(
                analysis, plan.get("user_prompt") or "", family=family
            )
        elif primary and theme in ("hero_click", "core_benefit", "felt_benefit"):
            if re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü]", primary):
                headline = primary[:56]
            else:
                from generation.services.listing_display_copy import _usp_to_display_es

                headline = (_usp_to_display_es(primary) or _fallback_for_family(family, theme))[:56]
        else:
            headline = _fallback_for_family(family, theme) or _THEME_HEADLINE_ES.get(
                theme, "Producto real"
            )
    if is_universal_filler(headline) or is_meta_headline(headline):
        headline = _fallback_for_family(family, theme) or _THEME_HEADLINE_ES.get(theme, "Producto real")
    if not claim:
        claim = primary or headline or theme.replace("_", " ")
    evidence = "package_or_seller"
    if analysis.get("ingredients_en") or analysis.get("label_text_exact"):
        evidence = "visible_package_label"
    return {
        "claim": claim[:120],
        "claim_id": (shot.get("selling_point_id") or task.get("point_id") or "").strip(),
        "headline_es": headline[:56],
        "evidence_source": evidence,
        "allow_medical_claim": False,
        "allow_quantified_result": False,
    }


def build_frame_plans(plan: dict) -> dict:
    """为每镜写入 shot['frame_plan'] 与 plan['listing_frame_plans']。"""
    if not isinstance(plan, dict):
        return plan
    tpl = (plan.get("plan_template") or "").strip()
    if tpl not in ("tk_mx_ecommerce_9", "tk_br_ecommerce_9"):
        return plan

    if not isinstance(plan.get("listing_info_matrix"), dict):
        plan = apply_listing_info_matrix(plan, phase="pre")

    frames: list[dict[str, Any]] = []
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        idx = _idx(shot)
        if not idx:
            continue
        theme = (shot.get("info_theme_id") or "").strip() or f"theme_{idx}"
        meta = THEME_META.get(theme) or {}
        claim = _concrete_claim(shot, plan)
        human = (shot.get("human_budget") or "none").strip().lower()
        # 图1 硬闸：永远产品主导、无人
        if idx == 1:
            human = "none"
            theme = "hero_click"
            shot["info_theme_id"] = theme
            shot["human_budget"] = "none"
            shot["human_cast_mode"] = "none"
            shot["human_cast_mandatory"] = False
            shot.pop("human_cast_mandatory_en", None)
        is_white = idx == 2 or theme == "product_truth" or (shot.get("role") or "") == "white_bg_catalog"
        sub = "" if is_white else (shot.get("subhead_es") or "").strip()
        bullets = [] if is_white else list(shot.get("icon_bullets_es") or [])[:3]
        hl = "" if is_white else (claim["headline_es"] or "")
        fp = {
            "frame_index": idx,
            "role": (shot.get("role") or shot.get("frame_registry_role") or "").strip(),
            "info_theme_id": theme,
            "info_theme_zh": shot.get("info_theme_zh") or meta.get("zh") or theme,
            "marketing_goal": (shot.get("marketing_job_zh") or meta.get("zh") or "").strip(),
            "buyer_question": (shot.get("consumer_question") or "").strip()[:160],
            "selling_point": claim["claim"],
            "claim_id": claim["claim_id"],
            "evidence_source": claim["evidence_source"],
            "headline_es": hl,
            "subhead_es": sub[:110],
            "icon_bullets_es": [str(b)[:42] for b in bullets if str(b).strip()],
            "proof_method": shot.get("proof_method") or meta.get("proof") or theme,
            "human_budget": human,
            "product_pose_theme": (shot.get("product_pose_theme") or "").strip(),
            "language": "es-MX",
            "forbidden": _forbidden_for(theme, idx, plan),
            "authority": "frame_plan_v1",
        }
        if is_white:
            for key in (
                "headline_es",
                "subhead_es",
                "display_copy_es_MX",
                "assigned_primary_message_es",
                "key_message_es",
                "prompt_es",
                "on_image_text_required_en",
                "on_image_text_non_negotiable_en",
                "usp_message_lock",
                "rich_copy_pin_en",
            ):
                shot[key] = ""
            shot["icon_bullets_es"] = []
            shot["display_bullets_es_MX"] = []
        shot["frame_plan"] = fp
        shot["frame_plan_lock_en"] = frame_plan_lock_en(fp, shot)
        # 回写 headline，避免详情图留白（白底除外）
        if fp.get("headline_es") and not is_white:
            shot["headline_es"] = fp["headline_es"]
            if isinstance(shot.get("marketing_task"), dict) and not (shot["marketing_task"].get("headline_es") or "").strip():
                shot["marketing_task"]["headline_es"] = fp["headline_es"]
        # 权威覆盖：清掉会重定义职责的 CVD 冲突句
        if human in ("none", "hands") or idx == 1:
            cvd = (shot.get("creative_visual_director_en") or "").strip()
            if cvd and _cvd_conflicts_human(cvd, human, idx):
                shot["creative_visual_director_en"] = (
                    f"CREATIVE VISUAL DIRECTOR — Obey FRAME PLAN only. "
                    f"Theme={theme}; human_budget={human}; pose={fp['product_pose_theme']}. "
                    "Do NOT introduce lifestyle portraits or competing missions."
                )
        frames.append(fp)

    plan["listing_frame_plans"] = frames
    plan["listing_frame_plan_authority_en"] = (
        "FRAME PLAN AUTHORITY — Each frame's theme, claim, human_budget, pose, and headline "
        "come ONLY from shot.frame_plan. CREATIVE / Registry / Matrix prose must not redefine the mission. "
        "If modules conflict, obey FRAME PLAN."
    )
    return plan


def _forbidden_for(theme: str, idx: int, plan: dict) -> list[str]:
    bans = [
        "unverified_ingredients",
        "unverified_medical_claims",
        "fabric_or_footwear_details",
        "leather_suede_straps_zippers_soles",
        "cross_sku_prompt_reuse",
    ]
    if idx == 1:
        bans.extend(
            [
                "full_model_portrait",
                "brushing_lifestyle_hero",
                "bathroom_model_hero",
                "product_under_40_percent",
            ]
        )
    if theme in ("paste_orifice", "texture_macro", "structure_macro", "verified_ingredient"):
        bans.extend(["smiling_portrait", "lifestyle_bathroom", "before_after"])
    if theme in ("correct_use", "usage_steps"):
        bans.extend(["before_after_teeth", "glowing_teeth_vfx", "standalone_smiling_portrait"])
    if theme == "audience_scene":
        bans.append("duplicate_felt_benefit_smile")
    analysis = plan.get("product_analysis") or {}
    cat = str(analysis.get("category") or "").lower()
    if "tooth" in cat or "oral" in cat or "牙膏" in str(plan.get("user_prompt") or ""):
        bans.extend(["lingerie", "bustier", "push_up", "footwear_sole", "handbag_leather"])
    return bans


def _cvd_conflicts_human(cvd: str, human: str, idx: int) -> bool:
    low = cvd.lower()
    if idx == 1 or human == "none":
        return any(k in low for k in ("model", "waist-up", "lifestyle", "portrait", "brush", "smile", "person"))
    if human == "hands":
        return any(k in low for k in ("waist-up", "full-body", "portrait", "face visible"))
    return False


def frame_plan_lock_en(fp: dict, shot: dict | None = None) -> str:
    forb = ", ".join(fp.get("forbidden") or [])
    claim = fp.get("selling_point") or "verified product benefit"
    hl = fp.get("headline_es") or ""
    shot = shot if isinstance(shot, dict) else {}
    idx = int(fp.get("frame_index") or 0)
    theme = (fp.get("info_theme_id") or "").strip()
    sub = (shot.get("subhead_es") or fp.get("subhead_es") or "").strip()
    bullets = shot.get("icon_bullets_es") or fp.get("icon_bullets_es") or []
    if isinstance(bullets, str):
        bullets = [s.strip() for s in bullets.split("|") if s.strip()]
    bullets = [str(b).strip() for b in bullets if str(b).strip()][:3]
    # Prefer live display_copy over stale frame_plan headline
    live_hl = (shot.get("display_copy_es_MX") or shot.get("headline_es") or hl or "").strip()
    live_sub = (shot.get("subhead_es") or sub or "").strip()
    live_bullets = list(shot.get("icon_bullets_es") or bullets or [])[:3]
    if idx == 2 or theme == "product_truth" or (shot.get("role") or "") == "white_bg_catalog":
        hl_bit = (
            " WHITE CATALOG — ZERO marketing text: no headline, no subhead, no icons, no stickers. "
            "Only the sellable unit on pure white. FORBIDDEN: Beneficio real or any filler copy."
        )
        claim = "white catalog identity only"
    elif live_hl and (live_sub or live_bullets):
        proof = " · ".join(str(b) for b in live_bullets if str(b).strip())
        hl_bit = (
            f" On-image MUST render ALL three Spanish layers: "
            f"Headline «{live_hl[:56]}»; Subhead «{live_sub[:110]}»; Proof chips: {proof}."
        )
    elif live_hl:
        hl_bit = (
            f" On-image headline MUST render: «{live_hl[:56]}» with a concrete supporting sentence "
            "and 3 non-repeating proof chips grounded in product facts."
        )
    else:
        hl_bit = (
            " Write Spanish México copy ONLY from verified product facts for this theme; "
            "FORBIDDEN: Beneficio real / Dato concreto / Resultado del uso / universal fillers."
        )
    return (
        f"FRAME PLAN (SOLE AUTHORITY) — Index {fp.get('frame_index')} "
        f"theme=`{fp.get('info_theme_id')}` ({fp.get('info_theme_zh')}). "
        f"Goal: {fp.get('marketing_goal')}. "
        f"VERIFIED SELLING POINT (concrete): «{claim}» "
        f"(evidence={fp.get('evidence_source')}; no medical/quantified invention). "
        f"Proof method: {fp.get('proof_method')}. "
        f"Human budget: {fp.get('human_budget')}. Pose: {fp.get('product_pose_theme')}. "
        f"{hl_bit} "
        f"FORBIDDEN: {forb}."
    )


def apply_frame_plan_authority(plan: dict, *, job=None) -> dict:
    """准备链末尾：重建 SSOT，并做跨类目污染清洗。"""
    plan = isolate_listing_plan_sku(plan, job=job)
    plan = apply_listing_info_matrix(plan, job=job, phase="post")
    from generation.services.listing_display_copy import apply_listing_display_copy

    plan = apply_listing_display_copy(plan, job=job)
    plan = build_frame_plans(plan)
    return plan


def isolate_listing_plan_sku(plan: dict, *, job=None) -> dict:
    """任务级隔离：清掉明显跨类目/内衣时尚残留，避免污染当前 SKU。"""
    if not isinstance(plan, dict):
        return plan
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user = (plan.get("user_prompt") or "")[:2000]
    if job is not None and not user:
        user = (getattr(job, "prompt", None) or "")[:2000]
    blob = f"{user} {analysis.get('category') or ''} {analysis.get('product_name_en') or ''}".lower()
    packaged = any(
        k in blob
        for k in ("toothpaste", "oral", "cream", "serum", "shampoo", "牙膏", "护肤", "美妆", "口红")
    )
    fashion_pollution = (
        "push up",
        "sin varillas",
        "bustier",
        "lingerie",
        "champag",
        "jet black 2-piece",
        "encaje floral",
        "bralette",
        "underwire",
        "paris boutique",
        "cup shape",
    )
    cleared = 0
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        for key in (
            "creative_direction_en",
            "composition_zh",
            "scene_zh",
            "fashion_model_pose_lock_en",
            "material_subject_lock_en",
            "on_image_text_layout_en",
        ):
            val = str(shot.get(key) or "").lower()
            if packaged and any(p in val for p in fashion_pollution):
                shot.pop(key, None)
                cleared += 1
        # DNA/创意里混入鞋包五金词且当前是包装消费品 → 标污染
        for key in ("creative_visual_director_en", "placement_lock", "product_pose_lock_en"):
            val = str(shot.get(key) or "").lower()
            if packaged and any(
                w in val for w in ("bustier", "lingerie", "strapless", "underwire", "lace bra")
            ):
                shot[key] = ""
                cleared += 1
    if cleared:
        plan["sku_isolation_cleared"] = cleared
        plan["sku_isolation_en"] = (
            f"SKU ISOLATION — Cleared {cleared} cross-category residual fields from prior fashion/lingerie tasks. "
            "Use ONLY current product DNA and references."
        )
    # DNA：类目/品名变化则强制重建
    dna = plan.get("product_dna") if isinstance(plan.get("product_dna"), dict) else {}
    dna_cat = str(dna.get("category_en") or dna.get("product_noun_en") or "").lower()
    cur_cat = str(analysis.get("category") or analysis.get("product_name_en") or "").lower()
    if dna and cur_cat and dna_cat and not any(t in dna_cat for t in cur_cat.split()[:2] if len(t) > 3):
        if packaged and any(k in dna_cat for k in ("bra", "lingerie", "dress", "bag", "shoe")):
            plan.pop("product_dna", None)
            plan.pop("product_dna_fingerprint_en", None)
            plan["sku_isolation_dna_reset"] = True
    return plan
