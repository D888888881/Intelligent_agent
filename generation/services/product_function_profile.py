"""产品功能档案：先确定商品身份和核心任务，再把推断卖点交给文案和效果图。"""

from __future__ import annotations

import re

from generation.services.product_listing_narrative import (
    default_portuguese_usps_for_zone,
    default_spanish_usps_for_zone,
)
from generation.services.product_usage_semantics import (
    BODY_BATH_KW,
    BODY_CARE_DEVICE_KW,
    BODY_WASH_STRONG_KW,
    CALLUS_CARE_KW,
    DEODORANT_KW,
    HAIR_STRONG_KW,
    HAND_BODY_KW,
    HAND_WASH_KW,
    HOME_CLEAN_KW,
    NAIL_FUNGUS_KW,
    ORAL_KW,
    SKIN_FACE_KW,
    WEARABLE_KW,
    ZONE_PROFILES,
    _packaging_implies_body_wash,
    is_body_care_device,
    is_callus_care,
    is_facial_exfoliation,
)
from generation.services.tool_product_scene import is_handheld_tool, tool_scene

_SYSTEM_HINT = re.compile(r"\[系统提示\][\s\S]*$")
_LISTING_BOILER = re.compile(
    r"帮我(?:分析|制作|生成)|制作\s*\d+\s*张|商品主图|商品白底图|商品详情图|"
    r"不要拼图|多视角展示|图中文字使用[^，。；]*|面向\s*TikTok\s*Shop[^，。；]*|"
    r"包括\s*1\s*张[^。]*|白底图|详情图|"
    r"分析该商品的作用(?:和卖点)?|分析(?:一下)?(?:商品)?(?:的)?(?:作用|卖点)|"
    r"\d+\s*张(?:商品)?(?:主图|详情图|白底图)?",
    re.I,
)
_COLOR_ASK = re.compile(r"多色|几种颜色|多个颜色|配色|colorways|multiple\s+colors", re.I)
_ICE_RE = re.compile(
    r"制冰\s*[摸模膜]具|冰格模具|冰块模具|ice\s*cube(?:\s*(?:tray|mold))?|ice\s*tray|molde\s+de\s+hielo",
    re.I,
)
_SOFA_RE = re.compile(
    r"沙发|sofa|couch|sof[aá]|canap[eé]|loveseat|sectional",
    re.I,
)
_SOFA_COVER_RE = re.compile(
    r"沙发套|沙发罩|sofa\s*cover|slipcover|couch\s*cover|funda\s+(?:de\s+)?sof|"
    r"cubre\s*sof|protector\s+de\s+sof[aá](?!\s*manchas)",
    re.I,
)
_SOFA_EXCLUDE_RE = re.compile(
    r"沙发清洁|sofa\s*cleaner|furniture\s*cleaner|stain\s*protector|"
    r"防污|清洁剂|sofa\s*pad|沙发垫",
    re.I,
)
_THIS_IS = re.compile(
    r"(?:这是|这款产品是|这款是|本品是)(?:一个|一款|一台|一只|一件)?\s*([^，。,；;]{2,40})"
)
_VAGUE_NAME = re.compile(r"^(这个|那个|很好用|好用|产品|商品|东西|本品)$")
_TRAILING_DEBRIS = re.compile(r"(的作用|作用|9\s*张|分析|帮我|用在身上).*$")
_FRAME4_CAPTION = (
    "One short benefit caption is allowed. "
    "No antes, después, before, after, or stage labels on the image."
)
_IN_USE_EN = (
    "ONE photo with two states of the same subject. "
    "LEFT: before this product is used. "
    "RIGHT: the same subject after this product is used. "
    "The product matches the reference shape and colors. "
    f"{_FRAME4_CAPTION}"
)
_ICE_FRAME4_EN = (
    "ONE photo. "
    "COMPARISON SUBJECT: one drinking glass. "
    "LEFT: the drink with no ice. "
    "RIGHT: the same drink with ice cubes made in this mold. "
    "The mold cavities and colors match the reference. "
    f"{_FRAME4_CAPTION}"
)
_ICE_FRAME4_ZH = "同一杯饮料。左边没有冰块，右边放入这只模具做出的冰块。模具的孔型和颜色照参考图。"
_SOFA_FRAME4_EN = (
    "ONE photo. "
    "COMPARISON SUBJECT: the same adult sitting. "
    "LEFT: that person sits on a plain hard chair, body stiff, one hand on the lower back, looking uncomfortable. "
    "RIGHT: the same person sits in this sofa from the reference, body relaxed, leaning into the backrest, looking comfortable. "
    "The sofa shape and colors match the reference. "
    "The plain chair is only a contrast seat. "
    f"{_FRAME4_CAPTION}"
)
_SOFA_FRAME4_ZH = (
    "同一个人坐着。左边坐在普通硬椅上，身体僵着、手托着腰，坐得难受；"
    "右边坐进参考图里的这只沙发，身体放松、靠进靠背，坐得很舒服。沙发造型和颜色照参考图。"
)
_SOFA_COVER_FRAME4_EN = (
    "ONE photo. "
    "COMPARISON SUBJECT: the same sofa. "
    "LEFT: that sofa with no cover on it. "
    "RIGHT: the same sofa fitted with this sofa cover from the reference. "
    "The cover fabric, pattern, and colors match the reference. "
    f"{_FRAME4_CAPTION}"
)
_SOFA_COVER_FRAME4_ZH = (
    "同一只沙发。左边没有套沙发套；右边套上参考图里的这只沙发套，面料、花色和颜色照参考图。"
)
_SPEC_OR_ACCESSORY = re.compile(
    r"规格|说明书|包装信息|详情页|配件|赠品|保护壳|保护套|笔帽|"
    r"spec|manual|instruction|accessory|gift|tip\s*cap",
    re.I,
)
_CURE = re.compile(r"治愈|根治|medical\s+cure|cura\s+definitiva|elimina\s+el\s+hongo", re.I)
_DENY_RULES = (
    (re.compile(r"无加热|不含加热|without\s+heat|no\s+heat", re.I), re.compile(r"加热|heat", re.I)),
    (re.compile(r"无微电流|不含微电流|no\s+microcurrent", re.I), re.compile(r"微电流|microcurrent", re.I)),
)

