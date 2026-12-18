"""完整提示词直出：不走 TK/Amazon 职能模板，按用户长文拆镜后直接生图。"""

from __future__ import annotations

import re
from typing import Any

PLAN_TEMPLATE = "user_brief_direct"

USER_BRIEF_NEGATIVE = (
    "collage, grid layout, nine-panel contact sheet, multi-image montage, "
    "split-screen collage, watermark, platform logo overlay, supplier name watermark, "
    "wrong SKU, redesigned product structure, extra product units not in the set, "
    "oversexualized pose, see-through clothing, exaggerated body proportions"
)

_COUNT = re.compile(
    r"(?:共需输出|一共输出|需要输出|输出|共|一共|制作|生成)\s*(\d{1,2})\s*张",
    re.I,
)
_ASPECT = re.compile(r"(1\s*:\s*1|3\s*:\s*4|4\s*:\s*5|9\s*:\s*16|16\s*:\s*9|正方形)", re.I)

_HERO_HEAD = re.compile(
    r"(?:^|\n)\s*(?:[一二三四五六七八九十]+[、.．]|\d+[、.．])?\s*主图(?:要求|设计|说明)?\s*[:：]?",
    re.I,
)
_DETAILS_HEAD = re.compile(
    r"(?:^|\n)\s*(?:[一二三四五六七八九十]+[、.．]|\d+[、.．])?\s*"
    r"(?:\d+\s*张)?附图(?:设计方向|要求|设计|说明)?",
    re.I,
)
_NUMBERED = re.compile(
    r"(?:^|\n)\s*(\d{1,2})\s*[\.、．]\s*([^\n]{2,80})",
)
_GLOBAL_HEADS = re.compile(
    r"(?:^|\n)\s*(?:所有图片要求|三[、.．]\s*西班牙语|四[、.．]\s*整体视觉|"
    r"五[、.．]\s*产品一致性|整体视觉风格|产品一致性及合规|合规要求)",
    re.I,
)


def looks_like_complete_user_brief(prompt: str | None) -> bool:
    """长文 + 分镜结构（主图/附图/逐镜主题）→ 走直出，不套模板。"""
    text = (prompt or "").strip()
    if not text:
        return False
    if re.search(r"按完整提示词|完整提示词直出|不需要走模板|不走模板|完全按照这个来进行生图", text):
        return True
    score = 0
    if len(text) >= 1200:
        score += 2
    elif len(text) >= 800:
        score += 1
    if _COUNT.search(text):
        score += 2
    if _HERO_HEAD.search(text):
        score += 2
    if _DETAILS_HEAD.search(text) or re.search(r"附图", text):
        score += 2
    if re.search(r"不要九宫格|独立成图|单独导出|每张独立", text):
        score += 1
    if _GLOBAL_HEADS.search(text):
        score += 1
    numbered = _NUMBERED.findall(text)
    if len(numbered) >= 4:
        score += 2
    if re.search(r"西班牙语主文案|主文案|辅助文案", text):
        score += 1
    return score >= 5


def infer_image_count_from_brief(prompt: str, fallback: int = 9) -> int:
    text = prompt or ""
    m = _COUNT.search(text)
    if m:
        return max(1, min(12, int(m.group(1))))
    # 主图1 + 附图N
    m2 = re.search(r"(\d+)\s*张附图", text)
    if m2:
        return max(1, min(12, 1 + int(m2.group(1))))
    return max(1, min(12, int(fallback or 9)))


def infer_aspect_ratio_from_brief(prompt: str) -> str | None:
    text = prompt or ""
    if re.search(r"1\s*:\s*1|正方形", text):
        return "1:1"
    m = re.search(r"(3\s*:\s*4|4\s*:\s*5|9\s*:\s*16|16\s*:\s*9)", text)
    if m:
        return re.sub(r"\s+", "", m.group(1))
    return None


def _slice_between(text: str, start: re.Match | None, end: re.Match | None) -> str:
    if not start:
        return ""
    a = start.end()
    b = end.start() if end else len(text)
    return text[a:b].strip()


def _extract_global_locks(text: str) -> str:
    chunks: list[str] = []
    # 开篇总述（主图之前）
    hero = _HERO_HEAD.search(text)
    if hero and hero.start() > 80:
        chunks.append(text[: hero.start()].strip()[:2500])
    # 所有图片要求 / 文案 / 视觉 / 合规整段
    for m in _GLOBAL_HEADS.finditer(text):
        nxt = None
        for other in _GLOBAL_HEADS.finditer(text):
            if other.start() > m.start():
                nxt = other
                break
        # 也可能被主图/附图切开，但这些标题通常在后部
        end_candidates = [n for n in (_HERO_HEAD.search(text[m.end() :]),) if n]
        end = nxt
        section = _slice_between(text, m, end)
        if section:
            chunks.append((m.group(0).strip() + "\n" + section)[:3500])
    # 去重保序
    seen: set[str] = set()
    out: list[str] = []
    for c in chunks:
        key = c[:120]
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return "\n\n".join(out)[:8000]


