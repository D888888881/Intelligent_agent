"""生成后产品一致性质检：识图对比参考图，不合格则给出纠偏指令供重生成。

设计原则
- 失败开放：识图/网络异常一律放行，绝不因质检拖垮出图。
- 只管「产品是否走样」，不评价构图美感。
- 重试时在原 prompt 前追加 QA 纠偏块，并保留得分最高的一版。
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Callable

from Intelligent_agent.model_catalog import fidelity_config

logger = logging.getLogger(__name__)

FIDELITY_JUDGE_PROMPT = """You are a strict e-commerce product QA inspector.
The FIRST images are REFERENCE photos of the real product (the ground truth).
The LAST image is an AI-GENERATED marketing image that must show the SAME product.

Compare the product in the generated image against the reference photos. Ignore background, model,
lighting, text overlays and composition — judge ONLY the product itself.

Check: overall silhouette & proportions, part count (straps/handles/zippers/buckles/soles/etc.),
part positions, colour blocking & colour shade, material/finish (matte/gloss/texture), pattern/logo
placement, and any invented / missing / merged / warped parts. Also judge whether the product is
clearly visible (not hidden, not tiny).

For ANY product held, worn, or used by a person: compare part count and topology to the reference
(straps, handles, pumps, caps, buttons, seams, screws). Wrong part count, merged/melted/extra/missing
parts, or a redesigned silhouette are ALWAYS severity=critical and type=part_count (or warped).
For footwear on a model's foot: COUNT the straps/bands; wrong strap count is always critical.

