"""TikTok MX 九图 V2.0：购买路径职责互斥 + 类目条件路由 + 主图五路 + 购买顾虑。

挂在卖点引擎之后、DNA 之前：不改 DNA / Compiler，只升级「轮换」为「条件路由」。
"""

from __future__ import annotations

from typing import Any

# ─── 九镜营销职责（硬互斥：每镜唯一 marketing_job）───────────────────────────

MARKETING_JOBS: dict[int, dict[str, str]] = {
    1: {
        "job_id": "click_attraction",
        "zh": "高点击引流",
        "kpi": "ctr",
        "mission_en": "Make the buyer instantly know what it is, the top advantage, and why to click",
        "forbid_overlap": "NOT catalog identity (frame2), NOT usage proof (frame4), NOT lifestyle immersion (frame7)",
    },
    2: {
        "job_id": "product_truth",
        "zh": "真实商品识别",
        "kpi": "trust_identity",
        "mission_en": "Pure #FFFFFF catalog of the actual sellable SKU — shape, color, pack, quantity; zero marketing copy",
        "forbid_overlap": "NOT scroll-stopper hero styling; NOT lifestyle; NOT claim panels",
    },
    3: {
        "job_id": "core_purchase_reason",
        "zh": "第一核心卖点",
        "kpi": "purchase_reason",
        "mission_en": "ONE primary purchase reason that closes the deal — not a second usage demo or quality macro",
        "forbid_overlap": "NOT structure/quality proof (frame5), NOT felt benefit (frame6), NOT conversion summary (frame9)",
    },
    4: {
        "job_id": "value_proof",
        "zh": "价值证明",
        "kpi": "functional_proof",
        "mission_en": "Prove real value via correct use / wear / capacity / install — default NOT before/after",
        "forbid_overlap": "NOT scroll hero (frame1), NOT audience lifestyle (frame7), NOT purchase specs (frame8)",
    },
    5: {
        "job_id": "credibility_quality",
        "zh": "产品可信度",
        "kpi": "quality_trust",
        "mission_en": "Why trust it: structure, material, craft, ingredient, or key detail — verified only",
        "forbid_overlap": "NOT purchase-decision pack size (frame8), NOT core claim drama (frame3)",
    },
    6: {
        "job_id": "felt_benefit",
        "zh": "使用利益体验",
        "kpi": "benefit_feel",
        "mission_en": "What the buyer feels after use (comfort, ease, cleanliness, natural look) — no unverified efficacy",
        "forbid_overlap": "NOT how-to usage action (frame4), NOT crowd seeding (frame7)",
    },
    7: {
        "job_id": "audience_immersion",
        "zh": "目标人群代入",
        "kpi": "resonance",
        "mission_en": (
            "Audience immersion OR believable use scene — full model when category fits; "
            "hands-only / product-in-scene OK for tools and appliances"
        ),
        "forbid_overlap": "NOT functional proof (frame4), NOT scroll-stopper studio hero (frame1)",
    },
    8: {
        "job_id": "objection_clearance",
        "zh": "购买决策",
        "kpi": "objection",
        "mission_en": "Clear the top purchase objection: size, net content, quantity, fit, kit, or SKU difference — verified only",
        "forbid_overlap": "NOT quality craft macro (frame5), NOT invent multi-color / multi-pack",
    },
    9: {
        "job_id": "conversion_close",
        "zh": "最终转化收尾",
        "kpi": "conversion",
        "mission_en": "Close the order: gift worth, daily utility, kit value, multi-scene fit, or verified claim summary",
        "forbid_overlap": "NOT repeat frame3 core claim as the only idea; NOT another packshot of frame1",
    },
}

# ─── 类目条件路由（图3/4/5/6/8 有目的分配，非随机）───────────────────────────

