"""生图前 Prompt 完整性与冲突清洗（P0）。

不重写整套提示词架构，只在最终字符串上做确定性清洗：
- 未替换中文占位 / 中文功能句混入英文主 prompt
- 白底镜与「禁止 upright / NEVER copy reference angle」冲突
- MATERIAL COMPOSITION 段重复
- Hero 文案密度过高时压缩措辞
"""

from __future__ import annotations

import re
from typing import Any

# 已知会漏进英文 prompt 的中文占位（功能档案 generic 默认值等）
_CN_PLACEHOLDER_PATTERNS = [
    re.compile(r"完成包装或外形所对应的用途"),
    re.compile(r"按看得见的结构使用"),
    re.compile(r"以实拍为准"),
    re.compile(r"上传的商品"),
    re.compile(r"完整外观、看得见的细节"),
    re.compile(r"待确认"),
]

# 较长中文片段（≥4 汉字连续）——英文主 prompt 里通常是泄漏
_CN_RUN = re.compile(r"[\u4e00-\u9fff]{4,}")

_ANGLE_BAN_FOR_WHITE = re.compile(
    r"(?:NEVER copy reference angle[^.]{0,160}\.?|"
    r"FORBIDDEN[^.]{0,40}(?:upright|front-facing|straight[- ]on)[^.]{0,120}\.?|"
    r"must change (?:the )?angle[^.]{0,80}\.?|"
    r"do not (?:copy|reuse) (?:the )?reference (?:angle|orientation)[^.]{0,80}\.?)",
    re.I,
)

_MATERIAL_BLOCK = re.compile(
    r"(MATERIAL COMPOSITION FRAME\s*—\s*.+?)(?=(?:\n\n|\s{2,}MATERIAL COMPOSITION FRAME\s*—|\Z))",
    re.I | re.S,
)

_HERO_DENSE_COPY = re.compile(
    r"bold headline,\s*a two-line introduction,\s*and three short proof lines[^.]*\.?",
    re.I,
)
_HERO_DENSE_COPY2 = re.compile(
    r"headline,\s*a two-line introduction,\s*and three proof lines[^.]*\.?",
    re.I,
)
_HERO_DENSE_COPY3 = re.compile(
    r"two-line introduction[^,]{0,40}three (?:short )?proof lines[^.]*\.?",
    re.I,
)

_HERO_COMPACT = (
    "INFO PANEL — compact copy only: one bold headline (3–7 words), one short supporting line, "
    "and 2–3 short proof tags about the SAME verified benefit; keep text ~20–25% of the frame."
)


def _is_white_catalog(shot: dict, plan: dict) -> bool:
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    role = (shot.get("role") or "").strip()
    return role == "white_bg_catalog" or idx == 2


def _is_hero(shot: dict) -> bool:
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    return idx == 1 or (shot.get("role") or "").strip() == "hero_hook"


def _is_material_frame(shot: dict) -> bool:
    if shot.get("material_composition_only") or shot.get("ingredient_composition_only"):
        return True
    for key in ("frame3_variant", "frame5_variant", "layout_subtype"):
        if (shot.get(key) or "").strip() in ("material_composition", "product_detail_macro"):
            return True
    return False


def _strip_cn_placeholders(text: str, warnings: list[str]) -> str:
    out = text
    for pat in _CN_PLACEHOLDER_PATTERNS:
        if pat.search(out):
            warnings.append(f"removed_cn_placeholder:{pat.pattern}")
            out = pat.sub("the verified product purpose from Product DNA", out)
    # 其余长中文跑段：删除（避免画进图里），保留短专有名词风险较小的不处理
    def _drop_cn(m: re.Match) -> str:
        frag = m.group(0)
        warnings.append(f"removed_cn_run:{frag[:24]}")
        return " "
    out = _CN_RUN.sub(_drop_cn, out)
    return re.sub(r"\s{2,}", " ", out).strip()


