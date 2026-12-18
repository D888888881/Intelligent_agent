"""Prompt Compiler：去重压缩、预算控制、截断检测（送模前最后一关）。"""

from __future__ import annotations

import re
from typing import Any

# grsai / 多数图像 API 有效上限；留余量避免半句
PROMPT_API_MAX = 8000
PROMPT_SAFE_TARGET = 7600

_BLOCK_HEADERS = (
    "PRODUCT CONSISTENCY ENGINE",
    "SOLID VIRTUAL BACKGROUND LOCK",
    "BACKGROUND MODE LOCK",
    "USAGE PRODUCT INTEGRITY LOCK",
    "FOOTWEAR STRUCTURE LOCK",
    "BACKGROUND COLOR LOCK",
    "FRAME REGISTRY",
    "CREATIVE VISUAL DIRECTOR",
    "LISTING DESIGN SYSTEM",
)

_FINAL_CHECK = re.compile(r"FINAL CHECK[^.]*\.", re.I)


def _collapse_duplicate_blocks(text: str) -> tuple[str, int]:
    """同名大写锁块只保留首次出现。"""
    removed = 0
    out = text
    for header in _BLOCK_HEADERS:
        positions = [m.start() for m in re.finditer(re.escape(header), out)]
        if len(positions) < 2:
            continue
        # 从后往前删重复块（到下一全大写标题或结尾）
        for start in reversed(positions[1:]):
            rest = out[start:]
            m = re.match(
                rf"{re.escape(header)}[\s\S]*?(?=(?:{'|'.join(re.escape(h) for h in _BLOCK_HEADERS)})|\Z)",
                rest,
            )
            if not m:
                continue
            chunk = m.group(0)
            # 保留极短标记，避免误删
            if len(chunk) < 40:
                continue
            out = out[:start] + " " + out[start + len(chunk) :]
            removed += 1
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out, removed


def _trim_to_budget(text: str, max_chars: int) -> tuple[str, bool]:
    """优先在句子边界裁切；返回 (text, was_trimmed)。"""
    if len(text) <= max_chars:
        return text, False
    cut = text[:max_chars]
    # 尽量退到句号/分号
    for sep in (". ", "! ", "? ", "; ", " — ", "\n"):
        pos = cut.rfind(sep)
        if pos >= int(max_chars * 0.72):
            return cut[: pos + len(sep)].strip(), True
    return cut.rstrip(), True


def looks_truncated_mid_sentence(text: str) -> bool:
    """仅识别明确半截（已知砍尾样例 / 未闭合书名号），避免把正常句尾当截断。"""
    s = (text or "").rstrip()
    if not s:
        return False
    if s[-1] in ".!?…»\"')]:":
        return False
    # 未闭合 «…»
    if re.search(r"«[^»]*$", s):
        return True
    # 已知 8000 砍尾半句（用户反馈样例）
    if re.search(
        r"(?:Prefer a|dramatic mo|No real roo|Headline «Detalle que se nota)\s*$",
        s,
        re.I,
    ):
        return True
    # 末尾半词：短残片且不像完整英文词（≥2 字母的常见词尾不算）
    # 例：DESI / roo / mo — 极短残片
    m = re.search(r"\b([A-Za-z]{1,4})$", s)
    if m:
        frag = m.group(1).lower()
        # 完整功能词 / 常见合法句尾词 → 不判截断
        ok_tails = {
            "sku", "dna", "ok", "en", "or", "to", "in", "on", "at", "by", "of", "as",
            "is", "be", "only", "shot", "lock", "frame", "set", "use", "pack", "kit",
            "copy", "text", "grid", "soft", "hard", "warm", "cool", "true", "same",
            "hero", "none", "full", "face", "hand", "sink", "tube", "cap",
        }
        if frag in ok_tails:
            return False
        # 全大写残片（如 DESI）更像砍尾
        if m.group(1).isupper() and len(frag) <= 4:
            return True
        # 其它短残片不默认当截断（否则 "photography"/"clutter" 会被误杀）
    return False


_RICH_PIN_RE = re.compile(r"【RICH COPY PIN】[\s\S]*?【/RICH COPY PIN】")
_ING_PIN_RE = re.compile(r"【INGREDIENT NO-PRODUCT PIN】[\s\S]*?【/INGREDIENT NO-PRODUCT PIN】")


