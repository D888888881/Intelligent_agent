"""图 4：有可信转化区才走 before/after；否则走产品价值证明（容量/穿着/安装/使用）。"""

from __future__ import annotations

import re

FRAME_4_NO_COMPARE_TEXT = (
    "FORBIDDEN ON IMAGE — Comparison typography only: no 'before', 'after', 'antes', 'después', "
    "no 使用前, 使用后, no arrows with words, and no left/right stage labels. "
    "One short benefit headline in the user-prompt on-image language is allowed "
    "as a quiet caption outside the comparison halves; do not invent English captions "
    "unless English was requested."
)

FRAME_4_VARIANT_BEFORE_AFTER = "before_after_visual"
FRAME_4_VARIANT_VALUE_DEMO = "value_demonstration"
# 兼容旧常量名
FRAME_4_VARIANT_ID = FRAME_4_VARIANT_BEFORE_AFTER

FRAME_4_LABEL_BEFORE_AFTER_ZH = "使用前→使用后（示意对比，禁 antes/después 标签）"
FRAME_4_LABEL_VALUE_DEMO_ZH = "产品价值证明（使用/容量/安装，非前后对比）"
# 对外默认展示：双路由总称（具体镜以 frame4_variant_label_zh 为准）
FRAME_4_LABEL_ZH = "使用/价值证明（护肤沐浴等默示意前后对比；口腔/鞋包等走真实使用）"

FRAME_4_AMAZON_SCENE_VARIANT = {
    "id": "scene_immersion",
    "label_zh": "场景代入",
}

# 有「用后可见变化」叙事空间的转化区才允许 before/after。
# oral 默认真实刷牙；仅用户/卖点明确要对比（如虚拟美白）时才开 before/after。
_TRANSFORM_ZONES = frozenset(
    {
        "hair",
        "skin_face",
        "skin_body",
        "body_bath",
        "body_hand",
        "body_deo",
        "oral",
        "underarm",
        "callus_care",
        "nail",
        "nail_fungus",
        "home_clean",
        "toilet_clean",
        "fabric_care",
    }
)

# V3.1+：这些类目/转化区默认走「示意性」前后对比（允许营销向虚假对比，非医疗承诺）
_ILLUSTRATIVE_BA_DEFAULT_ZONES = frozenset(
    {
        "hair",
        "skin_face",
        "skin_body",
        "body_bath",
        "body_hand",
        "body_deo",
        "underarm",
        "callus_care",
        "nail",
        "nail_fungus",
        "home_clean",
        "toilet_clean",
        "fabric_care",
    }
)

_CATEGORY_TO_ZONE = {
    "skincare": "skin_face",
    "beauty_makeup": "skin_face",
    "hair": "hair",
    "oral_care": "oral",
    "home": "home_clean",
}

_BEFORE_AFTER_INTENT = re.compile(
    r"前后对比|使用前后|美白对比|虚拟美白|对比效果|before\s*[&/→-]?\s*after|"
    r"whitening\s*compar|before.?after|antes\s*y\s*despu[eé]s|"
    r"示意对比|虚假对比|效果对比",
    re.I,
)
_WHITENING_CLAIM = re.compile(
    r"美白|亮白|whitening|whiten|stain\s*remov|white\s*teeth|dientes\s*blanc|brightening",
    re.I,
)
_SKIN_BATH_PRODUCT = re.compile(
    r"护肤|面霜|精华|乳液|爽肤|面膜|防晒霜|身体乳|润肤|沐浴露|沐浴乳|香皂|洗手乳|"
    r"skincare|serum|moisturizer|moisturiser|lotion|cream|toner|sunscreen|body\s*wash|"
    r"shower\s*gel|body\s*lotion|hand\s*cream|facial|cleanser|洁面|洗发水|护发素|"
    r"shampoo|conditioner|hair\s*mask|hair\s*oil|deodorant|止汗|香体|"
    r"清洁剂|洁厕|洗衣液|洗碗|cleaner|detergent|bleach",
    re.I,
)
_NO_BA_PRODUCT = re.compile(
    r"拖鞋|凉鞋|运动鞋|手提包|双肩包|支架|手机架|工具|扳手|电钻|"
    r"slipper|sneaker|handbag|backpack|phone\s*stand|bracket|wrench|drill",
    re.I,
)