# frame3_hint → 优先 frame3 variant；frame5_hint → frame5 variant；frame4_kind → value demo kind
# allow_ingredient: 仅美妆/护肤/口腔等可走成分镜；model_mode: full|hands|scene
CATEGORY_ROUTE_TABLE: dict[str, dict[str, str]] = {
    "beauty_makeup": {
        "label_zh": "美妆",
        "frame3": "core_makeup_effect",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "application_process",
        "frame4_kind": "worn_in_use",
        "frame5": "texture_or_ingredient",
        "frame5_variant": "ingredient_composition",
        "frame6": "after_look_feel",
        "frame8": "shade_or_net_content",
        "frame8_focus": "shade_net_content",
        "hero_default": "impact_visual",
        "allow_ingredient": "1",
        "allow_usage_steps": "1",
        "model_mode": "full",
    },
    "skincare": {
        "label_zh": "护肤",
        "frame3": "core_care_benefit",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "apply_process",
        "frame4_kind": "correct_use",
        "frame5": "ingredient_or_texture",
        "frame5_variant": "ingredient_composition",
        "frame6": "use_experience",
        "frame8": "capacity_quantity",
        "frame8_focus": "capacity_quantity",
        "hero_default": "impact_visual",
        "allow_ingredient": "1",
        "allow_usage_steps": "1",
        "model_mode": "full",
    },
    "bags": {
        "label_zh": "箱包",
        "frame3": "capacity_or_style",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "real_load",
        "frame4_kind": "capacity",
        "frame5": "hardware_stitch_material",
        "frame5_variant": "core_functions",
        "frame6": "outfit_effect",
        "frame8": "size_interior",
        "frame8_focus": "size_interior",
        "hero_default": "white_bg_marketing",
        "allow_ingredient": "0",
        "allow_usage_steps": "0",
        "model_mode": "full",
    },
    "shoes": {
        "label_zh": "鞋类",
        "frame3": "comfort_or_design",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "real_wear",
        "frame4_kind": "worn_in_use",
        "frame5": "sole_heel_structure",
        "frame5_variant": "core_functions",
        "frame6": "walk_feel",
        "frame8": "sizing",
        "frame8_focus": "sizing",
        "hero_default": "white_bg_marketing",
        "allow_ingredient": "0",
        "allow_usage_steps": "0",
        "model_mode": "full",
    },
    "apparel": {
        "label_zh": "服装",
        "frame3": "fit_or_fabric",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "on_body",
        "frame4_kind": "worn_in_use",
        "frame5": "fabric_stitch",
        "frame5_variant": "core_functions",
        "frame6": "wear_experience",
        "frame8": "size_chart",
        "frame8_focus": "sizing",
        "hero_default": "white_bg_marketing",
        "allow_ingredient": "0",
        "allow_usage_steps": "0",
        "model_mode": "full",
    },
    "tools": {
        "label_zh": "五金工具",
        "frame3": "core_function",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "operate_process",
        "frame4_kind": "install_operate",
        "frame5": "parts_structure",
        "frame5_variant": "core_functions",
        "frame6": "job_result",
        "frame8": "spec_compatibility",
        "frame8_focus": "spec_compatibility",
        "hero_default": "function_demo",
        "allow_ingredient": "0",
        "allow_usage_steps": "1",
        "model_mode": "hands",
    },
    "small_appliance": {
        "label_zh": "小家电",
        "frame3": "function_advantage",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "operate_demo",
        "frame4_kind": "install_operate",
        "frame5": "buttons_ports",
        "frame5_variant": "specs_features",
        "frame6": "real_use_feel",
        "frame8": "params_accessories",
        "frame8_focus": "params_accessories",
        "hero_default": "function_demo",
        "allow_ingredient": "0",
        "allow_usage_steps": "1",
        "model_mode": "hands",
    },
    "home": {
        "label_zh": "家居用品",
        "frame3": "core_utility",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "install_or_use",
        "frame4_kind": "install_operate",
        "frame5": "material_craft",
        "frame5_variant": "core_functions",
        "frame6": "home_effect",
        "frame8": "size_fit_range",
        "frame8_focus": "size_fit_range",
        "hero_default": "immersive_scene",
        "allow_ingredient": "0",
        "allow_usage_steps": "0",
        "model_mode": "scene",
    },
    "toys": {
        "label_zh": "玩具",
        "frame3": "fun_hook",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "play_interaction",
        "frame4_kind": "correct_use",
        "frame5": "parts_structure",
        "frame5_variant": "kit_contents",
        "frame6": "play_experience",
        "frame8": "config_age",
        "frame8_focus": "config_age",
        "hero_default": "impact_visual",
        "allow_ingredient": "0",
        "allow_usage_steps": "1",
        "model_mode": "full",
    },
    "oral_care": {
        "label_zh": "口腔护理",
        "frame3": "core_oral_benefit",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "correct_brush_use",
        "frame4_kind": "correct_use",
        "frame5": "texture_or_ingredient",
        "frame5_variant": "ingredient_composition",
        "frame6": "fresh_clean_feel",
        "frame8": "net_content_quantity",
        "frame8_focus": "capacity_quantity",
        "hero_default": "impact_visual",
        "allow_ingredient": "1",
        "allow_usage_steps": "1",
        "model_mode": "full",
    },
    "generic": {
        "label_zh": "通用",
        "frame3": "core_purchase_reason",
        "frame3_variant": "benefit_solve_visual",
        "frame4": "correct_use",
        "frame4_kind": "correct_use",
        "frame5": "structure_detail",
        "frame5_variant": "core_functions",
        "frame6": "felt_benefit",
        "frame8": "purchase_specs",
        "frame8_focus": "capacity_quantity",
        "hero_default": "impact_visual",
        "allow_ingredient": "0",
        "allow_usage_steps": "0",
        "model_mode": "scene",
    },
}

# ─── 主图五路（图1 允许白底营销，但必须 ≠ 图2 合规白底）─────────────────────