_ZONE_ORDER = (
    "handheld_tool",
    "wearable",
    "hand_wash",
    "nail_fungus",
    "callus_care",
    "body_care_device",
    "body_deo",
    "home_clean",
    "oral",
    "hair",
    "body_bath",
    "body_hand",
    "skin_face",
)
_ZONE_PATTERNS = {
    "wearable": WEARABLE_KW,
    "hand_wash": HAND_WASH_KW,
    "nail_fungus": NAIL_FUNGUS_KW,
    "callus_care": CALLUS_CARE_KW,
    "body_care_device": BODY_CARE_DEVICE_KW,
    "body_deo": DEODORANT_KW,
    "home_clean": HOME_CLEAN_KW,
    "oral": ORAL_KW,
    "hair": HAIR_STRONG_KW,
    "body_bath": BODY_WASH_STRONG_KW,
    "body_hand": HAND_BODY_KW,
    "skin_face": SKIN_FACE_KW,
}
_FOREIGN = {
    "body_bath": (HAIR_STRONG_KW, DEODORANT_KW, ORAL_KW, NAIL_FUNGUS_KW, HOME_CLEAN_KW, CALLUS_CARE_KW, BODY_CARE_DEVICE_KW),
    "hair": (BODY_WASH_STRONG_KW, DEODORANT_KW, ORAL_KW, NAIL_FUNGUS_KW, CALLUS_CARE_KW, BODY_CARE_DEVICE_KW),
    "body_deo": (HAIR_STRONG_KW, BODY_WASH_STRONG_KW, ORAL_KW, NAIL_FUNGUS_KW, CALLUS_CARE_KW, BODY_CARE_DEVICE_KW),
    "handheld_tool": (DEODORANT_KW, HAIR_STRONG_KW, BODY_WASH_STRONG_KW, SKIN_FACE_KW, ORAL_KW, CALLUS_CARE_KW, BODY_CARE_DEVICE_KW),
    "skin_face": (HAIR_STRONG_KW, DEODORANT_KW, BODY_WASH_STRONG_KW, ORAL_KW, CALLUS_CARE_KW, BODY_CARE_DEVICE_KW),
    "callus_care": (HAIR_STRONG_KW, DEODORANT_KW, BODY_WASH_STRONG_KW, ORAL_KW, SKIN_FACE_KW, BODY_CARE_DEVICE_KW),
    "body_care_device": (HAIR_STRONG_KW, DEODORANT_KW, BODY_WASH_STRONG_KW, ORAL_KW, SKIN_FACE_KW, HOME_CLEAN_KW),
    "oral": (HAIR_STRONG_KW, DEODORANT_KW, BODY_WASH_STRONG_KW),
    "nail_fungus": (HAIR_STRONG_KW, DEODORANT_KW, BODY_WASH_STRONG_KW),
    "home_clean": (HAIR_STRONG_KW, DEODORANT_KW, SKIN_FACE_KW),
    "hand_wash": (HAIR_STRONG_KW, DEODORANT_KW),
    "body_hand": (HAIR_STRONG_KW, DEODORANT_KW, ORAL_KW, CALLUS_CARE_KW, BODY_CARE_DEVICE_KW),
    "wearable": (HAIR_STRONG_KW, DEODORANT_KW, BODY_WASH_STRONG_KW),
}
_STRUCTURE = {
    "body_bath": re.compile(r"bottle|pump|jar|gel|foam|瓶|泵|膏|液体", re.I),
    "hair": re.compile(r"bottle|spray|pump|mist|瓶|喷|雾", re.I),
    "body_deo": re.compile(r"stick|roll|jar|膏|棒|瓶", re.I),
    "handheld_tool": re.compile(r"handle|grip|tip|pen|tool|按钮|焊|手柄|刀头|屏幕", re.I),
    "oral": re.compile(r"tube|paste|brush|管|牙膏|牙刷", re.I),
    "skin_face": re.compile(r"bottle|jar|dropper|pump|瓶|泵|膏", re.I),
    "callus_care": re.compile(
        r"handle|grip|head|roller|file|device|tool|手柄|刀头|磨头|滚头|充电|按钮|机身",
        re.I,
    ),
    "body_care_device": re.compile(
        r"handle|grip|loop|ring|screen|display|button|dual|双环|双握|屏|按键|充电|机身",
        re.I,
    ),
    "home_clean": re.compile(r"bottle|spray|瓶|喷", re.I),
    "wearable": re.compile(r"fabric|scarf|cloth|围巾|布", re.I),
    "nail_fungus": re.compile(r"bottle|pen|brush|瓶|笔|刷", re.I),
    "hand_wash": re.compile(r"pump|bottle|泵|瓶", re.I),
    "body_hand": re.compile(r"tube|bottle|pump|泵|瓶|管", re.I),
}