def _extract_hero_body(text: str) -> str:
    hero = _HERO_HEAD.search(text)
    if not hero:
        return ""
    details = _DETAILS_HEAD.search(text[hero.end() :])
    end = None
    if details:
        # rebuild match absolute
        end = type("M", (), {"start": lambda self=None: hero.end() + details.start()})()
    # also stop at global heads after hero
    g = None
    for m in _GLOBAL_HEADS.finditer(text):
        if m.start() > hero.start():
            g = m
            break
    ends = []
    if details:
        ends.append(hero.end() + details.start())
    if g:
        ends.append(g.start())
    b = min(ends) if ends else len(text)
    return text[hero.end() : b].strip()


def _extract_detail_bodies(text: str) -> list[tuple[str, str]]:
    """返回 [(title, body), ...] 附图分镜。"""
    details = _DETAILS_HEAD.search(text)
    if not details:
        # 全文里直接找编号段
        region = text
        region_start = 0
    else:
        region_start = details.end()
        region = text[region_start:]
        # 切到下一个大节
        g = _GLOBAL_HEADS.search(region)
        if g:
            region = region[: g.start()]

    matches = list(_NUMBERED.finditer(region))
    if not matches:
        return []
    # 只要像「1. 核心卖点…」这种主题行
    items: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        title = m.group(2).strip()
        # 跳过不像主题的（过短且无中文/字母）
        if len(title) < 4:
            continue
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(region)
        body = region[start:end].strip()
        items.append((title, body))
    return items


def _trim(text: str, limit: int) -> str:
    t = re.sub(r"\n{3,}", "\n\n", (text or "").strip())
    if len(t) <= limit:
        return t
    return t[: limit - 1].rstrip() + "…"


def _build_shot_prompt(
    *,
    index: int,
    title: str,
    body: str,
    global_locks: str,
    total: int,
    language_lock: str,
    product_identity: str,
) -> str:
    parts = [
        f"USER-BRIEF DIRECT FRAME {index}/{total} — Execute ONLY this frame. "
        "Do NOT render a collage or multi-panel grid. One photograph only.",
        "AUTHORITATIVE BRIEF: Follow the user's frame brief below faithfully. "
        "Do not replace it with a generic TikTok/Amazon listing template role.",
    ]
    if product_identity:
        parts.append(f"PRODUCT IDENTITY LOCK: {product_identity[:500]}")
    if language_lock:
        parts.append(language_lock)
    if global_locks:
        parts.append("GLOBAL CONSTRAINTS FROM USER BRIEF:\n" + _trim(global_locks, 2800))
    parts.append(f"THIS FRAME THEME: {title}")
    parts.append("THIS FRAME BRIEF (authoritative):\n" + _trim(body, 4500))
    parts.append(
        "Render on-image marketing copy exactly as specified in THIS FRAME BRIEF when present. "
        "Keep SKU structure/colors/count consistent with the product identity and reference images."
    )
    return "\n\n".join(parts)


