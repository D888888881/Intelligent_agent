"""Listing 图上文案语言：只跟输入框强调的语言，不跟模板默认值。"""

from __future__ import annotations

import re
from typing import Any

_ES_PHRASES: tuple[tuple[str, str], ...] = (
    ("axila fresca todo el dia", "Axila fresca o dia todo"),
    ("proteccion bajo la axila", "Proteção embaixo da axila"),
    ("fresco al vestirte", "Fresco ao se vestir"),
    ("confianza al salir", "Confiança para sair"),
    ("sin marcas en la ropa", "Sem marcas na roupa"),
    ("odor protection all day", "Proteção contra odor o dia todo"),
    ("cabello suave", "Cabelo macio"),
    ("brillo sano", "Brilho saudável"),
    ("sin frizz", "Sem frizz"),
    ("control del frizz", "Controle do frizz"),
    ("piel luminosa", "Pele luminosa"),
    ("piel radiante", "Pele radiante"),
    ("piel suave", "Pele macia"),
    ("hidratacion real", "Hidratação de verdade"),
    ("cuidado en el rostro", "Cuidado no rosto"),
    ("cuida tu piel", "cuida a sua pele"),
    ("todo el dia", "o dia todo"),
    ("para tu dia", "para o seu dia"),
    ("vale la pena", "vale a pena"),
    ("resultado visible", "resultado visível"),
    ("calidad premium", "qualidade premium"),
    ("facil de usar", "fácil de usar"),
    ("uso facil", "uso fácil"),
)

_ES_WORDS: tuple[tuple[str, str], ...] = (
    ("cabello", "cabelo"),
    ("cabellos", "cabelos"),
    ("piel", "pele"),
    ("uña", "unha"),
    ("uñas", "unhas"),
    ("encía", "gengiva"),
    ("encias", "gengivas"),
    ("aliento", "hálito"),
    ("dientes", "dentes"),
    ("sonrisa", "sorriso"),
    ("manos", "mãos"),
    ("baño", "banho"),
    ("frescura", "frescor"),
    ("protección", "proteção"),
    ("proteccion", "proteção"),
    ("hidratación", "hidratação"),
    ("hidratacion", "hidratação"),
    ("limpieza", "limpeza"),
    ("brillo", "brilho"),
    ("suave", "macio"),
    ("día", "dia"),
    ("más", "mais"),
    ("sin", "sem"),
    ("para el", "para o"),
    ("para la", "para a"),
    ("el ", "o "),
    ("la ", "a "),
    ("tu ", "seu "),
)

# 输入框可强调的语言；模板站点不得覆盖这些结果。
ON_IMAGE_LANGUAGE_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "locale": "es-MX",
        "label": "Spanish (Mexico)",
        "short": "Spanish",
        "aliases": (
            "西班牙语",
            "西语",
            "墨西哥西班牙语",
            "墨西哥西语",
            "español",
            "espanol",
            "spanish",
            "mexican spanish",
            "spanish (mexico)",
            "spanish (méxico)",
        ),
    },
    {
        "locale": "pt-BR",
        "label": "Portuguese (Brazil)",
        "short": "Portuguese",
        "aliases": (
            "葡萄牙语",
            "葡语",
            "巴西葡萄牙语",
            "巴西葡语",
            "português",
            "portugues",
            "portuguese",
            "brazilian portuguese",
            "portuguese (brazil)",
        ),
    },
    {
        "locale": "en-US",
        "label": "English",
        "short": "English",
        "aliases": (
            "英语",
            "英文",
            "美式英语",
            "english",
            "american english",
            "en-us",
        ),
    },
    {
        "locale": "en-GB",
        "label": "English (UK)",
        "short": "English",
        "aliases": (
            "英式英语",
            "英国英语",
            "british english",
            "english (uk)",
            "en-gb",
        ),
    },
    {
        "locale": "de-DE",
        "label": "German",
        "short": "German",
        "aliases": (
            "德语",
            "德文",
            "german",
            "deutsch",
            "de-de",
        ),
    },
    {
        "locale": "ja-JP",
        "label": "Japanese",
        "short": "Japanese",
        "aliases": (
            "日语",
            "日文",
            "日本語",
            "japanese",
            "ja-jp",
        ),
    },
    {
        "locale": "id-ID",
        "label": "Indonesian",
        "short": "Indonesian",
        "aliases": (
            "印尼语",
            "印度尼西亚语",
            "bahasa indonesia",
            "indonesian",
            "id-id",
        ),
    },
    {
        "locale": "zh-CN",
        "label": "Chinese",
        "short": "Chinese",
        "aliases": (
            "中文",
            "汉语",
            "简体中文",
            "chinese",
            "mandarin",
            "zh-cn",
        ),
    },
)

