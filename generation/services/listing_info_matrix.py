"""全类目商品信息矩阵（Semantic Diversity）。

生图前为每镜分配唯一 info_theme_id，约束卖点/模特/姿态，禁止「换景换脸讲同一件事」。
挂在 flex 之后、卖点引擎之前；卖点后再 enforce 一次。
"""

from __future__ import annotations

from typing import Any

from generation.services.listing_v2_purchase_path import (
    MARKETING_JOBS,
    resolve_category_route_id,
)

# theme -> allowed selling-point kinds
THEME_KIND_PREFS: dict[str, list[str]] = {
    "hero_click": ["style", "experience", "function"],
    "product_truth": ["spec"],
    "core_benefit": ["experience", "style", "function"],
    "correct_use": ["function", "experience"],
    "capacity_load": ["function", "structure"],
    "worn_demo": ["experience", "style"],
    "operate_hands": ["function"],
    "verified_ingredient": ["material", "function"],
    "texture_macro": ["material"],
    "structure_macro": ["structure", "material"],
    "paste_orifice": ["material", "structure"],
    "fabric_macro": ["material"],
    "hardware_stitch": ["structure", "material"],
    "ports_controls": ["structure", "function"],
    "felt_benefit": ["experience"],
    "job_result": ["function", "experience"],
    "audience_scene": ["style", "experience"],
    "spec_decision": ["spec"],
    "kit_contents": ["spec", "structure"],
    "usage_steps": ["function"],
    "conversion_close": ["experience", "style"],
    "claim_summary": ["experience", "style"],
    "multi_scene": ["style", "experience"],
}

# 类目默认槽：index -> theme（证据不足时降级）
CATEGORY_THEME_SLOTS: dict[str, dict[int, str]] = {
    "oral_care": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "correct_use",
        5: "verified_ingredient",  # 无据 → paste_orifice
        6: "felt_benefit",
        7: "usage_steps",  # 独立步骤图，禁止再与图6同为微笑手持
        8: "spec_decision",
        9: "conversion_close",  # 收尾/顾虑；有据时才允许场景，禁止再挤牙膏
    },
    "skincare": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "correct_use",
        5: "verified_ingredient",
        6: "felt_benefit",
        7: "usage_steps",
        8: "spec_decision",
        9: "conversion_close",
    },
    "beauty_makeup": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "worn_demo",
        5: "texture_macro",
        6: "felt_benefit",
        7: "audience_scene",
        8: "spec_decision",
        9: "usage_steps",
    },
    "bags": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "capacity_load",
        5: "hardware_stitch",
        6: "felt_benefit",
        7: "audience_scene",
        8: "spec_decision",
        9: "kit_contents",
    },
    "shoes": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "worn_demo",
        5: "structure_macro",
        6: "felt_benefit",
        7: "audience_scene",
        8: "spec_decision",
        9: "multi_scene",
    },
    "apparel": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "worn_demo",
        5: "fabric_macro",
        6: "felt_benefit",
        7: "audience_scene",
        8: "spec_decision",
        9: "multi_scene",
    },
    "tools": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "operate_hands",
        5: "structure_macro",
        6: "job_result",
        7: "audience_scene",
        8: "spec_decision",
        9: "kit_contents",
    },
    "small_appliance": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "operate_hands",
        5: "ports_controls",
        6: "job_result",
        7: "audience_scene",
        8: "spec_decision",
        9: "kit_contents",
    },
    "home": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "correct_use",
        5: "structure_macro",
        6: "felt_benefit",
        7: "audience_scene",
        8: "spec_decision",
        9: "conversion_close",
    },
    "toys": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "correct_use",
        5: "structure_macro",
        6: "felt_benefit",
        7: "audience_scene",
        8: "spec_decision",
        9: "kit_contents",
    },
    "generic": {
        1: "hero_click",
        2: "product_truth",
        3: "core_benefit",
        4: "correct_use",
        5: "structure_macro",
        6: "felt_benefit",
        7: "audience_scene",
        8: "spec_decision",
        9: "conversion_close",
    },
}