# 类目内常见商业好处。身份锁定后可以进入卖点和效果图，摘要里标成推断。
_INFERRED_ZH = {
    "body_bath": ["泡沫丰富", "洗后清爽", "肤感滋润"],
    "hair": ["发丝更顺", "减少毛躁", "看起来有光泽"],
    "body_deo": ["腋下干爽", "全天清新", "衣物少留白痕"],
    "skin_face": ["肤感更光滑", "看起来更有光泽", "日常护理方便"],
    "callus_care": ["脚跟更光滑", "硬皮打磨干净", "手脚护理方便"],
    "body_care_device": ["双握孔好握", "屏显模式可见", "贴身震动护理"],
    "oral": ["口气清新", "牙齿看起来更干净", "使用后清爽"],
    "body_hand": ["皮肤更柔软", "吸收后不黏", "日常滋润"],
    "hand_wash": ["手部洗得干净", "泡沫容易冲掉", "用后清爽"],
    "nail_fungus": ["指甲看起来更干净", "甲面更整齐", "方便涂在指甲上"],
    "home_clean": ["污渍被清掉", "表面更亮", "气味更清爽"],
    "wearable": ["戴上就改变造型", "面料看得清", "日常好搭配"],
    "handheld_tool": ["操作顺手", "工件处理完成", "握持稳定"],
    "generic": ["外观清楚", "细节可辨", "方便日常查看"],
}
_INFERRED_EN = {
    "body_bath": ["Rich foam", "Fresh after washing", "Moisturized feel"],
    "hair": ["Smoother hair", "Less frizz", "Visible shine"],
    "body_deo": ["Fresh underarm", "All-day freshness", "Less white marks"],
    "skin_face": ["Smoother feel", "Healthier-looking glow", "Easy daily care"],
    "callus_care": ["Smoother heels", "Hard skin filed away", "Easy foot or hand care"],
    "body_care_device": ["Dual grip", "Visible screen", "On-body care"],
    "oral": ["Fresh breath", "Cleaner-looking teeth", "Fresh finish"],
    "body_hand": ["Softer skin", "Not sticky", "Daily moisture"],
    "hand_wash": ["Clean hands", "Foam rinses off", "Fresh finish"],
    "nail_fungus": ["Cleaner-looking nail", "Neater nail surface", "Easy on the nail"],
    "home_clean": ["Stains lifted", "Brighter surface", "Fresher smell"],
    "wearable": ["Worn in the outfit", "Fabric reads clearly", "Easy to style"],
    "handheld_tool": ["Sure grip", "Workpiece finished", "Steady control"],
    "generic": ["Clear product", "Visible detail", "Everyday use"],
}
_EXTRA_ES = {
    "body_bath": ["Piel nutrida"],
    "nail_fungus": ["Uña más clara"],
}
_EXTRA_PT = {
    "body_bath": ["Pele nutrida"],
    "nail_fungus": ["Unha mais clara"],
}
_META = {
    "body_bath": ("美妆个护", "身体清洁", "沐浴露", "用于身体清洁", "取适量液体，配合水清洗", "液体瓶装", "瓶身、取液、泡沫、浴室，以及洗后的肤感"),
    "hair": ("美妆个护", "头发护理", "护发产品", "护理头发", "作用于发丝", "瓶装", "瓶身、喷或涂在头发上、发丝状态"),
    "body_deo": ("美妆个护", "身体护理", "除臭产品", "保持腋下干爽", "涂在腋下", "膏体或喷雾", "包装、涂抹腋下、干爽效果"),
    "skin_face": ("美妆个护", "面部护理", "面部护理产品", "护理面部皮肤", "作用于面部", "瓶装或罐装", "包装、面部使用、肤感效果"),
    "callus_care": (
        "美妆个护",
        "手足角质护理",
        "角质打磨器",
        "打磨脚上或手上的硬皮角质",
        "磨头接触脚跟、脚底或手掌，禁止上脸",
        "手持电动打磨器",
        "机身、磨脚跟或手掌、硬皮变光滑",
    ),
    "body_care_device": (
        "美妆个护",
        "身体震动护理",
        "筋膜环 / 身体震动护理器",
        "双手握住设备，把震动接触面贴在身体软组织上护理",
        "双手握持，接触面贴身，设备不承重，禁止撑地",
        "双环手持震动护理器",
        "机身、双握孔、屏显、坐姿或站立贴身使用",
    ),
    "oral": ("美妆个护", "口腔护理", "口腔护理产品", "清洁口腔", "作用于牙齿", "管装或支装", "包装、清洁牙齿、清爽效果"),
    "body_hand": ("美妆个护", "身体护理", "身体乳或护手霜", "滋润手部或身体皮肤", "涂在皮肤上", "瓶装或管装", "包装、涂抹、滋润效果"),
    "hand_wash": ("美妆个护", "手部清洁", "洗手液", "清洁双手", "按压取液后洗手", "泵头瓶装", "瓶身、按压、手部泡沫"),
    "nail_fungus": ("美妆个护", "指甲护理", "指甲护理产品", "让指甲看起来更干净", "涂在指甲上", "瓶装或笔刷", "包装、涂抹指甲、甲面看起来更整齐"),
    "home_clean": ("家居", "清洁", "家居清洁产品", "清洁目标表面", "作用于洁具或地面", "瓶装", "包装、清洁表面、前后效果"),
    "wearable": ("服饰", "穿戴", "穿戴商品", "穿戴后改变造型", "戴在身上", "织物", "平铺、穿上、搭配"),
    "handheld_tool": ("工具", "手持工具", "手持工具", "在工件上完成操作", "手持工具接触工件", "手持工具", "机身、接触工件、使用过程、完成后的工件"),
    "generic": (
        "商品",
        "通用商品",
        "uploaded product",
        "serve the product's visible purpose",
        "use according to visible structure",
        "match the real photo",
        "full appearance and visible details",
    ),
}
_ZONE_QUESTION = {
    "body_bath": "身体清洁",
    "hair": "头发护理",
    "body_deo": "腋下除臭",
    "skin_face": "面部护理",
    "callus_care": "手脚角质打磨",
    "body_care_device": "贴身震动护理器具",
    "oral": "口腔护理",
    "body_hand": "手部或身体滋润",
    "hand_wash": "洗手",
    "nail_fungus": "指甲护理",
    "home_clean": "家居清洁",
    "wearable": "穿戴",
    "handheld_tool": "手持工具",
    "generic": "当前看到的商品",
}

