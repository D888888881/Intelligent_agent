"""创意视觉导演：每镜一个不可互换的主变量，降低套图雷同。"""

from __future__ import annotations

from typing import Any

# 每镜主变量：动作 / 景别 / 情绪光 / 道具关系 — 只选一个强调点
_FRAME_VISUAL_VARS: dict[int, tuple[dict[str, str], ...]] = {
    1: (
        {
            "action": "product-only scroll-stopping hero, slight dynamic tilt, NO model",
            "framing": "medium product hero, 55–70% of frame, no human",
            "light": "hard-soft commercial key with crisp rim",
            "prop": "minimal accent prop that does not compete",
        },
        {
            "action": "product emerging from theme color field",
            "framing": "tight three-quarter hero",
            "light": "bold directional key, deep shadow pocket",
            "prop": "none — product alone",
        },
    ),
    3: (
        {
            "action": "macro material skim",
            "framing": "extreme close-up surface ≥70%",
            "light": "raking side light for texture",
            "prop": "none",
        },
        {
            "action": "print/finish detail hold",
            "framing": "edge-to-edge material plate",
            "light": "soft overhead with specular sparkle",
            "prop": "none",
        },
    ),
    4: (
        {
            "action": "one mid-use gesture only (apply / dispense / brush)",
            "framing": "hands + product dominant, face optional",
            "light": "soft window daylight",
            "prop": "one correct tool only (e.g. toothbrush)",
        },
        {
            "action": "before/after split on the true application zone (when variant allows)",
            "framing": "split halves share one continuous subject",
            "light": "matched key both halves; only brightness may change",
            "prop": "hero SKU visible once",
        },
    ),
    5: (
        {
            "action": "structural reveal (cap / seam / joint / nozzle)",
            "framing": "macro structure, one detail only",
            "light": "precision studio softbox",
            "prop": "none",
        },
        {
            "action": "opened mechanism or pack interface",
            "framing": "3/4 detail, structure sharp",
            "light": "cool-neutral craft light",
            "prop": "none",
        },
    ),
    6: (
        {
            "action": "benefit moment AFTER use — not the same gesture as frame 4",
            "framing": "product still readable, emotion secondary",
            "light": "warm practical daylight",
            "prop": "context prop that proves the benefit",
        },
        {
            "action": "quiet satisfaction beat with packaging readable",
            "framing": "waist-up lifestyle with product in focus zone",
            "light": "golden practical bounce",
            "prop": "routine items already in use",
        },
    ),
    7: (
        {
            "action": "natural hold integrated into routine — not a hard sell stare",
            "framing": "half / 3/4 body; product in focus triangle",
            "light": "TikTok-organic soft key",
            "prop": "wardrobe that matches target buyer, not generic black turtleneck default",
        },
        {
            "action": "candid mid-routine glance with product in hand",
            "framing": "environmental portrait; product ≥12% of frame",
            "light": "mixed practical + soft fill",
            "prop": "one lifestyle prop that signals audience identity",
        },
    ),
    8: (
        {
            "action": "spec / net-content / kit clarity flat-lay",
            "framing": "overhead or high 45°",
            "light": "even catalog light, no drama",
            "prop": "only verified size markers — never invent numbers",
        },
    ),
    9: (
        {
            "action": "post-purchase daily payoff — different wardrobe and gesture from frame 7",
            "framing": "wider lifestyle; product still identifiable",
            "light": "warm aspirational late-day light",
            "prop": "routine completion (e.g. tidy vanity after oral care)",
        },
        {
            "action": "quiet ownership moment, not another packshot",
            "framing": "environmental medium shot",
            "light": "soft dusk practical",
            "prop": "lived-in setting matching the product category",
        },
    ),
}


def _batch_pick(plan: dict, index: int) -> dict[str, str]:
    options = _FRAME_VISUAL_VARS.get(index) or ()
    if not options:
        return {}
    try:
        batch = int(plan.get("visual_batch_index") or plan.get("listing_variation_nonce") or 0)
    except (TypeError, ValueError):
        batch = 0
    return dict(options[batch % len(options)])


def apply_creative_visual_director(plan: dict) -> dict:
    """为每镜写入唯一视觉主变量锁，拉开套图差异。"""
    if not isinstance(plan, dict):
        return plan
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    if not is_listing_ecommerce_plan(plan):
        return plan

    director: dict[str, Any] = {"frames": {}}
    used_actions: list[str] = []
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx in (0, 2):
            continue
        pick = _batch_pick(plan, idx)
        if not pick:
            continue
        # 图4：按 variant 选动作轨
        if idx == 4:
            variant = (shot.get("frame4_variant") or plan.get("frame4_variant_id") or "").strip()
            opts = _FRAME_VISUAL_VARS.get(4) or ()
            if variant == "before_after_visual" and len(opts) >= 2:
                pick = dict(opts[1])
            else:
                pick = dict(opts[0]) if opts else pick
        # 避免与已用 action 字面完全相同
        action = pick.get("action") or ""
        if action in used_actions and len(_FRAME_VISUAL_VARS.get(idx) or ()) > 1:
            alt = _batch_pick({**plan, "visual_batch_index": int(plan.get("visual_batch_index") or 0) + 1}, idx)
            if alt.get("action") and alt["action"] not in used_actions:
                pick = alt
                action = pick.get("action") or ""
        if action:
            used_actions.append(action)

        lock = (
            "CREATIVE VISUAL DIRECTOR — One unique visual story for this frame only. "
            f"PRIMARY ACTION: {pick.get('action')}. "
            f"FRAMING: {pick.get('framing')}. "
            f"LIGHT MOOD: {pick.get('light')}. "
            f"PROP RULE: {pick.get('prop')}. "
            "Do not reuse another frame's action, framing, or light mood. "
            "Camera angle serves this story and product geometry — "
            "never force a new angle that hides the SKU identity."
        )
        shot["creative_visual_director_en"] = lock
        prior = (shot.get("creative_detail_direction_en") or "").strip()
        if "CREATIVE VISUAL DIRECTOR" not in prior:
            shot["creative_detail_direction_en"] = f"{lock} {prior}".strip()
        director["frames"][str(idx)] = pick

    plan["creative_visual_director"] = director
    return plan
