"""正确用法合同：先锁握持/接触/承重，再写模特动作。"""

from __future__ import annotations

import re

from generation.services.listing_bundle import is_listing_ecommerce_plan

BODY_CARE_DEVICE_KW = re.compile(
    r"筋膜环|震脂|塑性震|筋膜枪|按摩枪|筋膜按摩|震动按摩|振动按摩|"
    r"fascia\s*ring|massage\s*gun|percussion\s*massager|"
    r"vibration\s*(?:fascia|massage|ring)|body\s*sculpt(?:ing)?\s*(?:ring|gun|device)|"
    r"anillo\s*(?:de\s*)?(?:fascia|masaje)|pistola\s*de\s*masaje",
    re.I,
)
ON_BODY_KW = re.compile(
    r"用在身上|贴在身上|按在身上|作用于身体|身体护理|"
    r"on\s*(?:the\s*)?body|against\s*(?:the\s*)?(?:skin|body)|body\s*contact|"
    r"sobre\s*el\s*cuerpo|en\s*el\s*cuerpo",
    re.I,
)
BODY_SITE_KW = re.compile(
    r"腰|腹|大腿|小腿|手臂|胳膊|肩|背|臀|"
    r"waist|abdomen|belly|thigh|calf|arm|shoulder|back|hip|"
    r"cintura|abdomen|muslo|brazo|espalda",
    re.I,
)
LOAD_BEARING_CONFLICT_KW = re.compile(
    r"\bplank\b|push[\s-]?up|pushup|floor\s*support|hand\s*stand|"
    r"撑地|撑着地|平板支撑|俯卧撑|手撑地|用设备支撑身体|"
    r"bodyweight\s*on\s*(?:the\s*)?(?:device|product|ring)|"
    r"lean(?:ing)?\s*(?:full\s*)?body\s*weight|"
    r"as\s*(?:a\s*)?(?:push[\s-]?up|plank)\s*(?:bar|handle|stand)",
    re.I,
)

_FAT_CLAIM = re.compile(
    r"燃脂|减脂|瘦身|减围|溶脂|fat\s*burn|weight\s*loss|slim(?:ming)?\s*waist|"
    r"quema\s*grasa|pierde\s*peso",
    re.I,
)


def is_body_care_device(text: str) -> bool:
    return bool(BODY_CARE_DEVICE_KW.search(text or ""))


def _blob(analysis: dict | None, user_prompt: str = "") -> str:
    analysis = analysis or {}
    profile = analysis.get("product_function_profile") or {}
    parts = [
        user_prompt or "",
        str(analysis.get("label_text_exact") or ""),
        str(analysis.get("package_ocr_text") or ""),
        str(analysis.get("product_name_zh") or ""),
        str(analysis.get("product_name_en") or ""),
        str(analysis.get("product_name_es") or ""),
        str(analysis.get("category") or ""),
        str(analysis.get("primary_function") or ""),
        str(analysis.get("visual_identity") or ""),
        str(profile.get("identity_name") or ""),
        str(profile.get("core_job") or ""),
        " ".join(str(x) for x in (analysis.get("key_selling_points") or [])[:8]),
    ]
    return " ".join(parts)


def _named_sites(blob: str) -> list[str]:
    mapping = (
        (r"腰|waist|cintura", "waist"),
        (r"腹|abdomen|belly", "abdomen"),
        (r"大腿|thigh|muslo", "thigh"),
        (r"小腿|calf", "calf"),
        (r"手臂|胳膊|arm|brazo", "arm"),
        (r"肩|shoulder", "shoulder"),
        (r"背|back|espalda", "back"),
        (r"臀|hip", "hip"),
    )
    found: list[str] = []
    for pattern, name in mapping:
        if re.search(pattern, blob, re.I) and name not in found:
            found.append(name)
    return found


