"""电商主图策略：卖点 / 痛点 / 购买动机 → 9 张差异化视觉矩阵。"""

import json

from django.conf import settings

# 9 张图固定「营销职能」，避免只做角度微调
TK_MX_NINE_FRAME_MATRIX = [
    {
        "index": 1,
        "role": "hero_hook",
        "frame_contract": "fixed",
        "marketing_pillar": "高点击引流",
        "consumer_question": "一眼知道卖什么、有何优势、为何点击？（五路主图路由，可白底营销但≠图2）",
        "visual_archetype": "hero_route_aware",
        "scene_family": "hero_route",
    },
    {
        "index": 2,
        "role": "white_bg_catalog",
        "frame_contract": "fixed",
        "marketing_pillar": "真实商品识别",
        "consumer_question": "实际销售商品的外形、颜色、包装与数量是什么？",
        "visual_archetype": "catalog_white_seamless",
        "scene_family": "pure_white",
    },
    {
        "index": 3,
        "role": "pain_empathy",
        "frame_contract": "creative_detail",
        "marketing_pillar": "第一核心卖点",
        "consumer_question": "最能促成购买的那一个理由是什么？（单利益，类目条件路由）",
        "visual_archetype": "core_purchase_reason",
        "scene_family": "single_core_benefit",
    },
    {
        "index": 4,
        "role": "usp_primary",
        "frame_contract": "flex_variant",
        "marketing_pillar": "价值证明",
        "consumer_question": (
            "真实使用/穿戴/容量/安装能否证明价值？"
            "（默认价值证明；仅可信转化区才前后对比，禁对比文字）"
        ),
        "visual_archetype": "value_demo_or_before_after",
        "scene_family": "usage_or_transformation",
    },
    {
        "index": 5,
        "role": "usp_secondary",
        "frame_contract": "flex_variant",
        "marketing_pillar": "产品可信度",
        "consumer_question": "结构/材质/工艺/成分/细节为何值得信赖？（≠图8购买规格）",
        "visual_archetype": "credibility_quality",
        "scene_family": "quality_craft_detail",
    },
    {
        "index": 6,
        "role": "trust_quality",
        "frame_contract": "creative_detail",
        "marketing_pillar": "使用利益体验",
        "consumer_question": "用后获得什么可感知体验？（≠图4怎么用）",
        "visual_archetype": "felt_benefit_payoff",
        "scene_family": "benefit_in_daily_use",
    },
    {
        "index": 7,
        "role": "ease_objection",
        "frame_contract": "creative_detail",
        "marketing_pillar": "目标人群代入",
        "consumer_question": "和我类似的人在真实生活里怎么用？能否想象拥有它？",
        "visual_archetype": "audience_immersion_ugc",
        "scene_family": "target_audience_lifestyle",
    },
    {
        "index": 8,
        "role": "value_stack",
        "frame_contract": "creative_detail",
        "marketing_pillar": "消除购买顾虑",
        "consumer_question": "尺寸/净含量/数量/适配/套装是否清楚？（按顾虑路由，有依据才写）",
        "visual_archetype": "objection_clearance",
        "scene_family": "decision_support_specs",
    },
    {
        "index": 9,
        "role": "lifestyle_payoff",
        "frame_contract": "creative_detail",
        "marketing_pillar": "最终转化收尾",
        "consumer_question": "为何现在下单？（送礼/日常/套装价值/多场景，禁止复读图3卖点）",
        "visual_archetype": "conversion_close",
        "scene_family": "purchase_atmosphere_close",
    },
]

