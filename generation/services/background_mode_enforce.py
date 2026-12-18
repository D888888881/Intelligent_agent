"""背景模式硬执行：用户选「纯颜色虚拟背景」时，压住卖点/时尚场景里的真实房间文案。

有用户背景色：类型锁 + 颜色锁（背景色模块）齐发。
无用户背景色：仍强制全套虚拟色底，颜色落到产品主题色 / 主色 / 中性灰，强度与有色时同级。
"""

from __future__ import annotations

import re

REAL_ENV_NEGATIVE = (
    "real bedroom, real living room, real kitchen, real bathroom, real street, "
    "outdoor plaza, cafe terrace, furniture set, window view, tiled floor room, "
    "residential interior, photoreal home location, photographed location backdrop"
)

_REAL_SCENE_WORDS = re.compile(
    r"\b("
    r"bedroom|living room|kitchen|bathroom|hallway|balcony|street|plaza|cafe|terrace|"
    r"pavement|sidewalk|apartment|residential|outdoor|doorstep|vanity room|"
    r"mexican bedroom|mexican living|mexican street|home hallway|window sill"
    r")\b",
    re.I,
)

_WEAK_THEME = frozenset(
    {
        "",
        "the set theme colour",
        "the set theme color",
        "the packaging dominant color",
        "the packaging dominant colour",
    }
)


def background_mode(plan: dict) -> str:
    raw = (plan.get("background_mode") or "random").strip().lower()
    if raw not in ("random", "solid_virtual", "real_environment"):
        return "random"
    return raw


def resolve_solid_virtual_theme(plan: dict) -> str:
    """solid_virtual 的色底目标：用户色 > 套图主题色 > 产品主色 > 中性灰。"""
    from generation.services.background_color import describe_background, get_background_directive

    user_bg = get_background_directive(plan)
    if user_bg:
        return describe_background(user_bg)

    theme = (plan.get("listing_theme_color_en") or "").strip()
    if theme and theme.lower() not in _WEAK_THEME:
        return theme

    analysis = plan.get("product_analysis") if isinstance(plan, dict) else None
    if isinstance(analysis, dict):
        colors = analysis.get("primary_colors") or analysis.get("colors") or []
        if isinstance(colors, list):
            for c in colors:
                name = str(c or "").strip()
                if name:
                    return f"{name} derived from the product packaging"
        for key in ("dominant_color_en", "packaging_color_en", "primary_color_en"):
            name = str(analysis.get(key) or "").strip()
            if name:
                return f"{name} derived from the product"

    return "soft neutral studio grey (#D0D0D0)"


def solid_virtual_lock_en(plan: dict) -> str:
    theme = resolve_solid_virtual_theme(plan)
    from generation.services.background_color import get_background_directive

    user_bg = get_background_directive(plan)
    color_src = "user-specified backdrop colour" if user_bg else "product/theme colour (no UI colour picked)"
    return (
        "BACKGROUND MODE LOCK — USER SELECTED solid_virtual. "
        f"EVERY non-white frame MUST be a virtual studio: seamless solid or very soft gradient in {theme} "
        f"({color_src}). "
        "The backdrop fills at least 70% of the visible background as a color field — not a photographed place. "
        "FORBIDDEN on every frame: real rooms, furniture, windows, tiles, streets, cafes, balconies, "
        "outdoor locations, residential interiors, lifestyle location photography. "
        "Props may float on the color field; people may appear, "
        "but the backdrop behind them is ONLY the solid/gradient studio — never a photographed home."
    )


def solid_virtual_prompt_block(shot: dict, plan: dict) -> tuple[str, str]:
    """提示词级硬锁：无用户背景色时也必须注入（与 BACKGROUND COLOR LOCK 同级优先级）。"""
    from generation.services.background_color import get_background_directive, is_white_catalog_shot

    if background_mode(plan) != "solid_virtual":
        return "", ""
    if not isinstance(shot, dict) or is_white_catalog_shot(shot, plan):
        return "", ""

    theme = resolve_solid_virtual_theme(plan)
    user_bg = get_background_directive(plan)
    if user_bg:
        # 颜色已由 BACKGROUND COLOR LOCK 负责；这里只钉死「类型=虚拟色底」
        lead = (
            "SOLID VIRTUAL BACKGROUND LOCK — TOP PRIORITY FOR BACKGROUND TYPE: "
            f"this frame MUST be a seamless virtual studio color field (solid or very soft gradient) in {theme}. "
            "FORBIDDEN: real rooms, furniture, windows, tiles, streets, cafes, outdoor locations, "
            "residential interiors, or any photographed place. Soft geometric shadow is OK; "
            "the backdrop itself remains ONLY the studio color field."
        )
    else:
        lead = (
            "SOLID VIRTUAL BACKGROUND LOCK — TOP PRIORITY FOR BACKGROUND TYPE AND COLOUR: "
            f"this frame MUST be a seamless virtual studio color field in {theme}. "
            "Even though the user did not pick a custom colour swatch, EVERY non-white frame still uses "
            "this same solid/soft-gradient studio — never a real environment. "
            "The color field fills at least 70% of the visible background. "
            "FORBIDDEN: real rooms, furniture, windows, tiles, streets, cafes, outdoor locations, "
            "residential interiors, lifestyle location photography, beige empty walls that are not this studio field. "
            "Props and people may appear on the field; walls/backdrop behind them are ONLY this colour. "
            "The product keeps its own real colours."
        )
    tail = (
        f"FINAL CHECK — background type is solid_virtual studio in {theme}; "
        "not a real room, street, cafe, or photographed location."
    )
    return lead, tail