# 主题降级链（无证据时）
THEME_FALLBACKS: dict[str, str] = {
    "verified_ingredient": "paste_orifice",
    "paste_orifice": "texture_macro",
    "texture_macro": "structure_macro",
    "usage_steps": "conversion_close",
    "kit_contents": "claim_summary",
    "capacity_load": "structure_macro",
}

THEME_META: dict[str, dict[str, str]] = {
    "hero_click": {
        "zh": "高点击主图",
        "proof": "thumbnail_readable_hero",
        "lock": "ONE click reason only; NOT another usage-lifestyle clone.",
    },
    "product_truth": {
        "zh": "纯白真实识别",
        "proof": "white_catalog",
        "lock": "Pure #FFFFFF catalog; zero marketing copy.",
    },
    "core_benefit": {
        "zh": "第一核心卖点",
        "proof": "single_benefit_visual",
        "lock": (
            "ONE concrete verified purchase reason as the SUBJECT of the frame, "
            "with a short Spanish México headline naming that reason. "
            "FORBIDDEN: generic tooth+water splash with no claim text; "
            "FORBIDDEN: inventing mint leaves/herbs unless package lists botanical actives; "
            "NOT smiling lifestyle; NOT packaging-surface craft macro."
        ),
    },
    "correct_use": {
        "zh": "正确使用/价值证明",
        "proof": "real_use_action",
        "lock": "Correct real use; default NOT before/after split.",
    },
    "capacity_load": {
        "zh": "容量装载证明",
        "proof": "load_relationship",
        "lock": "Show real capacity/load relationship; NOT model portrait.",
    },
    "worn_demo": {
        "zh": "穿着/上妆证明",
        "proof": "on_body_wear",
        "lock": "Worn/in-use proof; NOT a second lifestyle smile shot.",
    },
    "operate_hands": {
        "zh": "手部操作证明",
        "proof": "hands_operate",
        "lock": "Hands operating the SKU; NO full-body fashion model required.",
    },
    "verified_ingredient": {
        "zh": "已确认成分",
        "proof": "ingredient_still_life",
        "lock": "Verified ingredients only; full product pack optional; NEVER invent actives.",
    },
    "texture_macro": {
        "zh": "质地微距",
        "proof": "texture_macro",
        "lock": "Texture/paste still-life; may omit full pack; NOT brushing portrait.",
    },
    "structure_macro": {
        "zh": "结构细节",
        "proof": "structure_closeup",
        "lock": "One structural/craft detail; NOT lifestyle; NOT pack-size decision.",
    },
    "paste_orifice": {
        "zh": "膏体/管口细节",
        "proof": "orifice_paste_macro",
        "lock": (
            "MACRO only: nozzle/cap/paste texture filling most of frame; "
            "NOT a bathroom hand-squeeze twin of frame 4; NOT smiling model; NO toothbrush lifestyle."
        ),
    },
    "fabric_macro": {
        "zh": "面料细节",
        "proof": "fabric_macro",
        "lock": "Fabric/weave close-up; NOT full outfit clone of frame7.",
    },
    "hardware_stitch": {
        "zh": "五金走线",
        "proof": "hardware_stitch",
        "lock": "Hardware/stitch/material proof; NOT capacity remake of frame4.",
    },
    "ports_controls": {
        "zh": "接口按键",
        "proof": "ports_controls",
        "lock": "Buttons/ports/controls close-up; verified only.",
    },
    "felt_benefit": {
        "zh": "使用利益体验",
        "proof": "felt_payoff",
        "lock": "Felt benefit after use; NOT how-to (frame4); NOT crowd seeding (frame7).",
    },
    "job_result": {
        "zh": "作业结果",
        "proof": "work_result",
        "lock": "Show the job result of using the tool/appliance; hands OK.",
    },
    "audience_scene": {
        "zh": "人群/场景代入",
        "proof": "audience_or_scene",
        "lock": "At most one full-model immersion beat; tools prefer hands/scene.",
    },
    "spec_decision": {
        "zh": "规格决策",
        "proof": "spec_callout",
        "lock": "Verified size/net/qty/fit only; Spanish Contenido neto — no English NET CONTENT.",
    },
    "kit_contents": {
        "zh": "套装清单",
        "proof": "kit_layout",
        "lock": "Verified kit pieces only; never invent extras.",
    },
    "usage_steps": {
        "zh": "使用步骤",
        "proof": "step_sequence",
        "lock": "Model/hands show continuous steps in ONE frame; NOT a lone brushing smile.",
    },
    "conversion_close": {
        "zh": "转化收尾",
        "proof": "purchase_atmosphere",
        "lock": "Close the order; do NOT restatement brushing/core claim only.",
    },
    "claim_summary": {
        "zh": "卖点总结",
        "proof": "claim_panel",
        "lock": "Summarize a DIFFERENT verified angle than frames 3–7.",
    },
    "multi_scene": {
        "zh": "多场景适用",
        "proof": "multi_context",
        "lock": "Show versatility without repeating the same benefit story.",
    },
}

