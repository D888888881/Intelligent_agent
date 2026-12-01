"""Listing 图上文案语言：墨西哥西语，巴西葡萄牙语。"""

from __future__ import annotations

import re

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


def listing_locale(plan: dict | None) -> str:
    return str((plan or {}).get("locale") or "es-MX").lower().replace("_", "-")


def is_portuguese_listing(plan: dict | None) -> bool:
    return listing_locale(plan).startswith("pt")


def on_image_language_label(plan: dict | None) -> str:
    if is_portuguese_listing(plan):
        return "Portuguese (Brazil)"
    loc = listing_locale(plan)
    if loc.startswith("en"):
        return "English"
    if loc.startswith("de"):
        return "German"
    return "Spanish (Mexico)"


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
    import unicodedata

    raw = unicodedata.normalize("NFKD", text or "")
    raw = "".join(ch for ch in raw if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", raw.lower()).strip()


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


def localize_on_image_line(text: str, plan: dict | None) -> str:
    """巴西站把西语卖点改写成巴西葡萄牙语。墨西哥站保持原文。"""
    raw = (text or "").strip()
    if not raw or not is_portuguese_listing(plan):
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