# Amazon 7 图（卖家叙事顺序，独立矩阵 — 非 TikTok 九图压缩）
AMAZON_LISTING_7_FRAME_MATRIX = [
    {
        "index": 1,
        "role": "white_bg_catalog",
        "frame_contract": "fixed",
        "marketing_pillar": "主图合规",
        "consumer_question": "看清商品本体，符合 Amazon 主图规范",
        "visual_archetype": "amazon_main_white_catalog",
        "scene_family": "pure_white",
    },
    {
        "index": 2,
        "role": "hero_hook",
        "frame_contract": "fixed",
        "marketing_pillar": "核心卖点",
        "consumer_question": "为什么值得买？核心购买价值是什么？",
        "visual_archetype": "amazon_core_value_hero",
        "scene_family": "studio_value_hero",
    },
    {
        "index": 3,
        "role": "usp_secondary",
        "frame_contract": "flex_variant",
        "marketing_pillar": "规格参数",
        "consumer_question": "尺寸、容量、颜色等规格疑问能否一眼看懂？",
        "visual_archetype": "specs_callout_single_photo",
        "scene_family": "infographic_product_hero",
    },
    {
        "index": 4,
        "role": "usp_primary",
        "frame_contract": "flex_variant",
        "marketing_pillar": "对比或场景",
        "consumer_question": "痛点前后变化明显吗？或真实使用场景能否代入？（批次轮换）",
        "visual_archetype": "amazon_frame4_dual_rotation",
        "scene_family": "transformation_or_real_life_scene",
    },
    {
        "index": 5,
        "role": "pain_empathy",
        "frame_contract": "creative_detail",
        "marketing_pillar": "细节品质",
        "consumer_question": "材质做工、细节特写或成分是否可信？",
        "visual_archetype": "frame3_flex_rotation",
        "scene_family": "benefit_or_detail_macro",
    },
    {
        "index": 6,
        "role": "ease_objection",
        "frame_contract": "creative_detail",
        "marketing_pillar": "功能演示",
        "consumer_question": "功能/效果如何被直观证明？",
        "visual_archetype": "feature_demonstration_in_use",
        "scene_family": "proof_of_function",
    },
    {
        "index": 7,
        "role": "value_stack",
        "frame_contract": "creative_detail",
        "marketing_pillar": "包装配件",
        "consumer_question": "盒内有什么、买到什么？",
        "visual_archetype": "whats_in_the_box",
        "scene_family": "kit_layout_angled",
    },
]