# 默认 human_budget / pose per theme
THEME_HUMAN: dict[str, str] = {
    "hero_click": "none",
    "product_truth": "none",
    "core_benefit": "none",
    "correct_use": "hands",
    "capacity_load": "hands",
    "worn_demo": "partial",
    "operate_hands": "hands",
    "verified_ingredient": "none",
    "texture_macro": "none",
    "structure_macro": "none",
    "paste_orifice": "none",
    "fabric_macro": "none",
    "hardware_stitch": "none",
    "ports_controls": "none",
    "felt_benefit": "partial",
    "job_result": "hands",
    "audience_scene": "full",
    "spec_decision": "none",
    "kit_contents": "none",
    "usage_steps": "hands",
    "conversion_close": "partial",
    "claim_summary": "none",
    "multi_scene": "partial",
}

THEME_POSE: dict[str, str] = {
    "hero_click": "three_quarter",
    "product_truth": "upright",
    "core_benefit": "angled_hero",
    "correct_use": "hand_use",
    "capacity_load": "open_interior",
    "worn_demo": "worn",
    "operate_hands": "hand_operate",
    "verified_ingredient": "flat_lay",
    "texture_macro": "macro",
    "structure_macro": "macro",
    "paste_orifice": "macro_orifice",
    "fabric_macro": "macro",
    "hardware_stitch": "macro",
    "ports_controls": "macro",
    "felt_benefit": "in_context",
    "job_result": "work_angle",
    "audience_scene": "lifestyle_hold",
    "spec_decision": "topdown",
    "kit_contents": "flat_lay",
    "usage_steps": "step_row",
    "conversion_close": "side_back",
    "claim_summary": "angled_hero",
    "multi_scene": "varied_context",
}

# 容易复读的「体验」主题族（用于碰撞检测）
EXPERIENCE_FAMILY = frozenset(
    {"felt_benefit", "audience_scene", "worn_demo", "correct_use", "conversion_close", "multi_scene"}
)

BRUSHING_SMILE_THEMES = frozenset({"felt_benefit", "audience_scene", "correct_use", "conversion_close"})


def _has_verified_ingredients(analysis: dict, user_prompt: str = "") -> bool:
    from generation.services.ingredient_frame_policy import has_provided_ingredients

    return has_provided_ingredients(analysis, user_prompt)


def _max_full_models(category: str) -> int:
    if category in ("tools", "small_appliance"):
        return 1
    if category in ("home", "generic"):
        return 1
    if category in ("oral_care", "skincare", "beauty_makeup"):
        return 2
    return 2


def _resolve_theme(category: str, index: int, analysis: dict, user_prompt: str = "", *, plan: dict | None = None) -> str:
    slots = CATEGORY_THEME_SLOTS.get(category) or CATEGORY_THEME_SLOTS["generic"]
    theme = slots.get(index) or f"theme_{index}"
    if theme == "verified_ingredient":
        from generation.services.ingredient_frame_policy import should_schedule_ingredient_frame

        # 有成分必保留；无成分时由 should_schedule 决定（随机或降级）
        want, _reason = should_schedule_ingredient_frame(
            {"product_analysis": analysis, "user_prompt": user_prompt, "job_id": (plan or {}).get("job_id")},
        )
        if not want:
            theme = THEME_FALLBACKS.get(theme, "structure_macro")
            if category == "oral_care":
                theme = "paste_orifice"
    if theme == "usage_steps":
        # 无步骤类目已在表里避开；口腔/护肤保留
        pass
    if theme == "kit_contents":
        variants = analysis.get("product_variants") or []
        pkg = str(analysis.get("package_includes") or analysis.get("kit_contents_en") or "")
        if not pkg and not (isinstance(variants, list) and len(variants) > 1):
            # 单件：图9 改转化收尾，避免编造套装
            if index == 9:
                theme = "conversion_close"
    return theme