def build_correct_usage_contract(analysis: dict | None, user_prompt: str = "") -> dict | None:
    """没有身体护理器具证据时返回 None。"""
    blob = _blob(analysis, user_prompt)
    visual = str((analysis or {}).get("visual_identity") or "")
    looks_like_dual_grip_device = bool(
        re.search(r"double[\s-]?loop|dual[\s-]?grip|B[\s-]?shaped|双环|双握", visual, re.I)
        and re.search(r"screen|display|button|LED|屏|按键", visual, re.I)
        and ON_BODY_KW.search(blob)
    )
    if not (
        is_body_care_device(blob)
        or looks_like_dual_grip_device
        or (ON_BODY_KW.search(blob) and re.search(r"环|ring|枪|gun|按摩|massage|震动|vibration", blob, re.I))
    ):
        return None

    sites = _named_sites(blob)
    site_known = bool(sites)
    on_body = bool(ON_BODY_KW.search(blob) or sites or is_body_care_device(blob))
    identity = "筋膜环 / 身体震动护理器"
    if re.search(r"筋膜枪|massage\s*gun|pistola", blob, re.I):
        identity = "筋膜枪 / 深层按摩枪"

    if site_known:
        site_en = ", ".join(sites)
        contact_en = f"the vibrating contact face against soft tissue on the {site_en}"
        pose_en = (
            "Adult sits on a chair or stands naturally. Both hands hold the dual grips. "
            f"The device's contact face presses gently on the {site_en}. "
            "Body weight rests on the chair or the person's own feet — never on the device."
        )
        pose_zh = f"坐姿或自然站立，双手握住双环，设备贴在{site_en}；身体由椅子或双脚支撑，设备不承重。"
        uncertain = []
    else:
        site_en = ""
        contact_en = (
            "the vibrating contact face against soft body tissue "
            "(only a site named by the user or package; otherwise show a neutral soft-tissue hold)"
        )
        pose_en = (
            "Adult sits on a chair or stands naturally. Both hands hold the dual grips or handles. "
            "Press the device's contact face to a soft body area without inventing a fat-loss result. "
            "If no body site is named, prefer a seated grip demo or a gentle press on the outer upper arm. "
            "Body weight rests on the chair or feet. The device never supports the body."
        )
        pose_zh = (
            "坐姿或自然站立，双手握住双环；贴身使用但不编造燃脂效果。"
            "部位未写明时，优先坐姿握持演示或轻贴上臂外侧；设备不承重。"
        )
        uncertain = ["具体贴敷部位未写明，确认前不画腰围缩小前后对比"]

    contract = {
        "kind": "body_care_device",
        "identity_zh": identity,
        "zone": "body_care_device",
        "grip_en": "both hands on the dual loops / grips; device held by the person",
        "grip_zh": "双手握住双环/手柄",
        "contact_surface_en": contact_en,
        "body_sites": sites,
        "body_site_en": site_en or "soft body tissue (unspecified)",
        "site_known": site_known,
        "on_body": on_body,
        "load_bearing": False,
        "pose_en": pose_en,
        "pose_zh": pose_zh,
        "forbidden_en": (
            "plank, push-up, floor support, handstand, leaning full body weight on the device, "
            "using the ring as a push-up bar or fitness stand, feet off the ground on the product"
        ),
        "forbidden_zh": "平板支撑、俯卧撑、手撑地、用本产品支撑身体、把双环当健身支架",
        "allowed_claims_zh": ["双握孔好握", "屏显模式可见", "贴身震动护理"],
        "allowed_claims_es": ["Doble agarre", "Pantalla visible", "Uso sobre el cuerpo"],
        "allowed_claims_pt": ["Agarre duplo", "Tela visível", "Uso no corpo"],
        "allowed_claims_en": ["Dual grip", "Visible screen", "On-body care"],
        "denied_claims": ["燃脂", "减围", "fat burn", "weight loss"],
        "uncertain": uncertain,
        "lock_en": "",
        "preview_zh": "",
    }
    contract["lock_en"] = (
        "CORRECT USAGE CONTRACT — NON-NEGOTIABLE. "
        f"Product: {identity}. "
        f"Grip: {contract['grip_en']}. "
        f"Contact: {contract['contact_surface_en']}. "
        "Load-bearing: FALSE. The device does not support body weight. "
        f"Correct pose: {contract['pose_en']} "
        f"FORBIDDEN poses: {contract['forbidden_en']}. "
        "Do not invent fat-burning, waist-slimming, or medical cure results."
    )
    sites_txt = site_en or "未指定具体部位"
    contract["preview_zh"] = (
        f"正确用法：{contract['pose_zh']} "
        f"握持·{contract['grip_zh']}；接触·{sites_txt}；承重·否。 "
        f"禁止：{contract['forbidden_zh']}。"
    )
    return contract