HERO_ROUTES: dict[str, dict[str, str]] = {
    "impact_visual": {
        "zh": "强视觉冲击型",
        "en": (
            "HERO ROUTE impact_visual — High-contrast PRODUCT-DOMINANT scroll-stopper: vivid accent stage, "
            "shallow DOF behind the SKU, NOT a bathroom model lifestyle, NOT pure #FFFFFF catalog. "
            "Product 55–70%. NO human face/model on index 1. Distinct from index-2 compliance white."
        ),
        "allow_white_marketing": "0",
    },
    "white_bg_marketing": {
        "zh": "白背景营销型",
        "en": (
            "HERO ROUTE white_bg_marketing — Clean white/near-white COMMERCIAL hero with marketing hierarchy "
            "( asymmetric crop, soft shadow, optional short claim panel ). "
            "ALLOWED near-white stage BUT MUST differ from index 2: index 2 is upright centered zero-copy catalog; "
            "index 1 may use dynamic angle, props, claim panel, or styled lighting. NEVER clone index-2 packshot."
        ),
        "allow_white_marketing": "1",
    },
    "immersive_scene": {
        "zh": "沉浸场景型",
        "en": (
            "HERO ROUTE immersive_scene — Product placed in a believable home/decor environment that sells atmosphere; "
            "SKU still dominant and readable at thumbnail. NOT pure white catalog."
        ),
        "allow_white_marketing": "0",
    },
    "function_demo": {
        "zh": "功能展示型",
        "en": (
            "HERO ROUTE function_demo — Show the product mid-function or with the clearest functional silhouette; "
            "tool/appliance readability first. NOT lifestyle crowd scene (save for frame 7)."
        ),
        "allow_white_marketing": "0",
    },
    "quantity_value": {
        "zh": "数量价值型",
        "en": (
            "HERO ROUTE quantity_value — Emphasize verified multi-pack / kit / bundle count as the click reason; "
            "layout must not invent extra units beyond evidence."
        ),
        "allow_white_marketing": "0",
    },
}

# 禁止规则（跨类目视觉逻辑）
CROSS_CATEGORY_BANS_EN = (
    "CROSS-CATEGORY BANS — Packaged consumables MUST NOT use leather/grain/shoe-bag material logic. "
    "Do NOT invent cutaway internals for ordinary mechanical goods without evidence. "
    "Ingredient frames: only confirmed ingredients. "
    "No invented multi-color SKUs. No single-unit → multi-pack for composition. "
    "No before/after without verified transform evidence."
)

_FRAME8_FOCUS_EN: dict[str, str] = {
    "shade_net_content": "Decision support: verified shade/color name and/or net content only.",
    "capacity_quantity": "Decision support: verified capacity, net content, or pack quantity only.",
    "size_interior": "Decision support: verified exterior size and/or interior space/load cues only.",
    "sizing": "Decision support: verified size guidance / fit range only — no invented size chart numbers.",
    "spec_compatibility": "Decision support: verified specs and compatibility range only.",
    "params_accessories": "Decision support: verified parameters and included accessories only.",
    "size_fit_range": "Decision support: verified dimensions and fit/coverage range only.",
    "config_age": "Decision support: verified kit configuration and/or age suitability only.",
}


def _blob(analysis: dict, user_prompt: str = "") -> str:
    parts = [
        user_prompt or "",
        str(analysis.get("category") or ""),
        str(analysis.get("product_name_en") or ""),
        str(analysis.get("primary_function") or ""),
        " ".join(str(x) for x in (analysis.get("key_selling_points") or [])[:8]),
        " ".join(str(x) for x in (analysis.get("usage_scenarios") or [])[:6]),
    ]
    profile = analysis.get("product_function_profile") or {}
    if isinstance(profile, dict):
        parts.append(str(profile.get("category_l1") or ""))
        parts.append(str(profile.get("category_l2") or ""))
    return " ".join(parts).lower()


def _product_identity_blob(analysis: dict, user_prompt: str = "") -> str:
    """只取商品身份相关文本，避开提示词模板里的「美妆个护/成分图」等规划套话。"""
    profile = analysis.get("product_function_profile") if isinstance(analysis.get("product_function_profile"), dict) else {}
    parts = [
        str(analysis.get("product_name_en") or ""),
        str(analysis.get("product_name_es") or ""),
        str(analysis.get("category") or ""),
        str(analysis.get("application_zone") or ""),
        str(analysis.get("primary_function") or ""),
        str(analysis.get("upload_name_hint") or ""),
        " ".join(str(x) for x in (analysis.get("key_selling_points") or [])[:8]),
        " ".join(str(x) for x in (analysis.get("spanish_headlines") or [])[:6]),
        str(profile.get("form") or ""),
        str(profile.get("core_job") or ""),
        str(profile.get("zone") or ""),
        str(profile.get("category_l1") or ""),
        str(profile.get("category_l2") or ""),
    ]
    # 用户提示：只取【商品名】括号/书名号片段，不吃后面长模板
    prompt = user_prompt or ""
    for m in __import__("re").finditer(r"[【\[]([^】\]]{2,40})[】\]]", prompt):
        parts.append(m.group(1))
    for m in __import__("re").finditer(r"(?:商品|产品|品名)\s*[:：]\s*([^\n。；;]{2,40})", prompt):
        parts.append(m.group(1))
    return " ".join(parts).lower()


