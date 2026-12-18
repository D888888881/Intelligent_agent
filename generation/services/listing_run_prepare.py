"""确认生图 / Celery 开跑前：重新套用套图规则（人物、卖点、机位、SKU）。"""

from __future__ import annotations

from generation.services.camera_diversity import apply_camera_diversity
from generation.services.listing_bundle import is_listing_ecommerce_plan
from generation.services.listing_conversion_story import apply_listing_conversion_story
from generation.services.listing_frame_focus import apply_listing_frame_focus
from generation.services.listing_human_cast import apply_mandated_human_casts
from generation.services.listing_usp_distribution import apply_listing_usp_distribution
from generation.services.listing_visual_cohesion import (
    apply_listing_visual_cohesion,
    ensure_listing_variation,
)
from generation.services.product_sku_guard import apply_product_sku_guard
from generation.services.product_usage_semantics import apply_product_usage_locks
from generation.services.listing_shot_roles import enforce_tk_mx_shot_roles
from generation.services.tk_mx_listing import apply_tk_mx_listing_plan


def _apply_tk_flex_variants(plan: dict, *, job=None) -> dict:
    tpl = (plan.get("plan_template") or "").strip()
    if tpl != "tk_mx_ecommerce_9":
        return plan
    plan = enforce_tk_mx_shot_roles(plan)
    from generation.services.frame3_flex import apply_frame3_flex_variant
    from generation.services.frame4_flex import apply_frame4_flex_variant
    from generation.services.frame5_flex import apply_frame5_flex_variant
    from generation.services.frame9_conversion import apply_frame9_conversion_variant

    plan = apply_frame3_flex_variant(plan, job=job)
    plan = apply_frame4_flex_variant(plan, job=job)
    plan = apply_frame5_flex_variant(plan, job=job)
    plan = apply_frame9_conversion_variant(plan, job=job)
    return plan