_CALLUS_FRAME4_EN = (
    "ONE photo of this callus file. "
    "COMPARISON SUBJECT: a heel, sole, or palm. "
    "LEFT: thick rough callused skin on that foot or hand area. "
    "RIGHT: the same area smoother after filing with this device. "
    "The device is visible. FORBIDDEN: face, cheeks, forehead."
)
_CALLUS_FRAME4_ZH = "同一只脚跟或手掌：左边硬皮粗糙，右边用这台角质打磨机打磨后更光滑。禁止磨脸。"
_BODY_DEVICE_FRAME4_EN = (
    "ONE photo of this handheld body-care device. "
    "COMPARISON SUBJECT: soft body tissue during correct use. "
    "LEFT: the area feels tense before use. "
    "RIGHT: the same area looks more relaxed after a short handheld session. "
    "Adult sits or stands; both hands hold the dual grips; device is not load-bearing. "
    "FORBIDDEN: plank, push-up, floor support, fat-burn waist shrink claims."
)
_BODY_DEVICE_FRAME4_ZH = "坐姿或站立正确贴身使用：左边肌肉紧绷，右边短暂护理后更放松。禁止平板支撑/撑地，不写燃脂减围。"


def user_product_facts(user_prompt: str) -> str:
    """去掉出图指令，保留用户写出的产品事实。"""
    text = _SYSTEM_HINT.sub("", user_prompt or "")
    text = _LISTING_BOILER.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def is_sofa_cover_product(blob: str) -> bool:
    """沙发套：对比套上前后。"""
    text = blob or ""
    if not text.strip() or _SOFA_EXCLUDE_RE.search(text):
        return False
    return bool(_SOFA_COVER_RE.search(text))


def is_sofa_product(blob: str) -> bool:
    """可坐的沙发。沙发套、清洁剂不走坐感对比。"""
    text = blob or ""
    if not text.strip() or _SOFA_EXCLUDE_RE.search(text) or _SOFA_COVER_RE.search(text):
        return False
    return bool(_SOFA_RE.search(text))


def extract_named_product(user_prompt: str) -> str:
    """只保留商品名。出图指令的残句和空话不进入核心任务。"""
    facts = user_product_facts(user_prompt)
    if _ICE_RE.search(facts):
        return "饮料制冰模具" if "饮料" in facts else "制冰模具"
    if is_sofa_cover_product(facts):
        return "沙发套"
    if is_sofa_product(facts):
        return "沙发"
    if is_callus_care(facts):
        return "角质打磨机" if re.search(r"打磨|磨脚|file|grinder", facts, re.I) else "手足角质护理器"
    if is_body_care_device(facts):
        if re.search(r"筋膜枪|massage\s*gun", facts, re.I):
            return "筋膜枪"
        return "塑性震脂筋膜环" if "筋膜环" in facts or "震脂" in facts else "身体震动护理器"
    match = _THIS_IS.search(facts)
    if not match:
        return ""
    name = _TRAILING_DEBRIS.sub("", match.group(1)).strip(" ，,。")
    if len(name) < 2 or _VAGUE_NAME.match(name):
        return ""
    return name


def matching_zones(blob: str) -> list[str]:
    """一段文字里同时说得通的商品身份。"""
    blob = blob or ""
    if not blob.strip():
        return []
    hits: list[str] = []
    if is_handheld_tool({"label_text_exact": blob, "upload_name_hint": blob}, blob):
        hits.append("handheld_tool")
    for zone in _ZONE_ORDER:
        pattern = _ZONE_PATTERNS.get(zone)
        if pattern and pattern.search(blob) and zone not in hits:
            hits.append(zone)
    if (
        "body_bath" not in hits
        and "hair" not in hits
        and _packaging_implies_body_wash(blob)
    ):
        hits.append("body_bath")
    elif "body_bath" not in hits and "hair" not in hits and BODY_BATH_KW.search(blob):
        hits.append("body_bath")
    if is_callus_care(blob) and "callus_care" not in hits:
        hits.append("callus_care")
        hits = [h for h in hits if h != "skin_face"]
    if is_body_care_device(blob) and "body_care_device" not in hits:
        hits.append("body_care_device")
        hits = [h for h in hits if h not in ("handheld_tool", "skin_face")]
    elif is_facial_exfoliation(blob) and "skin_face" not in hits and "hair" not in hits:
        hits.append("skin_face")
    return hits


def claim_conflicts_zone(text: str, zone: str) -> bool:
    """卖点如果在讲另一种商品，就不能进入这套图。"""
    if not text or not zone or zone == "generic":
        return False
    if zone == "handheld_tool" and re.search(r"detector|detec|金属探测", text, re.I):
        return True
    return any(pattern.search(text) for pattern in _FOREIGN.get(zone, ()))


def zone_override_for_profile(profile: dict | None, user_prompt: str = "") -> str | None:
    """档案锁定身份之后，识图补写的卖点不能再改分区。用户新的说明仍优先。"""
    if not isinstance(profile, dict) or not profile:
        return None
    hits = matching_zones(user_product_facts(user_prompt))
    if len(hits) == 1:
        return hits[0]
    if profile.get("lock_zone") and profile.get("zone"):
        return str(profile.get("zone"))
    if profile.get("grade") == "C":
        return "generic"
    return None


def _keep_claim(claim: str, evidence: str) -> bool:
    if not claim or _CURE.search(claim):
        return False
    for deny, token in _DENY_RULES:
        if deny.search(evidence) and token.search(claim):
            return False
    return True


def _listed(value) -> list[str]:
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value or "").strip()
    return [text] if text else []


def _snapshot(analysis: dict) -> dict:
    if isinstance(analysis.get("function_source_snapshot"), dict):
        return analysis["function_source_snapshot"]
    snap = {
        "label_text_exact": analysis.get("label_text_exact") or "",
        "package_ocr_text": analysis.get("package_ocr_text") or "",
        "visual_identity": analysis.get("visual_identity") or "",
        "identity_lock_en": analysis.get("identity_lock_en") or "",
        "primary_function": analysis.get("primary_function") or "",
        "category": analysis.get("category") or "",
        "product_name_en": analysis.get("product_name_en") or "",
        "product_name_es": analysis.get("product_name_es") or "",
        "product_name_zh": analysis.get("product_name_zh") or "",
        "spanish_headlines": _listed(analysis.get("spanish_headlines")),
        "portuguese_headlines": _listed(analysis.get("portuguese_headlines")),
        "english_headlines": _listed(analysis.get("english_headlines")),
        "key_selling_points": _listed(analysis.get("key_selling_points")),
        "pain_points": _listed(analysis.get("pain_points")),
    }
    analysis["function_source_snapshot"] = snap
    return snap