def resolve_category_route_id(analysis: dict, user_prompt: str = "") -> str:
    """统一类目路由键（与 L2 bucket / 卖点类目桥接）。"""
    # 类目关键词只在商品身份文本上匹配，避免模板「美妆个护可成分」污染
    blob = _product_identity_blob(analysis, user_prompt)
    profile = analysis.get("product_function_profile") if isinstance(analysis.get("product_function_profile"), dict) else {}
    l1 = str(profile.get("category_l1") or "").lower()
    l2 = str(profile.get("category_l2") or "").lower()
    cat = str(analysis.get("category") or "").lower()
    zone = str(analysis.get("application_zone") or profile.get("zone") or "").lower()

    # 显式设备/工具区：优先于美妆关键词
    if zone in ("body_care_device", "handheld_tool", "device", "tool") or any(
        k in blob
        for k in (
            "筋膜",
            "按摩器",
            "按摩枪",
            "fascia",
            "massager",
            "massage gun",
            "percussion",
            "双环",
            "震动护理器",
        )
    ):
        return "tools"

    # 卖点引擎已识别鞋包
    try:
        from generation.services.selling_point_engine import detect_selling_point_category

        sp = detect_selling_point_category(analysis, user_prompt)
        if sp == "bags":
            return "bags"
        if sp in ("shoes", "slippers"):
            return "shoes"
    except Exception:
        pass

    if any(k in blob for k in ("toothpaste", "oral", "dental", "mouthwash", "牙刷", "牙膏", "口腔")):
        return "oral_care"
    if any(k in blob for k in ("lipstick", "mascara", "foundation", "makeup", "cosmetic", "口红", "眼影")):
        return "beauty_makeup"
    # 「美妆」只认身份字段，不认规划模板套话
    if "美妆" in blob and not any(k in blob for k in ("筋膜", "按摩", "工具", "支架", "电器")):
        return "beauty_makeup"
    if any(k in blob for k in ("serum", "moisturizer", "skincare", "护肤", "精华", "面霜")) or l1 in (
        "beauty",
        "skincare",
    ):
        if "makeup" in blob or "lipstick" in blob:
            return "beauty_makeup"
        return "skincare"
    # cream/lotion 易误伤设备文案，仅当身份里明确是膏霜且非工具时
    if any(k in blob for k in ("cream", "lotion", "body lotion", "面霜", "身体乳")) and not any(
        k in blob for k in ("筋膜", "按摩", "gun", "massager", "device", "tool")
    ):
        return "skincare"
    if any(k in blob for k in ("bag", "handbag", "backpack", "tote", "purse", "钱包", "背包", "手提包", "腋下包")):
        return "bags"
    if any(k in blob for k in ("shoe", "sneaker", "boot", "sandal", "slipper", "鞋", "拖鞋", "鞋垫")):
        return "shoes"
    if any(k in blob for k in ("dress", "shirt", "apparel", "clothing", "pants", "jacket", "服装", "连衣裙", "T恤")):
        return "apparel"
    if any(
        k in blob
        for k in (
            "drill",
            "wrench",
            "hammer",
            "tool",
            "screwdriver",
            "massager",
            "massage",
            "fascia",
            "五金",
            "工具",
            "扳手",
            "按摩",
            "筋膜",
        )
    ):
        return "tools"
    if any(k in blob for k in ("blender", "kettle", "appliance", "vacuum", "小家电", "电吹风", "吸尘器")):
        return "small_appliance"
    if any(k in blob for k in ("toy", "puzzle", "doll", "lego", "玩具", "积木")):
        return "toys"
    if any(
        k in blob
        for k in (
            "sofa",
            "lamp",
            "curtain",
            "pillow",
            "home",
            "decor",
            "家具",
            "沙发",
            "灯",
            "家居",
            "收纳",
        )
    ) or l1 in ("home", "furniture"):
        return "home"
    if cat in CATEGORY_ROUTE_TABLE:
        return cat
    return "generic"


def resolve_hero_route(analysis: dict, route_id: str, user_prompt: str = "") -> str:
    route = CATEGORY_ROUTE_TABLE.get(route_id) or CATEGORY_ROUTE_TABLE["generic"]
    default = route.get("hero_default") or "impact_visual"
    blob = _blob(analysis, user_prompt)
    # 子意图覆盖
    if any(
        k in blob
        for k in (
            "set of",
            "pack of",
            "multipack",
            "bundle",
            "kit",
            "套装",
            "多件",
            "组合",
            "子母",
            "三件",
            "四件",
            "件套",
        )
    ):
        return "quantity_value"
    if route_id in ("bags", "shoes", "apparel") and any(
        k in blob for k in ("insole", "shoe pad", "sofa cover", "鞋垫", "沙发套", "标准")
    ):
        return "white_bg_marketing"
    # 显式偏好
    pref = (analysis.get("hero_image_route") or "").strip()
    if pref in HERO_ROUTES:
        return pref
    return default if default in HERO_ROUTES else "impact_visual"


