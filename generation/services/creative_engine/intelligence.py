"""Creative Intelligence Engine：产品理解之后、动作规划之前的视觉创意策划。"""

from __future__ import annotations

from generation.services.creative_engine.category_plugins import (
    METHOD_LABELS_ZH,
    get_category_plugin,
)


def _profile(plan: dict) -> dict:
    analysis = plan.get("product_analysis") or {}
    profile = analysis.get("product_function_profile") or {}
    return profile if isinstance(profile, dict) else {}


def _grade(profile: dict) -> str:
    grade = str(profile.get("grade") or "B").upper()
    return grade if grade in ("A", "B", "C") else "B"


def _batch_index(plan: dict) -> int:
    try:
        return int(plan.get("visual_batch_index") or plan.get("listing_variation_nonce") or 0)
    except (TypeError, ValueError):
        return 0


def _pick_main_method(plugin: dict, grade: str, batch: int) -> str:
    primary = list(plugin.get("primary_methods") or ("function_viz",))
    if grade == "C":
        return "function_viz"
    if grade == "B":
        # B 档只用看得见的结构与真实使用，不做隐喻主线
        for method in primary:
            if method != "metaphor":
                return method
        return "function_viz"
    return primary[batch % len(primary)]


def _support_methods(plugin: dict, main: str, grade: str) -> list[str]:
    if grade == "C":
        return []
    support = [m for m in (plugin.get("support_methods") or ()) if m != main]
    primary = [m for m in (plugin.get("primary_methods") or ()) if m != main]
    ordered = []
    for method in [*primary, *support]:
        if method == "metaphor" and grade != "A":
            continue
        if method not in ordered:
            ordered.append(method)
    return ordered[:2]


def _direction_pair(plugin: dict, method: str) -> tuple[str, str]:
    templates = plugin.get("main_direction_templates") or {}
    pair = templates.get(method)
    if isinstance(pair, (list, tuple)) and len(pair) >= 2:
        return str(pair[0]), str(pair[1])
    label = METHOD_LABELS_ZH.get(method, method)
    return f"用{label}讲清产品价值", f"Use {method} to show the product value"


def _frame_method(idx: int, role: str, main: str, plugin_id: str, profile: dict) -> str:
    role = (role or "").strip()
    if idx == 2 or role == "white_bg_catalog":
        return "structure"
    if idx == 4 or role == "usp_primary":
        # 图四：before/after → pain_viz；价值证明 → function_viz / action
        return "pain_viz"  # 具体 variant 由 frame4_flex 决定；创意任务仍标痛点/结果轨
    if idx in (6, 7) or role == "ease_objection":
        return "action" if main == "action" else "function_viz"
    return {
        1: main if main != "pain_viz" else "function_viz",
        3: "photo_language",
        5: "function_viz",
        8: "function_viz",
        9: "space" if plugin_id in ("sofa", "storage", "sofa_cover") else "story",
    }.get(idx, main)


def _frame_task_zh(method: str, plugin: dict, profile: dict, idx: int) -> str:
    if method == "structure":
        return "白底合规：只展示产品外形，不套用套图主题色。"
    labels = METHOD_LABELS_ZH.get(method, method)
    if method == "pain_viz":
        if profile.get("frame4_zh"):
            return str(profile.get("frame4_zh"))
        return f"{labels}：同一对象使用前后的真实结果"
    allowed = plugin.get("allowed_visuals_zh") or []
    if not allowed:
        return f"{labels}：真实使用"
    tip = allowed[min((idx - 1) % len(allowed), len(allowed) - 1)]
    return f"{labels}：{tip}"


def _frame_task_en(method: str, plugin: dict, profile: dict, direction_en: str) -> str:
    if method == "structure":
        return (
            "STRUCTURE ONLY — Pure product on #FFFFFF. Do not apply the set theme color to the background."
        )
    if method == "pain_viz" and profile.get("frame4_comparison_en"):
        return (
            "PAIN / RESULT VISUAL — Follow the frame-4 comparison subject. "
            f"{profile.get('frame4_comparison_en')}"
        )
    photo = plugin.get("photo_language_en") or ""
    label = {
        "function_viz": "FUNCTION VISUAL",
        "pain_viz": "PAIN VISUAL",
        "metaphor": "VISUAL METAPHOR",
        "space": "SPATIAL CREATIVE",
        "action": "ACTION CREATIVE",
        "photo_language": "PHOTO LANGUAGE",
        "story": "VISUAL STORY",
    }.get(method, "CREATIVE TASK")
    forbid = "; ".join(plugin.get("forbidden_visuals_zh") or [])
    metaphor = ""
    if method == "metaphor":
        ok = ", ".join(plugin.get("metaphor_ok_zh") or []) or "none"
        bad = ", ".join(plugin.get("metaphor_forbid_zh") or []) or "none"
        metaphor = f" Allowed metaphor cues: {ok}. Forbidden metaphor cues: {bad}."
    return (
        f"CREATIVE VISUAL TASK — {label}. {direction_en}. {photo} "
        f"Stay inside the product function profile. Forbidden: {forbid or 'unverified claims'}.{metaphor}"
    )


