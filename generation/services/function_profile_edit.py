"""策划确认阶段：手动修改产品功能理解。"""

from __future__ import annotations

from generation.models import GeneratedImage, GenerationJob
from generation.services.listing_bundle import LISTING_PLAN_TEMPLATES, is_listing_ecommerce_plan
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.shot_plan import normalize_shot_list


_EDITABLE = (
    "identity_name",
    "category_l2",
    "form",
    "core_job",
    "mechanism",
    "frame4_zh",
    "image_direction",
    "clarifying_question",
)


def _split_claims(value) -> list[str]:
    if isinstance(value, list):
        items = value
    else:
        text = str(value or "").strip()
        if not text:
            return []
        items = []
        for part in text.replace("\n", "、").replace(",", "、").replace("，", "、").replace(";", "、").split("、"):
            part = part.strip()
            if part:
                items.append(part)
    out: list[str] = []
    for item in items:
        text = str(item).strip()[:80]
        if text and text not in out:
            out.append(text)
    return out[:8]


def apply_manual_function_profile_edits(plan: dict, edits: dict | None) -> dict:
    """把用户手改写回档案，并标记 user_locked，避免后续 stamp 冲掉。"""
    if not isinstance(plan, dict):
        return plan
    edits = edits or {}
    plan = dict(plan)
    analysis = dict(plan.get("product_analysis") or {})
    profile = dict(analysis.get("product_function_profile") or {})
    if not profile:
        profile = {
            "grade": "B",
            "lock_zone": True,
            "zone": analysis.get("application_zone") or "generic",
            "category_l1": "商品",
            "category_l2": "待确认",
            "form": "以实拍为准",
            "core_job": "完成用户确认的用途",
            "mechanism": "按用户说明使用",
            "image_direction": "完整外观、看得见的细节",
            "limitations": [
                "不把这个商品画成另一种商品",
                "不写治愈类承诺",
                "容量和成分数字只使用包装或用户写明的内容",
            ],
        }

    for key in _EDITABLE:
        if key not in edits:
            continue
        value = edits.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if key == "clarifying_question" and not text:
            profile.pop("clarifying_question", None)
            continue
        if text:
            profile[key] = text[:300]

    if "inferred_selling_points" in edits:
        claims = _split_claims(edits.get("inferred_selling_points"))
        profile["inferred_selling_points"] = claims
        # 手改中文卖点同时作为优先卖点
        profile["user_claims"] = list(claims)

    if "on_image_claims_es" in edits:
        profile["on_image_claims_es"] = _split_claims(edits.get("on_image_claims_es"))
    if "on_image_claims_pt" in edits:
        profile["on_image_claims_pt"] = _split_claims(edits.get("on_image_claims_pt"))

    if "core_job" in edits and str(edits.get("core_job") or "").strip():
        profile["core_job_en"] = str(edits.get("core_job")).strip()[:300]

    profile["user_locked"] = True
    profile["lock_zone"] = True
    profile["grade"] = profile.get("grade") or "B"
    if profile.get("grade") == "C":
        profile["grade"] = "B"
    profile["product_named"] = True
    verified = list(profile.get("verified_facts") or [])
    note = "用户已手动确认产品理解"
    if note not in verified:
        verified = [note, *[v for v in verified if v]][:4]
    profile["verified_facts"] = verified

    analysis["product_function_profile"] = profile
    analysis["primary_function"] = f"{profile.get('core_job')} | {profile.get('core_job_en') or profile.get('core_job')}"
    analysis["key_selling_points"] = [
        *profile.get("user_claims", []),
        *[
            item
            for item in profile.get("inferred_selling_points") or []
            if item not in (profile.get("user_claims") or [])
        ],
    ]
    if profile.get("on_image_claims_es"):
        analysis["spanish_headlines"] = list(profile["on_image_claims_es"])[:8]
    plan["product_analysis"] = analysis
    plan["function_profile_user_locked"] = True
    return plan


def refresh_plan_after_function_edit(job: GenerationJob, plan: dict) -> dict:
    """手改后刷新 USP、预览与槽位提示词，保持待确认状态。"""
    plan = dict(plan)
    plan["awaiting_generation_confirm"] = True
    plan["plan_ready"] = True
    plan["user_prompt"] = plan.get("user_prompt") or job.prompt

    if is_listing_ecommerce_plan(plan) or (plan.get("plan_template") or "") in LISTING_PLAN_TEMPLATES:
        from generation.services.listing_run_prepare import prepare_listing_plan_for_generation

        plan = prepare_listing_plan_for_generation(plan, job=job)
        plan["awaiting_generation_confirm"] = True
        plan["plan_ready"] = True
        from generation.services.tk_mx_listing import format_step1_preview_markdown

        plan["planning_summary"] = format_step1_preview_markdown(plan)
    else:
        from generation.services.planner import _planning_summary_text

        plan["planning_summary"] = _planning_summary_text(
            plan.get("shots") or [],
            plan.get("product_analysis") or {},
            plan.get("ecommerce_strategy"),
        )

    shots = normalize_shot_list(plan.get("shots") or [], job.image_count or 9, job.prompt)
    plan["shots"] = shots
    job.plan_json = plan
    job.image_count = len(shots) or job.image_count
    job.save(update_fields=["plan_json", "image_count"])

    for shot in shots:
        idx = int(shot.get("index") or 0)
        if idx <= 0:
            continue
        gen_img, _ = GeneratedImage.objects.get_or_create(
            job=job,
            index=idx,
            defaults={"prompt": shot.get("prompt_en", job.prompt)},
        )
        gen_img.prompt = build_shot_generation_prompt(shot, plan, attach_reference=True)
        gen_img.save(update_fields=["prompt"])

    from generation.tasks import _update_assistant_message_after_plan

    if job.conversation_id:
        _update_assistant_message_after_plan(job, plan, awaiting_confirm=True)
    return plan


def save_function_profile_edits(job: GenerationJob, edits: dict) -> dict:
    if job.status == GenerationJob.Status.RUNNING:
        raise ValueError("任务正在生图，请稍后再改产品理解")
    plan = dict(job.plan_json or {})
    if not plan:
        raise ValueError("还没有策划结果，无法修改")
    plan = apply_manual_function_profile_edits(plan, edits)
    return refresh_plan_after_function_edit(job, plan)