def _human_for(category: str, theme: str, index: int) -> str:
    base = THEME_HUMAN.get(theme, "none")
    if category in ("tools", "small_appliance"):
        if theme in ("audience_scene", "felt_benefit", "conversion_close", "job_result"):
            return "hands"
        if base == "full":
            return "hands"
    if theme == "usage_steps":
        return "hands" if category in ("tools", "small_appliance", "oral_care") else "partial"
    if index in (1, 2, 3, 5, 8) and base in ("full", "partial"):
        # 信息图默认无人，除非主题需要手
        if theme in ("correct_use", "operate_hands", "capacity_load", "usage_steps"):
            return "hands"
        return "none"
    return base


def _row(index: int, theme: str, category: str, analysis: dict) -> dict[str, Any]:
    meta = THEME_META.get(theme) or {
        "zh": theme,
        "proof": theme,
        "lock": f"Unique info theme {theme}.",
    }
    job = MARKETING_JOBS.get(index) or {}
    human = _human_for(category, theme, index)
    pose = THEME_POSE.get(theme, "angled_hero")
    if index == 2:
        pose = "upright"
        human = "none"
    kinds = THEME_KIND_PREFS.get(theme) or ["experience", "function"]
    return {
        "index": index,
        "marketing_job": job.get("job_id") or "",
        "marketing_job_zh": job.get("zh") or "",
        "info_theme_id": theme,
        "info_theme_zh": meta.get("zh") or theme,
        "proof_method": meta.get("proof") or theme,
        "theme_lock_en": meta.get("lock") or "",
        "human_budget": human,
        "product_pose_theme": pose,
        "allowed_point_kinds": list(kinds),
        "must_new_info": True,
        "claim_id": "",
        "category_route": category,
    }


def _dedupe_themes(rows: list[dict[str, Any]], category: str, analysis: dict) -> list[dict[str, Any]]:
    """保证 info_theme_id 唯一；碰撞则沿降级链或备用主题换槽。"""
    used: set[str] = set()
    alt_pool = [
        "structure_macro",
        "texture_macro",
        "paste_orifice",
        "kit_contents",
        "claim_summary",
        "multi_scene",
        "ports_controls",
        "hardware_stitch",
        "fabric_macro",
        "job_result",
        "conversion_close",
    ]
    out: list[dict[str, Any]] = []
    for row in rows:
        theme = row["info_theme_id"]
        if theme in used and int(row["index"]) != 2:
            # 尝试降级
            cand = THEME_FALLBACKS.get(theme)
            if not cand or cand in used:
                for a in alt_pool:
                    if a not in used:
                        cand = a
                        break
            if cand and cand not in used:
                theme = cand
                row = _row(int(row["index"]), theme, category, analysis)
            else:
                theme = f"{theme}_{row['index']}"
                row = dict(row)
                row["info_theme_id"] = theme
                row["info_theme_zh"] = f"{row.get('info_theme_zh')}-{row['index']}"
        used.add(row["info_theme_id"])
        out.append(row)
    return out