def _fix_white_catalog_angle_conflict(text: str, warnings: list[str]) -> str:
    new_text, n = _ANGLE_BAN_FOR_WHITE.subn("", text)
    if n:
        warnings.append(f"white_catalog_removed_angle_ban:{n}")
        new_text = re.sub(r"\s{2,}", " ", new_text).strip()
        if "INDEX 2 POSE LOCK" not in new_text and "UPRIGHT" not in new_text.upper():
            new_text += (
                " INDEX 2 POSE LOCK — Upright compliance catalog ONLY: vertical standing packshot "
                "on white, front label to camera; this frame MAY match a clear reference orientation."
            )
    return new_text


def _dedupe_material_blocks(text: str, warnings: list[str]) -> str:
    matches = list(_MATERIAL_BLOCK.finditer(text))
    if len(matches) < 2:
        # 也处理无换行的重复标题
        parts = re.split(r"(?=MATERIAL COMPOSITION FRAME\s*—)", text, flags=re.I)
        material_parts = [p for p in parts if re.match(r"MATERIAL COMPOSITION FRAME\s*—", p or "", re.I)]
        if len(material_parts) >= 2:
            warnings.append(f"deduped_material_blocks:{len(material_parts)}")
            kept = material_parts[0]
            rest = "".join(p for p in parts if not re.match(r"MATERIAL COMPOSITION FRAME\s*—", p or "", re.I))
            return f"{kept} {rest}".strip()
        return text
    warnings.append(f"deduped_material_blocks:{len(matches)}")
    keep = matches[0].group(1).strip()
    # 删掉后续重复块
    out = text
    for m in matches[1:]:
        out = out.replace(m.group(0), " ", 1)
    if keep not in out:
        out = f"{keep} {out}"
    return re.sub(r"\s{2,}", " ", out).strip()


_HERO_PERSON_LEAK = re.compile(
    r"(?:MODEL GENDER[^.]*\.|"
    r"HUMAN CAST[^.]*\.|"
    r"MANDATORY HUMAN[^.]*\.|"
    r"If human present[^.]*\.|"
    r"waist-up lifestyle[^.]*\.|"
    r"brushing teeth[^.]*\.|"
    r"female model[^.]*\.|"
    r"light lifestyle DOF[^.]*\.)",
    re.I,
)

_FASHION_POLLUTION = re.compile(
    r"(?:PUSH UP SIN VARILLAS|Encaje Floral|Bustier|CREAMY CHAMPAGNE|"
    r"DRAMATIC JET BLACK|lingerie|bralette|underwire|Paris boutique|"
    r"structured floral lace|2-PIECE SET|sin costuras)[^.]*\.?",
    re.I,
)

_FOOTWEAR_PACKAGED_LEAK = re.compile(
    r"(?:\bstraps\b|\bscrews\b|\bsoles\b|\bzippers\b|\bleather\b|\bsuede\b|"
    r"footwear hardware|shoe bag material)[^.]*\.?",
    re.I,
)


def _enforce_product_only_hero(text: str, shot: dict, warnings: list[str]) -> str:
    budget = (shot.get("human_budget") or shot.get("human_cast_mode") or "none").strip().lower()
    if budget not in ("none", "", "product"):
        # 仅当明确允许人物时保留
        if budget in ("full", "partial", "hands", "face"):
            return text
    out, n = _HERO_PERSON_LEAK.subn(" ", text)
    if n:
        warnings.append(f"hero_stripped_person_leak:{n}")
    pin = (
        " HERO PRODUCT AUTHORITY — Index 1 is PRODUCT-DOMINANT scroll-stopper (SKU 55–70%). "
        "NO models, NO brushing lifestyle, NO bathroom portrait. "
        "One verified Spanish claim panel only."
    )
    if "HERO PRODUCT AUTHORITY" not in out:
        out = f"{out} {pin}".strip()
    return re.sub(r"\s{2,}", " ", out).strip()