def prepare_listing_plan_for_generation(plan: dict, *, job=None) -> dict:
    """套图任务在 RUNNING 前刷新策划，避免确认后仍用陈旧 shot 字段。"""
    if not is_listing_ecommerce_plan(plan):
        return plan

    plan = dict(plan)
    from generation.services.product_function_profile import stamp_function_profile

    analysis = dict(plan.get("product_analysis") or {})
    user_prompt = ""
    if job is not None:
        user_prompt = (getattr(job, "prompt", None) or "").strip()
        # 文案打散种子 + 透传用户图4选项
        try:
            plan["job_id"] = int(getattr(job, "id", 0) or 0)
        except (TypeError, ValueError):
            plan["job_id"] = 0
        from generation.services.job_references import job_attachments
        from generation.services.product_usage_semantics import attach_package_hints

        analysis = attach_package_hints(analysis, job_attachments(job))
    if not user_prompt:
        user_prompt = plan.get("user_prompt") or plan.get("subject_lock") or ""
    from generation.services.listing_copy_language import apply_prompt_on_image_language

    plan = apply_prompt_on_image_language(plan, user_prompt)
    plan["product_analysis"] = stamp_function_profile(
        analysis,
        user_prompt,
    )
    plan = ensure_listing_variation(plan)
    plan = apply_tk_mx_listing_plan(plan)
    plan = apply_product_usage_locks(plan)
    plan = _apply_tk_flex_variants(plan, job=job)
    plan = apply_listing_conversion_story(plan)
    plan = apply_listing_frame_focus(plan)
    plan = apply_mandated_human_casts(plan)
    plan = apply_listing_visual_cohesion(plan)
    plan = apply_camera_diversity(plan, merge=True)
    plan = apply_listing_usp_distribution(plan)
    plan = apply_tk_mx_listing_plan(plan)
    plan = apply_mandated_human_casts(plan)
    plan = apply_listing_frame_focus(plan)
    plan = apply_product_sku_guard(plan)
    plan = _apply_tk_flex_variants(plan, job=job)
    plan = apply_product_usage_locks(plan)
    plan = apply_listing_usp_distribution(plan)
    plan = apply_mandated_human_casts(plan)
    if (plan.get("plan_template") or "") == "tk_mx_ecommerce_9":
        from generation.services.listing_frame6_benefit import apply_tk_frame6_benefit
        from generation.services.listing_tk_frame_role import apply_tk_frame_role_preambles
        from generation.services.tk_mx_listing import reassert_tk_mx_invariants

        plan = apply_tk_frame_role_preambles(plan)
        plan = apply_tk_frame6_benefit(plan)
        plan = reassert_tk_mx_invariants(plan)
        from generation.services.tk_mx_listing import reassert_white_bg_catalog_shots

        plan = reassert_white_bg_catalog_shots(plan)
        plan = apply_listing_usp_distribution(plan)
        plan = apply_tk_frame_role_preambles(plan)
        plan = apply_mandated_human_casts(plan)
        plan = reassert_white_bg_catalog_shots(plan)
        from generation.services.product_usage_semantics import finalize_frame4_product_truth

        plan = finalize_frame4_product_truth(plan)
    from generation.services.job_references import job_attachment_ids
    from generation.services.variant_shots import apply_multi_reference_listing_rules

    attachment_count = len(job_attachment_ids(job)) if job is not None else 0
    if attachment_count <= 1:
        attachment_count = len(plan.get("reference_attachment_ids") or [])
    if attachment_count <= 1:
        variants = (plan.get("product_analysis") or {}).get("product_variants") or []
        if isinstance(variants, list):
            attachment_count = len(variants)
    if attachment_count > 1:
        plan = apply_multi_reference_listing_rules(plan, attachment_count)
    from generation.services.tool_product_scene import apply_tool_scene_locks

    plan = apply_tool_scene_locks(plan)
    from generation.services.product_function_profile import bind_profile_to_shots, enforce_profile_sku
    from generation.services.creative_engine.intelligence import apply_creative_intelligence
    from generation.services.correct_usage_contract import apply_correct_usage_contract
    from generation.services.visual_impact_direction import apply_visual_impact_direction

    plan = enforce_profile_sku(plan)
    plan = bind_profile_to_shots(plan)
    plan = apply_creative_intelligence(plan)
    plan = apply_visual_impact_direction(plan)
    plan = apply_correct_usage_contract(plan)
    # 鞋包：材质无整品 + 机位/模特动作去雷同（在创意后、DNA 前再刷一遍）
    from generation.services.fashion_accessories import apply_fashion_accessories_diversity

    plan = apply_fashion_accessories_diversity(plan)
    # 信息矩阵（Semantic Diversity）：flex 随机题材之后盖主题，再约束卖点分配
    from generation.services.listing_info_matrix import apply_listing_info_matrix

    plan = apply_listing_info_matrix(plan, job=job, phase="pre")
    # 卖点先行：每图营销任务单（在文案分发之后覆盖，保证卖点与画面一致）
    from generation.services.selling_point_engine import apply_selling_point_engine

    plan = apply_selling_point_engine(plan, job=job)
    # V3.1：主题绑定可见文案 + claim 语义占用（必须在卖点分发之后）
    from generation.services.listing_display_copy import apply_listing_display_copy

    plan = apply_listing_display_copy(plan, job=job)
    # 卖点分发后再充实图4价值证明（早前 flex 时尚无 marketing_task）
    from generation.services.frame4_flex import enrich_frame4_from_marketing_task

    plan = enrich_frame4_from_marketing_task(plan)
    # 图4 路由确定后再跑一次用法锁，避免 value_demo 仍被注入 LEFT/RIGHT
    plan = apply_product_usage_locks(plan)
    # 卖点后再次 enforce：claim 占用 + 模特配额 + 主题回写
    plan = apply_listing_info_matrix(plan, job=job, phase="post")
    # 矩阵可能改 theme：再刷一遍展示文案
    plan = apply_listing_display_copy(plan, job=job)
    # 护肤/沐浴等高收益类目：矩阵偏好后再裁定图4 before/after（允许示意对比）
    from generation.services.frame4_flex import apply_frame4_flex_variant

    plan = apply_frame4_flex_variant(plan, job=job)
    plan = enrich_frame4_from_marketing_task(plan)
    # V2.0：购买路径 / 类目条件路由 / 主图五路 / 顾虑→图8 / 职责互斥（卖点后、DNA 前）
    from generation.services.listing_v2_purchase_path import apply_listing_v2_purchase_path

    plan = apply_listing_v2_purchase_path(plan, job=job)
    # V2 可能改 human；矩阵配额再盖一次
    plan = apply_listing_info_matrix(plan, job=job, phase="post")
    # 图上文案英文化扫尾（NET CONTENT / Before After 等）
    from generation.services.listing_copy_language import apply_listing_es_copy_sweep

    plan = apply_listing_es_copy_sweep(plan)
    # 创意之后再锁 DNA：结构/身份优先级高于创意与美观
    from generation.services.product_consistency import apply_product_consistency_engine

    analysis = plan.get("product_analysis") or {}
    if isinstance(analysis.get("product_dna"), dict) and not isinstance(plan.get("product_dna"), dict):
        plan["product_dna"] = analysis["product_dna"]
    plan = apply_product_consistency_engine(plan)
    plan = apply_fashion_accessories_diversity(plan)
    # 非鞋包套图也要跨批次换脸换衣（鞋包已在 fashion 多样性里跑过）
    from generation.services.fashion_accessories import plan_is_fashion_accessories
    from generation.services.model_cast_diversity import apply_model_cast_diversity

    if not plan_is_fashion_accessories(plan):
        plan = apply_model_cast_diversity(plan)
    # 用户背景色：最后再补一遍每镜负面词（上游重建分镜时可能丢失）
    from generation.services.background_color import carry_background_color

    plan = carry_background_color(plan, None)
    # 纯颜色虚拟背景：必须压在卖点/时尚真实场景文案之后，否则会被卧室/街道盖掉
    from generation.services.background_mode_enforce import apply_background_mode_enforcement

    plan = apply_background_mode_enforcement(plan)
    # 全品类使用/场景保真 → 鞋类再叠鞋带条数锁
    from generation.services.usage_product_integrity import apply_usage_product_integrity
    from generation.services.footwear_structure import apply_footwear_structure_locks

    plan = apply_usage_product_integrity(plan)
    plan = apply_footwear_structure_locks(plan)
    # P0/P1：Frame Registry → 背景一镜一模 → 创意主变量 → 品名清洗 → 包装材质门闸
    from generation.services.frame_registry import apply_frame_registry
    from generation.services.background_router import apply_background_router
    from generation.services.creative_visual_director import apply_creative_visual_director
    from generation.services.prompt_variables import sanitize_analysis_product_names
    from generation.services.packaged_surface_gate import apply_packaged_surface_gate

    analysis = plan.get("product_analysis")
    if isinstance(analysis, dict):
        plan["product_analysis"] = sanitize_analysis_product_names(analysis)
    # enforce 已在上方执行；router 对齐每镜 route，并在非 solid 时写策略句
    plan = apply_background_router(plan)
    plan = apply_creative_visual_director(plan)
    plan = apply_frame_registry(plan)
    # 必须在材质合同/Registry 之后：切断牙膏→皮料路径
    plan = apply_packaged_surface_gate(plan)
    # Frame Plan SSOT：CVD/Registry 之后重建唯一职责，并隔离跨 SKU 污染
    from generation.services.listing_frame_plan import apply_frame_plan_authority

    plan = apply_frame_plan_authority(plan, job=job)
    # 末尾硬闸：牙膏图4强制示意前后对比（防止被 CVD/Registry/用法锁盖回 value_demo）
    from generation.services.frame4_flex import finalize_frame4_route
    from generation.services.listing_display_copy import apply_listing_display_copy

    plan = finalize_frame4_route(plan, job=job)
    plan = apply_listing_display_copy(plan, job=job)
    # 成分帧硬闸：有成分必出；无成分可随机；成分帧禁止出现产品
    from generation.services.ingredient_frame_policy import finalize_ingredient_frame_route

    plan = finalize_ingredient_frame_route(plan, job=job)
    plan = apply_listing_display_copy(plan, job=job)
    # 文案定稿后再重建 frame_plan，避免陈旧 Beneficio real 锁进生图提示词
    from generation.services.listing_frame_plan import build_frame_plans

    plan = build_frame_plans(plan)
    plan = apply_listing_display_copy(plan, job=job)
    plan = build_frame_plans(plan)
    plan["listing_generation_enforced"] = True
    return plan