def _enforce_full_model_quota(rows: list[dict[str, Any]], category: str) -> list[dict[str, Any]]:
    max_full = _max_full_models(category)
    full_idx = [r for r in rows if r.get("human_budget") == "full"]
    if len(full_idx) <= max_full:
        return rows
    # 保留图7优先，其余降为 partial/hands
    keep = {7}
    demoted = 0
    need = len(full_idx) - max_full
    for r in rows:
        if need <= 0:
            break
        if r.get("human_budget") != "full":
            continue
        if int(r["index"]) in keep and demoted < need:
            # 若超额仍多，连图7也降（工具类）
            if category in ("tools", "small_appliance"):
                r["human_budget"] = "hands"
                demoted += 1
            continue
        if int(r["index"]) not in keep:
            r["human_budget"] = "hands" if category in ("tools", "small_appliance", "oral_care") else "partial"
            demoted += 1
            need -= 1
    # 再扫一遍
    full_left = [r for r in rows if r.get("human_budget") == "full"]
    while len(full_left) > max_full:
        victim = full_left.pop()
        if int(victim["index"]) == 7 and len(full_left) >= max_full:
            victim["human_budget"] = "partial"
        elif int(victim["index"]) != 7:
            victim["human_budget"] = "none"
        full_left = [r for r in rows if r.get("human_budget") == "full"]
    return rows


