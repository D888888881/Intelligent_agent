"""单槽位套图修复：商品原图 + 当前成图双参考，生成候选后再由用户确认替换。

修图逻辑由 image_retouch_engine 负责（意图解析 / 模式编译 / 无变化验收重试）。
"""

from __future__ import annotations

import logging

from django.core.files.base import ContentFile

from generation.models import GeneratedImage, GenerationJob, SlotRefineCandidate
from generation.services.grsai import GrsaiError, attachment_to_image_payload, storage_file_to_image_payload
from generation.services.image_gen import generate_image_file
from generation.services.image_retouch_engine import (
    EditIntent,
    MODE_PRODUCT_FIX,
    MODE_SCALE,
    RETOUCH_AVOID,
    accept_retouch_result,
    boost_intent_for_retry,
    compile_retouch_prompt,
    is_product_consistency_edit,
    is_scale_edit_request,
    parse_edit_intent,
    parse_scale_ops,
    scale_magnitude_phrase,
    scrub_identity_noise,
)
from generation.services.image_text_policy import on_image_text_mandate_for_plan
from generation.services.model_strategy import model_family
from generation.services.prompt_builder import is_reference_refusal_error, is_violation_error

logger = logging.getLogger(__name__)

# Backward-compatible aliases for older imports / tests.
SLOT_REFINE_AVOID = RETOUCH_AVOID
_scrub_identity_noise = scrub_identity_noise
_is_scale_edit_request = is_scale_edit_request
_is_product_consistency_edit = is_product_consistency_edit
_parse_scale_ops = parse_scale_ops
_scale_magnitude_phrase = scale_magnitude_phrase

MAX_RETOUCH_RETRIES = 2  # initial attempt + up to 2 boosted retries


def _shot_for_index(plan: dict, index: int) -> dict | None:
    for shot in plan.get("shots") or []:
        if int(shot.get("index") or 0) == index:
            return shot
    return None


def _identity_snippet(plan: dict, *, max_len: int = 800) -> str:
    identity = scrub_identity_noise(
        plan.get("identity_lock") or plan.get("product_identity") or plan.get("subject_lock") or ""
    )
    if not identity:
        return ""
    cap = max(200, max_len)
    return f"SKU identity (when product is visible): {identity[:cap]}"


def _scale_edit_directive(user_prompt: str, *, ref_layout: str = "sku_first") -> str:
    """Compat wrapper — prefer compile_retouch_prompt via parse_edit_intent."""
    intent = parse_edit_intent(user_prompt)
    if intent.mode != MODE_SCALE:
        return ""
    return compile_retouch_prompt(intent, ref_layout=ref_layout)


def _product_consistency_directive(user_prompt: str, *, ref_layout: str = "sku_first") -> str:
    intent = parse_edit_intent(user_prompt)
    if intent.mode != MODE_PRODUCT_FIX:
        return ""
    return compile_retouch_prompt(intent, ref_layout=ref_layout)


def _plan_identity_lock(plan: dict) -> str:
    return scrub_identity_noise(
        plan.get("identity_lock") or plan.get("product_identity") or plan.get("subject_lock") or ""
    )


def build_slot_refine_prompt(
    *,
    user_prompt: str,
    job: GenerationJob,
    slot_index: int,
    image_model: str | None = None,
    mode: str = "standard",
    ref_layout: str = "sku_first",
    reference_mode: str = "dual",
    reference_count: int = 1,
    intent: EditIntent | None = None,
) -> str:
    user = (user_prompt or "").strip()
    plan = job.plan_json or {}
    shot = _shot_for_index(plan, slot_index) or {}
    role = (shot.get("marketing_pillar") or shot.get("role") or "").strip()
    locale = plan.get("locale") or ""
    family = model_family(image_model)

    if reference_mode == "upload_only":
        n = max(1, int(reference_count or 1))
        order = ", ".join(f"image {i} = 图{i}" for i in range(1, n + 1))
        parts: list[str] = []
        if family == "gpt_image":
            parts.append(
                f"The images array contains {n} user-uploaded reference(s) in upload order ({order}). "
                "Generate a new listing photograph — do not ask for more images."
            )
        parts.append(
            f"New listing frame #{slot_index} from the uploaded references + prompt "
            "(not in-place retouch of a prior frame)."
        )
        parts.append(on_image_text_mandate_for_plan(plan))
        parts.append(
            f"REFERENCE ORDER — {order}. When the user says 图1/图2 or image 1/image 2, "
            "use this order. If they say 图1 is the product and 图2 is the design/layout to imitate, "
            "lock product identity (shape, label, colors) to image 1 and copy composition, layout, "
            "and typography placement from image 2. Do not swap those roles."
        )
        parts.append(
            f"User creative direction (apply visually; do NOT print as on-image text): {user}"
        )
        parts.append(
            "Use only these uploaded references. Do not assume a separate product packshot or a prior listing frame."
        )
        parts.append(
            "Output: one photorealistic full-frame photo. No collage. No instructional text in the image."
        )
        if locale:
            parts.append(
                f"If marketing copy appears, use locale {locale} short callouts only when the prompt asks."
            )
        parts.append(f"Avoid: {SLOT_REFINE_AVOID}")
        return " ".join(parts)

    edit_intent = intent or parse_edit_intent(user)
    return compile_retouch_prompt(
        edit_intent,
        slot_index=slot_index,
        role=role,
        locale=locale,
        identity_lock=_plan_identity_lock(plan),
        ref_layout=ref_layout,
        image_family=family or "",
        runtime_mode=mode,
    )