Reply with ONE JSON object only, no markdown:
{
  "same_product": true|false,
  "score": 0-100,                      // 100 = indistinguishable from reference
  "product_visible": true|false,
  "observed_strap_count": null|number, // if footwear straps are visible, the count you see
  "distortions": [
    {"type": "shape|proportion|part_count|part_position|colour|material|pattern_logo|extra_part|missing_part|warped|occluded|too_small",
     "severity": "critical|minor",
     "detail": "short, concrete, English"}
  ],
  "fix_en": "one or two imperative sentences telling the image model exactly what to correct"
}
Rules: critical = a shopper would say 'this is not the product I saw'. Wrong strap/part count is
always critical. If the generated image contains no recognisable product, same_product=false and score<=20."""


@dataclass
class FidelityResult:
    passed: bool = True
    score: int = 100
    same_product: bool = True
    product_visible: bool = True
    distortions: list[dict] = field(default_factory=list)
    fix_en: str = ""
    checked: bool = False  # False = 跳过/异常放行
    error: str = ""

    def summary(self) -> str:
        if not self.checked:
            return f"skipped({self.error})" if self.error else "skipped"
        issues = "; ".join(
            f"{d.get('severity', '?')}:{d.get('type', '?')}" for d in self.distortions[:6]
        )
        return f"score={self.score} passed={self.passed} issues=[{issues}]"


def fidelity_enabled() -> bool:
    return bool(fidelity_config()["enabled"])


def fidelity_threshold() -> int:
    return int(fidelity_config()["threshold"])


def fidelity_max_retries() -> int:
    return max(0, int(fidelity_config()["max_retries"]))


def shot_needs_fidelity_check(shot: dict, plan: dict | None = None, *, has_reference: bool) -> bool:
    """有参考图、且画面里含完整产品的镜头才质检。

    总质检开关关闭时：使用/场景镜（全品类）与鞋带专项仍自动质检，避免手持/穿着把 SKU 画歪。
    """
    if not has_reference:
        return False
    if str(shot.get("reference_mode") or "identity").strip().lower() == "none":
        if not (shot.get("footwear_strap_qa") or shot.get("usage_product_qa")):
            return False
    if (
        shot.get("ingredient_composition_only")
        or shot.get("material_composition_only")
        or (shot.get("frame3_variant") or "") in ("ingredient_composition", "material_composition")
        or (shot.get("frame5_variant") or "") in ("ingredient_composition", "material_composition")
    ):
        return False
    if fidelity_enabled():
        return True
    # 总开关关闭：使用场景保真 / 鞋带条数仍跑
    plan = plan or {}
    try:
        from generation.services.usage_product_integrity import shot_needs_usage_product_qa

        if shot_needs_usage_product_qa(shot, plan, has_reference=has_reference):
            return True
    except Exception:  # noqa: BLE001
        pass
    try:
        from generation.services.footwear_structure import shot_needs_footwear_strap_qa

        if shot_needs_footwear_strap_qa(shot, plan, has_reference=has_reference):
            return True
    except Exception:  # noqa: BLE001
        pass
    return bool(shot.get("usage_product_qa") or shot.get("footwear_strap_qa"))


def _to_data_url(raw: bytes, mime_hint: str = "image/png") -> str:
    from generation.services.grsai import _bytes_to_data_url, _optimize_image_bytes

    optimized, mime = _optimize_image_bytes(raw, mime_hint=mime_hint)
    return _bytes_to_data_url(optimized, mime)


def reference_data_urls_for_shot(job, shot: dict, limit: int = 3) -> list[str]:
    from generation.services.job_references import job_attachments, order_attachments_for_shot

    atts = order_attachments_for_shot(job_attachments(job), shot)[:limit]
    if not atts and getattr(job, "reference_attachment", None):
        atts = [job.reference_attachment]
    urls: list[str] = []
    for att in atts:
        try:
            with att.file.open("rb") as f:
                urls.append(_to_data_url(f.read(), att.mime_type or "image/png"))
        except Exception as exc:  # noqa: BLE001
            logger.warning("fidelity: cannot read reference %s: %s", getattr(att, "id", "?"), exc)
    return urls


def _parse_judge_json(raw: str) -> dict:
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            raise
        data = json.loads(m.group(0))
    return data if isinstance(data, dict) else {}


def _default_vision_call(
    reference_urls: list[str],
    generated_url: str,
    dna_text: str,
    structure_hint: str = "",
) -> str:
    from chat.services.openai_client import get_openai_client, is_chat_configured
    from chat.services.vision import _vision_chat_create
    from Intelligent_agent.model_catalog import resolve_vision_model

    if not is_chat_configured():
        raise RuntimeError("chat api not configured")
    text = FIDELITY_JUDGE_PROMPT
    if dna_text:
        text += f"\n\nProduct DNA hints (must hold): {dna_text[:700]}"
    if structure_hint:
        text += f"\n\n{structure_hint[:500]}"
    parts: list[dict] = [{"type": "text", "text": text}]
    for u in reference_urls:
        parts.append({"type": "image_url", "image_url": {"url": u}})
    parts.append({"type": "image_url", "image_url": {"url": generated_url}})
    resp = _vision_chat_create(
        get_openai_client(),
        model=resolve_vision_model(None),
        messages=[{"role": "user", "content": parts}],
        max_tokens=700,
        temperature=0,
    )
    choices = getattr(resp, "choices", None) or []
    if not choices:
        raise RuntimeError("vision returned nothing")
    return (choices[0].message.content or "").strip()


def _expected_strap_count(structure_hint: str, plan_structure: dict | None) -> int | None:
    if isinstance(plan_structure, dict) and plan_structure.get("strap_count"):
        try:
            return int(plan_structure["strap_count"])
        except (TypeError, ValueError):
            pass
    m = re.search(r"exactly\s+(\d+)\s+straps?", structure_hint or "", re.I)
    return int(m.group(1)) if m else None


def evaluate_fidelity(
    reference_urls: list[str],
    generated_bytes: bytes,
    *,
    dna_text: str = "",
    structure_hint: str = "",
    footwear_structure: dict | None = None,
    threshold: int | None = None,
    vision_call: Callable[..., str] | None = None,
) -> FidelityResult:
    """对比参考图与成图。任何异常 → checked=False, passed=True（失败开放）。"""
    if not reference_urls or not generated_bytes:
        return FidelityResult(checked=False, error="no refs or image")
    thr = fidelity_threshold() if threshold is None else threshold
    try:
        gen_url = _to_data_url(generated_bytes)
        if vision_call is None:
            raw = _default_vision_call(reference_urls, gen_url, dna_text, structure_hint)
        else:
            try:
                raw = vision_call(reference_urls, gen_url, dna_text, structure_hint)
            except TypeError:
                raw = vision_call(reference_urls, gen_url, dna_text)
        data = _parse_judge_json(raw)
    except Exception as exc:  # noqa: BLE001
        logger.warning("product fidelity check skipped: %s", exc)
        return FidelityResult(checked=False, error=str(exc)[:120])

    try:
        score = int(float(data.get("score", 0)))
    except (TypeError, ValueError):
        score = 0
    score = max(0, min(100, score))
    distortions = [d for d in (data.get("distortions") or []) if isinstance(d, dict)]
    same = bool(data.get("same_product", score >= thr))
    visible = bool(data.get("product_visible", True))

    # 鞋带条数：与结构卡不一致 → 强制 critical
    expected = _expected_strap_count(structure_hint, footwear_structure)
    observed = data.get("observed_strap_count")
    try:
        observed_n = int(observed) if observed is not None else None
    except (TypeError, ValueError):
        observed_n = None
    if expected and observed_n is not None and observed_n != expected:
        distortions.append(
            {
                "type": "part_count",
                "severity": "critical",
                "detail": f"observed {observed_n} straps, expected exactly {expected}",
            }
        )
        same = False
        score = min(score, 55)
        if not (data.get("fix_en") or "").strip():
            data["fix_en"] = (
                f"Redraw the shoe with exactly {expected} separate straps matching the reference; "
                "do not merge or drop straps."
            )

    critical = any(str(d.get("severity", "")).lower() == "critical" for d in distortions)
    # part_count 一律按 critical 处理
    if any(str(d.get("type", "")).lower() == "part_count" for d in distortions):
        for d in distortions:
            if str(d.get("type", "")).lower() == "part_count":
                d["severity"] = "critical"
        critical = True
        same = False

    passed = same and visible and score >= thr and not critical
    return FidelityResult(
        passed=passed,
        score=score,
        same_product=same,
        product_visible=visible,
        distortions=distortions,
        fix_en=str(data.get("fix_en") or "").strip(),
        checked=True,
    )


def build_fidelity_correction_block(result: FidelityResult, attempt: int) -> str:
    """重生成时前置的纠偏块（英文，面向生图模型）。"""
    issues = "; ".join(
        str(d.get("detail") or d.get("type") or "").strip()
        for d in result.distortions[:5]
        if (d.get("detail") or d.get("type"))
    )
    lines = [
        f"QA CORRECTION (retry {attempt}) — the previous render did NOT match the reference product "
        f"(fidelity {result.score}/100).",
    ]
    if issues:
        lines.append(f"Detected problems: {issues}.")
    if result.fix_en:
        lines.append(f"Fix: {result.fix_en}")
    if not result.product_visible:
        lines.append(
            "Make the product larger, unobstructed and clearly visible (at least ~35% of the frame)."
        )
    lines.append(
        "Re-render the same scene, but copy the product from the reference photo EXACTLY: identical "
        "silhouette, proportions, part count and positions, colours and material. Simplify the pose or "
        "camera angle if needed so the product stays undistorted — the product matters more than the scene."
    )
    if any(str(d.get("type", "")).lower() == "part_count" for d in result.distortions):
        lines.append(
            "PART COUNT FIX — Recount straps/bands against the reference photo before drawing. "
            "Each strap must stay separate; never fuse straps and never add an ankle/heel strap "
            "that is not on the reference (that is how 4 straps become 5). "
            "Use a calm planted-foot 3/4 angle; no mid-stride kick."
        )
    return " ".join(lines) + "\n\n"


def run_with_fidelity_loop(
    *,
    generate: Callable[[str], Any],
    prompt: str,
    check: Callable[[Any], FidelityResult],
    max_retries: int | None = None,
    on_log: Callable[[str], None] | None = None,
) -> tuple[Any, FidelityResult, list[FidelityResult]]:
    """生成→质检→纠偏重试；返回 (最佳成图, 最佳结果, 历次结果)。generate/check 由调用方注入，便于测试。"""
    retries = fidelity_max_retries() if max_retries is None else max_retries
    history: list[FidelityResult] = []
    best: tuple[Any, FidelityResult] | None = None
    cur_prompt = prompt
    for attempt in range(retries + 1):
        try:
            out = generate(cur_prompt)
        except Exception:
            if best is None:
                raise
            if on_log:
                on_log(f"attempt={attempt} regenerate failed — keep best score={best[1].score}")
            break  # 重试生成失败：保留已有最佳版本
        res = check(out)
        history.append(res)
        if on_log:
            on_log(f"attempt={attempt} {res.summary()}")
        if not res.checked or res.passed:
            return out, res, history
        if best is None or res.score > best[1].score:
            best = (out, res)
        if attempt < retries:
            cur_prompt = build_fidelity_correction_block(res, attempt + 1) + prompt
    assert best is not None
    return best[0], best[1], history