def build_creative_intelligence(plan: dict) -> dict:
    """根据功能档案 + 类目插件，生成一套图的主创意与分镜视觉任务。"""
    profile = _profile(plan)
    grade = _grade(profile)
    plugin = get_category_plugin(plan)
    batch = _batch_index(plan)
    main = _pick_main_method(plugin, grade, batch)
    support = _support_methods(plugin, main, grade)
    direction_zh, direction_en = _direction_pair(plugin, main)

    if grade == "C":
        direction_zh = "身份未定时，只拍看得见的产品与真实使用"
        direction_en = "Identity is unclear. Show only the visible product and real use"
        metaphors: list[str] = []
        forbidden = list(plugin.get("forbidden_visuals_zh") or []) + ["不做创意发散"]
    elif grade == "B":
        metaphors = []
        forbidden = list(plugin.get("forbidden_visuals_zh") or []) + list(
            plugin.get("metaphor_forbid_zh") or []
        )
    else:
        metaphors = list(plugin.get("metaphor_ok_zh") or [])[:3]
        forbidden = list(plugin.get("forbidden_visuals_zh") or []) + list(
            plugin.get("metaphor_forbid_zh") or []
        )

    frame_strategies: dict[str, dict] = {}
    for shot in plan.get("shots") or []:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx <= 0:
            continue
        method = _frame_method(idx, shot.get("role") or "", main, plugin["id"], profile)
        if grade == "C" and method not in ("structure", "function_viz", "action"):
            method = "function_viz"
        if grade == "B" and method == "metaphor":
            method = "function_viz"
        frame_strategies[str(idx)] = {
            "method": method,
            "method_zh": METHOD_LABELS_ZH.get(method, method),
            "task_zh": _frame_task_zh(method, plugin, profile, idx),
            "task_en": _frame_task_en(method, plugin, profile, direction_en),
        }

    mandate = (
        "CREATIVE INTELLIGENCE — One main creative direction for this set. "
        f"Plugin: {plugin.get('label_zh')} ({plugin['id']}). "
        f"Main method: {METHOD_LABELS_ZH.get(main, main)}. "
        f"Direction: {direction_en}. "
        f"Core question: {plugin.get('core_question_zh')}. "
        f"Forbidden: {'; '.join(forbidden) if forbidden else 'unverified claims'}. "
        "Do not invent product structures or unproven effects. "
        "White catalog stays #FFFFFF. Frame 4 keeps its comparison subject."
    )
    if metaphors and grade == "A":
        mandate += f" Metaphor cues allowed only as expression: {', '.join(metaphors)}."

    return {
        "plugin_id": plugin["id"],
        "plugin_label_zh": plugin.get("label_zh") or plugin["id"],
        "grade": grade,
        "core_question_zh": plugin.get("core_question_zh") or "",
        "main_method": main,
        "main_method_zh": METHOD_LABELS_ZH.get(main, main),
        "support_methods": support,
        "support_methods_zh": [METHOD_LABELS_ZH.get(m, m) for m in support],
        "main_direction_zh": direction_zh,
        "main_direction_en": direction_en,
        "allowed_visuals_zh": list(plugin.get("allowed_visuals_zh") or [])[:5],
        "forbidden_visuals_zh": forbidden[:6],
        "metaphor_zh": metaphors,
        "photo_language_en": plugin.get("photo_language_en") or "",
        "frame_strategies": frame_strategies,
        "mandate_en": mandate,
    }


def apply_creative_intelligence(plan: dict) -> dict:
    """写入 plan，并把每张图的视觉任务落到 shot 字段。"""
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    if not is_listing_ecommerce_plan(plan):
        return plan

    brief = build_creative_intelligence(plan)
    plan["creative_intelligence"] = brief
    plan["creative_intelligence_mandate_en"] = brief.get("mandate_en") or ""
    plan["creative_main_direction_zh"] = brief.get("main_direction_zh") or ""
    plan["creative_plugin_id"] = brief.get("plugin_id") or ""

    strategies = brief.get("frame_strategies") or {}
    for shot in plan.get("shots") or []:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        strategy = strategies.get(str(idx)) or {}
        if not strategy:
            continue
        shot["creative_method"] = strategy.get("method")
        shot["creative_method_zh"] = strategy.get("method_zh")
        shot["creative_visual_task_zh"] = strategy.get("task_zh")
        shot["creative_visual_task_en"] = strategy.get("task_en")
        # 白底与图四专责提示词自己处理；其余帧把任务写入 lock，供 prompt 消费
        if strategy.get("method") == "structure":
            continue
        prior = (shot.get("creative_detail_direction_en") or "").strip()
        task = (strategy.get("task_en") or "").strip()
        if task and task not in prior:
            shot["creative_detail_direction_en"] = f"{task} {prior}".strip()
    return plan


def format_creative_intelligence_markdown(plan: dict) -> str:
    brief = plan.get("creative_intelligence") or {}
    if not isinstance(brief, dict) or not brief.get("main_direction_zh"):
        return ""
    lines = [
        "【视觉创意策划】",
        f"- 类目插件：{brief.get('plugin_label_zh')}（{brief.get('plugin_id')}）。",
        f"- 核心提问：{brief.get('core_question_zh')}。",
        f"- 主创意：{brief.get('main_method_zh')} — {brief.get('main_direction_zh')}。",
        f"- 功能档：{brief.get('grade')}。",
    ]
    support = brief.get("support_methods_zh") or []
    if support:
        lines.append("- 辅助手法：" + "、".join(support) + "。")
    allowed = brief.get("allowed_visuals_zh") or []
    if allowed:
        lines.append("- 可拍：" + "；".join(allowed) + "。")
    forbidden = brief.get("forbidden_visuals_zh") or []
    if forbidden:
        lines.append("- 不拍：" + "；".join(forbidden) + "。")
    metaphors = brief.get("metaphor_zh") or []
    if metaphors:
        lines.append("- 可用隐喻：" + "、".join(metaphors) + "。")
    strategies = brief.get("frame_strategies") or {}
    if strategies:
        lines.append("- 分镜视觉任务：")
        for key in sorted(strategies.keys(), key=lambda x: int(x)):
            item = strategies[key]
            lines.append(
                f"  - 图{key} · {item.get('method_zh')}：{item.get('task_zh')}"
            )
    return "\n".join(lines)