# 各转化区示意性前后对比文案（营销可视化，非临床试验）
_ILLUSTRATIVE_AUTH_BY_ZONE: dict[str, tuple[str, str]] = {
    "skin_face": (
        "ILLUSTRATIVE BEFORE/AFTER (marketing visualisation, not a clinical claim): "
        "LEFT — skin looking dull/uneven as commonly portrayed in beauty ads. "
        "RIGHT — the same face/skin looking fresher, smoother, more even-toned after using THIS SKU. "
        "Keep the hero product packaging identical; no invented lab numbers or medical guarantees.",
        "LEFT duller skin. RIGHT fresher even-toned skin; same person; product unchanged.",
    ),
    "skin_body": (
        "ILLUSTRATIVE BEFORE/AFTER (marketing visualisation): "
        "LEFT — dry or uneven body skin. RIGHT — the same area looking softer and more cared-for after THIS SKU. "
        "Packaging identical; not a medical claim.",
        "LEFT drier body skin. RIGHT softer cared-for skin; same area.",
    ),
    "body_bath": (
        "ILLUSTRATIVE BEFORE/AFTER (marketing visualisation): "
        "LEFT — tired/dull shower-skin feel. RIGHT — the same skin looking clean, fresh, lightly glowing after THIS body wash. "
        "Hero bottle identical; aspirational beauty ad style, not a lab result.",
        "LEFT dull shower skin. RIGHT clean fresh skin; same person; bottle unchanged.",
    ),
    "body_hand": (
        "ILLUSTRATIVE BEFORE/AFTER: LEFT dry hands. RIGHT softer smoother hands after THIS SKU. Not a medical claim.",
        "LEFT dry hands. RIGHT softer hands; product unchanged.",
    ),
    "hair": (
        "ILLUSTRATIVE BEFORE/AFTER (marketing visualisation): "
        "LEFT — frizzy/dull hair. RIGHT — the same hair looking smoother, shinier, more managed after THIS SKU. "
        "Product packaging identical; not a clinical guarantee.",
        "LEFT frizzy dull hair. RIGHT smoother shinier hair; same person.",
    ),
    "body_deo": (
        "ILLUSTRATIVE BEFORE/AFTER: LEFT stressed underarm confidence moment. "
        "RIGHT fresher confident underarm vibe after THIS deodorant. Not a medical claim.",
        "LEFT concern. RIGHT fresh confidence; same person; stick/bottle unchanged.",
    ),
    "underarm": (
        "ILLUSTRATIVE BEFORE/AFTER: LEFT concern. RIGHT fresher confidence after THIS SKU. Not medical.",
        "LEFT concern. RIGHT fresher; product unchanged.",
    ),
    "home_clean": (
        "ILLUSTRATIVE BEFORE/AFTER (marketing visualisation): "
        "LEFT — visibly dirty/stained surface. RIGHT — the same surface looking cleaner after THIS cleaner. "
        "Product bottle visible; aspirational cleaning ad, not a lab certificate.",
        "LEFT dirty surface. RIGHT cleaner surface; same angle; bottle unchanged.",
    ),
    "toilet_clean": (
        "ILLUSTRATIVE BEFORE/AFTER: LEFT stained toilet bowl. RIGHT cleaner bowl after THIS SKU. Not a lab claim.",
        "LEFT stained bowl. RIGHT cleaner bowl; product unchanged.",
    ),
    "fabric_care": (
        "ILLUSTRATIVE BEFORE/AFTER: LEFT dull/stained fabric. RIGHT fresher brighter fabric after THIS SKU.",
        "LEFT dull fabric. RIGHT fresher fabric; product unchanged.",
    ),
    "callus_care": (
        "ILLUSTRATIVE BEFORE/AFTER: LEFT rough callused skin. RIGHT smoother-looking skin after THIS SKU. Not medical.",
        "LEFT rough. RIGHT smoother; product unchanged.",
    ),
    "nail": (
        "ILLUSTRATIVE BEFORE/AFTER: LEFT dull nails. RIGHT tidier healthier-looking nails after THIS SKU. Not medical.",
        "LEFT dull nails. RIGHT tidier nails; product unchanged.",
    ),
    "nail_fungus": (
        "ILLUSTRATIVE BEFORE/AFTER (cosmetic visualisation only, not a medical cure claim): "
        "LEFT concerned nail look. RIGHT tidier cared-for nail look after THIS SKU.",
        "LEFT concern. RIGHT tidier look; product unchanged.",
    ),
}

VARIANT_BY_ID = {
    FRAME_4_VARIANT_BEFORE_AFTER: {
        "id": FRAME_4_VARIANT_BEFORE_AFTER,
        "label_zh": FRAME_4_LABEL_BEFORE_AFTER_ZH,
    },
    FRAME_4_VARIANT_VALUE_DEMO: {
        "id": FRAME_4_VARIANT_VALUE_DEMO,
        "label_zh": FRAME_4_LABEL_VALUE_DEMO_ZH,
    },
    FRAME_4_AMAZON_SCENE_VARIANT["id"]: FRAME_4_AMAZON_SCENE_VARIANT,
}

FRAME_4_VISUAL_SPLIT_EN = (
    "REQUIRED BEFORE/AFTER — Show transformation on the application zone from product vision analysis "
    "(hair strands, shower skin, smile, surface cleaned, etc.) — NOT a wrong body part."
)
FRAME_4_MANDATE_EN = (
    "FRAME 4 — before/after visual contrast; obey product_analysis frame4_authoritative_en for this SKU."
)


def _text_list(val) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def _product_blob(analysis: dict, plan: dict | None = None) -> str:
    plan = plan if isinstance(plan, dict) else {}
    return " ".join(
        [
            str(plan.get("user_prompt") or ""),
            str(analysis.get("category") or ""),
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("product_name_zh") or ""),
            str(analysis.get("key_selling_points") or ""),
            str(analysis.get("on_image_claims_en") or ""),
            str(analysis.get("primary_function") or ""),
            str(analysis.get("stated_claims_en") or ""),
            str(analysis.get("label_text_exact") or "")[:200],
        ]
    )