def _listish(val) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def analyze_purchase_path(
    analysis: dict,
    user_prompt: str = "",
    strategy: dict | None = None,
) -> dict[str, Any]:
    """购买路径分析器：类目、卖点、顾虑、主图路线、九镜分配。"""
    strategy = strategy if isinstance(strategy, dict) else {}
    route_id = resolve_category_route_id(analysis, user_prompt)
    route = dict(CATEGORY_ROUTE_TABLE.get(route_id) or CATEGORY_ROUTE_TABLE["generic"])
    hero = resolve_hero_route(analysis, route_id, user_prompt)

    usps = _listish(analysis.get("key_selling_points") or strategy.get("core_usps"))
    motivations = _listish(analysis.get("purchase_motivations") or strategy.get("purchase_motivations"))
    pains = _listish(analysis.get("pain_points") or strategy.get("pain_points"))
    objections = _listish(analysis.get("purchase_objections") or analysis.get("objections") or strategy.get("objections"))

    # 类目默认顾虑（无策略时补齐）
    default_obj = {
        "bags": ["能装多少 / 尺寸是否合适", "内里收纳是否实用", "材质与做工是否耐用"],
        "shoes": ["尺码是否合脚", "穿着是否舒适", "鞋底耐磨/防滑"],
        "apparel": ["版型是否合身", "面料亲肤度", "尺码对照"],
        "skincare": ["容量是否够用", "成分是否温和", "质地是否油腻"],
        "beauty_makeup": ["色号是否合适", "妆效是否自然", "净含量"],
        "oral_care": ["净含量/支数", "是否刺激", "美白/清新效果是否可信"],
        "tools": ["规格是否匹配", "是否好操作", "配件是否齐全"],
        "small_appliance": ["功率/参数", "配件清单", "是否好用"],
        "home": ["尺寸是否适配", "安装难度", "材质耐用"],
        "toys": ["适用年龄", "零件是否齐全", "安全性"],
        "generic": ["规格是否清楚", "值不值得买", "收到几件"],
    }
    if not objections:
        objections = list(default_obj.get(route_id) or default_obj["generic"])

    # 箱包子意图：覆盖主卖点与图8焦点
    blob = _blob(analysis, user_prompt)
    sub_intent = ""
    if route_id == "bags":
        if any(k in blob for k in ("母婴", "套", "set", "3pcs", "4pcs", "子母")):
            sub_intent = "multi_piece_set"
            route["frame3"] = "kit_piece_count"
            route["frame8_focus"] = "capacity_quantity"
            hero = "quantity_value"
        elif any(k in blob for k in ("underarm", "腋下", "baguette", "法式", "迷你")):
            sub_intent = "fashion_underarm"
            route["frame3"] = "style_fashion"
            route["frame4_kind"] = "worn_in_use"
            route["frame8_focus"] = "size_interior"
        elif any(k in blob for k in ("commute", "通勤", "backpack", "双肩", "电脑")):
            sub_intent = "commute_backpack"
            route["frame3"] = "organization_utility"
            route["frame4_kind"] = "capacity"
            route["frame8_focus"] = "size_interior"
        elif any(k in blob for k in ("capacity", "大容量", "travel", "旅行", "能装")):
            sub_intent = "high_capacity"
            route["frame3"] = "capacity_or_style"
            route["frame4_kind"] = "capacity"
            route["frame8_focus"] = "size_interior"

    verified = usps[:4] or _listish(analysis.get("verified_claims"))
    unknown = _listish(analysis.get("unknown_attributes"))
    if not unknown:
        # 启发式：无数字规格时标为未确认
        if not any(ch.isdigit() for ch in " ".join(usps)):
            unknown.append("exact_numeric_specs")

    primary = usps[0] if usps else route.get("frame3", "core_purchase_reason")
    secondary = usps[1:4]

    visual_proof = {
        "capacity": "real load / interior fill relationship",
        "worn_in_use": "on-body / worn mid-use",
        "correct_use": "correct application / use action",
        "install_operate": "install or operate demonstration",
    }.get(route.get("frame4_kind") or "", "correct real-world use")

    return {
        "version": "listing_v2",
        "product_category": route_id,
        "product_category_zh": route.get("label_zh") or route_id,
        "sub_intent": sub_intent,
        "target_audience": (
            strategy.get("target_buyer_zh")
            or analysis.get("target_buyer_zh")
            or "Mexico TikTok shopper"
        ),
        "primary_selling_point": primary,
        "secondary_selling_points": secondary,
        "purchase_motivation": motivations[:4] or pains[:3] or ["solve daily need"],
        "purchase_objections": objections[:6],
        "verified_claims": verified,
        "unknown_attributes": unknown[:6],
        "visual_proof_method": visual_proof,
        "hero_image_route": hero,
        "category_route": route,
        "frame_jobs": {i: dict(j) for i, j in MARKETING_JOBS.items()},
        "cross_category_bans_en": CROSS_CATEGORY_BANS_EN,
    }