def _structure_supports(zone: str, visual: str) -> bool:
    pattern = _STRUCTURE.get(zone)
    if not pattern or not visual.strip():
        return False
    return bool(pattern.search(visual))


def _user_claims(facts: str) -> list[str]:
    match = re.search(r"(?:卖点|功效|好处)[:：]\s*(.+)", facts or "")
    if not match:
        return []
    parts = re.split(r"[、,，;；/|]", match.group(1))
    return [part.strip()[:40] for part in parts if part.strip()][:6]


def _localized_claims(zone: str, evidence: str) -> tuple[list[str], list[str], list[str]]:
    es = [*_EXTRA_ES.get(zone, []), *default_spanish_usps_for_zone(zone)]
    pt = [*_EXTRA_PT.get(zone, []), *default_portuguese_usps_for_zone(zone)]
    en = list(_INFERRED_EN.get(zone) or _INFERRED_EN["generic"])
    scene = tool_scene({"label_text_exact": evidence}, evidence) if zone == "handheld_tool" else None
    if scene:
        es = list(scene.get("es") or es)
        pt = list(scene.get("pt") or pt)
        en = list(scene.get("en") or en)
    keep = lambda items: [item for item in items if _keep_claim(item, evidence)][:6]
    return keep(es), keep(pt), keep(en)


def _question(left: str, right: str) -> str:
    a = _ZONE_QUESTION.get(left, left)
    b = _ZONE_QUESTION.get(right, right)
    return f"目前有两种都说得通的商品：{a}，以及{b}。它是哪一种？"