def _image_model_for_job(job: GenerationJob) -> str:
    plan = job.plan_json or {}
    from django.conf import settings

    return plan.get("image_model") or settings.GRSAI_IMAGE_MODEL


def _image_model_for_candidate(candidate: SlotRefineCandidate) -> str:
    from Intelligent_agent.model_catalog import resolve_image_model

    if (candidate.image_model or "").strip():
        return resolve_image_model(candidate.image_model)
    return _image_model_for_job(candidate.job)


def _aspect_for_job(job: GenerationJob) -> str:
    return (job.plan_json or {}).get("aspect_ratio") or "1:1"


def _upload_reference_attachments(candidate: SlotRefineCandidate):
    from generation.services.job_references import normalize_attachment_id_list
    from uploads.models import Attachment

    ids = normalize_attachment_id_list(getattr(candidate, "reference_attachment_ids", None))
    if not ids and candidate.reference_attachment_id:
        ids = [int(candidate.reference_attachment_id)]
    if not ids:
        return []
    found = {
        a.id: a
        for a in Attachment.objects.filter(pk__in=ids, user_id=candidate.user_id)
    }
    return [found[i] for i in ids if found.get(i) and found[i].file]


def _slot_refine_reference_images(
    job: GenerationJob,
    gen_img: GeneratedImage,
    *,
    candidate: SlotRefineCandidate | None = None,
) -> list[str]:
    if candidate and (candidate.reference_mode or "") == "upload_only":
        atts = _upload_reference_attachments(candidate)
        if not atts:
            raise GrsaiError("缺少新上传参考图")
        return [attachment_to_image_payload(a) for a in atts]

    from generation.services.job_references import job_attachments

    attachments = job_attachments(job)
    if not attachments and job.reference_attachment:
        attachments = [job.reference_attachment]
    if not attachments:
        raise GrsaiError("任务缺少商品原图参考，无法修复")
    from generation.services.job_references import max_ref_images_per_grsai_request

    cap = max(1, max_ref_images_per_grsai_request() - 1)
    product_payloads = [attachment_to_image_payload(a) for a in attachments[:cap]]
    slot_payload = storage_file_to_image_payload(gen_img.file)
    return product_payloads + [slot_payload]


def _read_base_canvas_bytes(gen_img: GeneratedImage) -> bytes:
    with gen_img.file.open("rb") as f:
        return f.read()


def _generate_slot_refine_file(
    *,
    job: GenerationJob,
    slot_index: int,
    user_prompt: str,
    image_model: str,
    aspect: str,
    gen_img: GeneratedImage,
    candidate: SlotRefineCandidate | None = None,
) -> ContentFile:
    ref_mode = (candidate.reference_mode if candidate else "dual") or "dual"
    refs = _slot_refine_reference_images(job, gen_img, candidate=candidate)
    ref_purpose = "slot_refine_upload" if ref_mode == "upload_only" else "slot_refine"
    intent = parse_edit_intent(user_prompt) if ref_mode != "upload_only" else None

    def _prompt_for(edit_intent: EditIntent | None, runtime_mode: str = "standard") -> str:
        return build_slot_refine_prompt(
            user_prompt=user_prompt,
            job=job,
            slot_index=slot_index,
            image_model=image_model,
            mode=runtime_mode,
            reference_mode=ref_mode,
            reference_count=len(refs),
            intent=edit_intent,
        )

    def _call(body: str) -> ContentFile:
        return generate_image_file(
            body,
            slot_index,
            job.id,
            reference_images=refs,
            aspect_ratio=aspect,
            image_model=image_model,
            reference_purpose=ref_purpose,
        )

    def _call_with_fallbacks(edit_intent: EditIntent | None) -> ContentFile:
        prompt_body = _prompt_for(edit_intent, "standard")
        try:
            return _call(prompt_body)
        except Exception as exc:
            if is_reference_refusal_error(exc):
                return _call(_prompt_for(edit_intent, "forced_attach"))
            if is_violation_error(exc):
                return _call(_prompt_for(edit_intent, "moderation_safe"))
            if isinstance(exc, GrsaiError):
                raise
            raise GrsaiError(str(exc)) from exc

    # upload_only: no base-canvas acceptance loop
    if ref_mode == "upload_only" or intent is None:
        return _call_with_fallbacks(None)

    base_bytes = _read_base_canvas_bytes(gen_img)
    current_intent = intent
    last_file: ContentFile | None = None
    last_accept_reason = ""

    for attempt in range(MAX_RETOUCH_RETRIES + 1):
        content_file = _call_with_fallbacks(current_intent)
        last_file = content_file
        after_bytes = content_file.read()
        content_file.seek(0)
        verdict = accept_retouch_result(base_bytes, after_bytes, current_intent)
        logger.info(
            "slot refine accept job=%s slot=%s mode=%s intensity=%s attempt=%s ok=%s mad=%.2f edge=%.2f",
            job.id,
            slot_index,
            current_intent.mode,
            current_intent.intensity,
            attempt,
            verdict.ok,
            verdict.mad,
            verdict.edge_mad,
        )
        if verdict.ok:
            return content_file
        last_accept_reason = verdict.reason
        if attempt >= MAX_RETOUCH_RETRIES:
            break
        current_intent = boost_intent_for_retry(current_intent)
        logger.info(
            "slot refine retry boost job=%s slot=%s -> intensity=%s",
            job.id,
            slot_index,
            current_intent.intensity,
        )

    # Still return best effort so the user can review; surface reason in logs.
    logger.warning(
        "slot refine accepted with residual no-change risk job=%s slot=%s reason=%s",
        job.id,
        slot_index,
        last_accept_reason,
    )
    assert last_file is not None
    return last_file