def _enforce_frame_plan_authority(text: str, shot: dict, plan: dict, warnings: list[str]) -> str:
    fp = shot.get("frame_plan") if isinstance(shot.get("frame_plan"), dict) else None
    if not fp:
        return text
    out = text
    human = (fp.get("human_budget") or "none").strip().lower()
    theme = (fp.get("info_theme_id") or "").strip()
    if human in ("none", "hands") or int(fp.get("frame_index") or 0) == 1:
        # 去掉与预算冲突的半身生活化
        if re.search(r"waist-up lifestyle|full-body|smiling portrait|face visible", out, re.I):
            warnings.append("frame_plan_stripped_lifestyle_vs_budget")
            out = re.sub(
                r"(?:waist-up lifestyle[^.]*\.|full-body[^.]*\.|smiling portrait[^.]*\.)",
                " ",
                out,
                flags=re.I,
            )
    if theme in ("paste_orifice", "texture_macro", "structure_macro", "verified_ingredient"):
        if re.search(r"bathroom lifestyle|smiling model|handholding product casually", out, re.I):
            warnings.append("frame_plan_stripped_smile_on_macro")
            out = re.sub(
                r"(?:bathroom lifestyle[^.]*\.|smiling model[^.]*\.|handholding product casually[^.]*\.)",
                " ",
                out,
                flags=re.I,
            )
    # 多职责冲突：有 FRAME PLAN 时压缩重复 SEMANTIC/V2/INFO MATRIX 长段（保留 Plan）
    if out.count("SEMANTIC DIVERSITY CONTROL") > 1:
        warnings.append("deduped_semantic_diversity")
        first = True

        def _keep_one(m: re.Match) -> str:
            nonlocal first
            if first:
                first = False
                return m.group(0)
            return " "

        out = re.sub(r"SEMANTIC DIVERSITY CONTROL[^.]*\.", _keep_one, out)
    if "FRAME PLAN (SOLE AUTHORITY)" in out and "INFO MATRIX —" in out:
        warnings.append("stripped_info_matrix_under_frame_plan")
        out = re.sub(r"INFO MATRIX —[^\n]*", " ", out)
    return re.sub(r"\s{2,}", " ", out).strip()


def _strip_cross_category_fashion(text: str, plan: dict, warnings: list[str]) -> str:
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    blob = f"{plan.get('user_prompt') or ''} {analysis.get('category') or ''} {analysis.get('product_name_en') or ''}".lower()
    packaged = any(
        k in blob for k in ("toothpaste", "oral", "cream", "serum", "shampoo", "牙膏", "护肤", "mouthwash")
    )
    if not packaged:
        return text
    out, n1 = _FASHION_POLLUTION.subn(" ", text)
    out2, n2 = _FOOTWEAR_PACKAGED_LEAK.subn(" ", out)
    if n1 or n2:
        warnings.append(f"stripped_cross_category_fashion:{n1 + n2}")
        out2 += (
            " CATEGORY SCOPE — Packaged oral/beauty SKU only; "
            "ignore any lingerie/footwear/handbag composition leftovers."
        )
    return re.sub(r"\s{2,}", " ", out2).strip()


def _compact_hero_copy(text: str, shot: dict, warnings: list[str]) -> str:
    has_claim = bool(
        (shot.get("headline_es") or shot.get("assigned_primary_message_es") or shot.get("marketing_task") or "")
    )
    if not has_claim and "three short proof" not in text.lower() and "three proof lines" not in text.lower():
        return text
    out = text
    changed = False
    for pat in (_HERO_DENSE_COPY, _HERO_DENSE_COPY2, _HERO_DENSE_COPY3):
        if pat.search(out):
            out = pat.sub(_HERO_COMPACT, out, count=1)
            changed = True
    if changed:
        warnings.append("hero_copy_compacted")
        # 若已有卖点引擎标题，强调用它而不是从包装自创
        task = shot.get("marketing_task") if isinstance(shot.get("marketing_task"), dict) else {}
        claim = (
            (task.get("headline_es") if task else None)
            or shot.get("headline_es")
            or shot.get("assigned_primary_message_es")
            or (task.get("headline_en") if task else None)
            or ""
        )
        claim = str(claim).strip()
        if claim and "VERIFIED HERO CLAIM" not in out:
            out = (
                f"VERIFIED HERO CLAIM — Use this exact on-image claim (do not invent another): «{claim}». "
                f"{out}"
            )
    return out