def compile_prompt_for_api(
    text: str,
    *,
    max_chars: int = PROMPT_API_MAX,
    target_chars: int = PROMPT_SAFE_TARGET,
) -> tuple[str, dict[str, Any]]:
    """
    编译送模 Prompt。
    - 去重锁块
    - 压缩到 safe target，硬上限 max_chars（句界裁切）
    - 保留 RICH COPY PIN / 成分禁品钉块（截断时钉回最前）
    - meta 记录是否 trim / 是否疑似半句
    """
    meta: dict[str, Any] = {
        "input_len": len(text or ""),
        "deduped_blocks": 0,
        "trimmed": False,
        "mid_sentence_risk": False,
        "output_len": 0,
        "max_chars": max_chars,
        "rich_pin_preserved": False,
        "ingredient_pin_preserved": False,
    }
    if not text:
        return "", meta

    # 抽出钉块，裁切后再强制钉回最前（成分禁品优先于文案）
    ing_pins = _ING_PIN_RE.findall(text)
    ing_pin = ing_pins[0].strip() if ing_pins else ""
    pins = _RICH_PIN_RE.findall(text)
    rich_pin = pins[0].strip() if pins else ""
    out = _ING_PIN_RE.sub(" ", text)
    out = _RICH_PIN_RE.sub(" ", out)
    out, n = _collapse_duplicate_blocks(out)
    meta["deduped_blocks"] = n

    # 多余 FINAL CHECK 只留最后一条
    checks = list(_FINAL_CHECK.finditer(out))
    if len(checks) > 1:
        for m in checks[:-1]:
            out = out.replace(m.group(0), " ", 1)
        out = re.sub(r"\s{2,}", " ", out).strip()

    head_pin = " ".join(p for p in (ing_pin, rich_pin) if p).strip()
    pin_budget = len(head_pin) + 2 if head_pin else 0
    body_target = max(1200, target_chars - pin_budget)
    body_max = max(1200, max_chars - pin_budget)

    if len(out) > body_target:
        out, trimmed = _trim_to_budget(out, body_target)
        meta["trimmed"] = trimmed
    if len(out) > body_max:
        out, trimmed = _trim_to_budget(out, body_max)
        meta["trimmed"] = meta["trimmed"] or trimmed

    if head_pin:
        out = f"{head_pin} {out}".strip()
        meta["rich_pin_preserved"] = bool(rich_pin)
        meta["ingredient_pin_preserved"] = bool(ing_pin)
        if len(out) > max_chars:
            # 极端情况：仍超长则保钉块、再砍正文
            body = out[len(head_pin) :].strip()
            body, _ = _trim_to_budget(body, max(400, max_chars - len(head_pin) - 1))
            out = f"{head_pin} {body}".strip()
            meta["trimmed"] = True

    meta["mid_sentence_risk"] = looks_truncated_mid_sentence(out)
    meta["output_len"] = len(out)
    # 若裁切后仍半句，再向后找回一个句号（若原文有）
    if meta["mid_sentence_risk"] and meta["trimmed"] and len(text) > len(out):
        # 尝试在 target 内找更早的完整句（保留钉块）
        if head_pin and out.startswith(head_pin):
            body = out[len(head_pin) :].strip()
            earlier, _ = _trim_to_budget(body[: max(0, len(body) - 40)] + ".", body_max)
            if earlier.endswith(".") and not looks_truncated_mid_sentence(earlier):
                out = f"{head_pin} {earlier}".strip()
                meta["mid_sentence_risk"] = False
                meta["output_len"] = len(out)
        else:
            earlier, _ = _trim_to_budget(out[: max(0, len(out) - 40)] + ".", max_chars)
            if earlier.endswith(".") and not looks_truncated_mid_sentence(earlier):
                out = earlier
                meta["mid_sentence_risk"] = False
                meta["output_len"] = len(out)
    return out, meta


def apply_compiler_to_plan(plan: dict, shot: dict, text: str) -> str:
    """编译并写入 plan.prompt_validation。"""
    compiled, meta = compile_prompt_for_api(text)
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
            entry["compiler"] = meta
            per[str(idx)] = entry
        if meta.get("mid_sentence_risk"):
            bag.setdefault("blocked_shots", [])
            if isinstance(bag["blocked_shots"], list) and idx not in bag["blocked_shots"]:
                bag["blocked_shots"].append(idx)
            bag.setdefault("block_reasons", {})
            if isinstance(bag["block_reasons"], dict):
                bag["block_reasons"][str(idx)] = "prompt_truncated_mid_sentence"
    return compiled