def _enforce_pose_diversity(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    poses = [r.get("product_pose_theme") for r in rows if int(r["index"]) != 2]
    unique = {p for p in poses if p}
    if len(unique) >= 4:
        return rows
    extras = ["flat_lay", "topdown", "macro_orifice", "side_back", "hand_squeeze", "three_quarter", "open_interior"]
    used = set(unique)
    for r in rows:
        if int(r["index"]) in (1, 2):
            continue
        if len(used) >= 4:
            break
        pose = r.get("product_pose_theme") or ""
        if pose in used and pose == "upright":
            for e in extras:
                if e not in used:
                    r["product_pose_theme"] = e
                    used.add(e)
                    break
        else:
            used.add(pose)
    return rows


def _enforce_experience_cap(rows: list[dict[str, Any]], category: str) -> list[dict[str, Any]]:
    """口腔等：体验族主题不得超过 2 个，超出改为物证主题。"""
    if category not in ("oral_care", "skincare", "beauty_makeup"):
        return rows
    exp = [r for r in rows if r["info_theme_id"] in BRUSHING_SMILE_THEMES and int(r["index"]) not in (1, 2)]
    if len(exp) <= 2:
        return rows
    replacements = ["paste_orifice", "structure_macro", "texture_macro", "usage_steps", "spec_decision"]
    used = {r["info_theme_id"] for r in rows}
    # 保留图4 correct_use；图7 已改为 usage_steps 时不在 smile 族
    keep_priority = {4}
    for r in exp:
        if len([x for x in rows if x["info_theme_id"] in BRUSHING_SMILE_THEMES and int(x["index"]) not in (1, 2)]) <= 2:
            break
        if int(r["index"]) in keep_priority:
            continue
        for rep in replacements:
            if rep not in used:
                nr = _row(int(r["index"]), rep, category, {})
                r.clear()
                r.update(nr)
                used.add(rep)
                break
    return rows


def build_info_matrix(plan: dict, *, job=None) -> dict:
    """构建并写入 plan['listing_info_matrix']，stamp 到每镜。"""
    if not isinstance(plan, dict):
        return plan
    tpl = (plan.get("plan_template") or "").strip()
    if tpl not in ("tk_mx_ecommerce_9", "tk_br_ecommerce_9"):
        return plan

    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    user_prompt = (plan.get("user_prompt") or "")[:2000]
    if job is not None and not user_prompt:
        user_prompt = (getattr(job, "prompt", None) or "")[:2000]
    category = resolve_category_route_id(analysis, user_prompt)

    rows = [
        _row(i, _resolve_theme(category, i, analysis, user_prompt, plan=plan), category, analysis)
        for i in range(1, 10)
    ]
    rows = _dedupe_themes(rows, category, analysis)
    rows = _enforce_experience_cap(rows, category)
    rows = _dedupe_themes(rows, category, analysis)
    rows = _enforce_full_model_quota(rows, category)
    rows = _enforce_pose_diversity(rows)

    plan["listing_info_matrix"] = {
        "version": "info_matrix_v1",
        "category": category,
        "max_full_models": _max_full_models(category),
        "frames": rows,
        "semantic_rule_zh": (
            "每张图唯一信息主题；禁止换模特/背景重复同一商品信息；"
            "完整模特场景有配额；优先覆盖成分/材质/结构/质地/规格/操作/核心功能；"
            "无依据不虚构。"
        ),
    }
    plan["listing_semantic_diversity_en"] = (
        "SEMANTIC DIVERSITY CONTROL — Before rendering, each frame has a unique info_theme_id. "
        "FORBIDDEN: repeating the same product information by only changing model, background, angle, or copy. "
        "Usage-effect, how-to, audience, and pain frames MUST carry different information. "
        f"Full-model lifestyle scenes ≤ {_max_full_models(category)} for this category. "
        "If removing one frame would not lose unique product information, replan that frame. "
        "Never invent ingredients, specs, or efficacy to satisfy diversity."
    )

    by_idx = {int(r["index"]): r for r in rows}
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        row = by_idx.get(idx)
        if not row:
            continue
        _stamp_shot(shot, row)
        # 覆盖 flex 随机题材：成分/物证主题
        if row["info_theme_id"] == "verified_ingredient" and idx in (3, 5):
            shot["frame5_variant" if idx == 5 else "frame3_variant"] = "ingredient_composition"
        if row["info_theme_id"] in ("texture_macro", "paste_orifice", "structure_macro", "fabric_macro", "hardware_stitch") and idx == 5:
            # 禁止 core_functions duty（该路径只渲标题）；走 detail_macro + 完整西语包
            shot["frame5_variant"] = "detail_macro"
            shot["layout_subtype"] = "detail_macro"
            shot["material_composition_only"] = False
        if row["info_theme_id"] == "usage_steps":
            shot["frame5_variant"] = "usage_steps"
            if idx == 9:
                shot["frame9_variant"] = shot.get("frame9_variant") or "usage_steps_close"
            elif idx == 7:
                shot["frame7_variant"] = "usage_steps"
        if row["info_theme_id"] in ("correct_use", "operate_hands", "capacity_load") and idx == 4:
            # 口腔：默认真实使用；美白/明确对比意图才保留 before/after
            # 护肤/沐浴等：由 frame4_flex 选择示意前后对比，矩阵不强制关掉
            if category == "oral_care":
                from generation.services.frame4_flex import apply_frame4_mode_flags

                mode = apply_frame4_mode_flags(plan, analysis)
                # 牙膏默认示意前后对比；仅 value_demo 强制真实使用
                if mode == "value_demo":
                    shot["frame4_variant"] = "value_demonstration"
                    plan["frame4_variant_id"] = "value_demonstration"
                else:
                    shot["frame4_variant"] = "before_after_visual"
                    plan["frame4_variant_id"] = "before_after_visual"
                    plan["frame4_prefer_before_after"] = True
            elif category in ("skincare", "beauty_makeup"):
                # 高收益类目：偏好示意前后对比（具体注入由 frame4_flex 完成）
                if (shot.get("frame4_variant") or plan.get("frame4_variant_id") or "") != "before_after_visual":
                    shot["frame4_prefer_before_after"] = True
                    plan["frame4_prefer_before_after"] = True
    return plan


def _stamp_shot(shot: dict, row: dict) -> None:
    shot["info_theme_id"] = row["info_theme_id"]
    shot["info_theme_zh"] = row["info_theme_zh"]
    shot["proof_method"] = row["proof_method"]
    shot["human_budget"] = row["human_budget"]
    shot["product_pose_theme"] = row["product_pose_theme"]
    shot["allowed_point_kinds"] = list(row.get("allowed_point_kinds") or [])
    shot["info_matrix_lock_en"] = matrix_lock_en(shot, row)
    # 人物预算
    hb = row["human_budget"]
    if hb == "none":
        shot["human_cast_mode"] = "none"
        shot["human_cast_mandatory"] = False
        shot.pop("human_cast_mandatory_en", None)
    elif hb == "hands":
        shot["human_cast_mode"] = "hands"
        shot["human_cast_mandatory"] = False
        shot["human_cast_mandatory_en"] = (
            "HANDS ONLY — Show hands operating/using the SKU; no full-body fashion portrait."
        )
    elif hb == "partial":
        shot["human_cast_mode"] = "partial"
        shot["human_cast_mandatory"] = False
    elif hb == "full":
        shot["human_cast_mode"] = "full"
        shot["human_cast_mandatory"] = True
    # 姿态
    pose = row["product_pose_theme"]
    shot["product_pose_lock_en"] = (
        f"PRODUCT POSE THEME — {pose}. "
        "Vary real feasible placement; do NOT keep every frame as the same upright cap-down packshot. "
        "Never invent unseen sides or deform structure for pose variety."
    )


def matrix_lock_en(shot: dict, row: dict | None = None) -> str:
    row = row or {}
    theme = row.get("info_theme_id") or shot.get("info_theme_id") or ""
    meta = THEME_META.get(theme) or {}
    idx = row.get("index") or shot.get("index") or ""
    return (
        f"INFO MATRIX — Index {idx} unique theme=`{theme}` ({meta.get('zh') or theme}). "
        f"Proof method: {row.get('proof_method') or shot.get('proof_method') or meta.get('proof')}. "
        f"{meta.get('lock') or row.get('theme_lock_en') or ''} "
        f"Human budget: {row.get('human_budget') or shot.get('human_budget')}. "
        f"Pose theme: {row.get('product_pose_theme') or shot.get('product_pose_theme')}. "
        "Do NOT inherit another frame's information story."
    )


def enforce_semantic_diversity(plan: dict) -> dict:
    """卖点分配后：回写 claim_id，检测体验复读与模特超额，必要时换主题。"""
    if not isinstance(plan, dict):
        return plan
    matrix = plan.get("listing_info_matrix")
    if not isinstance(matrix, dict):
        return build_info_matrix(plan)

    frames = list(matrix.get("frames") or [])
    by_idx = {int(f["index"]): f for f in frames if isinstance(f, dict)}
    claim_owners: dict[str, int] = {}
    flags: list[dict[str, Any]] = []

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        row = by_idx.get(idx)
        if not row:
            continue
        claim = str(shot.get("selling_point_id") or "").strip()
        if claim:
            row["claim_id"] = claim
            if claim in claim_owners and claim_owners[claim] != idx and idx in (3, 5, 6, 7, 9):
                flags.append({"type": "claim_dup", "frames": [claim_owners[claim], idx], "claim": claim})
                shot["semantic_claim_fix_en"] = (
                    f"SEMANTIC — Claim «{claim}» already owns frame {claim_owners[claim]}. "
                    "Switch to a different verified information angle for this theme."
                )
            else:
                claim_owners[claim] = idx
        # 人物服从矩阵（卖点引擎可能又写成 full）
        hb = row.get("human_budget") or "none"
        if hb == "none":
            shot["human_cast_mode"] = "none"
            shot["human_cast_mandatory"] = False
        elif hb == "hands":
            shot["human_cast_mode"] = "hands"
            shot["human_cast_mandatory"] = False
        elif hb == "full":
            shot["human_cast_mode"] = "full"
        _stamp_shot(shot, row)

    category = matrix.get("category") or "generic"
    frames = _enforce_full_model_quota(list(by_idx.values()), category)
    # 口腔：若体验主题仍过多，再压
    frames = _enforce_experience_cap(frames, category)
    frames = _dedupe_themes(frames, category, plan.get("product_analysis") or {})
    matrix["frames"] = frames
    matrix["flags"] = flags
    matrix["claim_owners"] = claim_owners
    matrix["ok"] = len(flags) == 0
    plan["listing_info_matrix"] = matrix

    by_idx = {int(f["index"]): f for f in frames}
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx in by_idx:
            _stamp_shot(shot, by_idx[idx])
    return plan


def apply_listing_info_matrix(plan: dict, *, job=None, phase: str = "pre") -> dict:
    """phase=pre：卖点前建矩阵；phase=post：卖点后再 enforce。"""
    if phase == "post":
        if not isinstance(plan.get("listing_info_matrix"), dict):
            plan = build_info_matrix(plan, job=job)
        return enforce_semantic_diversity(plan)
    plan = build_info_matrix(plan, job=job)
    return plan
