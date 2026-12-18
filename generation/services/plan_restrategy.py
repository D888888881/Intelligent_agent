"""步骤三：在已有 job 上重新分析卖点并更新策划（可选重新出图）。"""

from __future__ import annotations

from generation.models import GeneratedImage, GenerationJob
from generation.services.job_references import job_attachments
from generation.services.planner import analyze_product_for_plan, build_plan
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.shot_plan import normalize_shot_list
from generation.services.tk_mx_listing import format_step1_preview_markdown


def reoptimize_job_plan(
    job: GenerationJob,
    *,
    vision_model: str | None = None,
    regenerate_images: bool = False,
) -> dict:
    attachments = job_attachments(job)
    if not attachments:
        raise ValueError("缺少参考图，无法优化卖点")

    product_analysis = analyze_product_for_plan(
        attachments,
        job.prompt,
        vision_model=vision_model,
    )
    existing = job.plan_json or {}
    plan_template = existing.get("plan_template") or "auto"
    image_count = job.image_count or 9
    # 仅优化卖点会重跑分析，清掉手改锁
    if isinstance(product_analysis, dict):
        product_analysis = dict(product_analysis)
        old_profile = (existing.get("product_analysis") or {}).get("product_function_profile") or {}
        if isinstance(old_profile, dict) and old_profile.get("user_locked"):
            product_analysis.pop("product_function_profile", None)

    plan = build_plan(
        job.prompt,
        image_count,
        plan_template=plan_template,
        product_analysis=product_analysis,
        reference_attachment_count=len(attachments),
    )
    # 始终保持待确认，避免优化后策划被收起
    plan["awaiting_generation_confirm"] = True
    plan["plan_ready"] = True
    plan["user_prompt"] = job.prompt
    plan["image_model"] = existing.get("image_model") or plan.get("image_model")
    plan["cast_skin_preset"] = existing.get("cast_skin_preset") or plan.get("cast_skin_preset")
    plan["background_mode"] = existing.get("background_mode") or plan.get("background_mode") or "random"
    plan["frame4_mode"] = existing.get("frame4_mode") or plan.get("frame4_mode") or "auto"
    from generation.services.background_color import carry_background_color

    plan = carry_background_color(plan, existing)
    plan["visual_batch_index"] = existing.get("visual_batch_index", 0)

    from generation.services.listing_bundle import LISTING_PLAN_TEMPLATES

    if existing.get("marketplace_id"):
        from generation.services.marketplace_profiles import apply_marketplace_profile

        plan = apply_marketplace_profile(plan, existing.get("marketplace_id"))

    from generation.services.listing_copy_language import apply_prompt_on_image_language

    plan = apply_prompt_on_image_language(plan, job.prompt)

    if plan.get("plan_template") in LISTING_PLAN_TEMPLATES:
        from generation.services.listing_run_prepare import prepare_listing_plan_for_generation

        plan = prepare_listing_plan_for_generation(plan, job=job)
        plan["awaiting_generation_confirm"] = True
        plan["plan_ready"] = True
        plan["planning_summary"] = format_step1_preview_markdown(plan)
    elif plan.get("plan_template") == "reference_guided":
        from generation.services.reference_director import format_reference_guided_preview_markdown

        plan["planning_summary"] = format_reference_guided_preview_markdown(plan)
    elif plan.get("plan_template") == "user_brief_direct":
        from generation.services.user_brief_direct import (
            build_user_brief_direct_plan,
            format_user_brief_direct_preview_markdown,
        )

        rebuilt = build_user_brief_direct_plan(
            job.prompt,
            image_count,
            plan.get("product_identity") or plan.get("identity_lock") or "",
            plan.get("product_analysis") or product_analysis,
            reference_attachment_count=len(attachments),
        )
        plan.update(rebuilt)
        plan["awaiting_generation_confirm"] = True
        plan["plan_ready"] = True
        plan["planning_summary"] = format_user_brief_direct_preview_markdown(plan)

    shots = normalize_shot_list(plan.get("shots") or [], image_count, job.prompt)
    plan["shots"] = shots
    plan["awaiting_generation_confirm"] = True
    plan["plan_ready"] = True
    job.plan_json = plan
    job.image_count = len(shots) or image_count
    job.save(update_fields=["plan_json", "image_count"])

    for shot in shots:
        idx = int(shot.get("index", 0))
        if idx <= 0:
            continue
        gen_img, _ = GeneratedImage.objects.get_or_create(
            job=job,
            index=idx,
            defaults={"prompt": shot.get("prompt_en", job.prompt)},
        )
        final_prompt = build_shot_generation_prompt(shot, plan, attach_reference=True)
        gen_img.prompt = final_prompt
        if regenerate_images:
            gen_img.status = GeneratedImage.Status.PENDING
            gen_img.error_message = ""
            gen_img.save(update_fields=["prompt", "status", "error_message"])
        else:
            gen_img.save(update_fields=["prompt"])

    from generation.tasks import _update_assistant_message_after_plan

    if job.conversation_id:
        _update_assistant_message_after_plan(job, plan, awaiting_confirm=True)
    return plan
