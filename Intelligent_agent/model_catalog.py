"""页面可选模型列表：内置 + 管理员手动新增；默认值可后台覆盖。"""

from __future__ import annotations

from django.conf import settings

CHAT_MODELS = [
    {"id": "gpt-6.2-sol", "label": "GPT 6.2 Sol"},
    {"id": "gpt-6.2-astra", "label": "GPT 6.2 Astra"},
    {"id": "gpt-6.1-sol", "label": "GPT 6.1 Sol"},
    {"id": "gpt-6.1-terra", "label": "GPT 6.1 Terra"},
    {"id": "gpt-6-luna", "label": "GPT 6 Luna"},
    {"id": "gpt-5.6-luna", "label": "GPT 5.6 Luna"},
    {"id": "gpt-5.6-terra", "label": "GPT 5.6 Terra"},
    {"id": "gpt-5.6", "label": "GPT 5.6"},
    {"id": "gpt-4.1", "label": "GPT-4.1"},
    {"id": "gpt-4o", "label": "GPT-4o"},
    {"id": "gpt-4o-mini", "label": "GPT-4o Mini"},
    {"id": "deepseek-v4.1-flash", "label": "DeepSeek V4.1 Flash"},
    {"id": "deepseek-v4-flash-0731", "label": "DeepSeek V4 Flash 0731"},
    {"id": "deepseek-v4-pro-0813", "label": "DeepSeek V4 Pro 0813"},
    {"id": "deepseek-v4-flash-vision-exp", "label": "DeepSeek V4 Flash Vision Exp"},
    {"id": "deepseek-v4-pro", "label": "DeepSeek V4 Pro"},
]

VISION_MODELS = [
    {"id": "gpt-6.2-sol", "label": "GPT 6.2 Sol"},
    {"id": "gpt-6.2-astra", "label": "GPT 6.2 Astra"},
    {"id": "gpt-6.1-sol", "label": "GPT 6.1 Sol"},
    {"id": "gpt-6.1-terra", "label": "GPT 6.1 Terra"},
    {"id": "gpt-6-luna", "label": "GPT 6 Luna"},
    {"id": "gpt-5.6-luna", "label": "GPT 5.6 Luna"},
    {"id": "gpt-5.6-terra", "label": "GPT 5.6 Terra"},
    {"id": "gpt-5.6", "label": "GPT 5.6"},
    {"id": "gpt-4.1", "label": "GPT-4.1"},
    {"id": "gpt-4o", "label": "GPT-4o"},
    {"id": "gpt-4o-mini", "label": "GPT-4o Mini"},
]

IMAGE_MODELS = [
    {"id": "nano-banana-2", "label": "Nano Banana 2", "group": "nano-banana"},
    {"id": "nano-banana-2-cl", "label": "Nano Banana 2 CL", "group": "nano-banana"},
    {"id": "nano-banana-2-2k-cl", "label": "Nano Banana 2 2K CL", "group": "nano-banana"},
    {"id": "nano-banana-pro", "label": "Nano Banana Pro", "group": "nano-banana"},
    {"id": "nano-banana-fast", "label": "Nano Banana Fast", "group": "nano-banana"},
    {"id": "gpt-image-2", "label": "GPT Image 2", "group": "gpt-image"},
    {"id": "gpt-image-2.5", "label": "GPT Image 2.5", "group": "gpt-image"},
    {"id": "gpt-image-2-vip", "label": "GPT Image 2 VIP", "group": "gpt-image"},
    {"id": "gpt-image-2.5-flare", "label": "GPT Image 2.5 Flare", "group": "gpt-image"},
    {"id": "gpt-image-2.5-sunburst", "label": "GPT Image 2.5 Sunburst", "group": "gpt-image"},
]

_BUILTIN_BY_KIND = {
    "chat": CHAT_MODELS,
    "vision": VISION_MODELS,
    "image": IMAGE_MODELS,
}


def _system_config():
    try:
        from accounts.models import ModelSystemConfig

        return ModelSystemConfig.get_solo()
    except Exception:
        return None


def _disabled_builtin_ids(kind: str) -> set[str]:
    cfg = _system_config()
    if not cfg:
        return set()
    raw = (cfg.disabled_builtins or {}).get(kind) or []
    return {str(x).strip() for x in raw if str(x).strip()}


