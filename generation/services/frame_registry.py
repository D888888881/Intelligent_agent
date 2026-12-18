"""Frame Registry：固定九图营销身份（V2.0 购买路径）；卖点/场景/人物由上游动态填充。"""

from __future__ import annotations

from typing import Any

FRAME_REGISTRY: list[dict[str, Any]] = [
    {
        "index": 1,
        "role": "hero_hook",
        "mission": "High-CTR hero: what it is, top advantage, why click (route-aware composition)",
        "primary_pillar": "click_attraction",
        "visual_story": "Hero readable at thumbnail with one clear verified claim — route may be impact/white-marketing/scene/function/quantity",
        "consumer_takeaway": "I instantly understand why this SKU is worth clicking",
    },
    {
        "index": 2,
        "role": "white_bg_catalog",
        "mission": "Product-truth catalog on pure #FFFFFF — actual sellable unit only",
        "primary_pillar": "product_identity",
        "visual_story": "Upright packshot, label readable, zero marketing copy/lifestyle",
        "consumer_takeaway": "I can clearly see what I will receive",
    },
    {
        "index": 3,
        "role": "core_purchase_reason",
        "mission": "ONE primary purchase reason that drives the buy — not quality macro or usage demo",
        "primary_pillar": "purchase_reason",
        "visual_story": "Single core benefit / effect / utility proof for THIS SKU",
        "consumer_takeaway": "I know the main reason to buy",
    },
    {
        "index": 4,
        "role": "value_proof",
        "mission": "Value proof via correct use / wear / capacity / install — default NOT before/after",
        "primary_pillar": "functional_proof",
        "visual_story": "One authentic usage or relationship proof, or compliant before/after when allowed",
        "consumer_takeaway": "I understand how it works and why it is useful",
    },
    {
        "index": 5,
        "role": "credibility_quality",
        "mission": "Credibility: structure, material, craft, ingredient, or key detail — verified only",
        "primary_pillar": "quality_trust",
        "visual_story": "One meaningful quality/credibility close-up — NOT pack-size decision (frame 8)",
        "consumer_takeaway": "I trust the build / formula / craft",
    },
    {
        "index": 6,
        "role": "felt_benefit",
        "mission": "Felt benefit after use — comfort, ease, cleanliness, natural look; no unverified efficacy",
        "primary_pillar": "benefit_feel",
        "visual_story": "Benefit evidence in a payoff moment — NOT a second how-to demo (frame 4)",
        "consumer_takeaway": "I know what real benefit I will feel after using it",
    },
    {
        "index": 7,
        "role": "audience_immersion",
        "mission": "Target-audience immersion: Mexico-local, real life, UGC feel",
        "primary_pillar": "resonance",
        "visual_story": "Product in the buyer's daily life — NOT functional proof, NOT scroll hero",
        "consumer_takeaway": "This fits someone like me",
    },
    {
        "index": 8,
        "role": "objection_clearance",
        "mission": "Clear top purchase objection with verified size/net/qty/fit/kit/SKU facts",
        "primary_pillar": "objection",
        "visual_story": "Decision facts only — never invent multi-color or multi-pack",
        "consumer_takeaway": "My main doubt is answered with real specs",
    },
    {
        "index": 9,
        "role": "conversion_close",
        "mission": "Conversion close: gift / daily utility / kit value / multi-scene / claim summary",
        "primary_pillar": "conversion",
        "visual_story": "Purchase atmosphere — NOT a repeat of frame-3 claim or frame-1 packshot",
        "consumer_takeaway": "I am ready to order",
    },
]

_BY_INDEX = {int(f["index"]): f for f in FRAME_REGISTRY}


def get_frame_identity(index: int) -> dict[str, Any]:
    return dict(_BY_INDEX.get(int(index) or 0) or {})


def apply_frame_registry(plan: dict) -> dict:
    """写入 plan.frame_registry，并为每镜 stamp 身份字段（不覆盖已有更具体卖点）。"""
    if not isinstance(plan, dict):
        return plan
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    if not is_listing_ecommerce_plan(plan):
        return plan

    plan["frame_registry"] = [dict(f) for f in FRAME_REGISTRY]
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        identity = _BY_INDEX.get(idx)
        if not identity:
            continue
        shot["frame_registry_role"] = identity["role"]
        shot["frame_mission_en"] = identity["mission"]
        shot["frame_visual_story_en"] = identity["visual_story"]
        shot["frame_primary_pillar"] = identity["primary_pillar"]
        task = shot.get("marketing_task") if isinstance(shot.get("marketing_task"), dict) else {}
        takeaway = identity["consumer_takeaway"]
        shot["consumer_takeaway_en"] = takeaway
        if task is not None and isinstance(task, dict):
            old = (task.get("consumer_takeaway_en") or "").strip()
            benefit = (task.get("benefit_en") or "").strip()
            if not old or old == benefit or old == (task.get("goal_en") or "").strip():
                task["consumer_takeaway_en"] = takeaway
                shot["marketing_task"] = task
        if idx == 4 and (shot.get("frame4_variant") or plan.get("frame4_variant_id")) == "before_after_visual":
            ba_takeaway = "I can see the intended before/after difference this product claims"
            shot["consumer_takeaway_en"] = ba_takeaway
            if isinstance(task, dict):
                task["consumer_takeaway_en"] = ba_takeaway
                shot["marketing_task"] = task
        # V2 job 已存在时，把 job 并入 mission 提示
        job_zh = (shot.get("marketing_job_zh") or "").strip()
        if job_zh:
            shot["frame_mission_en"] = f"{identity['mission']} | V2 job: {job_zh}"
    return plan


def registry_lock_en(shot: dict, plan: dict | None = None) -> str:
    """短锁：本镜唯一身份，禁止串味到其他 Frame。"""
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    identity = _BY_INDEX.get(idx)
    if not identity:
        return ""
    others = ", ".join(
        f"#{f['index']}={f['role']}" for f in FRAME_REGISTRY if f["index"] != idx
    )
    variant = ""
    if idx == 4:
        vid = (shot.get("frame4_variant") or (plan or {}).get("frame4_variant_id") or "").strip()
        if vid:
            variant = f" Active variant: {vid}."
    job = (shot.get("marketing_job_id") or "").strip()
    job_bit = f" Marketing job: {job}." if job else ""
    return (
        f"FRAME REGISTRY — Index {idx} role={identity['role']}. "
        f"Mission: {identity['mission']}. "
        f"Visual story: {identity['visual_story']}. "
        f"Consumer takeaway: «{shot.get('consumer_takeaway_en') or identity['consumer_takeaway']}». "
        f"Do NOT inherit visual tasks from other frames ({others}).{variant}{job_bit}"
    )