_PROMPT_LANG_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"图中文字\s*(?:使用|用|为|是)\s*([^\s，。；,.;/|]{1,32})",
        re.I,
    ),
    re.compile(
        r"([^\s，。；,.;/|]{1,16})\s*(?:图上|成图)?\s*(?:文案|文字|标题)",
        re.I,
    ),
    re.compile(
        r"(?:on[- ]?image|in[- ]?image|image)\s*(?:text|copy|typography|language|words?)"
        r"\s*(?:use|in|as|:)?\s*([a-zA-Z\u4e00-\u9fff（）()\-\s]{2,40})",
        re.I,
    ),
    re.compile(
        r"(?:文字|文案|标题).{0,10}(?:使用|用|为|是)\s*([^\s，。；,.;/|]{1,32})",
        re.I,
    ),
    re.compile(
        r"(?:统一使用|全部使用|均使用)\s*([^\s，。；,.;/|]{1,32})",
        re.I,
    ),
    re.compile(
        r"(?:use|using|in)\s+([a-zA-Z][a-zA-Z\s()]{1,30})\s+(?:on[- ]?image|for\s+on[- ]?image)",
        re.I,
    ),
)


def _fold_key(text: str) -> str:
    import unicodedata

    raw = unicodedata.normalize("NFKD", text or "")
    raw = "".join(ch for ch in raw if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", raw.lower()).strip()


_ALIAS_TO_SPEC: dict[str, dict[str, Any]] = {}
for _spec in ON_IMAGE_LANGUAGE_CATALOG:
    for _alias in _spec["aliases"]:
        _ALIAS_TO_SPEC[_fold_key(_alias)] = _spec
    _ALIAS_TO_SPEC[_fold_key(_spec["label"])] = _spec
    _ALIAS_TO_SPEC[_fold_key(_spec["locale"])] = _spec


def _match_language_token(token: str) -> dict[str, Any] | None:
    key = _fold_key(token)
    if not key:
        return None
    if key in _ALIAS_TO_SPEC:
        return _ALIAS_TO_SPEC[key]
    # 去掉括号说明：葡萄牙语（巴西）
    key2 = re.sub(r"[\(（].*?[\)）]", "", key).strip()
    if key2 in _ALIAS_TO_SPEC:
        return _ALIAS_TO_SPEC[key2]
    # 前缀最长匹配，避免「西」误伤
    best: dict[str, Any] | None = None
    best_len = 0
    for alias, spec in _ALIAS_TO_SPEC.items():
        if len(alias) < 2:
            continue
        if key.startswith(alias) or alias.startswith(key):
            if len(alias) > best_len:
                best = spec
                best_len = len(alias)
        elif alias in key and len(alias) > best_len:
            best = spec
            best_len = len(alias)
    return best


def parse_on_image_language_from_prompt(user_prompt: str | None) -> dict[str, Any] | None:
    """从输入框解析「图中文字使用××语」。未写明则返回 None（不用模板默认语顶替）。"""
    text = (user_prompt or "").strip()
    if not text:
        return None
    for pat in _PROMPT_LANG_PATTERNS:
        for m in pat.finditer(text):
            spec = _match_language_token(m.group(1))
            if spec:
                return {
                    "locale": spec["locale"],
                    "on_image_language": spec["label"],
                    "short": spec["short"],
                    "source": "user_prompt",
                }
    # 宽松兜底：整句出现「图中文字…西班牙语」等
    folded = _fold_key(text)
    if "图中文字" in text or "on-image" in folded or "on image" in folded or "image text" in folded:
        for spec in ON_IMAGE_LANGUAGE_CATALOG:
            for alias in spec["aliases"]:
                if _fold_key(alias) in folded:
                    return {
                        "locale": spec["locale"],
                        "on_image_language": spec["label"],
                        "short": spec["short"],
                        "source": "user_prompt",
                    }
    return None


def listing_locale(plan: dict | None) -> str:
    return str((plan or {}).get("locale") or "").lower().replace("_", "-")


def is_portuguese_listing(plan: dict | None) -> bool:
    loc = listing_locale(plan)
    if loc.startswith("pt"):
        return True
    lang = str((plan or {}).get("on_image_language") or "").lower()
    return "portuguese" in lang or "português" in lang or "brazil" in lang


def on_image_language_label(plan: dict | None) -> str:
    explicit = str((plan or {}).get("on_image_language") or "").strip()
    if explicit:
        return explicit
    loc = listing_locale(plan)
    if loc.startswith("pt"):
        return "Portuguese (Brazil)"
    if loc.startswith("en-gb"):
        return "English (UK)"
    if loc.startswith("en"):
        return "English"
    if loc.startswith("de"):
        return "German"
    if loc.startswith("ja"):
        return "Japanese"
    if loc.startswith("id"):
        return "Indonesian"
    if loc.startswith("zh"):
        return "Chinese"
    if loc.startswith("es"):
        return "Spanish (Mexico)"
    return ""


def _forbidden_language_names(chosen_label: str) -> list[str]:
    chosen = _fold_key(chosen_label)
    out: list[str] = []
    for spec in ON_IMAGE_LANGUAGE_CATALOG:
        label = spec["label"]
        if _fold_key(label) == chosen or _fold_key(spec["short"]) == chosen:
            continue
        if chosen and chosen in _fold_key(label):
            continue
        out.append(label)
    # 常见漂移语种，即使未在 catalog 选中也要禁
    for extra in ("Chinese", "Japanese", "Indonesian", "Korean", "Thai", "Vietnamese"):
        if _fold_key(extra) != chosen and extra not in out:
            # 若选中语就是该语则跳过
            if chosen and chosen in _fold_key(extra):
                continue
            if any(_fold_key(extra) in _fold_key(x) for x in out):
                continue
            # 选中 Chinese 时不要再禁 Chinese
            if chosen_label and extra.lower() in chosen_label.lower():
                continue
            out.append(extra)
    return out


def on_image_language_lock_clause(plan: dict | None) -> str:
    lang = on_image_language_label(plan)
    if not lang:
        return (
            "ON-IMAGE LANGUAGE LOCK — CRITICAL: Use ONLY the language explicitly named in the user "
            "prompt (图中文字使用…). Do NOT invent or mix Chinese, Japanese, Indonesian, English, "
            "Spanish, or Portuguese unless that exact language was named. One language only for the whole set."
        )
    forbidden = ", ".join(_forbidden_language_names(lang))
    return (
        f"ON-IMAGE LANGUAGE LOCK — CRITICAL: Every marketing headline, introduction, proof line, "
        f"icon label, and sticker MUST be written ONLY in {lang}. "
        f"FORBIDDEN on-image languages for this set: {forbidden}. "
        f"Do not mix scripts or bilingual marketing. Packaging print may keep factory label text from reference only."
    )


def frame4_caption_lock_en(plan: dict | None, headline: str = "") -> str:
    """图四允许一条卖点字幕：必须是输入框指定语言，禁止模型自编英语。"""
    lang = on_image_language_label(plan) or "the language named in the user prompt"
    hl = (headline or "").strip()
    forbid_other = ""
    if "english" not in lang.lower():
        forbid_other = (
            f" FORBIDDEN: English marketing captions/headlines on this frame "
            f"(do not invent English just because the art direction is written in English)."
        )
    stage = (
        "FORBIDDEN stage labels on image: antes, después, before, after, 使用前, 使用后, "
        "left/right comparison words, arrows with comparison words."
    )
    if hl:
        return (
            f"FRAME 4 TEXT — REQUIRED: render EXACTLY this benefit headline in {lang} only: «{hl}». "
            f"REQUIRED: also render the planned supporting sentence and proof chips in {lang} "
            f"(from subhead_es / icon_bullets_es) — not headline alone. "
            f"Place all typography OUTSIDE the LEFT/RIGHT comparison halves as a campaign caption block."
            f"{forbid_other} {stage}"
        )
    return (
        f"FRAME 4 TEXT — REQUIRED: one benefit headline PLUS a supporting sentence in {lang} ONLY "
        f"(read packaging / product benefit; write shopper words in {lang}). "
        f"Do not leave the caption in English unless {lang} is English.{forbid_other} {stage}"
    )


def build_on_image_text_mandate(lang_label: str) -> str:
    lang = (lang_label or "").strip() or "the language named in the user prompt"
    return (
        f"ON-IMAGE TEXT POLICY — CRITICAL: Marketing typography must be {lang} ONLY and high-contrast. "
        f"Do NOT render any other language on marketing panels. "
        "Except the white catalog and the before/after frame, each image needs a designed title: "
        "bold headline, a two-line introduction, and three proof lines about one benefit. "
        "Follow THIS set's TITLE TREATMENT exactly. "
        "Reproduce packaging label text EXACTLY from reference only."
    )


def build_listing_typography_mandate(lang_label: str) -> str:
    lang = (lang_label or "").strip() or "the language named in the user prompt"
    short = lang.split("(")[0].strip() or lang
    return (
        "ON-IMAGE TYPOGRAPHY — Index 2: ZERO added marketing text. "
        f"Index 4: one short {short} benefit caption only (no before/after stage labels). "
        f"Every other frame: a LARGE {short} panel (headline, two-line introduction, three proof lines) "
        "covering about one third of the image, readable on a phone. The photo fills the rest. "
        f"No other language except exact packaging from reference. No tiny one-line label."
    )


def _rewrite_language_mentions(text: str, lang_label: str) -> str:
    if not text:
        return text
    out = text
    lang = lang_label.strip()
    short = lang.split("(")[0].strip() or lang
    replacements = (
        ("Spanish (México)", lang),
        ("Spanish (Mexico)", lang),
        ("Mexican Spanish", lang),
        ("Español México", lang),
        ("Portuguese (Brazil)", lang),
        ("Brazilian Portuguese", lang),
        ("português do Brasil", lang),
        ("English (UK)", lang),
        ("German", lang if "German" not in lang else "German"),
        ("Spanish headline", f"{short} headline"),
        ("Spanish panel", f"{short} panel"),
        ("Spanish ", f"{short} "),
        ("Portuguese ", f"{short} "),
        ("English ", f"{short} "),
        ("西语", short),
        ("葡语", short),
    )
    for src, dst in replacements:
        if src == dst:
            continue
        # 避免把目标语自身再替换坏
        if src.lower() in lang.lower() and src.lower() != "german":
            continue
        out = out.replace(src, dst)
    out = re.sub(r"misspelled\s+\w+(?:\s+\([^)]+\))?", f"misspelled {lang}", out, flags=re.I)
    return out


def apply_prompt_on_image_language(plan: dict, user_prompt: str | None = None) -> dict:
    """用输入框强调的语言覆盖站点/模板默认语；全套只用这一种语言。"""
    if not isinstance(plan, dict):
        return plan
    prompt = (user_prompt or plan.get("user_prompt") or plan.get("subject_lock") or "").strip()
    if prompt and not plan.get("user_prompt"):
        plan["user_prompt"] = prompt

    resolved = parse_on_image_language_from_prompt(prompt)
    if resolved:
        lang = resolved["on_image_language"]
        plan["locale"] = resolved["locale"]
        plan["on_image_language"] = lang
        plan["on_image_language_source"] = "user_prompt"
        plan["on_image_language_lock"] = True
        plan["on_image_text_mandate_en"] = build_on_image_text_mandate(lang)
        plan["listing_typography_mandate_en"] = build_listing_typography_mandate(lang)
        if (plan.get("negative_prompt") or "").strip():
            plan["negative_prompt"] = _rewrite_language_mentions(plan["negative_prompt"], lang)
        lock = on_image_language_lock_clause(plan)
        plan["on_image_language_lock_en"] = lock
        forbidden = _forbidden_language_names(lang)
        drift = ", ".join(
            f"{name} marketing text" for name in forbidden[:6]
        )
        if drift:
            neg = (plan.get("negative_prompt") or "").strip()
            extra = f"mixed-language marketing, bilingual captions, {drift}"
            if extra.lower() not in neg.lower():
                plan["negative_prompt"] = f"{neg}, {extra}".strip(", ")
        text_fields = (
            "prompt_en",
            "usp_message_lock",
            "on_image_text_layout_en",
            "conversion_story_lock_en",
            "listing_story_theme_en",
            "composition_mandate_en",
            "scene_mandate_en",
            "diversity_lock",
            "action_lock",
            "hero_visual_impact_lock",
        )
        for shot in plan.get("shots") or []:
            if not isinstance(shot, dict):
                continue
            for field in text_fields:
                if shot.get(field):
                    shot[field] = _rewrite_language_mentions(str(shot[field]), lang)
        return plan

    # 输入未点名语言：不沿用模板默认语冒充「已选定」
    plan["on_image_language_source"] = "unspecified"
    plan["on_image_language_lock"] = False
    plan["on_image_language_lock_en"] = on_image_language_lock_clause(plan)
    # 清掉仅来自模板的语言标签，避免生图时默认西语/葡语漂移成多语
    if plan.get("on_image_language"):
        plan["on_image_language_template_fallback"] = plan.get("on_image_language")
    plan.pop("on_image_language", None)
    plan.pop("locale", None)
    return plan


def adapt_listing_instruction(text: str, plan: dict | None) -> str:
    """把写给墨西哥站的英文指令改成巴西站：葡萄牙语、巴西场景。"""
    if not text or not is_portuguese_listing(plan):
        return text or ""
    out = text
    for src, dst in (
        ("short es-MX words", "short pt-BR words"),
        ("es-MX", "pt-BR"),
        ("Spanish (México)", "Portuguese (Brazil)"),
        ("Spanish (Mexico)", "Portuguese (Brazil)"),
        ("Español México", "português do Brasil"),
        ("Mexican Spanish", "Brazilian Portuguese"),
        ("Spanish", "Portuguese (Brazil)"),
        ("México", "Brasil"),
        ("Mexico", "Brazil"),
        ("Mexican", "Brazilian"),
    ):
        out = out.replace(src, dst)
    return out


def _fold(text: str) -> str:
    return _fold_key(text)


_SPANISH_LEFTOVER = re.compile(
    r"\b("
    r"piel|cabello|cabellos|brillo|manos|ducha|enjuague|aliento|sonrisa|"
    r"rostro|rutina|verdad|esfuerzo|acabado|cerca|unas|del|los|las|"
    r"queda|deja|manejable|apelmazar|toalla|cepillo|el|la|sin|con|tu"
    r")\b",
)


def looks_like_spanish(text: str) -> bool:
    folded = _fold(text)
    if not folded:
        return False
    return bool(_SPANISH_LEFTOVER.search(folded))


_INTRO_PT = (
    "{c}. O benefício aparece no uso de todos os dias.",
    "{c}. Dá para ver o resultado na rotina.",
    "{c}. Feito para quem quer esse cuidado de verdade.",
    "{c}. O efeito fica claro depois de usar.",
)


def portuguese_intro(claim: str, index: int = 0) -> str:
    c = (claim or "").strip().rstrip(".")
    if not c:
        return "Feito para o uso de todos os dias."
    return _INTRO_PT[index % len(_INTRO_PT)].format(c=c)[:120]


# AI 叠加营销文：英文化案 → 西语（包装原印刷除外，由 prompt 侧说明）
_EN_MARKETING_TO_ES: tuple[tuple[str, str], ...] = (
    (r"\bnet\s*content\b", "Contenido neto"),
    (r"\bbefore\s*/\s*after\b", "Antes y después"),
    (r"\bbefore\s*&\s*after\b", "Antes y después"),
    (r"\bbefore\s+and\s+after\b", "Antes y después"),
    (r"\bfresh\s*&\s*clean\s*feel\b", "Sensación fresca y limpia"),
    (r"\bfresh\s+and\s+clean\b", "Fresco y limpio"),
    (r"\bwhat\s+it\s+promises,?\s*you\s+can\s+see\b", "El beneficio se nota"),
    (r"\bkey\s+benefit\s+at\s+a\s+glance\b", "Beneficio clave de un vistazo"),
    (r"\bpack\s*size\b", "Tamaño del envase"),
    (r"\bhow\s+to\s+use\b", "Cómo usarlo"),
    (r"\bingredients?\b", "Ingredientes"),
)


def scrub_english_marketing_line(text: str, plan: dict | None = None) -> str:
    """去掉 AI 营销英文化案；巴西站再走葡语本地化。"""
    raw = (text or "").strip()
    if not raw:
        return raw
    out = raw
    for pattern, repl in _EN_MARKETING_TO_ES:
        out = re.sub(pattern, repl, out, flags=re.I)
    if is_portuguese_listing(plan):
        return localize_on_image_line(out, plan)
    return out


def apply_listing_es_copy_sweep(plan: dict) -> dict:
    """套图开跑前：扫 headline/subhead/key_message/bullets 的英文化案。"""
    if not isinstance(plan, dict):
        return plan
    fields = ("headline_es", "subhead_es", "key_message_es", "prompt_es")
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            idx = 0
        if idx == 2:
            continue
        for f in fields:
            val = shot.get(f)
            if isinstance(val, str) and val.strip():
                shot[f] = scrub_english_marketing_line(val, plan)
        bullets = shot.get("icon_bullets_es")
        if isinstance(bullets, list):
            shot["icon_bullets_es"] = [
                scrub_english_marketing_line(str(b), plan) for b in bullets if str(b).strip()
            ]
        task = shot.get("marketing_task")
        if isinstance(task, dict):
            for f in ("headline_es", "headline_en", "subhead_es"):
                if isinstance(task.get(f), str) and task.get(f).strip():
                    # headline_en 也清洗，避免锁进 VERIFIED HERO
                    cleaned = scrub_english_marketing_line(task[f], plan)
                    task[f] = cleaned
            shot["marketing_task"] = task
        # 规格镜强制西语提示
        if idx == 8 or (shot.get("info_theme_id") or "") == "spec_decision":
            shot["spec_language_lock_en"] = (
                "SPEC COPY LANGUAGE — Use Spanish México for AI overlays: "
                "«Contenido neto», never English «NET CONTENT». Packaging print may stay as photographed."
            )
        shot["no_english_marketing_lock_en"] = (
            "NO ENGLISH MARKETING OVERLAY — AI-added headlines/callouts must be Spanish (México) "
            "(or Portuguese for Brasil listings). Keep factory packaging text as-is. "
            "FORBIDDEN overlays: Before/After, Fresh & Clean Feel, NET CONTENT, How to use (English)."
        )
    return plan


def localize_on_image_line(text: str, plan: dict | None) -> str:
    """巴西站把西语卖点改写成巴西葡萄牙语。墨西哥站先洗英文化案。"""
    raw = scrub_english_marketing_line((text or "").strip(), None)
    if not raw:
        return raw
    if not is_portuguese_listing(plan):
        return raw
    folded = _fold(raw)
    for src, dst in _ES_PHRASES:
        if folded == src:
            return dst
        if src in folded:
            folded = folded.replace(src, _fold(dst))
    out = folded
    for src, dst in _ES_WORDS:
        out = re.sub(
            rf"(?<![a-z]){re.escape(_fold(src))}(?![a-z])",
            _fold(dst),
            out,
        )
    out = re.sub(r"\s+", " ", out).strip()
    if not out or out == _fold(raw):
        return raw
    return out[0].upper() + out[1:]