def _custom_items(kind: str) -> list[dict]:
    try:
        from accounts.models import ModelCatalogItem

        rows = ModelCatalogItem.objects.filter(kind=kind, enabled=True).order_by("sort_order", "id")
        out = []
        for row in rows:
            item = {"id": row.model_id, "label": row.label or row.model_id}
            if kind == "image" and row.group:
                item["group"] = row.group
            elif kind == "image":
                item["group"] = "custom"
            out.append(item)
        return out
    except Exception:
        return []


def merged_models(kind: str) -> list[dict]:
    """内置（可停用）+ 手动启用模型；同 ID 时手动覆盖标签/分组。"""
    disabled = _disabled_builtin_ids(kind)
    custom = _custom_items(kind)
    custom_by_id = {m["id"]: m for m in custom}
    merged: list[dict] = []
    seen: set[str] = set()
    for base in _BUILTIN_BY_KIND.get(kind) or []:
        mid = base["id"]
        if mid in disabled:
            continue
        if mid in custom_by_id:
            merged.append(dict(custom_by_id[mid]))
        else:
            merged.append(dict(base))
        seen.add(mid)
    for mid, item in custom_by_id.items():
        if mid not in seen:
            merged.append(dict(item))
            seen.add(mid)
    return merged


def chat_model_ids() -> set[str]:
    return {m["id"] for m in merged_models("chat")}


def image_model_ids() -> set[str]:
    return {m["id"] for m in merged_models("image")}


def vision_model_ids() -> set[str]:
    return {m["id"] for m in merged_models("vision")}


def system_default_chat_model() -> str:
    cfg = _system_config()
    mid = (cfg.default_chat_model if cfg else "") or ""
    mid = mid.strip() or settings.OPENAI_CHAT_MODEL
    ids = chat_model_ids()
    return mid if mid in ids else (settings.OPENAI_CHAT_MODEL if settings.OPENAI_CHAT_MODEL in ids else next(iter(ids), settings.OPENAI_CHAT_MODEL))


def system_default_vision_model() -> str:
    cfg = _system_config()
    mid = (cfg.default_vision_model if cfg else "") or ""
    mid = mid.strip() or settings.OPENAI_VISION_MODEL
    ids = vision_model_ids()
    return mid if mid in ids else (settings.OPENAI_VISION_MODEL if settings.OPENAI_VISION_MODEL in ids else next(iter(ids), settings.OPENAI_VISION_MODEL))


def system_default_image_model() -> str:
    cfg = _system_config()
    mid = (cfg.default_image_model if cfg else "") or ""
    mid = mid.strip() or settings.GRSAI_IMAGE_MODEL
    ids = image_model_ids()
    return mid if mid in ids else (settings.GRSAI_IMAGE_MODEL if settings.GRSAI_IMAGE_MODEL in ids else next(iter(ids), settings.GRSAI_IMAGE_MODEL))


def resolve_chat_model(model_id: str | None) -> str:
    mid = (model_id or "").strip() or system_default_chat_model()
    if mid in chat_model_ids():
        return mid
    return system_default_chat_model()


def resolve_image_model(model_id: str | None) -> str:
    mid = (model_id or "").strip() or system_default_image_model()
    if mid in image_model_ids():
        return mid
    return system_default_image_model()


def resolve_vision_model(model_id: str | None) -> str:
    mid = (model_id or "").strip() or system_default_vision_model()
    if mid in vision_model_ids():
        return mid
    return system_default_vision_model()


FIDELITY_DEFAULTS = {
    "enabled": False,
    "threshold": 80,
    "max_retries": 2,
    "scene_ref_images": 3,
}
FIDELITY_LIMITS = {
    "threshold": (50, 100),
    "max_retries": (0, 3),
    "scene_ref_images": (1, 4),
}


def fidelity_config() -> dict:
    """产品一致性质检配置：以超管后台为准（默认关闭），读库失败时回落到默认值。"""
    cfg = _system_config()
    if not cfg:
        return dict(FIDELITY_DEFAULTS)
    out = {
        "enabled": bool(cfg.fidelity_check_enabled),
        "threshold": int(cfg.fidelity_threshold),
        "max_retries": int(cfg.fidelity_max_retries),
        "scene_ref_images": int(cfg.scene_ref_images),
    }
    for key, (lo, hi) in FIDELITY_LIMITS.items():
        out[key] = max(lo, min(hi, out[key]))
    return out


