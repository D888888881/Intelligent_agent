"""图 3 灵活职能：批次轮换「卖点解决对比」或「产品细节特写」。"""

from __future__ import annotations

def _text_list(val) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


FRAME_3_VARIANTS: list[dict] = [
    {
        "id": "benefit_solve_visual",
        "label_zh": "卖点·解决问题",
        "action_code": "frame3_benefit_solve",
        "density": "balanced",
        "human": "none",
        "archetype": "benefit_problem_solver",
        "scene_family": "visual_benefit_contrast",
        "mandate_en": (
            "FRAME 3 — Benefit contrast: ONE photograph showing the problem solved for THIS SKU's real use case "
            "(pick 1–2 benefits from product analysis only — not generic kitchen storage gadgets). "
            "Use before/after metaphor OR side-by-side props WITHOUT text labels (no 使用前/使用后, no antes/después). "
            "Hero SKU from reference MUST occupy ≥35% of frame — NEVER make a kitchen gadget or cleaner the hero. "
            "Props must match product use (bathroom/vanity for toothpaste, not vegetable chopper demos). "
            "Differs from frame 4 pain-compare and frame 6 trust lifestyle scene."
        ),
    },
    {
        "id": "product_detail_macro",
        "label_zh": "产品细节特写",
        "action_code": "frame3_product_detail",
        "density": "minimal",
        "human": "none",
        "archetype": "sku_detail_hero",
        "scene_family": "macro_material_craft",
        "mandate_en": (
            "FRAME 3 — MATERIAL SUBJECT: texture/craft fills ≥70% of the frame on a designed stage. "
            "Product may appear only as a thin edge identity anchor. "
            "Sharp commercial light and visual punch; NOT a packshot; NOT frame-6 lifestyle; "
            "NOT white catalog; no face."
        ),
    },
    {
        "id": "ingredient_composition",
        "label_zh": "成分展示",
        "action_code": "frame3_ingredient_only",
        "density": "balanced",
        "human": "none",
        "archetype": "ingredient_full_bleed",
        "scene_family": "ingredient_still_life",
        "mandate_en": (
            "FRAME 3 — INGREDIENT SUBJECT: raw actives and textures fill ≥75% edge-to-edge on an art-directed "
            "background (color field, stone, or velvet stage). NO product bottle, NO packaging, NO SKU. "
            "Premium still-life with punch; single photo, not collage."
        ),
    },
]

VARIANT_BY_ID = {v["id"]: v for v in FRAME_3_VARIANTS}

_BENEFIT_KEYWORDS = (
    "comfortable", "comfort", "storage", "space-saving", "compact", "smooth", "durable", "durability",
    "slimming", "convenient", "easy", "收纳", "省空间", "舒适", "顺滑", "耐用", "显瘦", "方便",
)


def _last_frame3_variant_id(job, product_analysis: dict | None) -> str | None:
    """同 SKU 上一套成功任务的图 3 版式，用于强制 AB 交替。"""
    if not job:
        return None
    from generation.models import GenerationJob
    from generation.services.visual_batch_variance import product_fingerprint

    fp = product_fingerprint(job, product_analysis=product_analysis)
    prev = (
        GenerationJob.objects.filter(
            user_id=job.user_id,
            status=GenerationJob.Status.SUCCEEDED,
        )
        .exclude(pk=job.pk)
        .order_by("-finished_at")[:40]
    )
    for j in prev:
        if product_fingerprint(j) != fp:
            continue
        plan = j.plan_json or {}
        vid = plan.get("frame3_variant_id")
        if vid:
            return str(vid)
        detail_idx = 5 if (plan.get("plan_template") or "") == "amazon_listing_7" else 3
        for shot in plan.get("shots") or []:
            if int(shot.get("index") or 0) == detail_idx:
                return (shot.get("frame3_variant") or "") or None
    return None


