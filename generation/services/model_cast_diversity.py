"""跨套图模特身份多样性：同一 SKU 连出多套时，换脸 + 换上衣 + 换裤子/下装。

重点覆盖图 6/7/9（鞋包有人镜）；图 7 强制完整上半身/半身可见时衣裤都要换。
批次索引来自 plan['visual_batch_index']。
"""

from __future__ import annotations

from typing import Any

# 脸/发型卡：与肤色预设组合使用
_FACES_FEMALE: list[dict[str, str]] = [
    {
        "id": "f0",
        "look_en": "oval face, soft features, light freckles across the nose",
        "hair_en": "shoulder-length chestnut wavy hair, middle part",
        "age_en": "about 28",
        "makeup_en": "natural daytime makeup, soft pink lip",
    },
    {
        "id": "f1",
        "look_en": "heart-shaped face, high cheekbones, defined brows",
        "hair_en": "long straight black hair in a low ponytail",
        "age_en": "about 24",
        "makeup_en": "clean skin, brown liner, nude lip",
    },
    {
        "id": "f2",
        "look_en": "round soft face, warm smile lines, full cheeks",
        "hair_en": "short bob with soft caramel highlights",
        "age_en": "about 32",
        "makeup_en": "dewy skin, peach blush, sheer gloss",
    },
    {
        "id": "f3",
        "look_en": "angular jaw, sharp nose bridge, almond eyes",
        "hair_en": "long ash-blonde loose waves, side part",
        "age_en": "about 26",
        "makeup_en": "matte base, soft contour, berry lip",
    },
    {
        "id": "f4",
        "look_en": "narrow face, deep-set eyes, straight brows",
        "hair_en": "dark brown hair in a messy bun with face-framing strands",
        "age_en": "about 30",
        "makeup_en": "minimal makeup, tinted balm only",
    },
    {
        "id": "f5",
        "look_en": "square jaw softened with soft lighting, wide-set eyes",
        "hair_en": "copper-red medium layers, slightly tousled",
        "age_en": "about 27",
        "makeup_en": "warm bronze lids, coral lip",
    },
]

_FACES_MALE: list[dict[str, str]] = [
    {
        "id": "m0",
        "look_en": "oval face, light stubble, friendly eyes",
        "hair_en": "short textured dark brown hair",
        "age_en": "about 30",
        "makeup_en": "natural skin, no makeup",
    },
    {
        "id": "m1",
        "look_en": "square jaw, clean-shaven, thick brows",
        "hair_en": "short faded black hair",
        "age_en": "about 26",
        "makeup_en": "natural skin, no makeup",
    },
    {
        "id": "m2",
        "look_en": "narrow face, light beard, deep-set eyes",
        "hair_en": "medium wavy chestnut hair",
        "age_en": "about 33",
        "makeup_en": "natural skin, no makeup",
    },
]

# 上衣 + 裤子必须成套轮换；图 7 半身/全身时两者都要可见且与上套不同
_OUTFITS_FEMALE: list[dict[str, str]] = [
    {
        "id": "o0",
        "top_en": "cream knit crewneck sweater",
        "bottom_en": "light-wash straight jeans",
        "style_en": "casual weekend",
    },
    {
        "id": "o1",
        "top_en": "black fitted turtleneck",
        "bottom_en": "charcoal tailored trousers",
        "style_en": "smart casual",
    },
    {
        "id": "o2",
        "top_en": "soft sage linen blouse, sleeves rolled",
        "bottom_en": "beige wide-leg pants",
        "style_en": "relaxed chic",
    },
    {
        "id": "o3",
        "top_en": "white oversized cotton shirt",
        "bottom_en": "navy midi denim skirt",
        "style_en": "street casual",
    },
    {
        "id": "o4",
        "top_en": "burgundy short cardigan over a white tee",
        "bottom_en": "black slim ankle pants",
        "style_en": "city day look",
    },
    {
        "id": "o5",
        "top_en": "striped blue-and-white boat-neck top",
        "bottom_en": "olive chino pants",
        "style_en": "fresh daytime",
    },
    {
        "id": "o6",
        "top_en": "camel blazer over a soft pink tee",
        "bottom_en": "dark indigo skinny jeans",
        "style_en": "polished casual",
    },
    {
        "id": "o7",
        "top_en": "lavender cropped hoodie",
        "bottom_en": "grey sweatpants with a clean taper",
        "style_en": "athleisure home-to-street",
    },
]

