"""每镜唯一背景模式：studio_scene / real_lifestyle_scene / creative_commercial / pure_white。"""

from __future__ import annotations

import re
from typing import Any

# 背景模式常量
BG_PURE_WHITE = "pure_white_scene"
BG_STUDIO = "studio_scene"
BG_REAL_LIFESTYLE = "real_lifestyle_scene"
BG_CREATIVE = "creative_commercial_scene"
BG_TEXTURED = "textured_surface_scene"

# 默认按镜（用户未选 solid_virtual 时）
_DEFAULT_BY_INDEX: dict[int, str] = {
    1: BG_CREATIVE,
    2: BG_PURE_WHITE,
    3: BG_STUDIO,
    4: BG_REAL_LIFESTYLE,
    5: BG_STUDIO,
    6: BG_REAL_LIFESTYLE,
    7: BG_REAL_LIFESTYLE,
    8: BG_TEXTURED,
    9: BG_REAL_LIFESTYLE,
}

_STRATEGY_EN: dict[str, str] = {
    BG_PURE_WHITE: (
        "BACKGROUND MODE — pure_white_scene ONLY: seamless #FFFFFF. "
        "No props room, no furniture, no lifestyle location."
    ),
    BG_STUDIO: (
        "BACKGROUND MODE — studio_scene ONLY: seamless solid or soft gradient studio. "
        "No real residential rooms, no windows, no furniture sets."
    ),
    BG_REAL_LIFESTYLE: (
        "BACKGROUND MODE — real_lifestyle_scene: a believable everyday place matching product use "
        "(e.g. clean bathroom for oral care). Soft natural light. "
        "Furniture/windows allowed when they support authentic use. "
        "Do NOT force a grey seamless studio unless the user selected solid_virtual."
    ),
    BG_CREATIVE: (
        "BACKGROUND MODE — creative_commercial_scene: refined campaign surface or shallow-DOF "
        "set in the listing theme; not a blank compliance white."
    ),
    BG_TEXTURED: (
        "BACKGROUND MODE — textured_surface_scene: clean flat-lay surface "
        "(marble, linen, wood) — overhead or slight angle; no full residential room."
    ),
}

# solid_virtual 下禁止出现的「真房间」要求
_LIFESTYLE_ASK = re.compile(
    r"\b("
    r"believable everyday place|cozy everyday|real residential|real bathroom|"
    r"real bedroom|lifestyle interior|natural window light|photographed home|"
    r"everyday bathroom|clean bathroom sink|residential interior"
    r")\b",
    re.I,
)

# real_lifestyle 下禁止出现的「禁真房间」句
_STUDIO_BAN_ROOM = re.compile(
    r"(?:no furniture,\s*no windows,\s*no real room|"
    r"FORBIDDEN[^.]*real rooms[^.]*\.|"
    r"never a photographed (?:home|place|location)[^.]*\.|"
    r"No real room, furniture, window[^.]*\.)",
    re.I,
)


def resolve_frame_background_mode(index: int, plan: dict) -> str:
    from generation.services.background_mode_enforce import background_mode
    from generation.services.background_color import is_white_catalog_shot

    user_mode = background_mode(plan)
    if index == 2:
        return BG_PURE_WHITE
    # 探测白底镜
    for shot in plan.get("shots") or []:
        if isinstance(shot, dict) and int(shot.get("index") or 0) == index:
            if is_white_catalog_shot(shot, plan):
                return BG_PURE_WHITE
            break
    if user_mode == "solid_virtual":
        return BG_STUDIO
    if user_mode == "real_environment":
        if index in (4, 6, 7, 9):
            return BG_REAL_LIFESTYLE
        if index == 8:
            return BG_TEXTURED
        if index == 2:
            return BG_PURE_WHITE
        return BG_CREATIVE if index == 1 else BG_STUDIO
    # random / 默认：按镜独立
    return _DEFAULT_BY_INDEX.get(index, BG_STUDIO)


def apply_background_router(plan: dict) -> dict:
    """为每镜写入 background_route，并刷新 listing_background_strategy_en（非 solid 时）。"""
    if not isinstance(plan, dict):
        return plan
    from generation.services.listing_bundle import is_listing_ecommerce_plan
    from generation.services.background_mode_enforce import background_mode

    if not is_listing_ecommerce_plan(plan):
        return plan

    user_mode = background_mode(plan)
    routes: dict[str, str] = {}
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx <= 0:
            continue
        route = resolve_frame_background_mode(idx, plan)
        shot["background_route"] = route
        routes[str(idx)] = route
        strategy = _STRATEGY_EN.get(route, "")
        # solid_virtual 时 strategy 仍由 background_mode_enforce 的棚拍句主导；这里只记 route
        if user_mode != "solid_virtual" or route == BG_PURE_WHITE:
            shot["listing_background_strategy_en"] = strategy
        elif user_mode == "solid_virtual" and route == BG_STUDIO:
            # 保留 enforce 写入的 Virtual studio ONLY；补 route 标记
            existing = (shot.get("listing_background_strategy_en") or "").strip()
            if "BACKGROUND MODE — studio_scene" not in existing:
                shot["listing_background_strategy_en"] = (
                    f"{existing} {_STRATEGY_EN[BG_STUDIO]}".strip()
                    if existing
                    else _STRATEGY_EN[BG_STUDIO]
                )
    plan["background_routes"] = routes
    return plan


def strip_background_conflicts(text: str, shot: dict, plan: dict) -> tuple[str, list[str]]:
    """按本镜 background_route 删除冲突背景句。"""
    warnings: list[str] = []
    if not text:
        return "", warnings
    route = (shot.get("background_route") or "").strip()
    if not route:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            idx = 0
        route = resolve_frame_background_mode(idx, plan)

    out = text
    from generation.services.background_mode_enforce import background_mode

    user_mode = background_mode(plan)

    if route in (BG_STUDIO, BG_PURE_WHITE) or user_mode == "solid_virtual":
        # 去掉「真实生活场景」要求，避免与棚拍锁对掐
        new_text, n = _LIFESTYLE_ASK.subn("studio color field", out)
        if n:
            warnings.append(f"bg_stripped_lifestyle_ask:{n}")
            out = new_text
    if route == BG_REAL_LIFESTYLE and user_mode != "solid_virtual":
        new_text, n = _STUDIO_BAN_ROOM.subn(" ", out)
        if n:
            warnings.append(f"bg_stripped_studio_ban:{n}")
            out = new_text
        # 去掉误注入的 SOLID VIRTUAL 块（resolver 也会做，这里双保险）
        if "SOLID VIRTUAL BACKGROUND LOCK" in out:
            warnings.append("bg_stripped_solid_lock_on_lifestyle")
            out = re.sub(
                r"SOLID VIRTUAL BACKGROUND LOCK[\s\S]*?(?=\n\n|[A-Z]{3,} [A-Z]|FINAL CHECK|\Z)",
                " ",
                out,
                count=1,
            )
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out, warnings
