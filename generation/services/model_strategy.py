"""按 Grsai 生图模型（Banana / GPT Image）调整参考图策略与构图 prompt。"""

from __future__ import annotations

from generation.services.camera_diversity import apply_camera_diversity
from generation.services.image_text_policy import merge_image_text_negative
from generation.services.listing_visual_cohesion import apply_listing_visual_cohesion
from generation.services.product_sku_guard import apply_product_sku_guard
from generation.services.shot_reference_policy import apply_tiered_shot_reference_policy

BANANA_STRICT_NEGATIVE = (
    "redesigned packaging, different label artwork, wrong bottle color, wrong cap color, "
    "altered brand graphics, simplified label, generic mockup, different SKU, color shift"
)

GPT_IMAGE_NEGATIVE_EXTRA = (
    "tiny product, product lost in background, same angle as other photos, duplicate composition, "
    "identical camera position, flat layout, product smaller than 40 percent of frame"
)

P0_POSE_PLACEMENT_NEGATIVE = (
    "same angle as reference photo, duplicate 3/4 hero, identical product placement, "
    "mirrored pose from other listing frames, clone reference camera crop, repeating centered packshot"
)

# 历史：曾仅白底带参考；GPT Image 在无图时会以 violation 拒答「请上传参考图」，有参考时应全镜头带图。
GPT_REF_ROLES = frozenset({"white_bg_catalog"})

def model_family(model_id: str | None) -> str:
    m = (model_id or "").lower()
    if m.startswith("gpt-image"):
        return "gpt_image"
    if "banana" in m or m.startswith("nano-"):
        return "banana"
    return "other"


def tune_plan_for_image_model(
    plan: dict,
    image_model: str | None,
    *,
    has_reference: bool = False,
) -> dict:
    """根据模型改写 reference 策略与镜头构图约束。"""
    plan = apply_product_sku_guard(plan)
    family = model_family(image_model)
    plan["image_model_family"] = family
    plan["reference_attachment_present"] = bool(has_reference or plan.get("reference_attachment_present"))

    if plan.get("plan_template") == "reference_guided" or plan.get("generation_mode") == "reference_guided":
        plan.setdefault("reference_policy", "reference_guided")
        plan["default_reference_mode"] = "identity"
        neg = (plan.get("negative_prompt") or "").strip()
        if neg:
            plan["negative_prompt"] = merge_image_text_negative(neg)
        else:
            plan["negative_prompt"] = merge_image_text_negative(
                "collage watermark wrong SKU competitor trademark text"
            )
        return plan

    if plan.get("plan_template") == "user_brief_direct" or plan.get("generation_mode") == "user_brief_direct":
        plan.setdefault("reference_policy", "user_brief_identity")
        plan.setdefault("default_reference_mode", "identity" if has_reference else "none")
        neg = (plan.get("negative_prompt") or "").strip()
        plan["negative_prompt"] = merge_image_text_negative(
            neg or "collage grid nine-panel wrong SKU oversexualized"
        )
        return plan

    shots = plan.get("shots") or []

    if family == "banana":
        plan["default_reference_mode"] = "identity"
        neg = (plan.get("negative_prompt") or "").strip()
        plan["negative_prompt"] = f"{neg}, {BANANA_STRICT_NEGATIVE}".strip(", ")
        plan = apply_camera_diversity(plan, merge=False)
        shots = plan.get("shots") or []
        plan = apply_tiered_shot_reference_policy(
            plan, family=family, has_reference=bool(has_reference or plan.get("reference_attachment_present"))
        )
        shots = plan.get("shots") or []
        if not plan.get("reference_policy"):
            plan["reference_policy"] = "banana_strict_all"
        for shot in shots:
            shot.setdefault(
                "negative_extra",
                "wrong packaging print, bottle color mismatch, label redesign",
            )
            extra = (shot.get("negative_extra") or "").strip()
            if P0_POSE_PLACEMENT_NEGATIVE not in extra:
                shot["negative_extra"] = f"{extra}, {P0_POSE_PLACEMENT_NEGATIVE}".strip(", ")
    elif family == "gpt_image":
        if has_reference:
            plan["default_reference_mode"] = "identity"
        else:
            plan["default_reference_mode"] = "none"
        neg = (plan.get("negative_prompt") or "").strip()
        plan["negative_prompt"] = f"{neg}, {GPT_IMAGE_NEGATIVE_EXTRA}".strip(", ")
        plan = apply_camera_diversity(plan, merge=False)
        shots = plan.get("shots") or []
        plan = apply_tiered_shot_reference_policy(
            plan, family=family, has_reference=bool(has_reference or plan.get("reference_attachment_present"))
        )
        shots = plan.get("shots") or []
        if not has_reference:
            plan["reference_policy"] = "gpt_text_only"
        for shot in shots:
            extra = (shot.get("prompt_en") or "")
            if "mandated orientation" not in extra:
                shot["prompt_en"] = (
                    extra
                    + " Product must be the clear visual hero with professional e-commerce layout; "
                    "rotate the product to the mandated orientation — never clone the reference photo pose."
                )
            shot.setdefault(
                "negative_extra",
                "",
            )
            negx = (shot.get("negative_extra") or "").strip()
            if P0_POSE_PLACEMENT_NEGATIVE not in negx:
                shot["negative_extra"] = f"{negx}, {P0_POSE_PLACEMENT_NEGATIVE}".strip(", ")
    else:
        plan.setdefault("reference_policy", "default")

    plan["shots"] = shots
    plan["negative_prompt"] = merge_image_text_negative(plan.get("negative_prompt"))
    plan = apply_listing_visual_cohesion(plan)
    return plan