def _stamp_marketing_jobs(plan: dict, path: dict) -> None:
    used_claims: set[str] = set()
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        job = MARKETING_JOBS.get(idx)
        if not job:
            continue
        shot["marketing_job_id"] = job["job_id"]
        shot["marketing_job_zh"] = job["zh"]
        shot["marketing_kpi"] = job["kpi"]
        shot["marketing_job_lock_en"] = (
            f"V2 MARKETING JOB — Index {idx} ONLY: {job['job_id']} ({job['zh']}). "
            f"Mission: {job['mission_en']}. "
            f"HARD MUTEX: {job['forbid_overlap']}. "
            f"{CROSS_CATEGORY_BANS_EN}"
        )
        # 卖点占用：同一 claim 不得主导多镜
        claim = (
            (shot.get("selling_point_id") or "")
            or ((shot.get("marketing_task") or {}).get("point_id") if isinstance(shot.get("marketing_task"), dict) else "")
            or ""
        )
        claim = str(claim).strip()
        if claim and idx not in (2,):
            if claim in used_claims and idx in (3, 5, 6, 9):
                shot["selling_point_duplicate_guard_en"] = (
                    f"CLAIM MUTEX — Point «{claim}» already used on an earlier frame. "
                    "Pick a DIFFERENT verified angle for this job; do not restatement the same USP."
                )
            else:
                used_claims.add(claim)


def _apply_hero_route(plan: dict, path: dict) -> None:
    route_key = path.get("hero_image_route") or "impact_visual"
    hero = HERO_ROUTES.get(route_key) or HERO_ROUTES["impact_visual"]
    plan["hero_image_route"] = route_key
    plan["hero_image_route_zh"] = hero.get("zh") or route_key
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx != 1:
            continue
        shot["hero_image_route"] = route_key
        shot["hero_route_lock_en"] = hero["en"]
        # 白底营销型：替换「强制非白底」组合令
        if hero.get("allow_white_marketing") == "1":
            from generation.services.tk_mx_listing import HERO_VISUAL_IMPACT_EN

            white_mkt = (
                "HERO LISTING IMAGE (INDEX 1 ONLY) — White-background MARKETING hero "
                "(NOT index-2 compliance catalog). "
                f"{HERO_VISUAL_IMPACT_EN} "
                "Near-white or soft seamless stage OK. Product dominant with commercial clarity. "
                "Optional compact claim panel (~20%). Dynamic crop/angle allowed. "
                "FORBIDDEN: cloning index-2 upright zero-copy packshot; no Chinese; no medical absolutism."
            )
            shot["composition_mandate"] = white_mkt
            shot["hero_visual_impact_lock"] = (
                f"{hero['en']} {HERO_VISUAL_IMPACT_EN} Distinct from pure compliance white catalog."
            )
        else:
            existing = (shot.get("composition_mandate") or "").strip()
            if "HERO ROUTE" not in existing:
                shot["composition_mandate"] = f"{hero['en']} {existing}".strip()
            impact = (shot.get("hero_visual_impact_lock") or "").strip()
            if "HERO ROUTE" not in impact:
                shot["hero_visual_impact_lock"] = f"{hero['en']} {impact}".strip()


def _has_verified_ingredients(analysis: dict, user_prompt: str = "") -> bool:
    from generation.services.ingredient_frame_policy import has_provided_ingredients

    return has_provided_ingredients(analysis, user_prompt)


def _has_verified_ingredients_legacy(analysis: dict) -> bool:
    """仅当分析/包装侧有可核验成分线索时，才允许成分静物镜。"""
    for key in ("ingredients_en", "ingredient_list_en", "key_ingredients_en", "verified_ingredients"):
        val = analysis.get(key)
        if isinstance(val, list) and any(str(x).strip() for x in val):
            return True
        if isinstance(val, str) and len(val.strip()) >= 3:
            return True
    blob = " ".join(
        str(x)
        for x in (
            analysis.get("label_text_exact") or "",
            analysis.get("product_structure_en") or "",
            " ".join(str(p) for p in (analysis.get("key_selling_points") or [])[:6]),
        )
    ).lower()
    return any(k in blob for k in ("ingredient", "ingrediente", "成分", "niacinamide", "hyaluronic", "fluoride"))