def build_product_function_profile(analysis: dict | None, user_prompt: str = "") -> dict:
    analysis = analysis or {}
    src = _snapshot(analysis) if isinstance(analysis, dict) else {}
    facts = user_product_facts(user_prompt)
    packaging = " ".join(
        [
            str(src.get("label_text_exact") or ""),
            str(src.get("package_ocr_text") or ""),
        ]
    ).strip()
    filename = " ".join(
        _listed(analysis.get("upload_name_list"))
        or [str(analysis.get("upload_name_hint") or "")]
    ).strip()
    title = " ".join(
        [
            filename,
            str(src.get("product_name_zh") or ""),
            str(src.get("product_name_en") or ""),
            str(src.get("product_name_es") or ""),
            str(src.get("category") or ""),
        ]
    ).strip()
    visual = " ".join(
        [str(src.get("visual_identity") or ""), str(src.get("identity_lock_en") or "")]
    )
    strong_hits = matching_zones(f"{facts} {packaging}")
    title_hits = matching_zones(title)
    appearance_hits = matching_zones(
        " ".join(
            [
                str(src.get("primary_function") or ""),
                str(src.get("category") or ""),
                str(src.get("product_name_en") or ""),
                visual[:400],
            ]
        )
    )
    evidence = f"{facts} {packaging}"
    named = extract_named_product(user_prompt)
    ice_named = bool(named and _ICE_RE.search(named))
    sofa_named = bool(named and is_sofa_product(named)) or is_sofa_product(facts)
    sofa_from_materials = is_sofa_product(f"{packaging} {title} {visual[:300]}")
    cover_named = bool(named and is_sofa_cover_product(named)) or is_sofa_cover_product(facts)
    cover_from_materials = is_sofa_cover_product(f"{packaging} {title} {visual[:300]}")
    grade = "B"
    zone = "generic"
    lock = False
    question = ""
    candidates: list[str] = []
    product_named = False
    identity_override = ""
    core_override = ""
    core_en_override = ""
    frame4_en = ""
    frame4_zh = ""
    image_dir_override = ""
    ice_claims = False
    sofa_claims = False
    cover_claims = False

    if ice_named and strong_hits:
        grade = "C"
        candidates = ["ice_mold", strong_hits[0]]
        other = _ZONE_QUESTION.get(strong_hits[0], strong_hits[0])
        question = f"你写的是{named}，资料里又像{other}。它是哪一种？"
        frame4_en = _IN_USE_EN
        frame4_zh = "身份未定时，只展示商品正在被使用。"
    elif ice_named:
        zone = "generic"
        lock = True
        product_named = True
        ice_claims = True
        identity_override = named
        core_override = "用这只模具制作冰块，放进饮料"
        core_en_override = "A drink ice mold. It freezes ice cubes for a drink"
        frame4_en = _ICE_FRAME4_EN
        frame4_zh = _ICE_FRAME4_ZH
        if _ICE_RE.search(f"{packaging} {visual} {filename}"):
            grade = "A"
    elif cover_named and strong_hits:
        grade = "C"
        candidates = ["sofa_cover", strong_hits[0]]
        other = _ZONE_QUESTION.get(strong_hits[0], strong_hits[0])
        question = f"你写的是沙发套，资料里又像{other}。它是哪一种？"
        frame4_en = _IN_USE_EN
        frame4_zh = "身份未定时，只展示商品正在被使用。"
    elif cover_named or (cover_from_materials and not strong_hits):
        zone = "generic"
        lock = True
        product_named = True
        cover_claims = True
        identity_override = named if cover_named else "沙发套"
        core_override = "给沙发套上保护罩，改变外观"
        core_en_override = "A sofa cover. It fits over a sofa and changes how the sofa looks"
        frame4_en = _SOFA_COVER_FRAME4_EN
        frame4_zh = _SOFA_COVER_FRAME4_ZH
        image_dir_override = "沙发套平铺、套上沙发前后、面料细节"
        if cover_named and cover_from_materials:
            grade = "A"
        else:
            grade = "B"
    elif sofa_named and strong_hits:
        grade = "C"
        candidates = ["sofa", strong_hits[0]]
        other = _ZONE_QUESTION.get(strong_hits[0], strong_hits[0])
        question = f"你写的是沙发，资料里又像{other}。它是哪一种？"
        frame4_en = _IN_USE_EN
        frame4_zh = "身份未定时，只展示商品正在被使用。"
    elif sofa_named or (sofa_from_materials and not strong_hits):
        zone = "generic"
        lock = True
        product_named = True
        sofa_claims = True
        identity_override = named if sofa_named else "沙发"
        core_override = "让人坐着更舒服"
        core_en_override = "A sofa. A person sits in it and feels comfortable"
        frame4_en = _SOFA_FRAME4_EN
        frame4_zh = _SOFA_FRAME4_ZH
        image_dir_override = "沙发外观、坐上去的放松感、客厅场景"
        if sofa_named and sofa_from_materials:
            grade = "A"
        else:
            grade = "B"
    elif len(strong_hits) >= 2:
        grade = "C"
        candidates = strong_hits[:2]
        question = _question(candidates[0], candidates[1])
    elif len(strong_hits) == 1:
        zone = strong_hits[0]
        user_hit = zone in matching_zones(facts)
        pack_hit = zone in matching_zones(packaging)
        structure_hit = _structure_supports(zone, visual)
        if (user_hit and pack_hit) or (user_hit and structure_hit) or (pack_hit and structure_hit):
            grade = "A"
        lock = True
    elif named:
        zone = "generic"
        lock = True
        grade = "B"
        product_named = True
        identity_override = named
        core_override = named
        core_en_override = f"This product is {named}. Show it being used."
        frame4_en = _IN_USE_EN
        frame4_zh = f"展示{named}正在被使用。"
    elif len(title_hits) >= 2:
        grade = "C"
        candidates = title_hits[:2]
        question = _question(candidates[0], candidates[1])
    elif len(title_hits) == 1:
        zone = title_hits[0]
        lock = True
        grade = "B"
    elif len(appearance_hits) >= 2:
        grade = "C"
        candidates = appearance_hits[:2]
        question = _question(candidates[0], candidates[1])
    elif len(appearance_hits) == 1:
        zone = appearance_hits[0]
        lock = True
        grade = "B"
    else:
        zone = "generic"
        lock = True
        grade = "B"
        frame4_en = _IN_USE_EN
        frame4_zh = "展示商品正在被使用。"

    if zone == "callus_care" and not frame4_en:
        frame4_en = _CALLUS_FRAME4_EN
        frame4_zh = _CALLUS_FRAME4_ZH
        if not image_dir_override:
            image_dir_override = "机身、磨脚跟或手掌、硬皮变光滑"
        if not core_en_override:
            core_en_override = (
                "A callus file for feet or hands. It files hard skin on heels, soles, or palms — never the face"
            )
        if not core_override:
            core_override = "打磨脚上或手上的硬皮角质，禁止上脸"
    if zone == "body_care_device" and not frame4_en:
        frame4_en = _BODY_DEVICE_FRAME4_EN
        frame4_zh = _BODY_DEVICE_FRAME4_ZH
        if not image_dir_override:
            image_dir_override = "机身、双握孔、屏显、坐姿或站立贴身使用"
        if not core_en_override:
            core_en_override = (
                "A handheld body-care ring. Hold with both hands and press to soft tissue — never a floor support"
            )
        if not core_override:
            core_override = "双手握住设备，把震动接触面贴在身体软组织上护理，设备不承重"
        if not identity_override:
            identity_override = named or "筋膜环 / 身体震动护理器"

    if grade == "C":
        zone = "generic"
        lock = False
        product_named = False
        ice_claims = False
        sofa_claims = False
        cover_claims = False
        identity_override = ""
        core_override = ""
        core_en_override = ""
        frame4_en = _IN_USE_EN
        frame4_zh = "身份未定时，只展示商品正在被使用。"

    meta = _META.get(zone, _META["generic"])
    verified: list[str] = []
    if named:
        verified.append(named)
    elif facts:
        verified.append(facts[:80])
    if packaging:
        verified.append(packaging[:80])
    if _structure_supports(zone, visual):
        verified.append("实拍看得到与该商品相符的结构")
    user_claims = [item for item in _user_claims(facts) if _keep_claim(item, evidence)]
    inferred_zh = [
        item
        for item in _INFERRED_ZH.get(zone, _INFERRED_ZH["generic"])
        if _keep_claim(item, evidence) and item not in user_claims
    ]
    if grade == "C":
        inferred_zh = [item for item in _INFERRED_ZH["generic"] if item not in user_claims]
        es, pt, en = _localized_claims("generic", evidence)
    elif ice_claims:
        inferred_zh = ["冰块完整", "放进饮料", "容易脱模"]
        es = ["Hielo para bebidas", "Cubos enteros", "Desmoldado fácil"]
        pt = ["Gelo para bebidas", "Cubos inteiros", "Desenforme fácil"]
        en = ["Ice cubes in the drink", "Cubes from this mold", "Ready for the glass"]
    elif sofa_claims:
        inferred_zh = ["坐感舒服", "靠背放松", "久坐也稳"]
        es = ["Asiento cómodo", "Espalda relajada", "Descanso en casa"]
        pt = ["Assento confortável", "Costas relaxadas", "Descanso em casa"]
        en = ["Comfortable seat", "Relaxed back", "Easy home rest"]
    elif cover_claims:
        inferred_zh = ["套上就变样", "贴合沙发", "面料好看"]
        es = ["Sofá renovado", "Funda a medida", "Cambio de look"]
        pt = ["Sofá renovado", "Capa sob medida", "Novo visual"]
        en = ["Sofa looks renewed", "Fitted cover", "Fresh look"]
    elif zone == "body_care_device":
        inferred_zh = list(_INFERRED_ZH["body_care_device"])
        es = ["Doble agarre", "Pantalla visible", "Uso sobre el cuerpo"]
        pt = ["Agarre duplo", "Tela visível", "Uso no corpo"]
        en = ["Dual grip", "Visible screen", "On-body care"]
    else:
        es, pt, en = _localized_claims(zone, f"{evidence} {filename}")
    names = _listed(analysis.get("upload_name_list"))
    force_single = bool(
        len(names) > 1
        and not _COLOR_ASK.search(f"{facts} {filename}")
        and any(_SPEC_OR_ACCESSORY.search(name) for name in names)
    )
    limitations = [
        "不把这个商品画成另一种商品",
        "不写治愈类承诺",
        "容量和成分数字只使用包装或用户写明的内容",
    ]
    if grade == "C":
        limitations.insert(0, "身份还没确定，确认前可以改成其中一种")
    return {
        "grade": grade,
        "lock_zone": lock,
        "zone": zone,
        "candidates": candidates,
        "clarifying_question": question,
        "category_l1": meta[0],
        "category_l2": meta[1],
        "identity_name": identity_override or meta[2],
        "core_job": core_override or meta[3],
        "mechanism": meta[4],
        "form": meta[5],
        "image_direction": image_dir_override or meta[6],
        "core_job_en": core_en_override
        or ZONE_PROFILES.get(zone, ZONE_PROFILES["generic"]).get("label_en")
        or meta[3],
        "product_named": product_named,
        "frame4_comparison_en": frame4_en,
        "frame4_zh": frame4_zh,
        "contact_site_en": (
            "feet or hands only"
            if zone == "callus_care"
            else "soft body tissue, device not load-bearing"
            if zone == "body_care_device"
            else ""
        ),
        "verified_facts": verified[:4],
        "user_claims": user_claims,
        "inferred_selling_points": inferred_zh,
        "on_image_claims_es": es,
        "on_image_claims_pt": pt,
        "on_image_claims_en": en,
        "limitations": limitations
        + (
            ["不把双环画成平板支撑/俯卧撑支架", "不把品名里的震脂写成燃脂减围承诺"]
            if zone == "body_care_device"
            else []
        ),
        "force_single_sku": force_single,
        "identity_source": "user_or_package" if strong_hits and grade != "C" else (
            "title" if title_hits and grade != "C" else "appearance" if grade != "C" else "ambiguous"
        ),
    }