def build_user_brief_direct_plan(
    user_prompt: str,
    image_count: int,
    product_identity: str,
    product_analysis: dict | None = None,
    *,
    reference_attachment_count: int = 0,
) -> dict[str, Any]:
    text = (user_prompt or "").strip()
    count = infer_image_count_from_brief(text, fallback=image_count)
    count = max(1, min(12, int(count)))

    from generation.services.listing_copy_language import (
        apply_prompt_on_image_language,
        on_image_language_lock_clause,
    )

    global_locks = _extract_global_locks(text)
    hero_body = _extract_hero_body(text)
    details = _extract_detail_bodies(text)

    # 若拆不出附图，均分全文
    if not hero_body and not details:
        hero_body = _trim(text, 3500)
        details = []

    # 组装镜头列表：1=主图，其后附图；不足则补通用，超出则截断
    frames: list[tuple[str, str]] = []
    frames.append(("主图 / Hero product set", hero_body or _trim(text, 3000)))
    for title, body in details:
        frames.append((title, f"{title}\n{body}".strip()))

    while len(frames) < count:
        idx = len(frames) + 1
        frames.append(
            (
                f"Frame {idx}",
                f"Output listing frame #{idx} following the global constraints and product identity. "
                f"Keep visual diversity vs other frames.\n\n{_trim(global_locks or text, 2000)}",
            )
        )
    frames = frames[:count]

    lang_plan: dict = {"user_prompt": text}
    lang_plan = apply_prompt_on_image_language(lang_plan, text)
    language_lock = on_image_language_lock_clause(lang_plan)

    identity = (product_identity or "").strip()
    analysis = product_analysis or {}
    if not identity:
        identity = str(
            analysis.get("product_name_en")
            or analysis.get("product_name_es")
            or analysis.get("product_name_zh")
            or ""
        ).strip()

    n_refs = max(0, int(reference_attachment_count or 0))
    shots: list[dict] = []
    for i, (title, body) in enumerate(frames, start=1):
        prompt = _build_shot_prompt(
            index=i,
            title=title,
            body=body,
            global_locks=global_locks,
            total=count,
            language_lock=language_lock,
            product_identity=identity,
        )
        # 提取本镜西语主文案（若有）写入 headline，供预览
        headline = ""
        m_copy = re.search(
            r"(?:西班牙语)?主文案\s*[:：]\s*([^\n]+)",
            body,
        )
        if m_copy:
            headline = m_copy.group(1).strip()[:80]
        shot = {
            "index": i,
            "role": "hero_hook" if i == 1 else "user_brief_frame",
            "intent_zh": title[:120],
            "prompt_en": prompt,
            "headline_es": headline,
            "subhead_es": "",
            "prompt_es": headline,
            "key_message_es": headline,
            "icon_bullets_es": [],
            "reference_mode": "identity" if n_refs else "none",
            "diversity_lock": (
                f"USER-BRIEF DIVERSITY — Frame {i}/{count} owns theme «{title}». "
                "Different composition and marketing focus from every other frame."
            ),
            "usp_message_lock": (
                f"Follow THIS FRAME BRIEF only for marketing copy. Theme: {title}."
            ),
        }
        if n_refs:
            shot["reference_attachment_indices"] = [0]
            shot["reference_modes"] = ["identity"]
        shots.append(shot)

    aspect = infer_aspect_ratio_from_brief(text)
    plan: dict[str, Any] = {
        "plan_template": PLAN_TEMPLATE,
        "generation_mode": PLAN_TEMPLATE,
        "user_prompt": text,
        "subject_lock": identity,
        "identity_lock": identity,
        "product_analysis": analysis,
        "image_count": count,
        "shots": shots,
        "negative_prompt": USER_BRIEF_NEGATIVE,
        "default_reference_mode": "identity" if n_refs else "none",
        "user_brief_global_en": _trim(global_locks, 4000),
        "awaiting_generation_confirm": True,
        "plan_ready": True,
        "on_image_language": lang_plan.get("on_image_language") or "",
        "locale": lang_plan.get("locale") or "",
        "on_image_language_source": lang_plan.get("on_image_language_source") or "",
        "on_image_language_lock_en": language_lock,
    }
    if aspect:
        plan["aspect_ratio"] = aspect
    plan = apply_prompt_on_image_language(plan, text)
    from generation.services.product_consistency import (
        apply_product_consistency_engine,
        build_product_dna,
    )

    if isinstance(analysis, dict) and analysis.get("product_dna"):
        plan["product_dna"] = analysis["product_dna"]
    elif isinstance(analysis, dict) and analysis:
        plan["product_dna"] = build_product_dna(
            analysis,
            text,
            reference_attachment_ids=[],
        )
    plan = apply_product_consistency_engine(plan)
    plan["planning_summary"] = format_user_brief_direct_preview_markdown(plan)
    return plan


def format_user_brief_direct_preview_markdown(plan: dict | None) -> str:
    plan = plan or {}
    shots = plan.get("shots") or []
    lang = (plan.get("on_image_language") or "").strip() or "跟输入框"
    lines = [
        "### 完整提示词直出（不套 TK/Amazon 模板）",
        "",
        f"- 图数：**{len(shots)}**",
        f"- 图上语言：**{lang}**",
        f"- 比例：**{plan.get('aspect_ratio') or '跟输入框/默认'}**",
        "",
        "每镜按用户原文主题执行；确认后按镜直出。",
        "",
    ]
    for shot in shots:
        idx = shot.get("index")
        title = (shot.get("intent_zh") or "").strip() or f"图{idx}"
        headline = (shot.get("headline_es") or "").strip()
        lines.append(f"**图 {idx} · {title}**")
        if headline:
            lines.append(f"- 文案：`{headline}`")
        brief = (shot.get("prompt_en") or "")
        # 预览只展示 THIS FRAME BRIEF 摘要
        m = re.search(r"THIS FRAME BRIEF \(authoritative\):\s*(.+)$", brief, re.S)
        snippet = (m.group(1) if m else brief)[:220].replace("\n", " ")
        lines.append(f"- 摘要：{snippet}{'…' if len(snippet) >= 220 else ''}")
        lines.append("")
    return "\n".join(lines).strip()