def _apply_category_frame_overrides(plan: dict, path: dict) -> None:
    route = path.get("category_route") or {}
    analysis = plan.get("product_analysis") if isinstance(plan.get("product_analysis"), dict) else {}
    f3_var = (route.get("frame3_variant") or "").strip()
    f5_var = (route.get("frame5_variant") or "").strip()
    f4_kind = (route.get("frame4_kind") or "").strip()
    f8_focus = (route.get("frame8_focus") or "").strip()
    allow_ingredient = (route.get("allow_ingredient") or "0") == "1"
    allow_steps = (route.get("allow_usage_steps") or "0") == "1"
    model_mode = (route.get("model_mode") or "scene").strip()

    user_prompt = (plan.get("user_prompt") or "")[:2000]
    has_ings = _has_verified_ingredients(analysis, user_prompt)
    # 无实际成分名时不得保留成分整图（即使类目 allow_ingredient=1）。
    # 有成分时保留；工具类由 finalize 再清。
    if f5_var == "ingredient_composition" and not has_ings:
        f5_var = "core_functions"
        route = dict(route)
        route["frame5"] = route.get("frame5") or "structure_detail"
        route["frame5_variant"] = f5_var
        path["category_route"] = route
        path["ingredient_frame_demoted"] = True

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue

        if idx == 3 and f3_var:
            # 图3：无成分且不允许时禁止成分镜
            if f3_var == "ingredient_composition" and not has_ings and not allow_ingredient:
                f3_var = "benefit_solve_visual"
            shot["frame3_variant"] = f3_var
            shot["v2_category_frame3_en"] = (
                f"V2 CATEGORY ROUTE frame3={route.get('frame3')}: prefer visual of «{route.get('frame3')}». "
                "ONE core purchase reason only. Do NOT invent ingredients."
            )
            if f3_var == "benefit_solve_visual":
                shot["layout_subtype"] = shot.get("layout_subtype") or "benefit_solve"

        if idx == 4 and f4_kind:
            vid = (shot.get("frame4_variant") or plan.get("frame4_variant_id") or "").strip()
            if vid != "before_after_visual":
                shot["frame4_value_demo_kind"] = f4_kind
                steps_note = (
                    " Multi-step how-to may be condensed into this value-proof frame when useful."
                    if allow_steps
                    else " Do NOT force a multi-step tutorial panel for this category."
                )
                shot["v2_category_frame4_en"] = (
                    f"V2 CATEGORY ROUTE frame4 value proof kind={f4_kind} "
                    f"(«{route.get('frame4')}»). Default NOT before/after.{steps_note}"
                )

        if idx == 5 and f5_var:
            shot["frame5_variant"] = f5_var
            shot["layout_subtype"] = f5_var
            if f5_var == "ingredient_composition":
                shot["v2_category_frame5_en"] = (
                    f"V2 CATEGORY ROUTE frame5 ingredient/texture=«{route.get('frame5')}». "
                    "Show verified substances only; NO full product pack required. NEVER invent ingredients."
                )
            else:
                shot["v2_category_frame5_en"] = (
                    f"V2 CATEGORY ROUTE frame5 credibility=«{route.get('frame5')}» via {f5_var}. "
                    "NOT purchase pack-size decision (frame8). FORBIDDEN: fake ingredient still-life for this category."
                )
                if (shot.get("frame5_variant") or "") == "ingredient_composition":
                    shot["frame5_variant"] = f5_var

        if idx == 6:
            shot["v2_category_frame6_en"] = (
                f"V2 CATEGORY ROUTE frame6 felt benefit=«{route.get('frame6')}». "
                "NOT a second how-to usage demo (frame4). No unverified efficacy claims."
            )

        if idx == 7:
            if model_mode == "hands":
                shot["human_cast_mode"] = "hands"
                shot["human_cast_mandatory"] = False
                shot["v2_category_frame7_en"] = (
                    "V2 CATEGORY ROUTE frame7 — HANDS-ONLY or product-in-real-work-scene immersion. "
                    "Do NOT force a full-body fashion model for tools/appliances."
                )
            elif model_mode == "scene":
                shot["v2_category_frame7_en"] = (
                    "V2 CATEGORY ROUTE frame7 — Believable product-in-environment scene; "
                    "full model optional, not mandatory."
                )
            else:
                shot["v2_category_frame7_en"] = (
                    "V2 CATEGORY ROUTE frame7 — Local diverse model in real daily life (UGC feel)."
                )

        if idx == 8 and f8_focus:
            shot["frame8_decision_focus"] = f8_focus
            focus_en = _FRAME8_FOCUS_EN.get(f8_focus, "Decision support with verified purchase facts only.")
            objs = path.get("purchase_objections") or []
            top = objs[0] if objs else "unclear specs"
            shot["v2_purchase_objection_lock_en"] = (
                f"V2 PURCHASE OBJECTION — Top buyer doubt: «{top}». {focus_en} "
                "Answer with verified facts only; never invent numbers, shades, or kit pieces."
            )
            more = " | ".join(str(x) for x in objs[:3])
            if more:
                shot["purchase_objections_roster_en"] = f"OBJECTIONS ROSTER — {more}"