def _studio_scene(theme: str) -> str:
    return (
        f"virtual seamless studio in {theme}: soft solid or gentle gradient only, "
        "no furniture, no windows, no real room"
    )


def rewrite_scene_for_solid_virtual(scene_en: str, theme: str) -> str:
    text = (scene_en or "").strip()
    if not text:
        return _studio_scene(theme)
    if "virtual seamless studio" in text.lower() or "solid or gentle gradient" in text.lower():
        # 仍把主题色钉死，避免旧文案残留别的地点色
        if theme.lower() not in text.lower():
            return f"{text} — colour field locked to {theme}"
        return text
    cleaned = _REAL_SCENE_WORDS.sub("studio color field", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,;")
    return f"{cleaned} — rendered on {_studio_scene(theme)}"


def apply_background_mode_enforcement(plan: dict) -> dict:
    """在卖点/时尚多样性之后调用：把 solid_virtual 真正写进每镜任务与负面词。"""
    if not isinstance(plan, dict):
        return plan
    mode = background_mode(plan)
    plan["background_mode"] = mode
    # 仅当用户明确选择「纯颜色虚拟背景」时才整套锁棚拍；random / real_environment 不注入 solid 锁
    if mode != "solid_virtual":
        plan.pop("background_mode_lock_en", None)
        plan.pop("solid_virtual_theme_en", None)
        for shot in plan.get("shots") or []:
            if not isinstance(shot, dict):
                continue
            shot.pop("background_mode_lock_en", None)
            # 去掉误残留的 solid virtual 覆盖句
            for key in (
                "fashion_model_pose_lock_en",
                "placement_lock",
                "product_pose_lock_en",
                "human_cast_mandatory_en",
                "listing_background_strategy_en",
            ):
                val = (shot.get(key) or "").strip()
                if val and "SOLID VIRTUAL OVERRIDE" in val:
                    shot[key] = val.split("SOLID VIRTUAL OVERRIDE")[0].strip()
                if val and "solid_virtual" in val.lower() and "virtual studio ONLY" in val:
                    # 非用户选择时，不保留强制棚拍策略句
                    if key == "listing_background_strategy_en" and "Virtual studio ONLY" in val:
                        shot.pop(key, None)
        return plan

    from generation.services.background_color import is_white_catalog_shot

    theme = resolve_solid_virtual_theme(plan)
    plan["solid_virtual_theme_en"] = theme

    lock = solid_virtual_lock_en(plan)
    plan["background_mode_lock_en"] = lock
    plan["listing_background_variety_policy_en"] = (
        f"BACKGROUND POLICY — Except index 2 (pure #FFFFFF), EVERY frame is virtual studio "
        f"solid/soft gradient in {theme}. No real environments anywhere in this set. "
        "Same hue on every non-white frame — with or without a UI colour swatch."
    )

    neg_plan = (plan.get("negative_prompt") or "").strip()
    if "real bedroom" not in neg_plan.lower():
        plan["negative_prompt"] = f"{neg_plan}, {REAL_ENV_NEGATIVE}".strip(", ")

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict) or is_white_catalog_shot(shot, plan):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            idx = 0

        shot["listing_background_strategy_en"] = (
            f"BACKGROUND — Virtual studio ONLY. Seamless solid or very soft gradient in {theme}. "
            "No real room, furniture, window, tile, street, cafe, or outdoor. "
            "Same hue on every non-white frame. Color field ≥70% of the background."
        )
        shot["background_mode_lock_en"] = lock

        task = shot.get("marketing_task")
        if isinstance(task, dict):
            if task.get("scene_en"):
                task["scene_en"] = rewrite_scene_for_solid_virtual(task["scene_en"], theme)
            shot["marketing_task"] = task
            lock_task = (shot.get("marketing_task_lock_en") or "").strip()
            if lock_task and "BACKGROUND MODE LOCK" not in lock_task:
                from generation.services.selling_point_engine import _task_block_en

                roster = {
                    int(s.get("index") or 0): s.get("marketing_task")
                    for s in (plan.get("shots") or [])
                    if isinstance(s, dict) and isinstance(s.get("marketing_task"), dict)
                }
                shot["marketing_task_lock_en"] = (
                    f"{_task_block_en(task, plan, shot, roster)} {lock}"
                )

        for key in (
            "fashion_model_pose_lock_en",
            "placement_lock",
            "product_pose_lock_en",
            "human_cast_mandatory_en",
        ):
            val = (shot.get(key) or "").strip()
            if val and _REAL_SCENE_WORDS.search(val):
                shot[key] = (
                    f"{val} SOLID VIRTUAL OVERRIDE — keep the pose/action, but place it on a "
                    f"seamless {theme} studio backdrop; no real location."
                )

        extra = (shot.get("negative_extra") or "").strip()
        if "real bedroom" not in extra.lower():
            shot["negative_extra"] = f"{extra}, {REAL_ENV_NEGATIVE}".strip(", ")

        if shot.get("material_composition_only") and idx in (3, 5):
            mat = (shot.get("material_subject_lock_en") or "").strip()
            if mat and "seamless color field" not in mat.lower():
                shot["material_subject_lock_en"] = (
                    f"{mat} Stage = seamless {theme} color field only (solid_virtual)."
                )
                shot["frame_content_lock"] = shot["material_subject_lock_en"]

    return plan