_OUTFITS_MALE: list[dict[str, str]] = [
    {
        "id": "mo0",
        "top_en": "navy polo shirt",
        "bottom_en": "khaki chino pants",
        "style_en": "smart casual",
    },
    {
        "id": "mo1",
        "top_en": "grey crewneck sweatshirt",
        "bottom_en": "dark denim jeans",
        "style_en": "weekend casual",
    },
    {
        "id": "mo2",
        "top_en": "white oxford button-down, sleeves rolled",
        "bottom_en": "olive trousers",
        "style_en": "city day",
    },
    {
        "id": "mo3",
        "top_en": "black lightweight jacket over a tee",
        "bottom_en": "charcoal joggers",
        "style_en": "athleisure",
    },
]

# 图号 → 相对 batch 的偏移，保证同套内 6/7/9 也不撞脸撞衣
_FRAME_FACE_OFFSET = {6: 0, 7: 2, 9: 4}
_FRAME_OUTFIT_OFFSET = {6: 0, 7: 1, 9: 3}

# 需要换装的镜；图 7 额外要求衣裤都清晰可见
_CAST_FRAMES = frozenset({6, 7, 9})


def _gender(plan: dict) -> str:
    g = (plan.get("talent_cast_gender") or "").strip().lower()
    if not g:
        analysis = plan.get("product_analysis") or {}
        g = (analysis.get("model_cast_gender") or "").strip().lower()
    if g == "male":
        return "male"
    return "female"


def _skin_clause(plan: dict) -> str:
    preset = (plan.get("cast_skin_preset") or "caucasian").strip().lower()
    if preset == "black_only":
        return "Black / deep brown skin only"
    if preset == "diverse":
        return "skin tone suitable for LATAM, may be light, medium or brown — not the same default AI face"
    return "Caucasian / fair skin"


def pick_cast_card(plan: dict, frame_index: int) -> dict[str, Any]:
    batch = int(plan.get("visual_batch_index") or 0)
    gender = _gender(plan)
    faces = _FACES_MALE if gender == "male" else _FACES_FEMALE
    outfits = _OUTFITS_MALE if gender == "male" else _OUTFITS_FEMALE
    face = faces[(batch + _FRAME_FACE_OFFSET.get(frame_index, frame_index)) % len(faces)]
    outfit = outfits[(batch + _FRAME_OUTFIT_OFFSET.get(frame_index, frame_index)) % len(outfits)]
    # 再错开：batch 与 frame 组合，避免偶发同组合
    if frame_index == 7:
        outfit = outfits[(batch * 2 + 1) % len(outfits)]
        face = faces[(batch * 3 + 1) % len(faces)]
    return {
        "frame_index": frame_index,
        "batch": batch,
        "gender": gender,
        "face": face,
        "outfit": outfit,
        "skin_en": _skin_clause(plan),
    }


def build_cast_lock_en(card: dict[str, Any], *, frame_index: int) -> str:
    face = card["face"]
    outfit = card["outfit"]
    who = "woman" if card["gender"] == "female" else "man"
    base = (
        f"MODEL CAST CARD (batch {card['batch']}, frame {frame_index}) — UNIQUE IDENTITY THIS SET: "
        f"a {who}, {face['age_en']}, {card['skin_en']}; face: {face['look_en']}; "
        f"hair: {face['hair_en']}; makeup: {face['makeup_en']}. "
        f"OUTFIT (must be this exact combination, NOT a generic black top + jeans): "
        f"TOP = {outfit['top_en']}; BOTTOM / PANTS = {outfit['bottom_en']}; vibe = {outfit['style_en']}. "
        "Do NOT reuse the default repeated AI influencer face or the same plain outfit from another listing batch."
    )
    if frame_index == 7:
        base += (
            " FRAME 7 OUTFIT RULE — Both the TOP and the PANTS/BOTTOM must be clearly visible and readable "
            "(half-body or 3/4 crop preferred). Change BOTH the face AND the clothes vs other batches: "
            "different hair, different face shape, different top, and different pants/skirt. "
            "Forbidden: only changing the face while keeping the same top and same pants."
        )
    elif frame_index == 6:
        base += (
            " FRAME 6 — If crop is feet-only, still keep the visible pant hem / sock / cuff consistent with "
            f"«{outfit['bottom_en']}»; when more of the body is visible, show the full outfit."
        )
    else:
        base += (
            " FRAME 9 — Outfit must still match this cast card when the body is visible; "
            "do not fall back to a black dress or plain jeans."
        )
    return base


def build_cast_negative(card: dict[str, Any], *, frame_index: int) -> str:
    parts = [
        "same default AI model face as previous listing",
        "repeated influencer face",
        "identical face across batches",
        "same outfit as previous listing batch",
        "generic black top and blue jeans default",
    ]
    if frame_index == 7:
        parts.extend(
            [
                "same pants as previous batch",
                "same top as previous batch",
                "only face swapped with same clothes",
                "crop that hides the outfit so clothes never change",
            ]
        )
    return ", ".join(parts)