def usage_conflicts_text(text: str) -> bool:
    return bool(LOAD_BEARING_CONFLICT_KW.search(text or ""))


def strip_conflict_poses(text: str, replacement: str = "") -> str:
    if not text:
        return text
    cleaned = LOAD_BEARING_CONFLICT_KW.sub(" ", text)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,;")
    if replacement and usage_conflicts_text(text):
        return f"{cleaned} {replacement}".strip()
    return cleaned


def claim_denied_by_usage(text: str, contract: dict | None) -> bool:
    if not contract or not text:
        return False
    if _FAT_CLAIM.search(text):
        return True
    for deny in contract.get("denied_claims") or []:
        if deny and deny.lower() in text.lower():
            return True
    return False


def in_use_action_lock_en(contract: dict, *, frame_label: str = "IN-USE") -> str:
    return (
        f"{frame_label} USAGE LOCK — {contract['lock_en']} "
        "Show one correct use moment only. Diversify other frames with grip detail, "
        "screen readout, or post-care lifestyle — do not repeat the same plank-like pose."
    )


def apply_correct_usage_contract(plan: dict) -> dict:
    if not is_listing_ecommerce_plan(plan):
        return plan

    analysis = dict(plan.get("product_analysis") or {})
    user = (plan.get("user_prompt") or plan.get("subject_lock") or "")[:800]
    contract = analysis.get("correct_usage") if isinstance(analysis.get("correct_usage"), dict) else None
    if not contract:
        contract = build_correct_usage_contract(analysis, user)
    if not contract:
        return plan

    analysis["correct_usage"] = contract
    analysis["application_zone"] = "body_care_device"
    analysis["application_zone_en"] = "body-care handheld device used on the body (not a floor support)"
    profile = dict(analysis.get("product_function_profile") or {})
    if profile:
        profile["zone"] = "body_care_device"
        profile["lock_zone"] = True
        profile["contact_site_en"] = contract.get("body_site_en") or "soft body tissue"
        profile["correct_usage"] = contract
        if not profile.get("identity_name") or profile.get("identity_name") in ("上传的商品", "待确认"):
            profile["identity_name"] = contract.get("identity_zh") or profile.get("identity_name")
        if not profile.get("core_job") or "包装或外形" in str(profile.get("core_job") or ""):
            profile["core_job"] = "双手握住设备，把震动接触面贴在身体软组织上护理，设备不承重"
            profile["core_job_en"] = (
                "Hold with both hands and press the vibrating face to soft body tissue; "
                "the device never supports body weight"
            )
        profile["frame4_zh"] = (
            "坐姿或站立正确贴身使用；禁止平板支撑/撑地。"
            if not contract.get("site_known")
            else f"贴在{contract.get('body_site_en')}使用前后的放松感；禁止撑地。"
        )
        profile["inferred_selling_points"] = list(contract.get("allowed_claims_zh") or [])[:4]
        profile["on_image_claims_es"] = list(contract.get("allowed_claims_es") or [])
        profile["on_image_claims_pt"] = list(contract.get("allowed_claims_pt") or [])
        profile["on_image_claims_en"] = list(contract.get("allowed_claims_en") or [])
        if contract.get("uncertain"):
            profile["clarifying_question"] = contract["uncertain"][0]
            # 部位不明仍可出图，但保持 B 档提示
            if profile.get("grade") == "C":
                profile["grade"] = "B"
        analysis["product_function_profile"] = profile
        analysis["key_selling_points"] = [
            *profile.get("user_claims", []),
            *profile.get("inferred_selling_points", []),
        ]
        analysis["spanish_headlines"] = [
            item
            for item in (analysis.get("spanish_headlines") or [])
            if not claim_denied_by_usage(str(item), contract)
        ] or list(contract.get("allowed_claims_es") or [])

    plan["product_analysis"] = analysis
    plan["correct_usage_preview_zh"] = contract.get("preview_zh") or ""
    plan["correct_usage_lock_en"] = contract.get("lock_en") or ""

    usage_lock = in_use_action_lock_en(contract)
    for shot in plan.get("shots") or []:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            idx = 0
        role = (shot.get("role") or "").strip()

        # 清洗已有冲突姿势文案
        for key in (
            "prompt_en",
            "prompt_es",
            "composition_mandate",
            "product_action_lock_en",
            "product_usage_frame_lock_en",
            "human_cast_mandatory_en",
            "action_lock",
            "story_beat_lock",
            "scene_zh",
            "image_goal_zh",
        ):
            raw = shot.get(key)
            if isinstance(raw, str) and usage_conflicts_text(raw):
                shot[key] = strip_conflict_poses(raw, contract["pose_en"] if idx in (4, 6, 7) else "")

        if idx in (4, 6, 7) or role in ("usp_primary", "ease_objection", "trust_quality"):
            shot["correct_usage_lock_en"] = contract["lock_en"]
            shot["creative_visual_task_zh"] = contract.get("pose_zh") or shot.get("creative_visual_task_zh")
            prior = (shot.get("product_usage_frame_lock_en") or "").strip()
            if "CORRECT USAGE CONTRACT" not in prior:
                shot["product_usage_frame_lock_en"] = f"{usage_lock} {prior}".strip()
            action = (shot.get("product_action_lock_en") or "").strip()
            if shot.get("primary_action_id") in ("G05", "G08", "B11") or idx in (6, 7):
                shot["product_action_lock_en"] = (
                    f"{usage_lock} "
                    "PRODUCT ACTION — seated or standing on-body press with dual-hand grip; "
                    "never a plank or floor support."
                ).strip()
            elif action and usage_conflicts_text(action):
                shot["product_action_lock_en"] = usage_lock
            neg = (shot.get("negative_extra") or "").strip()
            shot["negative_extra"] = (
                f"{neg}, plank pose, push-up stance, hands on floor supporting body on the device, "
                f"using product as fitness stand, bodyweight on the ring"
            ).strip(", ")
            if idx == 7 or role == "ease_objection":
                shot["human_cast_mode"] = "full"
                shot["human_cast_mandatory"] = True
                shot["human_cast_mandatory_en"] = (
                    "MANDATORY HUMAN — Real adult using this body-care device correctly: "
                    f"{contract['pose_en']} "
                    "Face or half-body visible. Product clearly in contact with soft tissue or held for grip demo. "
                    "FORBIDDEN: plank, push-up, floor support."
                )
            if idx == 6:
                shot["human_cast_mode"] = shot.get("human_cast_mode") or "hands"
                shot["human_cast_mandatory"] = True
            if idx == 4:
                # 部位不明时，图4不做腰围瘦身前后
                if not contract.get("site_known"):
                    shot["frame4_content_lock"] = (
                        "FRAME 4 — Show correct on-body use comfort: tense soft tissue vs more relaxed feel "
                        "after a short handheld vibration session. "
                        "NO waist measurement, NO fat-loss claim, NO plank."
                    )
        elif idx == 1 or role == "hero_hook":
            neg = (shot.get("negative_extra") or "").strip()
            shot["negative_extra"] = f"{neg}, plank pose, push-up with product, floor support".strip(", ")

    return plan


def format_usage_preview_markdown(plan: dict) -> str:
    text = (plan.get("correct_usage_preview_zh") or "").strip()
    if not text:
        contract = (plan.get("product_analysis") or {}).get("correct_usage") or {}
        text = (contract.get("preview_zh") or "").strip()
    if not text:
        return ""
    return "【正确用法】\n- " + text