def _active_frame3_variants(plan: dict) -> list[dict]:
    from generation.services.fashion_accessories import (
        MATERIAL_COMPOSITION_VARIANT_FRAME3,
        listing_has_material_story,
    )
    from generation.services.ingredient_frame_policy import listing_has_ingredient_story

    if listing_has_ingredient_story(plan):
        return list(FRAME_3_VARIANTS)
    if listing_has_material_story(plan):
        return [
            FRAME_3_VARIANTS[0],
            FRAME_3_VARIANTS[1],
            dict(MATERIAL_COMPOSITION_VARIANT_FRAME3),
        ]
    return list(FRAME_3_VARIANTS[:2])


def resolve_frame3_variant_index(plan: dict, *, job=None) -> int:
    """
    图 3 版式轮换：
    - 默认「卖点·解决问题」↔「产品细节特写」
    - 美妆有成分故事 / 鞋包有材质故事时加入第三版式并轮换
  """
    analysis = plan.get("product_analysis") or {}
    batch = int(plan.get("visual_batch_index") or 0)
    if job:
        try:
            from generation.services.visual_batch_variance import resolve_visual_batch_index

            batch = resolve_visual_batch_index(job, product_analysis=analysis)
            plan["visual_batch_index"] = batch
        except Exception:
            pass

    variants = _active_frame3_variants(plan)
    variant_count = len(variants)
    order = tuple(v["id"] for v in variants)

    last_vid = _last_frame3_variant_id(job, analysis) if job else None
    if variant_count >= 3:
        if last_vid in order:
            return (order.index(last_vid) + 1) % variant_count
        return batch % variant_count
    if last_vid == "product_detail_macro":
        return 0
    if last_vid == "benefit_solve_visual":
        return 1
    return batch % variant_count


def _build_benefit_context(analysis: dict, user_prompt: str) -> str:
    pains = _text_list(analysis.get("pain_points"))
    usps = _text_list(analysis.get("key_selling_points"))
    motivations = _text_list(analysis.get("purchase_motivations"))
    picked: list[str] = []
    blob = " ".join(pains + usps + motivations + [user_prompt[:400]]).lower()
    for kw in _BENEFIT_KEYWORDS:
        if kw.lower() in blob and kw not in picked:
            picked.append(kw)
    for u in usps[:4]:
        if u not in picked:
            picked.append(u[:80])
    if not picked:
        cat = (
            (analysis.get("category") or "")
            + " "
            + (analysis.get("primary_function") or "")
            + " "
            + user_prompt[:120]
        ).lower()
        if any(x in cat for x in ("tooth", "oral", "dental", "paste", "牙膏")):
            picked = ["fresh breath", "cavity care", "bright smile", "daily oral care"]
        elif any(x in cat for x in ("skin", "cream", "serum", "lotion", "洁面", "护肤")):
            picked = ["hydration", "gentle care", "radiant skin"]
        else:
            picked = ["comfort", "convenience", "quality"]
    return (
        "Visualize benefits solved: "
        + "; ".join(picked[:5])
        + ". Show outcome or contrast props only — no comparison captions on image."
    )


def _build_ingredient_context(analysis: dict, plan: dict | None = None) -> str:
    if plan is not None:
        from generation.services.visual_impact_direction import build_ingredient_contract

        return build_ingredient_contract(plan)["lock_en"]
    ings = _text_list(analysis.get("key_ingredients")) or _text_list(analysis.get("ingredients"))
    if ings:
        return (
            "INGREDIENT SUBJECT — Fill ≥75% of the frame with: "
            + "; ".join(ings[:6])
            + ". Art-directed still life on a designed stage. No product package."
        )
    return (
        "INGREDIENT SUBJECT — Fill ≥75% of the frame with visible textures only: "
        "gel, foam, oil, powder, or botanicals. Designed still life, no package, no invented names."
    )


