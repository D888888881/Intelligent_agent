"""Prompt 变量清洗：禁止内部文件 ID / 空卖点进入自然语言。"""

from __future__ import annotations

import re
from typing import Any

# 上传名 / 存储 stem：img_v3_…、UUID、带扩展名文件名
_ASSET_ID_RE = re.compile(
    r"(?:"
    r"\bimg[_-]?v?\d*[_-][a-z0-9_-]{6,}\b|"
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|"
    r"\b(?:DSC|IMG|PHOTO|PIC|SCAN|UPLOAD)[_-]?\d{3,}\b|"
    r"[^\s/\\]+\.(?:png|jpe?g|webp|gif|bmp|heic)\b"
    r")",
    re.I,
)

_FALLBACK_NOUN = "the hero product"


def looks_like_asset_id(text: str) -> bool:
    raw = (text or "").strip()
    if not raw:
        return False
    if _ASSET_ID_RE.search(raw):
        return True
    # 整段几乎只有 id 字符且无空格（常见 upload stem）
    if " " not in raw and len(raw) >= 16 and re.fullmatch(r"[A-Za-z0-9._-]{16,}", raw):
        if re.search(r"\d", raw) and re.search(r"[A-Za-z]", raw):
            return True
    return False


def scrub_asset_ids_in_text(text: str, *, replacement: str = "the hero SKU") -> tuple[str, list[str]]:
    """从自然语言中剔除文件名/内部图 ID。返回 (新文本, 命中片段)。"""
    if not text:
        return "", []
    hits: list[str] = []

    def _sub(m: re.Match) -> str:
        frag = m.group(0)
        hits.append(frag[:48])
        return replacement

    out = _ASSET_ID_RE.sub(_sub, text)
    return out, hits


def safe_product_noun_en(analysis: dict | None, user_prompt: str = "", *, fallback: str = _FALLBACK_NOUN) -> str:
    """品名回退链：跳过文件名/资产 ID。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    for key in ("product_name_en", "category", "product_name_zh", "primary_function"):
        raw = str(analysis.get(key) or "").strip()
        if raw and not looks_like_asset_id(raw):
            return raw[:80]
    up = (user_prompt or "").strip()
    if up and not looks_like_asset_id(up):
        # 取用户提示前几个词作品类锚，避免整段提示词
        first = re.split(r"[,，。；;\n]", up, maxsplit=1)[0].strip()
        if first and not looks_like_asset_id(first):
            return first[:80]
    # upload_name 仅作最后手段，且必须不是资产 ID
    hint = str(analysis.get("upload_name_hint") or "").strip()
    if hint and not looks_like_asset_id(hint):
        return hint[:80]
    return fallback


def sanitize_analysis_product_names(analysis: dict) -> dict:
    """就地清洗 analysis 中的品名字段。"""
    if not isinstance(analysis, dict):
        return analysis
    for key in ("product_name_en", "product_name_zh", "product_name_es", "variant_label"):
        raw = str(analysis.get(key) or "").strip()
        if raw and looks_like_asset_id(raw):
            analysis[key] = _FALLBACK_NOUN if key.endswith("_en") else "商品"
    return analysis


def claim_is_empty(claim: Any) -> bool:
    text = str(claim or "").strip()
    if not text:
        return True
    low = text.lower()
    if low in ("«»", '""', "''", "—", "-", "n/a", "none", "null"):
        return True
    if "verified claim missing" in low:
        return True
    if re.fullmatch(r"[«»\"'\s]+", text):
        return True
    return False
