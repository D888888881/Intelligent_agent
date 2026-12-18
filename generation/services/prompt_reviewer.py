"""最终 Prompt 审查器：不过审不送生图。"""

from __future__ import annotations

import re
from typing import Any

from generation.services.prompt_compiler import looks_truncated_mid_sentence
from generation.services.prompt_variables import claim_is_empty, looks_like_asset_id


def _idx(shot: dict) -> int:
    try:
        return int(shot.get("index") or 0)
    except (TypeError, ValueError):
        return 0


def review_shot_prompt(text: str, shot: dict | None, plan: dict | None) -> dict[str, Any]:
    """
    返回 {
      ok: bool,
      block: bool,
      reasons: list[str],
      checks: dict[str, bool],
    }
    """
    shot = shot if isinstance(shot, dict) else {}
    plan = plan if isinstance(plan, dict) else {}
    raw = text or ""
    idx = _idx(shot)
    reasons: list[str] = []
    checks: dict[str, bool] = {}

    # 1. 营销任务是否唯一（Registry role 或 marketing_task）
    role = (shot.get("frame_registry_role") or shot.get("role") or "").strip()
    checks["unique_mission"] = bool(role)
    if not role:
        reasons.append("missing_frame_role")

    # 2. 卖点是否有依据（图1/6 硬要求）
    task = shot.get("marketing_task") if isinstance(shot.get("marketing_task"), dict) else {}
    claim = (
        (task.get("name_en") if task else None)
        or shot.get("headline_es")
        or shot.get("assigned_primary_message_es")
        or ""
    )
    ev = (task.get("evidence_level") if task else None) or ""
    needs_claim = idx in (1, 6) or (shot.get("marketing_task_owns_prompt") and idx == 6)
    if needs_claim:
        empty = claim_is_empty(claim) or "verified claim missing" in raw.lower()
        checks["verified_claim"] = not empty and ev != "excluded"
        if empty:
            reasons.append("empty_verified_claim")
        if ev == "excluded":
            reasons.append("excluded_evidence_claim")
    else:
        checks["verified_claim"] = True

    # 3. 产品参考（有 DNA / 参考锁 / attach 暗示即可）
    has_ref = bool(
        "PRODUCT CONSISTENCY" in raw
        or "REFERENCE" in raw
        or plan.get("product_dna")
        or shot.get("identity_lock_en")
    )
    checks["product_reference"] = has_ref or idx == 0
    if not checks["product_reference"] and idx > 0:
        reasons.append("missing_product_reference")

    # 4. 背景是否冲突
    from generation.services.background_mode_enforce import background_mode

    mode = background_mode(plan)
    route = (shot.get("background_route") or "").strip()
    lifestyle_and_studio = bool(
        re.search(r"believable everyday|real bathroom|cozy everyday", raw, re.I)
        and re.search(r"no real room|SOLID VIRTUAL|no furniture,\s*no windows", raw, re.I)
    )
    checks["background_consistent"] = not lifestyle_and_studio
    if lifestyle_and_studio:
        reasons.append("background_conflict")
    if mode == "solid_virtual" and route == "real_lifestyle_scene":
        reasons.append("background_route_mismatch")
        checks["background_consistent"] = False

    # 5. 人物动作 vs 功能（软检查：图4/7 有人时需有 use/hold 词）
    if idx in (4, 7, 9) and shot.get("human_cast_mandatory"):
        ok_action = bool(
            re.search(r"\b(use|using|hold|holding|apply|brush|wear|worn|carry)\b", raw, re.I)
        )
        checks["human_action_ok"] = ok_action
        if not ok_action:
            reasons.append("weak_human_product_action")
    else:
        checks["human_action_ok"] = True

    # 6. 镜头利于产品（软）
    checks["camera_product_first"] = "hide the SKU" not in raw.lower()
    if not checks["camera_product_first"]:
        reasons.append("camera_hides_sku")

    # 7. 其他 Frame 残留（LEFT/RIGHT 出现在 value_demo）
    if (shot.get("frame4_variant") or plan.get("frame4_variant_id")) == "value_demonstration":
        if re.search(r"LEFT:\s*\w+", raw) and "VALUE DEMO" in raw:
            reasons.append("other_frame_residue_before_after")
            checks["no_foreign_frame_residue"] = False
        else:
            checks["no_foreign_frame_residue"] = True
    else:
        checks["no_foreign_frame_residue"] = True

    # 8. 错误图片 ID
    id_hit = looks_like_asset_id(raw) or bool(
        re.search(r"\bimg_v3_[a-z0-9_-]+\b", raw, re.I)
    )
    # 全文扫描资产 ID（更严）
    from generation.services.prompt_variables import scrub_asset_ids_in_text

    _, hits = scrub_asset_ids_in_text(raw)
    checks["no_asset_id_leak"] = not hits and not id_hit
    if hits or id_hit:
        reasons.append("asset_id_in_prompt")

    # 9. 空变量
    if re.search(r"«\s*»|VERIFIED [A-Z ]+:\s*«\s*»", raw):
        reasons.append("empty_guillemets")
        checks["no_empty_vars"] = False
    else:
        checks["no_empty_vars"] = True

    # 10. 截断（仅告警，不硬拦——误杀会导致整套不请求中转站）
    trunc = looks_truncated_mid_sentence(raw)
    checks["prompt_complete"] = not trunc
    if trunc:
        reasons.append("prompt_truncated_mid_sentence")

    # 硬拦收窄：仅空卖点（图1/6）与仍残留的资产 ID；其余记 reasons 不拦生图
    hard = {
        "empty_verified_claim",
        "excluded_evidence_claim",
        "asset_id_in_prompt",
    }
    if idx in (1, 6) and "empty_guillemets" in reasons:
        hard.add("empty_guillemets")
    block_reasons = [r for r in reasons if r in hard]
    block = bool(block_reasons)
    return {
        "ok": not block and not reasons,
        "block": block,
        "reasons": reasons,
        "block_reasons": block_reasons,
        "checks": checks,
        "index": idx,
    }


def should_block_generation(review: dict | None) -> bool:
    return bool(review and review.get("block"))


def apply_review_to_plan(plan: dict, shot: dict, text: str) -> dict[str, Any]:
    review = review_shot_prompt(text, shot, plan)
    if isinstance(plan, dict):
        bag = plan.setdefault("prompt_validation", {})
        if not isinstance(bag, dict):
            bag = {}
            plan["prompt_validation"] = bag
        idx = review.get("index") or 0
        per = bag.setdefault("by_shot", {})
        if isinstance(per, dict):
            entry = dict(per.get(str(idx)) or {})
            entry["review"] = review
            per[str(idx)] = entry
        if review.get("block"):
            bag.setdefault("blocked_shots", [])
            if isinstance(bag["blocked_shots"], list) and idx not in bag["blocked_shots"]:
                bag["blocked_shots"].append(idx)
            bag.setdefault("block_reasons", {})
            if isinstance(bag["block_reasons"], dict):
                bag["block_reasons"][str(idx)] = ",".join(review.get("block_reasons") or [])
    return review