def apply_model_cast_diversity(plan: dict) -> dict:
    """为图 6/7/9 写入跨批次模特身份卡（脸+衣裤）。"""
    if not isinstance(plan, dict):
        return plan
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    if not is_listing_ecommerce_plan(plan):
        return plan

    # 鞋包优先；其他有人镜套图也受益
    from generation.services.fashion_accessories import plan_is_fashion_accessories

    fashion = plan_is_fashion_accessories(plan)
    roster: dict[str, Any] = {}
    cards_zh: list[str] = []

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx not in _CAST_FRAMES:
            continue
        mode = (shot.get("human_cast_mode") or "none").strip().lower()
        if mode in ("none", ""):
            continue
        # 营销任务锁人物时仍覆盖身份卡（任务说的是动作，不是固定某张脸）
        card = pick_cast_card(plan, idx)
        lock = build_cast_lock_en(card, frame_index=idx)
        shot["model_cast_card"] = {
            "id": f"{card['face']['id']}+{card['outfit']['id']}",
            "batch": card["batch"],
            "face_id": card["face"]["id"],
            "outfit_id": card["outfit"]["id"],
            "top_en": card["outfit"]["top_en"],
            "bottom_en": card["outfit"]["bottom_en"],
            "hair_en": card["face"]["hair_en"],
        }
        shot["model_cast_lock_en"] = lock
        shot["talent_profile_en"] = lock
        # 头发/体态字段供 prompt_builder 追加
        shot["human_cast_hair_en"] = f"HAIR — {card['face']['hair_en']}."
        if idx == 7 or mode in ("full", "face"):
            shot["human_cast_body_en"] = (
                f"WARDROBE — Top: {card['outfit']['top_en']}. "
                f"Pants/bottom: {card['outfit']['bottom_en']}. "
                "Both garments must be visible and different from other batches."
            )
        neg = (shot.get("negative_extra") or "").strip()
        cast_neg = build_cast_negative(card, frame_index=idx)
        if "same default AI model face" not in neg.lower():
            shot["negative_extra"] = f"{neg}, {cast_neg}".strip(", ")

        # 卖点任务人物句：把衣裤写进去，避免只剩 "candid woman 25-35"
        task = shot.get("marketing_task")
        if isinstance(task, dict) and task.get("person_en"):
            person = task["person_en"]
            wardrobe = (
                f"wearing {card['outfit']['top_en']} and {card['outfit']['bottom_en']}, "
                f"hair: {card['face']['hair_en']}"
            )
            if "wearing " not in person.lower():
                task["person_en"] = f"{person}; {wardrobe}"
            shot["marketing_task"] = task
            if shot.get("marketing_task_person_locked"):
                shot["human_cast_mandatory_en"] = (
                    f"MANDATORY HUMAN — {task['person_en']}. {lock}"
                )
            # 刷新任务单文案，否则 takeover 提示词仍是旧的「25-35 默认女模」
            if shot.get("marketing_task_lock_en") and "MODEL CAST CARD" not in (
                shot.get("marketing_task_lock_en") or ""
            ):
                from generation.services.selling_point_engine import _task_block_en

                roster_tasks = {
                    int(s.get("index") or 0): s.get("marketing_task")
                    for s in (plan.get("shots") or [])
                    if isinstance(s, dict) and isinstance(s.get("marketing_task"), dict)
                }
                try:
                    shot["marketing_task_lock_en"] = _task_block_en(
                        task, plan, shot, roster_tasks
                    )
                except Exception:
                    # 不因个别缺字段的 marketing_task 拖垮整套 prepare
                    pass

        roster[str(idx)] = shot["model_cast_card"]["id"]
        if fashion or idx == 7:
            cards_zh.append(
                f"图{idx}: {card['face']['hair_en'][:28]}… / "
                f"{card['outfit']['top_en'][:24]}… + {card['outfit']['bottom_en'][:24]}…"
            )

    if roster:
        plan["model_cast_roster"] = roster
        plan["talent_roster"] = {
            int(k): v for k, v in roster.items()
        }
        plan["model_cast_diversity_en"] = (
            "MODEL CAST DIVERSITY — Frames 6/7/9 each use a unique face+outfit card for this batch. "
            "Frame 7 MUST change both the face and the full outfit (top AND pants/bottom) vs other batches. "
            "Never reuse the default AI face or the same black-top-and-jeans look."
        )
        if cards_zh:
            plan["model_cast_preview_zh"] = "**【模特换装】** " + "；".join(cards_zh)
    return plan