def admin_model_config_payload() -> dict:
    """超管配置页数据：内置+手动、默认值、停用状态。"""
    from accounts.models import ModelCatalogItem

    cfg = _system_config()
    disabled = (cfg.disabled_builtins if cfg else {}) or {}
    custom_rows = list(ModelCatalogItem.objects.all().order_by("kind", "sort_order", "id"))
    custom_map = {(r.kind, r.model_id): r for r in custom_rows}

    def _rows(kind: str) -> list[dict]:
        out: list[dict] = []
        disabled_ids = {str(x) for x in (disabled.get(kind) or [])}
        for base in _BUILTIN_BY_KIND.get(kind) or []:
            mid = base["id"]
            override = custom_map.get((kind, mid))
            out.append(
                {
                    "db_id": override.id if override else None,
                    "kind": kind,
                    "model_id": mid,
                    "label": (override.label if override else base.get("label")) or mid,
                    "group": (override.group if override else base.get("group")) or "",
                    "source": "builtin",
                    "enabled": mid not in disabled_ids and (override.enabled if override else True),
                    "is_default": False,
                }
            )
        builtin_ids = {m["id"] for m in _BUILTIN_BY_KIND.get(kind) or []}
        for row in custom_rows:
            if row.kind != kind or row.model_id in builtin_ids:
                continue
            out.append(
                {
                    "db_id": row.id,
                    "kind": kind,
                    "model_id": row.model_id,
                    "label": row.label or row.model_id,
                    "group": row.group or "",
                    "source": "custom",
                    "enabled": bool(row.enabled),
                    "is_default": False,
                }
            )
        return out

    chat_default = system_default_chat_model()
    vision_default = system_default_vision_model()
    image_default = system_default_image_model()

    def _mark_default(rows: list[dict], default_id: str) -> list[dict]:
        for row in rows:
            row["is_default"] = row["model_id"] == default_id
        return rows

    return {
        "defaults": {
            "chat_model": chat_default,
            "vision_model": vision_default,
            "image_model": image_default,
            "env_chat_model": settings.OPENAI_CHAT_MODEL,
            "env_vision_model": settings.OPENAI_VISION_MODEL,
            "env_image_model": settings.GRSAI_IMAGE_MODEL,
        },
        "fidelity": {**fidelity_config(), "limits": FIDELITY_LIMITS},
        "chat_models": _mark_default(_rows("chat"), chat_default),
        "vision_models": _mark_default(_rows("vision"), vision_default),
        "image_models": _mark_default(_rows("image"), image_default),
    }


def catalog_payload(profile=None) -> dict:
    from generation.services.marketplace_profiles import (
        DEFAULT_MARKETPLACE_ID,
        MARKETPLACE_PROFILES,
        marketplace_catalog,
    )

    chat_default = system_default_chat_model()
    image_default = system_default_image_model()
    vision_default = system_default_vision_model()
    if profile:
        if profile.preferred_chat_model:
            chat_default = resolve_chat_model(profile.preferred_chat_model)
        if profile.preferred_image_model:
            image_default = resolve_image_model(profile.preferred_image_model)
        if profile.preferred_vision_model:
            vision_default = resolve_vision_model(profile.preferred_vision_model)

    marketplace_default = DEFAULT_MARKETPLACE_ID
    if profile and (profile.preferred_marketplace_id or "").strip() in MARKETPLACE_PROFILES:
        marketplace_default = profile.preferred_marketplace_id.strip()

    from generation.services.aspect_ratio import DEFAULT_ASPECT_RATIO, aspect_ratio_catalog
    from generation.services.marketplace_profiles import listing_prompt_presets

    return {
        "chat_models": merged_models("chat"),
        "image_models": merged_models("image"),
        "vision_models": merged_models("vision"),
        "marketplaces": marketplace_catalog(),
        "listing_prompt_presets": listing_prompt_presets(),
        "aspect_ratio_options": aspect_ratio_catalog(),
        "defaults": {
            "chat_model": chat_default,
            "image_model": image_default,
            "vision_model": vision_default,
            "marketplace_id": marketplace_default,
            "aspect_ratio": DEFAULT_ASPECT_RATIO,
        },
    }