def effect_frames_clause(analysis: dict | None) -> str:
    profile = (analysis or {}).get("product_function_profile") or {}
    if not isinstance(profile, dict) or profile.get("grade") == "C":
        return ""
    lines = profile.get("on_image_claims_en") or profile.get("inferred_selling_points") or []
    lines = [str(item).strip() for item in lines if str(item).strip()][:4]
    if not lines:
        return ""
    return (
        " Effect frames may show these commercial results of the same core job: "
        + "; ".join(lines)
        + "."
    )


def on_image_claims(plan: dict, profile: dict | None = None) -> list[str]:
    profile = profile or (plan.get("product_analysis") or {}).get("product_function_profile") or {}
    if not isinstance(profile, dict):
        return []
    locale = (plan.get("locale") or "").lower()
    if locale.startswith("pt"):
        claims = profile.get("on_image_claims_pt") or []
    elif locale.startswith("en"):
        claims = profile.get("on_image_claims_en") or []
    else:
        claims = profile.get("on_image_claims_es") or []
    user_claims = [
        item
        for item in profile.get("user_claims") or []
        if item and not re.search(r"[\u4e00-\u9fff]", item)
    ]
    ordered: list[str] = []
    for item in [*user_claims, *claims]:
        text = str(item).strip()
        if text and text not in ordered:
            ordered.append(text)
    return ordered[:8]


def stamp_function_profile(analysis: dict | None, user_prompt: str = "") -> dict:
    """把档案写回分析结果，并锁定已经确定的身份。"""
    if not isinstance(analysis, dict):
        analysis = {}
    else:
        analysis = dict(analysis)
    existing = analysis.get("product_function_profile")
    if isinstance(existing, dict) and existing.get("user_locked"):
        # 用户手改优先：不再用自动档案覆盖
        analysis["product_function_profile"] = existing
        zone = existing.get("zone") or analysis.get("application_zone") or "generic"
        if existing.get("lock_zone") and zone:
            analysis["application_zone"] = zone
            label = ZONE_PROFILES.get(zone, ZONE_PROFILES["generic"]).get("label_en") or ""
            if label:
                analysis["application_zone_en"] = label
        analysis["primary_function"] = (
            f"{existing.get('core_job')} | {existing.get('core_job_en') or existing.get('core_job')}"
        )
        analysis["key_selling_points"] = [
            *existing.get("user_claims", []),
            *[
                item
                for item in existing.get("inferred_selling_points") or []
                if item not in (existing.get("user_claims") or [])
            ],
        ]
        if existing.get("on_image_claims_es"):
            analysis["spanish_headlines"] = list(existing["on_image_claims_es"])[:8]
        return analysis
    _snapshot(analysis)
    profile = build_product_function_profile(analysis, user_prompt)
    analysis["product_function_profile"] = profile
    zone = profile.get("zone") or "generic"
    if profile.get("lock_zone") and zone:
        analysis["application_zone"] = zone
        label = ZONE_PROFILES.get(zone, ZONE_PROFILES["generic"]).get("label_en") or ""
        if label:
            analysis["application_zone_en"] = label
        analysis["primary_function"] = f"{profile.get('core_job')} | {profile.get('core_job_en')}"
    elif profile.get("grade") == "C":
        analysis["application_zone"] = "generic"
        analysis["application_zone_en"] = ZONE_PROFILES["generic"]["label_en"]
    from generation.services.correct_usage_contract import build_correct_usage_contract

    usage = build_correct_usage_contract(analysis, user_prompt)
    if usage:
        analysis["correct_usage"] = usage
        analysis["application_zone"] = "body_care_device"
        analysis["application_zone_en"] = ZONE_PROFILES["body_care_device"]["label_en"]
        profile["zone"] = "body_care_device"
        profile["lock_zone"] = True
        profile["correct_usage"] = usage
        profile["contact_site_en"] = usage.get("body_site_en") or profile.get("contact_site_en")
        if profile.get("grade") == "C":
            profile["grade"] = "B"
        if not profile.get("identity_name") or profile.get("identity_name") in ("上传的商品",):
            profile["identity_name"] = usage.get("identity_zh") or profile.get("identity_name")
        analysis["product_function_profile"] = profile
        zone = "body_care_device"
    zone_for_filter = zone if profile.get("lock_zone") else ""
    src = analysis.get("function_source_snapshot") or {}
    for key in (
        "spanish_headlines",
        "portuguese_headlines",
        "english_headlines",
        "key_selling_points_es",
        "pain_points",
    ):
        raw = src.get(key, analysis.get(key))
        analysis[key] = [
            item
            for item in _listed(raw)
            if not claim_conflicts_zone(str(item), zone_for_filter)
        ]
    # 保留识图卖点，再补推断；禁止只用类目默认三句覆盖导致多套图文案雷同
    vision_usps = [
        str(x).strip()
        for x in _listed(src.get("key_selling_points", analysis.get("key_selling_points")))
        if str(x).strip() and not claim_conflicts_zone(str(x), zone_for_filter)
    ]
    merged: list[str] = []
    for item in [
        *profile.get("user_claims", []),
        *vision_usps,
        *profile.get("inferred_selling_points", []),
    ]:
        text = str(item or "").strip()
        if text and text not in merged:
            merged.append(text)
    analysis["key_selling_points"] = merged[:8]
    # 识图西语标题优先，避免整套落到同一组类目套话
    vision_es = _listed(src.get("spanish_headlines", analysis.get("spanish_headlines")))
    vision_es = [x for x in vision_es if str(x).strip() and not claim_conflicts_zone(str(x), zone_for_filter)]
    if vision_es:
        analysis["spanish_headlines"] = vision_es[:8]
    elif profile.get("on_image_claims_es") and not analysis.get("spanish_headlines"):
        analysis["spanish_headlines"] = list(profile.get("on_image_claims_es") or [])[:8]
    return analysis