def build_marketing_strategy(product_analysis: dict, user_prompt: str) -> dict:
    """基于商品分析 + 用户需求，生成 9 帧营销策略（优先 LLM）。"""
    from chat.services.openai_client import is_chat_configured, get_openai_client
    from generation.services.product_usage_semantics import normalize_product_usage_analysis

    product_analysis = normalize_product_usage_analysis(dict(product_analysis or {}), user_prompt)
    base = _strategy_fallback(product_analysis, user_prompt)
    if product_analysis.get("pain_points"):
        base["pain_points"] = product_analysis["pain_points"]
    if product_analysis.get("purchase_motivations"):
        base["purchase_motivations"] = product_analysis["purchase_motivations"]
    if not is_chat_configured():
        return base

    matrix_json = json.dumps(TK_MX_NINE_FRAME_MATRIX, ensure_ascii=False)
    system = (
        "你是 TikTok Shop 墨西哥站「电商主图分析大师」：全套 9 张均为 Listing 主图（1 场景分层主图 + 1 白底 + 7 职能详情），"
        "先解剖商品再策划视觉。输出单个 JSON，无 markdown。"
        "顶层字段：product_summary_zh, target_buyer_zh, purchase_motivations[], pain_points[], "
        "core_usps[], objections[], trust_signals[], mexico_angle_zh, conversion_story_zh。"
        "shot_briefs：长度必须 9，与 matrix 的 index/role 一一对应；每项除 matrix 字段外还必须含："
        "image_goal_zh, composition_zh, scene_zh, headline_es（index1 必填主标题，8 词内）, subhead_es（index1 副标题可空）, "
        "icon_bullets_es（index1 为长度3的数组，每项2-3西语单词；其他镜可[]）, "
        "key_message_es（西语 3-8 词）, creative_direction_en（80+ 词，独特画面）, diversity_lock, "
        "layout_subtype（index 5 可选 category_compare|specs_features|kit_contents|usage_steps|core_functions；"
        "index 8 用 specs_features 或 value_bundle；index 9 用 benefit_summary 或 conversion_close）。"
        "index 1 hero_hook：按 hero_image_route 五路（强视觉/白底营销/沉浸场景/功能展示/数量价值）；"
        "白底营销允许近白舞台但必须≠index2 纯白零文案合规图；产品约55-70%，西语短标题可辅佐。"
        "index 2 white_bg_catalog：纯白合规 catalog，禁止任何营销文案/贴纸/icon，仅产品+包装原有印刷。"
        "creative_direction_en 必须包含明确的 product facing / camera angle（互不相同）；"
        "每张图只完成该 index 唯一 marketing_job，禁止卖点/场景/规格跨镜复读。"
        "必须消费 product_analysis 的 key_selling_points、purchase_objections、visual_identity、类目路由。"
        "放大卖点：creative_direction_en 要用画面直观强化 USP，解决 pain_points / purchase_objections，不要空话。"
        "index 3 第一核心卖点（单利益，类目条件路由，非随机细节）；"
        "4 默认价值证明（真实使用/穿着/容量/安装）；仅可信转化区才走使用前→使用后（纯视觉禁对比字）；"
        "5 产品可信度（结构/材质/工艺/成分），≠图8购买规格；"
        "6 使用利益体验（用后感受），≠图4怎么用；"
        "7 目标人群代入（墨西哥本地、UGC）；8 按购买顾虑消除疑虑（尺寸/净含量/适配等，有依据才写）；"
        "9 转化收尾（送礼/日常/套装价值），禁止只复读图3。"
        "人物：全组最多 2–3 帧出现人（含手）；index 2/5 无人；index 6 优先环境+产品，可无脸或仅手/背影；"
        "index 1 默认产品为主少露脸；index 7 为核心人群镜，优先露目标消费者。"
        "合规：禁止医疗夸大、绝对化承诺；西语墨西哥本地化短句；成图禁止中文（勿在 headline_es/icon 写中文，包装标签除外）。"
    )
    user = "\n".join(
        [
            f"user_prompt={user_prompt[:3000]}",
            f"product_analysis={json.dumps(product_analysis or {}, ensure_ascii=False)[:10000]}",
            f"fixed_matrix={matrix_json}",
        ]
    )
    try:
        client = get_openai_client()
        resp = client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            temperature=0.75,
        )
        raw = resp.choices[0].message.content or "{}"
        data = json.loads(raw)
        briefs = data.get("shot_briefs") or []
        if len(briefs) != 9:
            data["shot_briefs"] = base.get("shot_briefs")
        return {**base, **data}
    except Exception:
        return base


def _strategy_fallback(product_analysis: dict, user_prompt: str) -> dict:
    from generation.services.product_listing_narrative import (
        default_pain_phrases_en_for_zone,
        default_spanish_usps_for_zone,
        product_summary_for_story,
    )

    zone = (product_analysis.get("application_zone") or "generic").strip()
    usps = product_analysis.get("key_selling_points") or []
    pains = product_analysis.get("pain_points") or []
    if not pains:
        pains = default_pain_phrases_en_for_zone(zone)
    if not usps:
        usps = default_spanish_usps_for_zone(zone)

    headlines = product_analysis.get("spanish_headlines") or []
    h = lambda i: headlines[i % len(headlines)] if headlines else ""

    briefs = []
    for frame in TK_MX_NINE_FRAME_MATRIX:
        idx = frame["index"]
        role = frame["role"]
        creative = _fallback_creative_en(role, user_prompt, usps, pains, product_analysis)
        layout_subtype = ""
        if idx == 8:
            layout_subtype = "specs_features"
        elif idx == 9:
            layout_subtype = "conversion_close"
        headline = h(idx - 1) if role != "white_bg_catalog" else ""
        briefs.append(
            {
                **frame,
                "image_goal_zh": frame.get("consumer_question", "")[:80],
                "composition_zh": "单图1:1，产品主体清晰",
                "scene_zh": "墨西哥电商主图场景",
                "headline_es": headline if idx == 1 else "",
                "subhead_es": (usps[0] if usps else "")[:40] if idx == 1 else "",
                "icon_bullets_es": [str(u)[:20] for u in usps[:3]] if idx == 1 and usps else [],
                "key_message_es": headline if role != "white_bg_catalog" else "",
                "creative_direction_en": creative,
                "diversity_lock": f"Unique marketing frame '{role}' — not a minor angle change of other shots.",
                "layout_subtype": layout_subtype,
            }
        )

    return {
        "product_summary_zh": product_summary_for_story(product_analysis, user_prompt),
        "purchase_motivations": ["解决问题", "提升形象", "省时省心"],
        "pain_points": pains[:4] if isinstance(pains, list) else [str(pains)],
        "core_usps": usps[:4] if isinstance(usps, list) else [str(usps)],
        "shot_briefs": briefs,
    }