def resolve_frame4_zone(analysis: dict, plan: dict | None = None) -> str:
    """解析图4转化区：已有 zone → 类目映射 → 品名关键词 → reconcile。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    plan = plan if isinstance(plan, dict) else {}
    zone = (analysis.get("application_zone") or "").strip()
    if zone and zone != "generic":
        return zone
    blob = _product_blob(analysis, plan)
    if _NO_BA_PRODUCT.search(blob):
        return "generic"
    # info matrix / 粗类目
    try:
        from generation.services.listing_v2_purchase_path import resolve_category_route_id

        cat = resolve_category_route_id(analysis, plan.get("user_prompt") or "")
        mapped = _CATEGORY_TO_ZONE.get(cat or "")
        if mapped:
            return mapped
    except Exception:
        pass
    if re.search(r"牙膏|toothbrush|toothpaste|oral|漱口水", blob, re.I):
        return "oral"
    if re.search(r"洗发|护发|shampoo|conditioner|hair\s*mask|发膜", blob, re.I):
        return "hair"
    if re.search(r"沐浴露|沐浴乳|body\s*wash|shower\s*gel|香皂", blob, re.I):
        return "body_bath"
    if re.search(r"身体乳|body\s*lotion|润肤", blob, re.I):
        return "skin_body"
    if re.search(r"洁厕|清洁剂|cleaner|detergent|洗衣液", blob, re.I):
        return "home_clean"
    if _SKIN_BATH_PRODUCT.search(blob):
        return "skin_face"
    try:
        from generation.services.product_usage_semantics import reconcile_application_zone

        z = reconcile_application_zone(analysis, plan.get("user_prompt") or "")
        if z and z != "generic":
            return z
    except Exception:
        pass
    return zone or "generic"


def apply_frame4_mode_flags(plan: dict, analysis: dict | None = None) -> str:
    """把用户选择的 frame4_mode 写成 prefer / force 标志。返回规范化 mode。"""
    plan = plan if isinstance(plan, dict) else {}
    analysis = analysis if isinstance(analysis, dict) else {}
    mode = (
        plan.get("frame4_mode")
        or analysis.get("frame4_mode")
        or "auto"
    )
    mode = str(mode or "auto").strip().lower()
    if mode in ("before_after_visual", "ba", "contrast"):
        mode = "before_after"
    elif mode in ("value_demonstration", "real_use", "use"):
        mode = "value_demo"
    if mode not in ("auto", "before_after", "value_demo"):
        mode = "auto"
    plan["frame4_mode"] = mode
    if mode == "before_after":
        plan["frame4_prefer_before_after"] = True
        plan.pop("frame4_force_value_demo", None)
        analysis["frame4_prefer_before_after"] = True
        analysis.pop("frame4_force_value_demo", None)
    elif mode == "value_demo":
        plan["frame4_force_value_demo"] = True
        plan.pop("frame4_prefer_before_after", None)
        analysis["frame4_force_value_demo"] = True
        analysis.pop("frame4_prefer_before_after", None)
    return mode


def frame4_before_after_preferred(analysis: dict | None, plan: dict | None = None) -> bool:
    """用户要求对比、美白卖点，或护肤/沐浴等高收益类目默认偏好示意对比。"""
    analysis = analysis if isinstance(analysis, dict) else {}
    plan = plan if isinstance(plan, dict) else {}
    apply_frame4_mode_flags(plan, analysis)
    if analysis.get("frame4_prefer_before_after") or plan.get("frame4_prefer_before_after"):
        return True
    if analysis.get("frame4_force_value_demo") or plan.get("frame4_force_value_demo"):
        return False
    if (plan.get("frame4_mode") or "").strip().lower() == "before_after":
        return True
    if (plan.get("frame4_mode") or "").strip().lower() == "value_demo":
        return False
    blob = _product_blob(analysis, plan)
    if _NO_BA_PRODUCT.search(blob):
        return False
    if _BEFORE_AFTER_INTENT.search(blob) or _WHITENING_CLAIM.search(blob):
        return True
    zone = resolve_frame4_zone(analysis, plan)
    if zone in _ILLUSTRATIVE_BA_DEFAULT_ZONES:
        return True
    if _SKIN_BATH_PRODUCT.search(blob) and zone != "oral":
        return True
    return False


_ORAL_BA_COMPOSITION_EN = (
    "COMPOSITION HARD RULE — Clear vertical or horizontal 50/50 BEFORE|AFTER split "
    "must occupy ≥70% of the frame. Subject = close-up smile/teeth (same person). "
    "LEFT = duller/yellower everyday look. RIGHT = brighter cleaner aspirational look. "
    "Tube may appear as a small unchanged prop. "
    "FORBIDDEN as the primary layout: bathroom lifestyle brushing portrait, "
    "single person mid-brush with only a tiny circular inset compare, "
    "waist-up bathrobe selfie, or any non-split hero. "
    "A tiny inset comparison counts as FAILED."
)


def _ensure_oral_before_after_auth(analysis: dict) -> None:
    """口腔对比：注入合规虚拟示意 + 强制对半构图（非医疗承诺）。"""
    base = (
        "ILLUSTRATIVE VIRTUAL COMPARISON (not a medical claim): "
        "LEFT — everyday smile with ordinary dullness/stains as currently visible. "
        "RIGHT — the same person/teeth with a brighter, cleaner look as an aspirational "
        "visualisation of the pack's whitening/freshening promise. "
        "Keep the hero toothpaste packaging identical; never invent clinical results. "
        + _ORAL_BA_COMPOSITION_EN
    )
    existing = (analysis.get("frame4_authoritative_en") or "").strip()
    if existing:
        if "COMPOSITION HARD RULE" not in existing and "50/50" not in existing:
            analysis["frame4_authoritative_en"] = f"{existing} {_ORAL_BA_COMPOSITION_EN}".strip()
    else:
        analysis["frame4_authoritative_en"] = base
    analysis["frame4_visual_split_en"] = (
        "LEFT ordinary dull smile (large half). RIGHT brighter illustrative smile (large half); "
        "same face; packaging unchanged; NOT a lifestyle brushing shot."
    )
    analysis["transformation_subject_en"] = "smile / teeth brightness (illustrative)"
    analysis["frame4_illustrative_ba"] = True


def ensure_illustrative_before_after_auth(analysis: dict, zone: str) -> None:
    """为高收益类目注入示意性前后对比文案（允许营销向虚假对比，禁止医疗承诺）。"""
    if (analysis.get("frame4_authoritative_en") or "").strip():
        analysis.setdefault("frame4_illustrative_ba", True)
        return
    if zone == "oral":
        _ensure_oral_before_after_auth(analysis)
        analysis["frame4_illustrative_ba"] = True
        return
    auth, split = _ILLUSTRATIVE_AUTH_BY_ZONE.get(zone, (None, None))
    if not auth:
        auth, split = _ILLUSTRATIVE_AUTH_BY_ZONE["skin_face"]
    analysis["frame4_authoritative_en"] = auth
    analysis.setdefault("frame4_visual_split_en", split)
    analysis["frame4_illustrative_ba"] = True
    analysis.setdefault(
        "transformation_subject_en",
        {
            "skin_face": "facial skin tone and texture",
            "skin_body": "body skin softness",
            "body_bath": "shower-clean skin freshness",
            "hair": "hair frizz and shine",
            "home_clean": "surface cleanliness",
            "toilet_clean": "toilet bowl cleanliness",
        }.get(zone, "the treated area"),
    )


def frame4_supports_before_after(analysis: dict, plan: dict | None = None) -> bool:
    """护肤/沐浴等默认示意对比；口腔默认真实使用，但用户可选强制前后对比。

    frame4_mode:
      auto — 按类目自动
      before_after — 强制示意前后对比（含牙膏）
      value_demo — 强制真实使用/价值证明
    """
    if not isinstance(analysis, dict):
        return False
    plan = plan if isinstance(plan, dict) else {}
    mode = apply_frame4_mode_flags(plan, analysis)
    if mode == "value_demo" or analysis.get("frame4_force_value_demo") or plan.get("frame4_force_value_demo"):
        return False

    blob = _product_blob(analysis, plan)
    user_force_ba = mode == "before_after" or bool(
        analysis.get("frame4_prefer_before_after") or plan.get("frame4_prefer_before_after")
    )
    # 鞋包工具：即使用户误选对比，仍走价值证明（对比无购买意义）
    if _NO_BA_PRODUCT.search(blob) and not user_force_ba:
        return False
    if _NO_BA_PRODUCT.search(blob) and user_force_ba:
        # 用户强选对比但商品不适合：仍拒绝，避免箱包假前后对比
        return False

    zone = resolve_frame4_zone(analysis, plan)
    if zone and zone != (analysis.get("application_zone") or "").strip():
        analysis["application_zone"] = zone

    if zone not in _TRANSFORM_ZONES:
        # 品名像护肤但 zone 仍 generic：仍可开示意对比
        if _SKIN_BATH_PRODUCT.search(blob) and not re.search(r"牙膏|toothpaste|oral", blob, re.I):
            zone = "skin_face"
            analysis["application_zone"] = zone
        elif user_force_ba and re.search(r"牙膏|toothbrush|toothpaste|oral|漱口水", blob, re.I):
            zone = "oral"
            analysis["application_zone"] = zone
        elif user_force_ba:
            # 用户强制对比但区未知：按面部护肤示意兜底
            zone = "skin_face"
            analysis["application_zone"] = zone
        else:
            return False

    if zone == "oral":
        # 牙膏/口腔：自动模式默认示意前后对比（用户可选 value_demo 关掉）
        # 仅当 frame4_mode=value_demo / force_value_demo 时走真实使用
        if mode == "value_demo" or analysis.get("frame4_force_value_demo") or plan.get(
            "frame4_force_value_demo"
        ):
            return False
        if mode == "auto" or user_force_ba or frame4_before_after_preferred(analysis, plan):
            ensure_illustrative_before_after_auth(analysis, zone)
            return True
        return False

    # 高收益转化区：默认示意前后对比；或用户强制
    if (
        zone in _ILLUSTRATIVE_BA_DEFAULT_ZONES
        or frame4_before_after_preferred(analysis, plan)
        or user_force_ba
    ):
        ensure_illustrative_before_after_auth(analysis, zone)
        return True

    auth = (
        analysis.get("frame4_authoritative_en")
        or analysis.get("frame4_visual_split_en")
        or analysis.get("product_efficacy_anchor_en")
        or ""
    )
    return bool(str(auth).strip())


def _value_demo_kind(analysis: dict, plan: dict) -> str:
    from generation.services.fashion_accessories import plan_is_fashion_accessories, text_matches_fashion_accessories
    from generation.services.selling_point_engine import detect_selling_point_category

    cat = detect_selling_point_category(analysis, plan.get("user_prompt") or "")
    blob = " ".join(
        [
            str(analysis.get("category") or ""),
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("application_zone") or ""),
            str(plan.get("user_prompt") or "")[:200],
        ]
    )
    # 牙膏/口腔绝不能走到鞋靴 worn_in_use
    if (analysis.get("application_zone") or "").strip() == "oral" or re.search(
        r"toothpaste|tooth\s*paste|oral|牙膏|漱口水", blob, re.I
    ):
        return "correct_use"
    if cat == "bags" or (
        plan_is_fashion_accessories(plan)
        and text_matches_fashion_accessories(blob)
        and re_search_bag(blob)
    ):
        return "capacity"
    if cat in ("slippers", "shoes") or (
        plan_is_fashion_accessories(plan) and not re.search(r"牙膏|toothpaste|oral|cream|serum", blob, re.I)
    ):
        return "worn_in_use"
    if re_search_tool(blob):
        return "install_operate"
    return "correct_use"


def finalize_frame4_route(plan: dict, *, job=None) -> dict:
    """准备链末尾硬闸：牙膏/口腔在 auto 下强制 before_after，防止被后续模块盖回 value_demo。"""
    if not isinstance(plan, dict):
        return plan
    if (plan.get("plan_template") or "").strip() not in ("tk_mx_ecommerce_9", "tk_br_ecommerce_9"):
        return plan
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    mode = apply_frame4_mode_flags(plan, analysis)
    zone = resolve_frame4_zone(analysis, plan)
    blob = _product_blob(analysis, plan)
    is_oral = zone == "oral" or bool(re.search(r"toothpaste|tooth\s*paste|牙膏|oral\s*care|漱口水", blob, re.I))
    # 仅口腔任务盖口腔路由版本，避免护发素等任务误标 oral_ba
    if not is_oral:
        plan["frame4_route_version"] = plan.get("frame4_route_version") or "frame4_non_oral_v1"
        return plan
    plan["frame4_route_version"] = "oral_ba_rich_copy_v4"
    analysis["application_zone"] = "oral"
    plan["product_analysis"] = analysis
    shot4 = None
    for shot in plan.get("shots") or []:
        if isinstance(shot, dict) and int(shot.get("index") or 0) == 4:
            shot4 = shot
            break
    if not shot4:
        return plan
    shot4["role"] = "usp_primary"
    tpl = (plan.get("plan_template") or "").strip()
    if mode == "value_demo":
        _apply_value_demonstration(plan, shot4, analysis, tpl=tpl)
        return plan
    # auto / before_after → 示意前后对比
    ensure_illustrative_before_after_auth(analysis, "oral")
    _apply_before_after(plan, shot4, analysis, tpl=tpl)
    shot4["frame4_variant"] = FRAME_4_VARIANT_BEFORE_AFTER
    plan["frame4_variant_id"] = FRAME_4_VARIANT_BEFORE_AFTER
    plan["frame4_prefer_before_after"] = True
    shot4["info_theme_id"] = shot4.get("info_theme_id") or "correct_use"
    # 文案：对比帧卖「变化」而不是「用法」
    if not (shot4.get("display_copy_es_MX") or "").strip() or _norm_headline_is_usage(
        shot4.get("display_copy_es_MX") or shot4.get("headline_es") or ""
    ):
        shot4["display_copy_es_MX"] = "Sonrisa más limpia"
        shot4["headline_es"] = "Sonrisa más limpia"
        shot4["buyer_question"] = "用了以后牙齿/口气有什么看得见的变化？"
    return plan


def _norm_headline_is_usage(text: str) -> bool:
    n = (text or "").strip().casefold()
    return n in {"uso diario correcto", "así se usa de verdad", "modo de uso"} or "uso diario" in n


def re_search_bag(blob: str) -> bool:
    import re

    return bool(re.search(r"bag|handbag|purse|tote|backpack|包|箱包", blob or "", re.I))


def re_search_tool(blob: str) -> bool:
    import re

    return bool(
        re.search(
            r"stand|holder|bracket|clamp|tool|支架|夹|剪刀|剪|wrench|drill|gun|焊",
            blob or "",
            re.I,
        )
    )


def _value_demo_mandate_en(analysis: dict, plan: dict, *, kind: str) -> str:
    noun = (
        str(analysis.get("product_name_en") or analysis.get("category") or "the product").strip()[:80]
    )
    task = None
    for shot in plan.get("shots") or []:
        if int(shot.get("index") or 0) == 4 and isinstance(shot.get("marketing_task"), dict):
            task = shot["marketing_task"]
            break
    visual = (task or {}).get("visual_en") or ""
    benefit = (task or {}).get("benefit_en") or (task or {}).get("headline_en") or ""

    if kind == "capacity":
        core = (
            f"FRAME 4 — VALUE DEMONSTRATION (capacity): show {noun} with everyday items "
            "(phone, wallet, keys) in a believable size relationship — prove useful capacity, "
            "not a fake before/after split."
        )
    elif kind == "worn_in_use":
        core = (
            f"FRAME 4 — VALUE DEMONSTRATION (worn in use): show {noun} on a person mid-action "
            "(walking or slipping on) so structure and fit read clearly — "
            "NOT a before/after split, NOT a white catalog packshot."
        )
    elif kind == "install_operate":
        core = (
            f"FRAME 4 — VALUE DEMONSTRATION (install/operate): show the correct physical use of {noun} "
            "(mounting, clamping, cutting, or adjusting) with the real mechanism visible — "
            "NOT a staged before/after miracle."
        )
    else:
        core = (
            f"FRAME 4 — VALUE DEMONSTRATION (correct use): one candid mid-use moment of {noun} "
            "that proves the verified benefit — NOT a before/after split, NOT a packshot."
        )
    if visual:
        core += f" SHOW IT BY: {visual}."
    if benefit:
        core += f" THE BENEFIT THIS FRAME PROVES: {benefit}."
    core += (
        " THE SAME hero SKU from reference must stay structurally identical. "
        "NO generic-vs-hero product comparison (frame 5). "
        + FRAME_4_NO_COMPARE_TEXT
    )
    return core


def _frame4_mandate_en(analysis: dict, *, needs_model: bool) -> str:
    zone = (analysis.get("application_zone") or "generic").strip()
    subject = (analysis.get("transformation_subject_en") or analysis.get("application_zone_en") or zone).strip()
    model_line = (
        "Include a photorealistic person showing the transformation on the correct application zone."
        if needs_model
        else "NO human model — transform the object/surface the product cleans or treats."
    )
    oral_extra = f" {_ORAL_BA_COMPOSITION_EN}" if zone == "oral" else ""
    return (
        "FRAME 4 — Pain-point before/after in ONE photograph (not collage grid). "
        f"Comparison subject for THIS SKU: {subject}. "
        f"{model_line} "
        "Obey frame4_authoritative_en / product_usage_frame_lock on this shot — derived from vision product analysis, "
        "NOT generic skincare if the product is hair care. "
        "THE SAME hero SKU from reference must be visible. "
        "Transformation subject must dominate the frame (≥70% as a clear LEFT|RIGHT split). "
        "NO generic-vs-hero product comparison (frame 5). "
        + FRAME_4_NO_COMPARE_TEXT
        + oral_extra
    )


def _apply_before_after(plan: dict, shot4: dict, analysis: dict, *, tpl: str) -> None:
    from generation.services.product_usage_semantics import zone_requires_model

    variant_id = FRAME_4_VARIANT_BEFORE_AFTER
    label_zh = FRAME_4_LABEL_BEFORE_AFTER_ZH
    plan["frame4_variant_index"] = 0
    plan["frame4_variant_id"] = variant_id
    plan["frame4_variant_label_zh"] = label_zh
    shot4["frame4_variant"] = variant_id
    shot4["layout_subtype"] = variant_id
    shot4["frame_contract"] = "flex_variant"
    shot4["action_code"] = "frame4_before_after_visual"

    zone = (analysis.get("application_zone") or "").strip()
    needs_model = zone_requires_model(zone)
    mandate = _frame4_mandate_en(analysis, needs_model=needs_model)
    shot4["human_cast_mandatory"] = needs_model
    if needs_model and not (shot4.get("human_cast_mandatory_en") or "").strip():
        shot4["human_cast_mode"] = "full" if zone == "body_bath" else "face"
        from generation.services.product_usage_semantics import (
            FRAME4_MODEL_BY_ZONE,
            FRAME4_MODEL_MANDATE_BASE,
        )

        z = zone or "generic"
        shot4["human_cast_mandatory_en"] = (
            f"{FRAME4_MODEL_MANDATE_BASE} {FRAME4_MODEL_BY_ZONE.get(z, FRAME4_MODEL_BY_ZONE['generic'])}"
        )
    elif not needs_model:
        shot4["human_cast_mode"] = "none"

    shot4["visual_archetype"] = "pain_before_after_single_photo"
    shot4["scene_family"] = "transformation_visual_only"

    auth = (analysis.get("frame4_authoritative_en") or shot4.get("frame4_authoritative_en") or "").strip()
    split_hint = (shot4.get("frame4_visual_split_en") or analysis.get("frame4_visual_split_en") or "").strip()
    shot4["frame_single_focus_en"] = f"{auth or split_hint} {FRAME_4_NO_COMPARE_TEXT}".strip()

    existing = (shot4.get("composition_mandate") or "").strip()
    shot4["composition_mandate"] = f"{existing} {mandate}".strip() if existing else mandate

    batch_name = plan.get("visual_batch_pack_name") or "default"
    shot4["action_lock"] = (
        f"FRAME 4 — before/after visual only ({label_zh}), batch '{batch_name}'. {mandate}"
    )

    usage_lock = (shot4.get("product_usage_frame_lock_en") or "").strip()
    if not usage_lock:
        from generation.services.product_usage_semantics import apply_product_usage_locks

        apply_product_usage_locks(plan)
        usage_lock = (shot4.get("product_usage_frame_lock_en") or "").strip()

    split_en = (shot4.get("frame4_visual_split_en") or analysis.get("frame4_visual_split_en") or "").strip()
    if split_en:
        shot4["frame4_visual_split_en"] = split_en

    anchor = (
        analysis.get("product_efficacy_anchor_en") or shot4.get("frame4_efficacy_anchor_en") or ""
    ).strip()
    auth_line = (analysis.get("frame4_authoritative_en") or shot4.get("frame4_authoritative_en") or "").strip()
    if anchor or auth_line:
        shot4["frame_single_focus_en"] = f"{anchor} {auth_line} {FRAME_4_NO_COMPARE_TEXT}".strip()
    elif split_en:
        shot4["frame_single_focus_en"] = f"{split_en} {FRAME_4_NO_COMPARE_TEXT}"

    shot4.pop("frame4_content_lock", None)

    if tpl == "tk_mx_ecommerce_9":
        shot4["prompt_en"] = f"{anchor} {auth_line} {mandate} {usage_lock}".strip()[:2200]

    shot4["transformation_story_lock"] = (
        f"{anchor} {auth_line} {FRAME_4_NO_COMPARE_TEXT}".strip()
        or (
            "PAIN TRANSFORMATION BEAT — Single-frame before→after visual contrast for core USP; "
            + FRAME_4_NO_COMPARE_TEXT
        )
    )
    shot4["composition_density_lock"] = (
        "COMPOSITION DENSITY — Balanced: clear pain/transformation read at mobile thumbnail."
    )
    shot4.setdefault("marketing_pillar", "核心卖点")
    if not (shot4.get("consumer_question") or "").strip():
        shot4["consumer_question"] = "用了以后改善有多明显？（可带卖点，禁对比标签）"

    from generation.services.listing_copy_language import frame4_caption_lock_en

    headline = (shot4.get("headline_es") or shot4.get("assigned_primary_message_es") or "").strip()
    caption_lock = frame4_caption_lock_en(plan, headline)
    shot4["frame4_no_text_lock_en"] = caption_lock
    shot4["diversity_lock"] = (
        f"Frame 4 — before/after visual with one on-image-language benefit caption; "
        f"no antes/después labels; camera and product rotation must differ from frames 1/2/5. "
        f"{caption_lock}"
    )
    neg_extra = (shot4.get("negative_extra") or "").strip()
    shot4["negative_extra"] = (
        f"{neg_extra}, antes después text, before after labels, 使用前 使用后, comparison arrows with words, "
        "split-screen stage labels, generic product beside hero SKU, competitor comparison layout, "
        "plain trust lifestyle only, frame 6 duplicate bathroom scene, no visible before after contrast, "
        "single packshot only, no split lighting, no transformation subject"
    ).strip(", ")
    shot4["frame4_output_contract_en"] = (
        "OUTPUT CONTRACT — Index 4 must show visible before/after on application zone in ONE photo; "
        f"{caption_lock}"
    )
    plan["frame4_flex_summary_en"] = (
        f"Frame 4 is before/after visual ({label_zh}); "
        "never render before/after wording; never generic-vs-hero product compare on this frame."
    )


def _apply_value_demonstration(plan: dict, shot4: dict, analysis: dict, *, tpl: str) -> None:
    kind = _value_demo_kind(analysis, plan)
    variant_id = FRAME_4_VARIANT_VALUE_DEMO
    label_zh = FRAME_4_LABEL_VALUE_DEMO_ZH
    plan["frame4_variant_index"] = 0
    plan["frame4_variant_id"] = variant_id
    plan["frame4_variant_label_zh"] = label_zh
    plan["frame4_value_demo_kind"] = kind

    shot4["frame4_variant"] = variant_id
    shot4["layout_subtype"] = variant_id
    shot4["frame_contract"] = "flex_variant"
    shot4["action_code"] = f"frame4_value_demo_{kind}"
    shot4["visual_archetype"] = "value_demonstration"
    shot4["scene_family"] = "product_value_proof"

    mandate = _value_demo_mandate_en(analysis, plan, kind=kind)
    shot4["composition_mandate"] = mandate
    shot4["action_lock"] = f"FRAME 4 — value demonstration ({kind} / {label_zh}). {mandate}"
    shot4["frame_single_focus_en"] = mandate
    shot4["transformation_story_lock"] = mandate
    # 彻底剥离 before/after 残留，避免与真实使用任务冲突
    for key in (
        "frame4_visual_split_en",
        "frame4_content_lock",
        "frame4_authoritative_en",
        "before_after_visual_en",
    ):
        shot4.pop(key, None)
    # 也清掉 analysis 拷贝到 shot 后的对比锁
    if "LEFT:" in (shot4.get("product_usage_frame_lock_en") or ""):
        shot4["product_usage_frame_lock_en"] = (
            "VALUE DEMO — show correct real use; never invent LEFT/RIGHT before-after halves."
        )
    if "before→after" in (shot4.get("conversion_visual_lock_en") or "").lower() or "LEFT:" in (
        shot4.get("conversion_visual_lock_en") or ""
    ):
        shot4["conversion_visual_lock_en"] = (
            "FRAME 4 VALUE DEMONSTRATION — Real mid-use proof; NOT a before/after split."
        )

    # 人物：穿着/使用类需要人；容量/静物可不需要
    if kind in ("worn_in_use", "correct_use", "install_operate"):
        shot4["human_cast_mandatory"] = True
        shot4["human_cast_mode"] = "full"
        if not (shot4.get("human_cast_mandatory_en") or "").strip():
            shot4["human_cast_mandatory_en"] = (
                "MANDATORY HUMAN — Show a photorealistic person correctly using or wearing the hero SKU; "
                "product structure must stay identical to reference."
            )
    elif kind == "capacity":
        shot4["human_cast_mandatory"] = False
        shot4["human_cast_mode"] = "none"
        shot4.pop("human_cast_mandatory_en", None)

    shot4["composition_density_lock"] = (
        "COMPOSITION DENSITY — Value proof readable at mobile thumbnail; product structure sharp."
    )
    shot4.setdefault("marketing_pillar", "核心卖点")
    if not (shot4.get("consumer_question") or "").strip():
        shot4["consumer_question"] = "这个产品实际能帮我做什么？（真实使用/容量/安装，非虚假对比）"

    from generation.services.listing_copy_language import frame4_caption_lock_en

    headline = (shot4.get("headline_es") or shot4.get("assigned_primary_message_es") or "").strip()
    caption_lock = frame4_caption_lock_en(plan, headline)
    shot4["frame4_no_text_lock_en"] = caption_lock
    shot4["diversity_lock"] = (
        f"Frame 4 — value demonstration ({kind}) with one on-image-language benefit caption; "
        f"NO before/after split; camera must differ from frames 1/2/5. {caption_lock}"
    )
    neg_extra = (shot4.get("negative_extra") or "").strip()
    shot4["negative_extra"] = (
        f"{neg_extra}, before after split, antes después, 使用前 使用后, fake transformation halves, "
        "medical miracle claims, invented benefits, competitor comparison layout, "
        "white catalog packshot only"
    ).strip(", ")
    shot4["frame4_output_contract_en"] = (
        f"OUTPUT CONTRACT — Index 4 is value demonstration ({kind}) in ONE photo; "
        f"not a before/after split. {caption_lock}"
    )
    if tpl == "tk_mx_ecommerce_9":
        shot4["prompt_en"] = mandate[:2200]
    plan["frame4_flex_summary_en"] = (
        f"Frame 4 is value demonstration ({kind} / {label_zh}); "
        "not before/after; never invent unsupported performance claims."
    )


def enrich_frame4_from_marketing_task(plan: dict) -> dict:
    """卖点引擎之后：把图4已分配的 visual/benefit 写进价值证明锁。"""
    if not isinstance(plan, dict):
        return plan
    if (plan.get("frame4_variant_id") or "") != FRAME_4_VARIANT_VALUE_DEMO:
        return plan
    shot4 = None
    for shot in plan.get("shots") or []:
        if int(shot.get("index") or 0) == 4:
            shot4 = shot
            break
    if not shot4 or (shot4.get("frame4_variant") or "") != FRAME_4_VARIANT_VALUE_DEMO:
        return plan
    analysis = plan.get("product_analysis") or {}
    kind = plan.get("frame4_value_demo_kind") or _value_demo_kind(analysis, plan)
    mandate = _value_demo_mandate_en(analysis, plan, kind=kind)
    shot4["composition_mandate"] = mandate
    shot4["action_lock"] = f"FRAME 4 — value demonstration ({kind}). {mandate}"
    shot4["frame_single_focus_en"] = mandate
    shot4["transformation_story_lock"] = mandate
    if (plan.get("plan_template") or "") == "tk_mx_ecommerce_9":
        shot4["prompt_en"] = mandate[:2200]
    # 若卖点引擎已接管文案，保留 marketing_task，但去掉 before/after 专属输出合同
    shot4["frame4_output_contract_en"] = (
        f"OUTPUT CONTRACT — Index 4 is value demonstration ({kind}) in ONE photo; "
        "not a before/after split."
    )
    return plan


def apply_frame4_flex_variant(plan: dict, *, job=None) -> dict:
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    if not is_listing_ecommerce_plan(plan):
        return plan

    shots = plan.get("shots") or []
    shot4 = None
    for shot in shots:
        if int(shot.get("index") or 0) == 4:
            shot4 = shot
            break
    if not shot4:
        return plan
    tpl = (plan.get("plan_template") or "").strip()
    if tpl == "tk_mx_ecommerce_9":
        shot4["role"] = "usp_primary"
    role4 = (shot4.get("role") or "").strip()
    if role4 != "usp_primary":
        return plan

    from generation.services.product_usage_semantics import apply_product_usage_locks

    apply_product_usage_locks(plan)
    analysis = plan.get("product_analysis") or {}
    if not isinstance(analysis, dict):
        analysis = {}
        plan["product_analysis"] = analysis
    # 用户 UI 选择：auto / before_after / value_demo
    apply_frame4_mode_flags(plan, analysis)

    if frame4_supports_before_after(analysis, plan):
        _apply_before_after(plan, shot4, analysis, tpl=tpl)
        zone = (analysis.get("application_zone") or "").strip()
        # 示意/营销向对比：全转化区统一合规声明（允许虚假示意，禁止医疗承诺）
        if analysis.get("frame4_illustrative_ba") or zone in _ILLUSTRATIVE_BA_DEFAULT_ZONES or zone == "oral":
            extra = (
                "ILLUSTRATIVE BEFORE/AFTER COMPLIANCE — Marketing-style visualisation is allowed "
                "(aspirational left/right contrast even if dramatized). "
                "FORBIDDEN: medical/clinical guarantees, invented lab numbers, disease-cure claims. "
                "Do NOT print the words before/after/antes/después on the image."
            )
            if zone == "oral":
                extra = (
                    "ORAL BEFORE/AFTER COMPLIANCE — Illustrative visualisation only, "
                    "not a medical or clinical whitening guarantee. No invented lab numbers. "
                    "Do NOT print before/after/antes/después labels."
                )
            shot4["composition_mandate"] = f"{shot4.get('composition_mandate') or ''} {extra}".strip()
            shot4["frame4_compliance_en"] = extra
            shot4["info_theme_id"] = shot4.get("info_theme_id") or "correct_use"
            # 与矩阵对齐：对比帧仍回答「用了有什么变化」
            if not (shot4.get("buyer_question") or "").strip():
                shot4["buyer_question"] = "用了以后改善有多明显？"
    else:
        _apply_value_demonstration(plan, shot4, analysis, tpl=tpl)

    plan["shots"] = shots
    return plan