def _apply_diversity_guard(plan: dict, path: dict) -> dict:
    """整套重复度检查：卖点/场景/姿态指纹；冲突时打补丁锁。"""
    shots = [s for s in (plan.get("shots") or []) if isinstance(s, dict)]
    claim_owners: dict[str, int] = {}
    scene_owners: dict[str, int] = {}
    pose_owners: dict[str, int] = {}
    flags: list[dict[str, Any]] = []

    for shot in shots:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        if idx in (0, 2):
            continue
        claim = str(shot.get("selling_point_id") or "").strip().lower()
        scene = str(shot.get("scene_family") or shot.get("scene_zh") or "")[:80].strip().lower()
        pose = str(shot.get("orientation_lock") or shot.get("product_pose_lock_en") or "")[:100].strip().lower()

        if claim:
            if claim in claim_owners and claim_owners[claim] != idx:
                flags.append({"type": "claim_dup", "frames": [claim_owners[claim], idx], "key": claim})
                shot["diversity_fix_en"] = (
                    f"DIVERSITY — Claim «{claim}» already owned by frame {claim_owners[claim]}. "
                    "Change benefit angle; keep product structure identical."
                )
            else:
                claim_owners[claim] = idx
        if scene and len(scene) > 8:
            if scene in scene_owners and scene_owners[scene] != idx:
                flags.append({"type": "scene_dup", "frames": [scene_owners[scene], idx], "key": scene[:40]})
                shot["diversity_scene_fix_en"] = (
                    f"DIVERSITY — Scene family overlaps frame {scene_owners[scene]}. "
                    "Change environment; do NOT rotate or invent unseen product structure."
                )
            else:
                scene_owners[scene] = idx
        if pose and len(pose) > 12:
            if pose in pose_owners and pose_owners[pose] != idx:
                flags.append({"type": "pose_dup", "frames": [pose_owners[pose], idx], "key": pose[:40]})
                shot["diversity_pose_fix_en"] = (
                    f"DIVERSITY — Camera/pose overlaps frame {pose_owners[pose]}. "
                    "Vary angle within true visible structure only."
                )
            else:
                pose_owners[pose] = idx

    plan["listing_v2_diversity"] = {
        "flags": flags,
        "claim_owners": claim_owners,
        "ok": len(flags) == 0,
    }
    return plan


def apply_listing_v2_purchase_path(plan: dict, *, job=None) -> dict:
    """V2.0 主入口：购买路径分析 → 主图路由 → 类目覆盖 → 职责互斥 → 重复度检查。"""
    if not isinstance(plan, dict):
        return plan
    tpl = (plan.get("plan_template") or "").strip()
    if tpl not in ("tk_mx_ecommerce_9", "tk_br_ecommerce_9"):
        return plan

    analysis = dict(plan.get("product_analysis") or {})
    strategy = plan.get("ecommerce_strategy") if isinstance(plan.get("ecommerce_strategy"), dict) else {}
    user_prompt = (plan.get("user_prompt") or "")[:2000]
    if job is not None and not user_prompt:
        user_prompt = (getattr(job, "prompt", None) or "")[:2000]

    path = analyze_purchase_path(analysis, user_prompt, strategy)
    plan["listing_v2_purchase_path"] = path
    analysis["purchase_objections"] = path["purchase_objections"]
    analysis["hero_image_route"] = path["hero_image_route"]
    analysis["product_category_route"] = path["product_category"]
    analysis["primary_selling_point"] = path["primary_selling_point"]
    analysis["visual_proof_method"] = path["visual_proof_method"]
    plan["product_analysis"] = analysis

    plan["listing_purchase_path_en"] = (
        "V2 PURCHASE PATH (all-category) — "
        "1 click(frame1) → 2 product truth(frame2) → 3 why buy(frame3) → "
        "4–5 trust(frame4 value proof + frame5 category credibility) → "
        "6–7 desire(frame6 benefit + frame7 audience/scene/hands) → "
        "8 clear doubts(frame8) → 9 close(frame9). "
        "Do NOT force ingredient still-life or full-body models when category/evidence forbids it. "
        "DNA priority: product truth > consistency > marketing > creative > beauty. "
        f"Category={path['product_category']} hero={path['hero_image_route']}. "
        f"Top objection: {(path['purchase_objections'] or ['specs'])[0]}. "
        f"{CROSS_CATEGORY_BANS_EN}"
    )
    plan["article_matrix_hint"] = (
        "全类目V2：①引流主图 ②纯白识别 ③核心卖点 ④价值证明 ⑤类目可信度"
        "（有依据才成分）⑥利益体验 ⑦人群/场景/手部 ⑧消除顾虑 ⑨转化收尾｜禁止职能撞车与虚构"
    )

    _apply_hero_route(plan, path)
    _apply_category_frame_overrides(plan, path)
    _stamp_marketing_jobs(plan, path)
    _apply_diversity_guard(plan, path)
    return plan