def run_slot_refine_candidate(candidate_id: int) -> None:
    candidate = (
        SlotRefineCandidate.objects.select_related(
            "job",
            "job__reference_attachment",
            "reference_attachment",
            "user",
        )
        .filter(pk=candidate_id)
        .first()
    )
    if not candidate or candidate.status in (
        SlotRefineCandidate.Status.APPLIED,
        SlotRefineCandidate.Status.DISCARDED,
    ):
        return

    job = candidate.job
    slot_index = candidate.slot_index
    gen_img = GeneratedImage.objects.filter(job=job, index=slot_index).first()
    if not gen_img or not gen_img.file:
        candidate.status = SlotRefineCandidate.Status.FAILED
        candidate.error_message = "该槽位尚无可用成图"
        candidate.save(update_fields=["status", "error_message"])
        return

    ref_mode = (candidate.reference_mode or "dual").strip()
    if ref_mode == "upload_only":
        if not _upload_reference_attachments(candidate):
            candidate.status = SlotRefineCandidate.Status.FAILED
            candidate.error_message = "缺少新上传参考图"
            candidate.save(update_fields=["status", "error_message"])
            return
    elif not job.reference_attachment:
        from generation.services.job_references import job_attachment_ids

        if not job_attachment_ids(job):
            candidate.status = SlotRefineCandidate.Status.FAILED
            candidate.error_message = "任务缺少商品原图参考，无法修复"
            candidate.save(update_fields=["status", "error_message"])
            return

    candidate.status = SlotRefineCandidate.Status.RUNNING
    candidate.error_message = ""
    candidate.save(update_fields=["status", "error_message"])
    intent = parse_edit_intent(candidate.prompt or "")
    logger.info(
        "slot refine calling image api candidate=%s job=%s slot=%s mode=%s retouch=%s/%s model=%s",
        candidate.id,
        job.id,
        slot_index,
        ref_mode,
        intent.mode,
        intent.intensity,
        (candidate.image_model or "").strip(),
    )

    try:
        image_model = _image_model_for_candidate(candidate)
        aspect = _aspect_for_job(job)
        content_file = _generate_slot_refine_file(
            job=job,
            slot_index=slot_index,
            user_prompt=candidate.prompt,
            image_model=image_model,
            aspect=aspect,
            gen_img=gen_img,
            candidate=candidate,
        )
        from Intelligent_agent.media_store import save_image_field

        save_image_field(
            candidate.file,
            f"job{job.id}_slot{slot_index}_c{candidate.id}.png",
            content_file,
        )
        candidate.status = SlotRefineCandidate.Status.SUCCEEDED
        candidate.save(update_fields=["status", "file"])
    except GrsaiError as exc:
        candidate.status = SlotRefineCandidate.Status.FAILED
        candidate.error_message = str(exc)
        candidate.save(update_fields=["status", "error_message"])
    except Exception as exc:
        candidate.status = SlotRefineCandidate.Status.FAILED
        candidate.error_message = str(exc)[:2000]
        candidate.save(update_fields=["status", "error_message"])


def apply_slot_refine_candidate(candidate: SlotRefineCandidate) -> GeneratedImage:
    if candidate.status != SlotRefineCandidate.Status.SUCCEEDED or not candidate.file:
        raise ValueError("候选图尚未生成成功")
    gen_img = GeneratedImage.objects.get(job=candidate.job, index=candidate.slot_index)
    with candidate.file.open("rb") as f:
        data = f.read()
    from Intelligent_agent.media_store import save_image_field

    save_image_field(
        gen_img.file,
        f"slot{candidate.slot_index}_applied_{candidate.id}.png",
        ContentFile(data),
    )
    gen_img.status = GeneratedImage.Status.SUCCEEDED
    gen_img.error_message = ""
    image_model = _image_model_for_candidate(candidate)
    gen_img.prompt = build_slot_refine_prompt(
        user_prompt=candidate.prompt,
        job=candidate.job,
        slot_index=candidate.slot_index,
        image_model=image_model,
    )
    gen_img.save()
    candidate.status = SlotRefineCandidate.Status.APPLIED
    candidate.save(update_fields=["status"])
    return gen_img