def _build_detail_context(analysis: dict, plan: dict | None = None) -> str:
    if plan is not None:
        from generation.services.visual_impact_direction import build_material_contract

        return build_material_contract(plan)["lock_en"]
    texture = (
        (analysis.get("material_texture_en") or analysis.get("texture_description") or "")
    ).strip()
    visual = (analysis.get("visual_identity") or "")[:320]
    raw_label = analysis.get("label_text_exact")
    if isinstance(raw_label, (list, tuple)):
        label = " | ".join(str(x) for x in raw_label if x)[:200]
    else:
        label = (raw_label or "")[:200]
    parts = []
    if texture:
        parts.append(f"Material/texture: {texture}")
    if visual:
        parts.append(f"Visual identity: {visual}")
    if label:
        parts.append(f"Label zone fidelity: {label}")
    if not parts:
        parts.append("Show one craft zone: surface finish, seam, cap, weave, or port detail.")
    return (
        "MATERIAL SUBJECT — Texture fills ≥70% of the frame. "
        + " ".join(parts)[:900]
        + " Product may show only as an edge anchor."
    )


def apply_frame3_flex_variant(
    plan: dict,
    *,
    job=None,
    shot_index: int = 3,
    marketing_index: int | None = None,
) -> dict:
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    if not is_listing_ecommerce_plan(plan):
        return plan

    m_idx = marketing_index if marketing_index is not None else shot_index

    shots = plan.get("shots") or []
    shot3 = None
    for shot in shots:
        if int(shot.get("index") or 0) == shot_index:
            shot3 = shot
            break
    if not shot3 or (shot3.get("role") or "") != "pain_empathy":
        return plan

    variants = _active_frame3_variants(plan)
    vi = resolve_frame3_variant_index(plan, job=job)
    vi = vi % max(1, len(variants))
    variant = variants[vi]
    vid = variant["id"]
    if job:
        plan["frame3_rotation_reason"] = (
            "alternate_from_previous" if _last_frame3_variant_id(job, plan.get("product_analysis")) else "batch_parity"
        )

    plan["frame3_variant_index"] = vi
    plan["frame3_variant_id"] = vid
    plan["frame3_variant_label_zh"] = variant["label_zh"]

    shot3["frame3_variant"] = vid
    shot3["layout_subtype"] = vid
    shot3["frame_contract"] = "creative_detail"
    shot3["action_code"] = variant["action_code"]
    shot3.setdefault("human_cast_mode", "none")
    shot3["visual_archetype"] = variant["archetype"]
    shot3["scene_family"] = variant["scene_family"]
    shot3["content_density"] = variant.get("density", "balanced")

    mandate = variant["mandate_en"]
    existing = (shot3.get("composition_mandate") or "").strip()
    shot3["composition_mandate"] = f"{existing} {mandate}".strip() if existing else mandate

    batch_name = plan.get("visual_batch_pack_name") or "default"
    shot3["action_lock"] = (
        f"FRAME {m_idx} FLEX — variant '{vid}' ({variant['label_zh']}), batch '{batch_name}'. "
        f"{variant['mandate_en']}"
    )

    analysis = plan.get("product_analysis") or {}
    user_prompt = (plan.get("user_prompt") or "")[:800]
    if vid == "benefit_solve_visual":
        ctx = _build_benefit_context(analysis, user_prompt)
        shot3["frame3_content_lock"] = (
            f"FRAME 3 CONTENT — ONE benefit only from: {ctx}. Do not illustrate multiple pains in one frame."
        )
        shot3["story_beat_lock"] = (
            "BENEFIT SOLVE BEAT — Show comfort/storage/space/smooth/durable/slimming/convenience "
            "visually; no grim pain clutter; no comparison typography."
        )
        cam = (shot3.get("camera_angle_code") or "").lower()
        if "macro" in cam:
            shot3.pop("camera_angle_code", None)
            shot3.pop("orientation_lock", None)
    elif vid == "ingredient_composition":
        ctx = _build_ingredient_context(analysis, plan)
        shot3["frame3_content_lock"] = ctx
        shot3["primary_action_id"] = "B07"
        shot3["story_beat_lock"] = (
            "INGREDIENT BEAT — Ingredients/textures are the only subject; designed still-life; NO product unit."
        )
        shot3["ingredient_composition_only"] = True
        shot3["visual_subject"] = "ingredient"
        shot3["creative_visual_task_zh"] = "成分主体：原料/质地占满画面，禁止出瓶"
    elif vid == "material_composition":
        from generation.services.fashion_accessories import apply_material_composition_shot_flags

        apply_material_composition_shot_flags(shot3, plan)
        shot3["frame3_content_lock"] = shot3.get("material_subject_lock_en") or ""
        shot3["primary_action_id"] = "G04"
    else:
        ctx = _build_detail_context(analysis, plan)
        shot3["frame3_content_lock"] = ctx
        shot3["story_beat_lock"] = (
            "MATERIAL BEAT — Material/texture is the subject (≥70%). "
            "Optional thin product edge only. Designed background. No before/after."
        )
        shot3["visual_subject"] = "material"
        shot3["creative_visual_task_zh"] = "材质主体：纹理占画幅七成以上，产品最多露边角"
        variant = dict(variant)
        variant["density"] = "rich"

    density = variant.get("density", "balanced")
    if density == "minimal":
        shot3["composition_density_lock"] = (
            "COMPOSITION DENSITY — Fill the frame: the detail is large, and a text panel explains the benefit."
        )
    elif density == "rich":
        shot3["composition_density_lock"] = (
            "COMPOSITION DENSITY — Rich: multiple props allowed."
        )
    else:
        shot3["composition_density_lock"] = (
            "COMPOSITION DENSITY — Balanced hero plus context."
        )

    shot3.setdefault("marketing_pillar", "卖点呈现")
    if not (shot3.get("consumer_question") or "").strip():
        q = (
            "舒适、收纳、省空间等问题解决了吗？"
            if vid == "benefit_solve_visual"
            else "核心成分是什么、是否天然可信？"
            if vid == "ingredient_composition"
            else "面料/皮料/车线经得起细看吗？"
            if vid == "material_composition"
            else "材质、做工、细节经得起细看吗？"
        )
        shot3["consumer_question"] = q

    if vid == "benefit_solve_visual":
        shot3["diversity_lock"] = (
            f"Frame 3 '{vid}' — benefit-solve lifestyle scene; NOT macro product detail; "
            "unique vs frames 2 white catalog and frame 6 trust room."
        )
        neg_macro = "macro-only product crop, texture extreme close-up, label macro duplicate"
        shot3["negative_extra"] = f"{shot3.get('negative_extra') or ''}, {neg_macro}".strip(", ")
    elif vid == "ingredient_composition":
        shot3["diversity_lock"] = (
            f"Frame 3 '{vid}' — full-bleed ingredients; NO product bottle; unique vs frames 1–2 packshots."
        )
        shot3["negative_extra"] = (
            f"{shot3.get('negative_extra') or ''}, product bottle, packaging, SKU packshot"
        ).strip(", ")
    elif vid == "material_composition":
        shot3["diversity_lock"] = (
            f"Frame 3 '{vid}' — full-bleed material/structure; NO full shoe/bag; unique vs packshots."
        )
    else:
        shot3["diversity_lock"] = (
            f"Frame 3 '{vid}' — craft/detail macro; unique vs frames 2,4,6."
        )

    neg_extra = (shot3.get("negative_extra") or "").strip()
    shot3["negative_extra"] = (
        f"{neg_extra}, grim hoarder clutter as old pain frame, duplicate frame 6 lifestyle room, "
        "duplicate frame 2 white seamless, antes después labels"
    ).strip(", ")

    summaries = {
        "benefit_solve_visual": "benefit-solve contrast",
        "product_detail_macro": "product detail macro",
        "ingredient_composition": "full-frame ingredients only (no SKU)",
        "material_composition": "full-frame material/structure only (no full SKU)",
    }
    plan["frame3_flex_summary_en"] = (
        f"Frame {m_idx} uses '{vid}' ({variant['label_zh']}) this batch — {summaries.get(vid, vid)}."
    )
    plan["shots"] = shots
    return plan