def _fallback_before_scene(analysis: dict, pain_fallback: str) -> str:
    before = (analysis.get("before_use_state") or pain_fallback or "problem before use")[:300]
    return (
        f"BEFORE-use problem state (single photograph, no product hero yet or product small): "
        f"{before}. Relatable Mexican home context, muted tones, empathy-first, not a packshot."
    )


def _fallback_before_after(analysis: dict, usp_fallback: str) -> str:
    before = (analysis.get("before_use_state") or "before condition")[:200]
    after = (analysis.get("after_use_state") or "improved after use")[:200]
    visual = (analysis.get("before_after_visual_en") or "").strip()
    blob = (
        (analysis.get("category") or "")
        + (analysis.get("primary_function") or "")
        + before
        + after
    ).lower()
    oral_default = (
        "oral care split: yellowed/dull smile or stained teeth (muted cool light) vs "
        "brighter whiter smile and fresher look (warm bright light), same toothpaste tube on vanity"
    )
    if any(x in blob for x in ("tooth", "oral", "dental", "paste", "牙膏", "美白", "口腔")):
        if not visual or "lifestyle" in visual.lower() and "before" not in visual.lower():
            visual = oral_default
    hair_default = (
        "hair transformation split: left/muted dull frizzy damaged hair vs right/warm glossy smooth "
        "manageable hair; hero hair-care SKU on vanity or in shower scene — NOT hand moisturizer demo"
    )
    zone = (analysis.get("application_zone") or "").strip()
    body_default = (
        "body wash shower split: left/muted dull dry arm or shoulder skin vs right/bright smooth skin "
        "with rich white foam lather; hero gel bottle on shower tile — NOT hair frizz compare"
    )
    if zone == "body_bath" or any(
        x in blob for x in ("body wash", "shower gel", "沐浴露", "沐浴", "gel de ducha")
    ):
        if not visual or any(x in visual.lower() for x in ("hair", "frizz", "cabello", "scalp")):
            visual = body_default
    elif zone == "hair" or any(
        x in blob for x in ("hair", "shampoo", "conditioner", "护发", "洗发", "发膜", "护发素")
    ):
        if not visual or any(x in visual.lower() for x in ("hand", "palm", "skin care", "manos")):
            visual = hair_default
    home_default = (
        "toilet/surface cleaning split: left/muted stained dirty bowl or tile vs right/bright "
        "sparkling sanitary white result; cleaner bottle on rim or shelf — NO human, NO skin/hair compare"
    )
    if zone == "home_clean" or any(
        x in blob for x in ("toilet", "洁厕", "马桶", "wc clean", "bowl clean", "bathroom clean")
    ):
        if not visual or any(x in visual.lower() for x in ("skin", "hair", "model", "face")):
            visual = home_default
    extra = visual if visual else (
        f"One cohesive photo: transformation from '{before}' to '{after}' "
        f"while hero product {usp_fallback} is visible; asymmetric before/after lighting or split layout, "
        f"NOT a multi-panel collage grid."
    )
    return (
        f"Before/after transformation in ONE frame: {extra} "
        "Do NOT render before/after or 使用前/使用后 text on the image — visual contrast only."
    )