def enforce_profile_sku(plan: dict) -> dict:
    profile = (plan.get("product_analysis") or {}).get("product_function_profile") or {}
    if not profile.get("force_single_sku"):
        return plan
    plan["single_sku_listing"] = True
    plan["variant_count"] = 1
    plan["multi_variant_listing"] = False
    plan.pop("variant_family_lock_en", None)
    plan.pop("variants_catalog_en", None)
    analysis = dict(plan.get("product_analysis") or {})
    analysis["product_variants"] = []
    plan["product_analysis"] = analysis
    return plan


def bind_profile_to_shots(plan: dict) -> dict:
    """每张图标明自己在展示身份、结构、用法，还是效果。"""
    profile = (plan.get("product_analysis") or {}).get("product_function_profile") or {}
    inferred = "、".join(profile.get("inferred_selling_points") or [])
    for shot in plan.get("shots") or []:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        role = (shot.get("role") or "").strip()
        amazon = "amazon" in (plan.get("plan_template") or "")
        if idx == 4 or role == "usp_primary":
            kind = "effect"
            if profile.get("frame4_comparison_en"):
                text = profile.get("frame4_zh") or "效果：展示这个商品的核心结果。"
                en = str(profile.get("frame4_comparison_en"))
            else:
                text = "效果：可以表现这个核心任务的使用结果和推断卖点。"
                en = (
                    "EFFECT FRAME — Show the commercial result of this core job. "
                    f"Inferred benefits may appear: {inferred}."
                )
        elif role in ("white_bg_catalog",) or idx == 2:
            kind = "structure"
            text = "可见结构：展示实拍对得上的外观。"
            en = "STRUCTURE FRAME — Show the product parts visible in the reference."
        elif idx == 6 or role == "ease_objection" or (idx == 7 and not amazon):
            kind = "usage"
            text = "使用过程：画面符合核心任务。"
            en = "USAGE FRAME — Show the product used for its core job."
        elif idx == 1 or role.startswith("hero"):
            kind = "identity"
            text = "商品身份：完整展示这一个商品。"
            en = "IDENTITY FRAME — Show this one product clearly."
        else:
            kind = "structure"
            text = "可见结构：展示实拍对得上的外观或细节。"
            en = "STRUCTURE FRAME — Show a visible detail of this same product."
        shot["function_focus"] = kind
        shot["function_focus_zh"] = text
        prior = (shot.get("product_usage_frame_lock_en") or "").strip()
        if "EFFECT FRAME" not in prior and "STRUCTURE FRAME" not in prior and "USAGE FRAME" not in prior and "IDENTITY FRAME" not in prior:
            shot["product_usage_frame_lock_en"] = f"{en} {prior}".strip()
    return plan


def format_function_brief_markdown(plan: dict) -> str:
    profile = (plan.get("product_analysis") or {}).get("product_function_profile") or {}
    if not isinstance(profile, dict) or not profile.get("core_job"):
        return ""
    grade = profile.get("grade") or "B"
    lines = [
        "【产品功能理解】",
        f"- 商品：{profile.get('identity_name')}。类目：{profile.get('category_l1')} / {profile.get('category_l2')}。形态：{profile.get('form')}。",
        f"- 核心任务：{profile.get('core_job')}。",
        f"- 工作方式：{profile.get('mechanism')}。",
    ]
    if profile.get("frame4_zh"):
        lines.append(f"- 图四：{profile['frame4_zh']}")
    lines.append(f"- 判断：{grade} 档。")
    if profile.get("clarifying_question"):
        lines.append(f"- 需要确认：{profile['clarifying_question']}")
        lines.append("- 若直接确认，将只按两种身份都成立的部分出图。")
    verified = profile.get("verified_facts") or []
    if verified:
        lines.append("- 已证实：" + "；".join(str(item) for item in verified) + "。")
    user_claims = profile.get("user_claims") or []
    if user_claims:
        lines.append("- 你写的卖点：" + "、".join(user_claims) + "。这些优先进入文案。")
    inferred = profile.get("inferred_selling_points") or []
    if inferred:
        lines.append(
            "- 推断卖点："
            + "、".join(inferred)
            + "。这些会进入文案和效果图，确认前可以改。"
        )
    lines.append(f"- 画面：{profile.get('image_direction')}。")
    lines.append("- 不写：" + "；".join(profile.get("limitations") or []) + "。")
    return "\n".join(lines)