_BEFORE_AFTER_LEAK = re.compile(
    r"(?:COMPARISON SUBJECT\s*:[^.]*\.|"
    r"LEFT\s*:[^.]*\.|"
    r"RIGHT\s*:[^.]*\.|"
    r"before\s*→\s*after[^.]*\.|"
    r"before\s*/\s*after visual contrast[^.]*\.)",
    re.I,
)
_EMPTY_CLAIM = re.compile(r"«\s*»|\"\s*\"|VERIFIED [A-Z ]+:\s*«\s*»", re.I)
_FILENAME_AS_COPY = re.compile(
    r"(?:^|[\s「『])([^/\s]+\.(?:png|jpe?g|webp|gif))(?:$|[\s」』])",
    re.I,
)
_MATRIX_EMPTY = re.compile(r"MATRIX LOCK[^\n]*pillar=\s*(?:\||$)", re.I)


def _is_value_demo(shot: dict, plan: dict) -> bool:
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    if idx != 4 and (shot.get("role") or "") != "usp_primary":
        return False
    return (shot.get("frame4_variant") or plan.get("frame4_variant_id") or "") == "value_demonstration"


def _strip_before_after_leaks(text: str, warnings: list[str]) -> str:
    new_text, n = _BEFORE_AFTER_LEAK.subn(" ", text)
    if n:
        warnings.append(f"stripped_before_after_leak:{n}")
        new_text += (
            " VALUE DEMO LOCK — show correct real use only; "
            "never invent LEFT/RIGHT before-after halves."
        )
    return re.sub(r"\s{2,}", " ", new_text).strip()


def _scrub_empty_and_filename_artifacts(text: str, warnings: list[str]) -> str:
    from generation.services.prompt_variables import scrub_asset_ids_in_text

    out = text
    if _EMPTY_CLAIM.search(out) or "verified claim missing" in out.lower():
        warnings.append("empty_verified_claim")
        # 不把缺失卖点当文案发给模型：改成内部禁令句，并由 reviewer 硬拦
        out = _EMPTY_CLAIM.sub(
            "«CLAIM_BLOCKED — do not invent a benefit; use only packaging-visible facts»",
            out,
        )
        out = re.sub(
            r"«verified claim missing[^»]*»",
            "«CLAIM_BLOCKED — do not invent a benefit; use only packaging-visible facts»",
            out,
            flags=re.I,
        )
    if _MATRIX_EMPTY.search(out):
        warnings.append("empty_matrix_pillar")
        out = _MATRIX_EMPTY.sub("MATRIX LOCK (pillar assigned by marketing task)", out)
    for m in list(_FILENAME_AS_COPY.finditer(out)):
        warnings.append(f"filename_as_copy:{m.group(1)[:40]}")
        out = out.replace(m.group(1), "the hero SKU")
    out, hits = scrub_asset_ids_in_text(out, replacement="the hero SKU")
    for h in hits:
        warnings.append(f"asset_id_as_copy:{h[:40]}")
    return out


