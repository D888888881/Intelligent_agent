"""用大模型从真实卖点生成逐帧西语可见文案（禁止万能模板句）。

模板池只作 LLM 失败时的兜底；成功时 headline/subhead/bullets 必须来自商品证据。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)

_UNIVERSAL_BANNED = frozenset(
    {
        "beneficio real",
        "dato concreto",
        "resultado del uso",
        "beneficio concreto",
        "calidad visible",
        "elige con claridad",
        "beneficio principal",
        "efecto que buscas",
        "resultado cotidiano",
        "cuidado que se siente",
        "uso cotidiano",
        "se nota al usarlo",
        "cuidado real",
        "resultado suave",
        "día a día",
        "uso diario",
        "fácil de usar",
        "seguro de usar",
        "mejora tu bienestar",
        "cuida tu cuerpo",
        "acabado del tubo",
        "contenido neto",
        "tapa firme",
        "texto legible",
        "manejo práctico",
        "detalle estructural",
        "elige tu color",
        "listo para el carrito",
        "para tu rutina",
        "en tu rutina",
        "diseño resistente",
        "fácil de sostener",
        "tu aliado para el cuidado diario",
        "cuida tu cuerpo en cualquier momento",
        "postura correcta",
        "contacto visible",
        "sin exagerar",
    }
)

# 指令口吻副句（像给模型的要求，不是给消费者的文案）
_INSTRUCTIONAL_SUB_RE = re.compile(
    r"^(demuestra|muestra|revisa|confirma|acercamiento|sigue|asegúrate|haz ver|"
    r"show how|demonstrate|display how)\b",
    re.I,
)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().casefold())


def is_universal_filler(text: str) -> bool:
    n = _norm(text)
    if not n:
        return True
    if n in _UNIVERSAL_BANNED:
        return True
    if _INSTRUCTIONAL_SUB_RE.search((text or "").strip()):
        return True
    if re.fullmatch(r"(beneficio|dato|resultado|cuidado|calidad|uso)\s+\w+", n) and len(n) < 28:
        if not re.search(r"agarre|pantalla|masaje|anillo|especific|modo de uso|probi|blanque", n):
            return True
    return False


def _evidence_blob(analysis: dict, user_prompt: str) -> dict[str, Any]:
    return {
        "user_prompt": (user_prompt or "")[:2000],
        "product_name_en": analysis.get("product_name_en") or "",
        "product_name_es": analysis.get("product_name_es") or "",
        "product_name_zh": analysis.get("product_name_zh") or "",
        "category": analysis.get("category") or "",
        "product_category_route": analysis.get("product_category_route") or "",
        "application_zone": analysis.get("application_zone") or "",
        "primary_function": analysis.get("primary_function") or "",
        "key_selling_points": (analysis.get("key_selling_points") or [])[:12],
        "key_selling_points_es": (analysis.get("key_selling_points_es") or [])[:12],
        "spanish_headlines": (analysis.get("spanish_headlines") or [])[:12],
        "pain_points": (analysis.get("pain_points") or [])[:8],
        "purchase_objections": (analysis.get("purchase_objections") or [])[:8],
        "visual_identity": (analysis.get("visual_identity") or "")[:800],
        "identity_lock_en": (analysis.get("identity_lock_en") or "")[:800],
        "label_text_exact": (analysis.get("label_text_exact") or "")[:400],
        "correct_usage_steps_en": (analysis.get("correct_usage_steps_en") or [])[:5],
        "dimensions": analysis.get("dimensions") or "",
        "weight": analysis.get("weight") or "",
        "power_source": analysis.get("power_source") or analysis.get("battery") or "",
    }


def _frame_specs(plan: dict) -> list[dict[str, Any]]:
    specs = []
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx < 1:
            continue
        theme = (shot.get("info_theme_id") or "").strip()
        role = (shot.get("role") or shot.get("marketing_pillar") or "").strip()
        specs.append(
            {
                "index": idx,
                "info_theme_id": theme,
                "role": role,
                "buyer_question": (shot.get("buyer_question") or "")[:120],
            }
        )
    specs.sort(key=lambda x: x["index"])
    return specs


def _sanitize_frame_copy(item: dict[str, Any], *, family: str, idx: int) -> dict[str, Any] | None:
    if idx == 2:
        return {"index": 2, "headline_es": "", "subhead_es": "", "icon_bullets_es": []}
    hl = str(item.get("headline_es") or "").strip()[:56]
    sub = str(item.get("subhead_es") or "").strip()[:110]
    bullets = [str(b).strip()[:42] for b in (item.get("icon_bullets_es") or []) if str(b).strip()]
    bullets = bullets[:3]
    if not hl or is_universal_filler(hl):
        return None
    if family == "tools" and re.search(r"\b(tubo|contenido\s*neto|tapa|pasta|empaque)\b", hl, re.I):
        return None
    if is_universal_filler(sub):
        sub = ""
    clean_bullets: list[str] = []
    hl_tokens = set(re.findall(r"[a-záéíóúñü]{4,}", _norm(hl)))
    for b in bullets:
        if is_universal_filler(b):
            continue
        b_tokens = set(re.findall(r"[a-záéíóúñü]{4,}", _norm(b)))
        # 禁止要点几乎复读标题
        if hl_tokens and len(hl_tokens & b_tokens) >= max(1, len(hl_tokens) - 0):
            if len(b_tokens) <= len(hl_tokens) + 1:
                continue
        clean_bullets.append(b)
    if len(clean_bullets) < 2:
        return None
    if not sub or len(sub) < 20:
        return None
    # 副句不得只是标题复读
    if _norm(sub).startswith(_norm(hl)) and len(sub) < len(hl) + 18:
        return None
    return {
        "index": idx,
        "headline_es": hl,
        "subhead_es": sub,
        "icon_bullets_es": clean_bullets[:3],
        "source": "llm_usp",
    }


def generate_llm_frame_display_copy(plan: dict, *, family: str = "generic") -> dict[int, dict[str, Any]]:
    """返回 {index: {headline_es, subhead_es, icon_bullets_es}}；失败返回 {}。"""
    from chat.services.openai_client import get_openai_client, is_chat_configured

    if not is_chat_configured():
        return {}
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user_prompt = (plan.get("user_prompt") or "")[:2000]
    frames = _frame_specs(plan)
    if not frames:
        return {}

    evidence = _evidence_blob(analysis, user_prompt)
    system = (
        "You are a TikTok Shop Mexico listing copywriter. "
        "Write Spanish (Mexico) ON-IMAGE copy from REAL product evidence only. "
        "Output ONE JSON object: {\"frames\":[...]} with one object per input frame index. "
        "Each frame object fields: index (int), headline_es (max 6 words), "
        "subhead_es (one concrete sentence 12-22 words), icon_bullets_es (exactly 3 short labels, 2-4 words each). "
        "RULES:\n"
        "1) Index 2 (white catalog / product_truth): headline_es='', subhead_es='', icon_bullets_es=[].\n"
        "2) FORBIDDEN universal filler (never use): Beneficio real, Dato concreto, Resultado del uso, "
        "Beneficio concreto, Calidad visible, Elige con claridad, Uso cotidiano, Se nota al usarlo, "
        "Cuidado real, Resultado suave, Día a día, Fácil de usar, Seguro de usar, Mejora tu bienestar, "
        "Cuida tu cuerpo, Acabado del tubo, Contenido neto (unless verified net weight for packaged goods).\n"
        "3) Every headline must name a SPECIFIC product fact (structure, grip, screen, mode, color option, "
        "body contact, controls, kit, verified size/power). No abstract 'benefit/quality/result' words alone.\n"
        "4) Bullets must NOT repeat the headline wording; each bullet adds a different concrete detail.\n"
        "5) Subhead is CONSUMER-facing benefit copy — NEVER instructional ('Demuestra cómo…', 'Muestra el…', "
        "'Revisa…', 'Acercamiento a…'). Write what the buyer gains or sees.\n"
        "6) Across frames: no duplicate headlines; no duplicate bullet sets.\n"
        "7) For tools/massagers/electronics: NEVER write tube/cap/print/net-content packaging copy.\n"
        "8) Do not invent medical claims, mode counts, or specs not in evidence. If unknown, write structural facts only.\n"
        "9) Ground EVERY line in key_selling_points / spanish_headlines / visual_identity / primary_function. "
        "Translate Chinese USPs into specific Spanish facts (e.g. 双握孔好握→Agarre firme a dos manos).\n"
        "10) Avoid theme labels as headlines when a concrete USP exists (prefer facts over 'Manejo práctico' / "
        "'Detalle estructural' / 'Beneficio real')."
    )
    user = json.dumps(
        {
            "copy_family": family,
            "evidence": evidence,
            "frames": frames,
        },
        ensure_ascii=False,
    )[:12000]

    try:
        client = get_openai_client()
        model = getattr(settings, "OPENAI_CHAT_MODEL", None) or "gpt-4o-mini"
        kwargs = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
        }
        # 部分模型（o1/新推理模型）不接受自定义 temperature
        try:
            resp = client.chat.completions.create(**kwargs, temperature=0.4)
        except Exception as temp_exc:
            if "temperature" in str(temp_exc).lower():
                resp = client.chat.completions.create(**kwargs)
            else:
                raise

        raw = resp.choices[0].message.content or "{}"
        data = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        logger.warning("llm display copy failed: %s", exc)
        return {}

    items = data.get("frames") if isinstance(data, dict) else None
    if not isinstance(items, list):
        items = data.get("shot_briefs") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return {}

    out: dict[int, dict[str, Any]] = {}
    used_hl: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            idx = int(item.get("index") or 0)
        except (TypeError, ValueError):
            continue
        cleaned = _sanitize_frame_copy(item, family=family, idx=idx)
        if not cleaned:
            continue
        hn = _norm(cleaned["headline_es"])
        if idx != 2 and hn and hn in used_hl:
            continue
        if hn:
            used_hl.add(hn)
        out[idx] = cleaned
    # 白底强制空
    out[2] = {"index": 2, "headline_es": "", "subhead_es": "", "icon_bullets_es": [], "source": "llm_usp"}
    return out


def _usp_grounded_fallback_frames(plan: dict, *, family: str) -> dict[int, dict[str, Any]]:
    """LLM 失败时：用真实卖点/西语标题拼逐帧文案，仍禁止万能句。"""
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    from generation.services.listing_display_copy import _usp_to_display_es

    raw_usps: list[str] = []
    for src in (
        analysis.get("key_selling_points_es") or [],
        analysis.get("spanish_headlines") or [],
        analysis.get("key_selling_points") or [],
    ):
        for item in src:
            t = str(item or "").strip()
            if not t:
                continue
            es = _usp_to_display_es(t) if re.search(r"[\u4e00-\u9fff]", t) else t
            if not es:
                es = _usp_to_display_es(t)
            if es and not is_universal_filler(es) and es not in raw_usps:
                raw_usps.append(es[:56])
            if len(raw_usps) >= 8:
                break
        if len(raw_usps) >= 8:
            break

    if family == "tools" and not raw_usps:
        raw_usps = [
            "Agarre a dos manos",
            "Pantalla y botones",
            "Doble anillo",
            "Uso sobre el cuerpo",
            "Diseño portátil",
        ]

    theme_prefer = {
        1: 0,
        3: 1,
        4: 0,
        5: 2,
        6: 3,
        7: 4,
        8: 0,
        9: 4,
    }
    out: dict[int, dict[str, Any]] = {
        2: {"index": 2, "headline_es": "", "subhead_es": "", "icon_bullets_es": [], "source": "usp_fallback"},
    }
    used: set[str] = set()
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx in (0, 2):
            continue
        prefer = theme_prefer.get(idx, 0)
        hl = ""
        for offset in range(len(raw_usps) or 1):
            if not raw_usps:
                break
            cand = raw_usps[(prefer + offset) % len(raw_usps)]
            if _norm(cand) not in used and not is_universal_filler(cand):
                hl = cand
                break
        if not hl:
            continue
        used.add(_norm(hl))
        others = [u for u in raw_usps if _norm(u) != _norm(hl)][:3]
        while len(others) < 3:
            filler = ["Cuerpo compacto", "Control cercano", "SKU real", "Uso en casa"]
            for f in filler:
                if _norm(f) not in {_norm(hl), *(_norm(o) for o in others)} and not is_universal_filler(f):
                    others.append(f)
                    break
            else:
                break
        theme = (shot.get("info_theme_id") or "").strip()
        tools_subs = {
            "hero_click": "Estructura de doble anillo portátil que se reconoce al sujetarlo con ambas manos.",
            "core_benefit": "Panel y botones a la vista para cambiar de modo sin adivinar.",
            "operate_hands": "Sujeción estable a dos manos para acercar el anillo al tejido con control.",
            "structure_macro": "Anillo doble, uniones y textura de agarre tal como en el SKU real.",
            "job_result": "Contacto directo sobre el cuerpo en una escena de uso, no solo sostenido a cámara.",
            "audience_scene": "Encaja en el cuidado personal en casa, sin promesas médicas inventadas.",
            "spec_decision": "Medidas, alimentación y contenido de caja solo con datos verificables.",
            "conversion_close": "Negro o morado: elige el color real disponible para una sola unidad.",
            "kit_contents": "Una unidad de venta; los colores son opciones, no un set de dos.",
        }
        if family == "tools" and theme in tools_subs:
            sub = tools_subs[theme]
        else:
            sub = f"Detalle concreto del SKU: {hl.lower()}, sin frases vacías ni promesas inventadas."[:110]
        cleaned = _sanitize_frame_copy(
            {"index": idx, "headline_es": hl, "subhead_es": sub, "icon_bullets_es": others[:3]},
            family=family,
            idx=idx,
        )
        if cleaned:
            cleaned["source"] = "usp_fallback"
            out[idx] = cleaned
    return out


def apply_llm_display_copy_to_plan(plan: dict, *, family: str) -> dict:
    """写入 plan['llm_display_copy']；不直接改 shots（由 display_copy 层选用）。"""
    frames = generate_llm_frame_display_copy(plan, family=family)
    source = "llm_usp"
    ok = bool(frames) and any(int(i) != 2 and (v.get("headline_es") or "") for i, v in frames.items())
    if not ok:
        frames = _usp_grounded_fallback_frames(plan, family=family)
        source = "usp_fallback"
        ok = bool(frames) and any(int(i) != 2 and (v.get("headline_es") or "") for i, v in frames.items())
    plan["llm_display_copy"] = {
        "version": "llm_display_v2",
        "family": family,
        "source": source,
        "frames": {str(k): v for k, v in frames.items()},
        "ok": ok,
    }
    return plan