MIMIC_REFERENCE_MODES = frozenset(
    {"style_mimic", "layout_mimic", "model_mimic", "scene_mimic", "full_mimic"}
)


def shot_wants_layout_mimic(shot: dict | None, plan: dict | None) -> bool:
    if (plan or {}).get("plan_template") != "reference_guided" or not shot:
        return False
    modes = [str(m).lower() for m in (shot.get("reference_modes") or [])]
    return any(m in MIMIC_REFERENCE_MODES for m in modes)


def resolve_reference_purpose(shot: dict | None, plan: dict | None) -> str:
    if shot_wants_layout_mimic(shot, plan):
        return "reference_guided_layout"
    if (plan or {}).get("plan_template") == "reference_guided":
        return "reference_guided"
    return "generation"


def reference_prefix_for_model(
    model_id: str | None,
    *,
    has_reference: bool,
    purpose: str = "generation",
) -> str:
    if not has_reference:
        return ""
    family = model_family(model_id)
    if purpose == "reference_guided_layout":
        if family == "banana":
            return (
                "LAYOUT MIMIC — Image 1 in the images array is the LAYOUT BASE CANVAS: copy its composition, crop, "
                "layout zones, icon/text blocks, scene structure and lighting (no competitor logos/verbatim ad copy). "
                "Image 2+ lock the SKU product (shape, fabric, color) — replace only the product inside that canvas. "
                "The output must visibly follow the canvas layout structure. "
            )
        if family == "gpt_image":
            return (
                "LAYOUT MIMIC — images[0] is the LAYOUT BASE CANVAS: replicate composition, crop, UI zones, "
                "typography placement, scene structure and lighting from images[0]. "
                "images[1+] define the SKU (packaging, fabric, colors) — insert that SKU into the canvas layout. "
                "Do not copy competitor logos or verbatim marketing text. "
                "Generate one photorealistic listing image now; no text-only refusals. "
            )
        return (
            "Layout mimic: images[0]=canvas layout; images[1+]=SKU; match canvas structure; no competitor logos. "
        )
    if purpose == "reference_guided":
        if family == "banana":
            return (
                "REFERENCE-GUIDED — Follow per-image reference_modes in the prompt. "
                "Identity refs lock SKU graphics and colors; style/layout refs guide composition when instructed. "
            )
        if family == "gpt_image":
            return (
                "REFERENCE-GUIDED — Follow reference_modes per attached image in the prompt. "
                "Generate the image directly; identity refs lock SKU; mimic refs follow director intent. "
            )
        return "Reference-guided frame: follow director reference_modes in the prompt. "
    if purpose == "slot_refine_upload":
        if family == "gpt_image":
            return (
                "UPLOADED REFERENCES — images[] follow upload order (image 1 = 图1, image 2 = 图2, …). "
                "Create one new listing frame from the user prompt. "
                "If the prompt assigns roles (product vs layout to imitate), keep that mapping. "
                "Generate the image directly; do not ask for more uploads."
            )
        return (
            "Uploaded references are attached in order (图1, 图2, …). "
            "Generate one new frame and follow the prompt's role for each image."
        )
    if purpose == "slot_refine":
        if family == "banana":
            return (
                "BANANA IN-PLACE RETOUCH — Image 2 is the full listing frame (BASE CANVAS). Image 1 is SKU packshot for "
                "packaging, label, logo, and colors only — never replace the scene with image 1's studio pose. "
                "Edit image 2 in place; keep its camera, layout, lighting, and on-image text unless the edit request says otherwise. "
                "Do not redesign the product graphics. Apply only the edit request below. "
                "If the edit fixes wrong product in the scene, swap that item to match image 1 SKU while keeping image 2 people and layout. "
            )
        if family == "gpt_image":
            return (
                "SLOT RETOUCH — images[0]=SKU product photo; images[1]=current listing frame (BASE CANVAS). "
                "Retouch the listing frame (image index 1) in place per the edit request. "
                "Preserve that frame's scene, camera, layout, and marketing copy unless the edit request explicitly changes them. "
                "Match packaging and colors to image index 0. "
                "Generate one photorealistic listing image now; do not respond with text-only refusals. "
                "If the edit request changes object size or fixes product mismatch, the output must visibly differ from the input frame — not a duplicate. "
                "For product correction edits, render the SKU from image index 0 inside the lifestyle frame of image index 1. "
            )
        return (
            "Slot retouch: reference 1 = product identity, reference 2 = frame to edit; "
            "keep composition unless edit says otherwise. "
        )
    if family == "banana":
        return (
            "BANANA / SKU LOCK — Reference is ONLY for packaging graphics, label text, logo, and exact colors "
            "(hue, cap color, print pattern). DO NOT copy the reference photo's camera angle, crop, or product rotation. "
            "You MUST rotate the product to the MANDATORY PRODUCT ORIENTATION in this prompt. "
            "FORBIDDEN: redesigning label art, wrong bottle color, or cloning reference pose. "
            "Change background, lighting, camera position, and props as directed below. "
            "When humans or hands appear, follow HUMAN CAST in the prompt — unique face/skin per frame; "
            "include fair, olive, and brown skin tones across the set; never reuse the same model identity. "
        )
    if family == "gpt_image":
        return (
            "IMAGE GENERATION TASK — Reference image is attached (images field). Generate ONE 1024×1024 image now. "
            "Do not respond with text asking the user to upload photos — output the image directly. "
            "Match the package shape, logo, and label wording from the reference. "
            "Keep the reference colors on the product itself. "
            "Background and light follow the set theme, and a package-only color does not recolor the background. "
            "NEVER copy reference angle, "
            "upright standing placement, or orientation. "
            "Obey PRODUCT PHYSICAL POSE for this frame (tilt, recline, horizontal lay, top-down, or low-angle); "
            "each listing frame uses a different camera height AND different product staging. "
            "When humans or hands appear, follow HUMAN CAST — distinct photorealistic models per frame; "
            "use reference for SKU only, not for copying faces or poses from the reference photo. "
            "vary skin tone (light/fair, medium olive, brown); do not default to one repeated East-Asian-looking face. "
        )
    return (
        "Use reference ONLY for product identity (shape, label, colors). "
        "New scene and camera as described. "
    )