def resolve_prompt_conflicts(
    text: str,
    shot: dict | None = None,
    plan: dict | None = None,
) -> tuple[str, list[str]]:
    """返回 (清洗后文本, warnings)。"""
    warnings: list[str] = []
    if not text:
        return "", warnings
    shot = shot if isinstance(shot, dict) else {}
    plan = plan if isinstance(plan, dict) else {}
    out = text

    out = _strip_cn_placeholders(out, warnings)
    out = _scrub_empty_and_filename_artifacts(out, warnings)

    if _is_white_catalog(shot, plan):
        out = _fix_white_catalog_angle_conflict(out, warnings)

    if _is_value_demo(shot, plan):
        out = _strip_before_after_leaks(out, warnings)

    if _is_material_frame(shot) or "MATERIAL COMPOSITION FRAME" in out:
        out = _dedupe_material_blocks(out, warnings)

    if _is_hero(shot):
        out = _compact_hero_copy(out, shot, warnings)
        out = _enforce_product_only_hero(out, shot, warnings)

    # Frame Plan SSOT：剥掉与 human_budget / 主题冲突的生活化/人物句
    out = _enforce_frame_plan_authority(out, shot, plan, warnings)

    # 包装消费品：剥内衣/鞋包时尚残留
    out = _strip_cross_category_fashion(out, plan, warnings)

    # 用户未选纯虚拟时，清掉误注入的 SOLID VIRTUAL 硬锁句
    mode = (plan.get("background_mode") or "random").strip().lower()
    if mode != "solid_virtual" and "SOLID VIRTUAL BACKGROUND LOCK" in out:
        warnings.append("stripped_solid_virtual_without_user_choice")
        out = re.sub(
            r"SOLID VIRTUAL BACKGROUND LOCK[\s\S]*?(?=\n\n|[A-Z]{3,} [A-Z]|FINAL CHECK|\Z)",
            " ",
            out,
            count=1,
        )
        out = re.sub(r"BACKGROUND MODE LOCK — USER SELECTED solid_virtual[\s\S]*?(?=\n\n|[A-Z]{3,} |\Z)", " ", out, count=1)

    # 图5 hairline 标题：删掉自相矛盾的「不要换成细线」
    treat = (plan.get("listing_title_treatment") or "").strip().lower()
    if "hairline" in treat or "thin rule under the headline" in out.lower():
        if re.search(r"Do not replace it with a thin underline", out, re.I):
            warnings.append("fixed_title_treatment_contradiction")
            out = re.sub(
                r"Do not replace it with a thin underline,\s*and do not replace it with a color block,\s*"
                r"unless this treatment itself asks for that\.\s*",
                "Use only the named TITLE TREATMENT for this set. ",
                out,
                count=1,
                flags=re.I,
            )

    # 单权威：正文已有 FRAME REGISTRY 时剥掉 MATRIX LOCK 头（旧模板残留）
    if "FRAME REGISTRY" in out and "MATRIX LOCK" in out:
        warnings.append("stripped_matrix_lock_under_registry")
        out = re.sub(r"MATRIX LOCK[^.]*\.\s*", " ", out, flags=re.I)

    # 包装品：剥皮革/grain 词（图3/5 材质跑偏）
    try:
        from generation.services.packaged_surface_gate import (
            is_packaged_consumable_plan,
            scrub_leather_language,
        )

        if is_packaged_consumable_plan(plan):
            scrubbed = scrub_leather_language(out)
            if scrubbed != out:
                warnings.append("scrubbed_leather_on_packaged")
                out = scrubbed
            try:
                idx = int(shot.get("index") or 0)
            except (TypeError, ValueError):
                idx = 0
            if idx in (3, 5) and "PACKAGED SURFACE" not in out and "PACKAGED STRUCTURE" not in out:
                from generation.services.packaged_surface_gate import (
                    _PACKAGED_SURFACE_LOCK,
                    _PACKAGED_STRUCT_LOCK,
                )

                tip = _PACKAGED_STRUCT_LOCK if idx == 5 else _PACKAGED_SURFACE_LOCK
                out = f"{tip} {out}".strip()
                warnings.append("injected_packaged_surface_lock")
    except Exception:
        pass

    # 主题色全场重染色：软化成选择性点缀
    if re.search(
        r"Background,\s*walls,\s*light,\s*clothes,\s*and\s*props\s*stay\s*in\s*the\s*packaging\s*dominant\s*color",
        out,
        re.I,
    ):
        warnings.append("softened_full_scene_recolor")
        out = re.sub(
            r"Background,\s*walls,\s*light,\s*clothes,\s*and\s*props\s*stay\s*in\s*the\s*packaging\s*dominant\s*color[^.]*\.",
            (
                "CAMPAIGN COLOR HARMONY — Use a cohesive palette inspired by the product identity; "
                "keep natural skin tones and believable environment colours; "
                "theme colours are selective accents only; product original colours unchanged."
            ),
            out,
            count=1,
            flags=re.I,
        )

    out = re.sub(r"\n{3,}", "\n\n", out)
    out = re.sub(r"[ \t]{2,}", " ", out).strip()
    return out, warnings


