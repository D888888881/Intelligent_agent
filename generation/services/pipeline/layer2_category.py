"""第二层：类目策略 Agent — 品类规则 + 营销策略 + 站点约束。"""

from __future__ import annotations

from generation.services.ecommerce_strategy import build_marketing_strategy
from generation.services.marketplace_profiles import MARKETPLACE_PROFILES, normalize_marketplace_id
from generation.services.pipeline.schemas import layer_snapshot
from generation.services.visual_batch_variance import _normalize_category_bucket, is_beauty_skincare_plan


def _visual_style_for_category(category_bucket: str) -> str:
    if category_bucket == "beauty_skincare":
        return "beauty_clean_premium"
    if category_bucket == "fashion_accessories":
        return "fashion_editorial_commerce"
    if not category_bucket:
        return "generic_ecommerce"
    return f"category_{category_bucket}"


def run_layer2_category_strategy(
    product_analysis: dict,
    user_prompt: str,
    *,
    marketplace_id: str | None,
) -> tuple[dict, dict]:
    from generation.services.product_usage_semantics import normalize_product_usage_analysis

    product_analysis = normalize_product_usage_analysis(dict(product_analysis or {}), user_prompt)
    mid = normalize_marketplace_id(marketplace_id)
    prof = MARKETPLACE_PROFILES[mid]
    category_bucket = _normalize_category_bucket(str(product_analysis.get("category") or ""))
    zone = (product_analysis.get("application_zone") or "").strip()
    # 工具/身体护理器械不得落入美妆桶
    if zone in ("body_care_device", "handheld_tool", "device", "tool"):
        category_bucket = "tools"
    else:
        try:
            from generation.services.listing_v2_purchase_path import resolve_category_route_id

            route = resolve_category_route_id(product_analysis, user_prompt)
        except Exception:
            route = str(product_analysis.get("product_category_route") or "").strip()
        if route in ("tools", "small_appliance"):
            category_bucket = route
        elif zone in ("hair", "oral", "skin_face", "body_hand", "body_bath") and not category_bucket:
            category_bucket = "beauty_skincare"
        if category_bucket not in ("tools", "small_appliance") and not category_bucket and product_analysis:
            probe = {"product_analysis": product_analysis, "user_prompt": user_prompt}
            if is_beauty_skincare_plan(probe):
                category_bucket = "beauty_skincare"
            else:
                from generation.services.fashion_accessories import (
                    FASHION_CATEGORY_BUCKET,
                    plan_is_fashion_accessories,
                )

                if plan_is_fashion_accessories(probe):
                    category_bucket = FASHION_CATEGORY_BUCKET
        elif category_bucket not in ("beauty_skincare", "tools", "small_appliance"):
            from generation.services.fashion_accessories import (
                FASHION_CATEGORY_BUCKET,
                plan_is_fashion_accessories,
            )

            probe = {
                "product_analysis": product_analysis,
                "user_prompt": user_prompt,
                "category_strategy": {"category_bucket": category_bucket},
            }
            if plan_is_fashion_accessories(probe):
                category_bucket = FASHION_CATEGORY_BUCKET

    marketing_strategy = build_marketing_strategy(product_analysis, user_prompt)

    from generation.services.listing_copy_language import parse_on_image_language_from_prompt

    lang_spec = parse_on_image_language_from_prompt(user_prompt)
    category_strategy = {
        "marketplace_id": mid,
        "marketplace_label_zh": prof.get("label_zh"),
        "platform": prof.get("platform"),
        "plan_template": prof.get("plan_template"),
        "image_count": prof.get("image_count"),
        # 图上语言只认输入框；未点名时不回填站点默认语
        "locale": (lang_spec or {}).get("locale") or "",
        "on_image_language": (lang_spec or {}).get("on_image_language") or "",
        "on_image_language_source": (lang_spec or {}).get("source") or "unspecified",
        "category_bucket": category_bucket,
        "visual_style": _visual_style_for_category(category_bucket),
        "marketing_focus": (
            (marketing_strategy.get("conversion_story_zh") or "")[:200]
            or (marketing_strategy.get("product_summary_zh") or "")[:200]
        ),
        "ecommerce_strategy": marketing_strategy,
    }

    summary = {
        "marketplace_id": mid,
        "category_bucket": category_bucket,
        "visual_style": category_strategy["visual_style"],
        "shot_briefs": len(marketing_strategy.get("shot_briefs") or []),
        "core_usps": len(marketing_strategy.get("core_usps") or []),
    }
    return category_strategy, layer_snapshot("L2_category_strategy", summary=summary)