def _fallback_category_compare(analysis: dict, usp_fallback: str) -> str:
    from generation.services.product_sku_guard import primary_product_noun_en, sanitize_same_category_comparison

    noun = primary_product_noun_en(analysis, "")
    sanitize_same_category_comparison(analysis, noun)
    comp = analysis.get("same_category_comparison") or {}
    if isinstance(comp, dict):
        generic = (
            comp.get("generic_alternative_en")
            or f"plain unbranded generic {noun} in the same category only"
        )[:240]
        shot = (comp.get("comparison_shot_en") or "").strip()
        adv = comp.get("our_advantages_en") or []
        adv_txt = "; ".join(str(x) for x in adv[:4]) if adv else usp_fallback
    else:
        generic = f"plain unbranded generic {noun}"
        shot = ""
        adv_txt = usp_fallback
    if not shot:
        shot = (
            f"Single studio photograph: our branded {noun} on the right looking premium, "
            f"generic same-category alternative ({generic}) on the left looking dull; "
            f"same surface and lighting; highlights advantages: {adv_txt}. "
            "No competitor logos, no unrelated kitchen appliances or electronics."
        )
    return shot


def _fallback_creative_en(role: str, user_prompt: str, usps: list, pains: list, analysis: dict) -> str:
    fn = (analysis.get("primary_function") or user_prompt)[:400]
    usp1 = usps[0] if usps else "quality"
    usp2 = usps[1] if len(usps) > 1 else "easy to use"
    pain1 = pains[0] if pains else "daily frustration"
    templates = {
        "hero_hook": (
            f"TikTok scroll-stopper hero: product as star (prefer NO model face) with bold Spanish headline space, "
            f"emotional lighting, dynamic composition, communicates {usp1}, not a plain packshot."
        ),
        "white_bg_catalog": (
            "Pure #FFFFFF seamless catalog shot, front-facing product only, even softbox, "
            "full margins for TikTok Shop compliance."
        ),
        "pain_empathy": (
            "Listing frame 3 (batch variant): EITHER benefit-solve visual — comfort, storage, space-saving, "
            "smooth, durable, slimming, convenience — OR product detail macro on material, texture, craft, "
            "label, packaging; no portrait; differs from frames 4 and 6."
        ),
        "usp_primary": _fallback_before_after(analysis, usp1),
        "usp_secondary": _fallback_category_compare(analysis, usp2),
        "trust_quality": (
            "TK frame 6 usage benefit: show felt payoff after use — model may appear (face/half-body); "
            "bold Spanish benefit headline on image; authentic Mexico daily context; "
            "NOT frame-4 before/after split; NOT frame-7 UGC crowd duplicate."
        ),
        "ease_objection": (
            "TikTok-style crowd/social-proof scene: target consumer actively using the product in a "
            "believable Mexico daily-life setting — natural light, candid mid-action, relatable "
            "half-body or 3/4 portrait, product clearly visible in use; organic creator seeding vibe, "
            "NOT stiff catalog pose, NOT hands-only macro tutorial; gesture must differ from frames 3 and 9."
        ),
        "value_stack": (
            "Value story: kit contents from package_includes on shelf or angled layout (avoid duplicate top-down grid), "
            "value-for-money narrative, warm surface."
        ),
        "lifestyle_payoff": (
            "Conversion CLOSE frame 9: purchase atmosphere (daily essential / gift / family must-have / "
            "worth buying / benefit summary / lifestyle aspiration) — scene and props lead; product supports. "
            f"After-use mood when relevant: {(analysis.get('after_use_state') or fn)[:120]}. "
            "NOT lone packshot repeat of hero."
        ),
    }
    return templates.get(role, f"Unique e-commerce visual for {role}. {fn}")


def strategy_brief_by_index(strategy: dict) -> dict[int, dict]:
    out = {}
    for brief in strategy.get("shot_briefs") or []:
        try:
            out[int(brief["index"])] = brief
        except (KeyError, TypeError, ValueError):
            continue
    return out