def prompt_has_blocking_issues(
    text: str,
    warnings: list[str] | None = None,
    shot: dict | None = None,
) -> list[str]:
    """硬错误：应阻止送生图（或至少记入 plan）。"""
    blocks: list[str] = []
    raw = text or ""
    warns = warnings or []
    try:
        idx = int((shot or {}).get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    claim_missing = (
        "empty_verified_claim" in warns
        or _EMPTY_CLAIM.search(raw)
        or "CLAIM_BLOCKED" in raw
        or "verified claim missing" in raw.lower()
    )
    # 图1/6 缺卖点硬拦；其它镜记 warning 即可
    if claim_missing and idx in (0, 1, 6):
        blocks.append("empty_verified_claim")
    if re.search(r"LEFT:\s*dull teeth", raw, re.I) and "VALUE DEMO" in raw:
        blocks.append("frame4_before_after_conflict")
    if re.search(r"[\u4e00-\u9fff]{6,}", raw) and "完成包装" in raw:
        blocks.append("unresolved_chinese_placeholder")
    if re.search(r"\bimg_v3_[a-z0-9_-]+\b", raw, re.I):
        blocks.append("asset_id_in_prompt")
    # 截断只记 warning，不进 blocks——误杀会导致整套不发中转站
    return blocks


def apply_prompt_conflict_resolver(
    text: str,
    shot: dict | None = None,
    plan: dict | None = None,
) -> str:
    cleaned, warnings = resolve_prompt_conflicts(text, shot, plan)
    # 背景一镜一模：清冲突句
    try:
        from generation.services.background_router import strip_background_conflicts

        cleaned, bg_warns = strip_background_conflicts(cleaned, shot or {}, plan or {})
        warnings.extend(bg_warns)
    except Exception:
        pass
    # 编译压缩 + 截断检测
    try:
        from generation.services.prompt_compiler import apply_compiler_to_plan

        cleaned = apply_compiler_to_plan(plan or {}, shot or {}, cleaned)
    except Exception:
        pass
    blocks = prompt_has_blocking_issues(cleaned, warnings, shot=shot)
    if isinstance(plan, dict):
        bag = plan.setdefault("prompt_validation", {})
        if not isinstance(bag, dict):
            bag = {}
            plan["prompt_validation"] = bag
        try:
            idx = int((shot or {}).get("index") or 0)
        except (TypeError, ValueError):
            idx = 0
        per = bag.setdefault("by_shot", {})
        if isinstance(per, dict):
            entry = dict(per.get(str(idx)) or {})
            entry["warnings"] = list(warnings)
            entry["blocks"] = list(blocks)
            per[str(idx)] = entry
        bag["warning_count"] = int(bag.get("warning_count") or 0) + len(warnings)
        if blocks:
            bag.setdefault("blocked_shots", [])
            if isinstance(bag["blocked_shots"], list) and idx not in bag["blocked_shots"]:
                bag["blocked_shots"].append(idx)
            bag.setdefault("block_reasons", {})
            if isinstance(bag["block_reasons"], dict):
                bag["block_reasons"][str(idx)] = ",".join(blocks)
    # 审查器记账（硬拦由 tasks 执行）
    try:
        from generation.services.prompt_reviewer import apply_review_to_plan

        apply_review_to_plan(plan or {}, shot or {}, cleaned)
    except Exception:
        pass
    return cleaned


def summarize_prompt_validation(plan: dict) -> dict[str, Any]:
    raw = plan.get("prompt_validation") if isinstance(plan, dict) else None
    return dict(raw) if isinstance(raw, dict) else {}
