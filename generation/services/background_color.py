"""用户指定背景色：解析（颜色词 / HEX / 「图N的背景色」）→ 取色 → 注入所有模板的每张图提示词。

输入来源（优先级）：界面「背景色」输入框 > 提示词里的背景色描述。
白底目录图（图 2）永远保持纯白，不受背景色影响。
"""

from __future__ import annotations

import re
from typing import Any

# (英文名, 默认 HEX, 中文别名, 英/西别名)
_COLORS: list[tuple[str, str, tuple[str, ...], tuple[str, ...]]] = [
    ("vivid red", "#D91E2A", ("大红", "正红", "中国红", "红色", "红"), ("red", "rojo")),
    ("burgundy wine red", "#7B1E32", ("酒红", "暗红", "勃艮第红", "勃艮第", "深红"), ("burgundy", "wine red", "vino")),
    ("hot pink", "#FF4F9A", ("玫粉", "艳粉", "亮粉", "荧光粉", "桃红", "桃粉"), ("hot pink", "fucsia", "fuchsia", "magenta")),
    ("rose pink", "#E8668F", ("玫红", "玫瑰红"), ("rose",)),
    ("pink", "#F6A5C0", ("粉红色", "粉色", "粉红", "少女粉", "粉"), ("pink", "rosa")),
    ("blush pink", "#F8D9E0", ("浅粉", "淡粉", "裸粉", "奶粉", "粉嫩"), ("blush", "light pink", "rosa claro")),
    ("orange", "#F28C28", ("橙色", "橘色", "橙", "橘"), ("orange", "naranja")),
    ("coral", "#FF6F61", ("珊瑚红", "珊瑚色", "珊瑚"), ("coral",)),
    ("sunny yellow", "#F7CF2D", ("柠檬黄", "明黄", "黄色", "黄"), ("yellow", "amarillo")),
    ("mustard yellow", "#D4A017", ("芥末黄", "姜黄", "土黄"), ("mustard", "mostaza")),
    ("cream", "#F5EBD6", ("奶油色", "奶油", "奶白", "米白", "象牙白"), ("cream", "ivory", "crema", "marfil")),
    ("beige", "#D9C4A3", ("米色", "米黄", "卡其色", "卡其"), ("beige", "khaki")),
    ("apricot", "#F2C79C", ("杏色", "杏", "蜜桃色", "蜜桃"), ("apricot", "peach", "durazno")),
    ("nude", "#E3BFA8", ("裸色", "肉色", "肤色"), ("nude",)),
    ("camel", "#B88A5A", ("驼色", "焦糖色", "焦糖"), ("camel", "caramel")),
    ("chocolate brown", "#6B4430", ("咖啡色", "咖色", "棕色", "褐色", "巧克力色", "棕"), ("brown", "chocolate", "café", "marrón", "marron")),
    ("emerald green", "#1F7A5A", ("祖母绿", "墨绿", "深绿", "森林绿"), ("emerald", "dark green", "forest green", "verde oscuro")),
    ("fresh green", "#4CAF6A", ("草绿", "翠绿", "绿色", "绿"), ("green", "verde")),
    ("sage green", "#A9BBA0", ("鼠尾草绿", "豆沙绿", "橄榄绿", "抹茶绿"), ("sage", "olive")),
    ("mint green", "#BFE8D3", ("薄荷绿", "薄荷色", "薄荷", "浅绿"), ("mint", "menta")),
    ("teal", "#2A9D9A", ("青色", "青绿", "孔雀绿", "湖蓝"), ("teal", "turquoise", "turquesa")),
    ("sky blue", "#8EC9EE", ("天蓝", "浅蓝", "淡蓝", "婴儿蓝"), ("sky blue", "light blue", "celeste", "azul claro")),
    ("royal blue", "#2A5BD7", ("宝蓝", "钴蓝", "蓝色", "蓝"), ("blue", "azul")),
    ("navy blue", "#14284B", ("藏青", "深蓝", "海军蓝", "靛蓝"), ("navy", "azul marino", "dark blue")),
    ("lavender purple", "#C9B6E4", ("薰衣草紫", "薰衣草", "浅紫", "淡紫", "香芋紫", "香芋"), ("lavender", "lilac", "lila")),
    ("purple", "#7B4FB5", ("紫色", "紫"), ("purple", "violet", "morado")),
    ("black", "#121212", ("纯黑", "黑色", "黑"), ("black", "negro")),
    ("charcoal grey", "#4A4A50", ("深灰", "炭灰", "碳灰"), ("charcoal", "dark grey", "dark gray")),
    ("light grey", "#D6D6D8", ("浅灰", "淡灰", "银灰"), ("light grey", "light gray", "gris claro")),
    ("grey", "#8E8E93", ("灰色", "灰"), ("grey", "gray", "gris")),
    ("gold", "#C9A24B", ("金色", "土豪金", "金"), ("gold", "dorado")),
    ("champagne", "#E6CFA9", ("香槟色", "香槟金", "香槟"), ("champagne", "champán", "champan")),
    ("silver", "#C0C4C8", ("银色", "银"), ("silver", "plateado")),
    ("rose gold", "#C98E80", ("玫瑰金",), ("rose gold", "oro rosa")),
]

# 白色 = 白底目录图概念，不作为「背景色指令」解析（避免把“白底图”误判）
_MODIFIERS_ZH = {"浅": 0.45, "淡": 0.45, "嫩": 0.4, "奶": 0.35, "深": -0.35, "暗": -0.35, "浓": -0.2, "亮": 0.15, "鲜": 0.0}
_MODIFIER_EN = {"浅": "light ", "淡": "pale ", "嫩": "soft ", "奶": "creamy ", "深": "deep ", "暗": "dark ", "浓": "rich ", "亮": "bright ", "鲜": "vivid "}

_ALIAS_ZH: dict[str, int] = {}
_ALIAS_EN: dict[str, int] = {}
for _i, (_n, _h, _zh, _en) in enumerate(_COLORS):
    for _a in _zh:
        _ALIAS_ZH.setdefault(_a, _i)
    for _a in _en:
        _ALIAS_EN.setdefault(_a.lower(), _i)

_ZH_ALT = "|".join(sorted((re.escape(a) for a in _ALIAS_ZH), key=len, reverse=True))
_EN_ALT = "|".join(sorted((re.escape(a) for a in _ALIAS_EN), key=len, reverse=True))
_MOD = "[浅淡嫩奶深暗浓亮鲜]"

_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_NUM_ALT = "[一二三四五六七八九1-9]"
_BG_WORDS = r"(?:背景|底色)"

# 「图N的背景色」
_REF_PATTERNS = [
    re.compile(
        rf"(?:模仿|参考|仿照|仿|按照|按|照着|沿用|同|用|跟|和|像|取)?\s*(?:第\s*)?图\s*({_NUM_ALT})\s*(?:张图?)?\s*(?:里|中)?\s*(?:的)?\s*{_BG_WORDS}\s*(?:的)?\s*(?:颜色|色调|色|配色)?"
    ),
    re.compile(
        rf"(?:模仿|参考|仿照|仿|按照|按|照着|沿用|同|用|跟|和|像|取)?\s*第\s*({_NUM_ALT})\s*张\s*(?:图|图片)?\s*(?:里|中)?\s*(?:的)?\s*{_BG_WORDS}\s*(?:的)?\s*(?:颜色|色调|色|配色)?"
    ),
    re.compile(
        rf"{_BG_WORDS}\s*(?:的)?\s*(?:颜色|色调|色|配色)?\s*(?:参考|模仿|仿照|仿|按照|按|同|跟|用|取自)\s*(?:第\s*)?图\s*({_NUM_ALT})"
    ),
    re.compile(
        r"(?:image|img|pic(?:ture)?)\s*#?\s*([1-9])\s*(?:'s|’s)?\s*(?:background|backdrop)\s*(?:colou?r)?",
        re.I,
    ),
]

_NAMED_PATTERNS_ZH = [
    # 红色背景 / 浅粉色的背景 / 粉色系背景
    re.compile(rf"({_MOD})?\s*({_ZH_ALT})\s*(?:色)?\s*(?:系)?\s*(?:的)?\s*(?:纯色)?\s*{_BG_WORDS}"),
    # 背景(颜色/色)(要/改成/换成/用…)红色
    re.compile(
        rf"{_BG_WORDS}\s*(?:的)?\s*(?:颜色|色调|色)?\s*(?:要|想要|改成|换成|改为|换为|调成|用|使用|采用|设为|设置为|做成|变成|为|是|选|选用)?\s*(?:成)?\s*(?:纯)?\s*({_MOD})?\s*({_ZH_ALT})"
    ),
    # 用红色做背景 / 以粉色为背景
    re.compile(rf"(?:用|以|拿|选)\s*({_MOD})?\s*({_ZH_ALT})\s*(?:色)?\s*(?:做|当|作|为|作为|当作|做成)\s*(?:整套|所有|全部)?\s*(?:图)?\s*{_BG_WORDS}"),
]
_NAMED_PATTERNS_EN = [
    re.compile(rf"\b({_EN_ALT})\s+(?:colou?red\s+)?(?:background|backdrop)\b", re.I),
    re.compile(rf"\b(?:background|backdrop)\s*(?:colou?r)?\s*(?:is|to|in|of|=|:)?\s*({_EN_ALT})\b", re.I),
    re.compile(rf"\bfondo\s+(?:de\s+color\s+)?({_EN_ALT})\b", re.I),
]
_HEX_NEAR = re.compile(
    r"(?:背景|底色|background|backdrop|fondo)[^#\n]{0,16}#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b|"
    r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b[^#\n]{0,10}(?:背景|底色|background|backdrop|fondo)",
    re.I,
)
_HEX_ONLY = re.compile(r"#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")


def _norm_hex(h: str) -> str:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return "#" + h.upper()


def _rgb(hex_: str) -> tuple[int, int, int]:
    h = hex_.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _to_hex(rgb: tuple[float, float, float]) -> str:
    r, g, b = (max(0, min(255, int(round(v)))) for v in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def _shift_lightness(hex_: str, amount: float) -> str:
    """amount>0 向白混合，<0 向黑混合。"""
    r, g, b = _rgb(hex_)
    if amount >= 0:
        return _to_hex((r + (255 - r) * amount, g + (255 - g) * amount, b + (255 - b) * amount))
    k = 1 + amount
    return _to_hex((r * k, g * k, b * k))


def nearest_color_name(hex_: str) -> str:
    r, g, b = _rgb(hex_)
    best, best_d = _COLORS[0][0], 10**9
    for name, h, _zh, _en in _COLORS:
        cr, cg, cb = _rgb(h)
        d = 2 * (r - cr) ** 2 + 4 * (g - cg) ** 2 + 3 * (b - cb) ** 2
        if d < best_d:
            best, best_d = name, d
    # 近白/近黑/低饱和兜底描述
    mx, mn = max(r, g, b), min(r, g, b)
    if mn > 238:
        return "off-white"
    if mx < 28:
        return "black"
    return best


def hue_family(hex_: str) -> str:
    import colorsys

    r, g, b = (v / 255 for v in _rgb(hex_))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if v < 0.18:
        return "black"
    if s < 0.12:
        return "white" if v > 0.88 else "grey"
    deg = h * 360
    if deg < 15 or deg >= 350:
        return "red"
    if deg < 40:
        return "orange" if s > 0.35 else "beige"
    if deg < 70:
        return "yellow" if s > 0.35 else "beige"
    if deg < 165:
        return "green"
    if deg < 255:
        return "blue"
    if deg < 295:
        return "purple"
    return "pink"


def _directive(*, mode: str, hex_: str, name_en: str, name_zh: str = "", ref_index: int | None = None, raw: str = "", source: str = "prompt") -> dict:
    hex_ = _norm_hex(hex_)
    return {
        "mode": mode,
        "hex": hex_,
        "name_en": name_en,
        "name_zh": name_zh,
        "family": hue_family(hex_),
        "ref_index": ref_index,
        "ref_attachment_id": None,
        "raw": raw[:80],
        "source": source,
    }


def _named_from_zh(mod: str | None, alias: str) -> tuple[str, str, str]:
    idx = _ALIAS_ZH[alias]
    name, hex_, _zh, _en = _COLORS[idx]
    name_zh = alias if alias.endswith("色") else alias
    if mod:
        hex_ = _shift_lightness(hex_, _MODIFIERS_ZH.get(mod, 0.0))
        name = f"{_MODIFIER_EN.get(mod, '')}{name}"
        name_zh = f"{mod}{alias}"
    return name, hex_, name_zh


def strip_background_color_phrases(text: str) -> str:
    """去掉「图N的背景色」等短语，避免被误判为“参考图导演模式”。"""
    out = text or ""
    for pat in _REF_PATTERNS:
        out = pat.sub(" ", out)
    return out


def _parse_ref_index(raw: str) -> int | None:
    raw = raw.strip()
    if raw.isdigit():
        n = int(raw)
    else:
        n = _NUM.get(raw, 0)
    return n if n >= 1 else None


def parse_background_directive(text: str, *, source: str = "prompt", relaxed: bool = False) -> dict | None:
    """从文本解析背景色指令。relaxed=True 用于界面输入框（可直接写“红色”“#FF3366”“图2”）。"""
    t = (text or "").strip()
    if not t:
        return None

    for pat in _REF_PATTERNS:
        m = pat.search(t)
        if m:
            idx = _parse_ref_index(m.group(1))
            if idx:
                return _directive(mode="reference", hex_="#FFFFFF", name_en="", ref_index=idx, raw=m.group(0), source=source)
    if relaxed:
        m = re.fullmatch(r"\s*(?:参考|同|按|模仿)?\s*(?:第\s*)?图\s*(" + _NUM_ALT + r")\s*(?:张)?(?:图)?\s*(?:的)?\s*(?:背景|底色)?\s*(?:色|颜色)?\s*", t)
        if m:
            idx = _parse_ref_index(m.group(1))
            if idx:
                return _directive(mode="reference", hex_="#FFFFFF", name_en="", ref_index=idx, raw=t, source=source)

    m = _HEX_NEAR.search(t)
    if m:
        h = _norm_hex(m.group(1) or m.group(2))
        return _directive(mode="hex", hex_=h, name_en=nearest_color_name(h), raw=m.group(0), source=source)
    if relaxed:
        m = re.fullmatch(r"\s*#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\s*", t)
        if m:
            h = _norm_hex(m.group(1))
            return _directive(mode="hex", hex_=h, name_en=nearest_color_name(h), raw=t, source=source)

    for pat in _NAMED_PATTERNS_ZH:
        m = pat.search(t)
        if not m:
            continue
        groups = [g for g in m.groups() if g]
        alias = next((g for g in groups if g in _ALIAS_ZH), None)
        mod = next((g for g in groups if g in _MODIFIERS_ZH and g != alias), None)
        if alias:
            name, hex_, name_zh = _named_from_zh(mod, alias)
            return _directive(mode="named", hex_=hex_, name_en=name, name_zh=name_zh, raw=m.group(0), source=source)
    for pat in _NAMED_PATTERNS_EN:
        m = pat.search(t)
        if m:
            idx = _ALIAS_EN.get(m.group(1).lower())
            if idx is not None:
                name, hex_, zh, _en = _COLORS[idx]
                return _directive(mode="named", hex_=hex_, name_en=name, name_zh=zh[0], raw=m.group(0), source=source)

    if relaxed:
        # 输入框里直接写颜色词：红色 / 浅粉 / pink / rojo
        m = re.fullmatch(rf"\s*({_MOD})?\s*({_ZH_ALT})\s*(?:色)?\s*(?:系)?\s*", t)
        if m and m.group(2) in _ALIAS_ZH:
            name, hex_, name_zh = _named_from_zh(m.group(1), m.group(2))
            return _directive(mode="named", hex_=hex_, name_en=name, name_zh=name_zh, raw=t, source=source)
        idx = _ALIAS_EN.get(t.lower())
        if idx is not None:
            name, hex_, zh, _en = _COLORS[idx]
            return _directive(mode="named", hex_=hex_, name_en=name, name_zh=zh[0], raw=t, source=source)
    return None


def sample_background_hex(file_obj) -> str | None:
    """取参考图四周边缘区域的主色作为背景色（产品通常在画面中央）。"""
    try:
        from PIL import Image

        img = Image.open(file_obj).convert("RGB")
        img.thumbnail((200, 200))
        w, h = img.size
        px = img.load()
        border = max(2, int(min(w, h) * 0.10))
        buckets: dict[tuple[int, int, int], list[tuple[int, int, int]]] = {}
        for y in range(h):
            for x in range(w):
                if x < border or x >= w - border or y < border or y >= h - border:
                    p = px[x, y]
                    buckets.setdefault((p[0] >> 4, p[1] >> 4, p[2] >> 4), []).append(p)
        if not buckets:
            return None
        top = max(buckets.values(), key=len)
        n = len(top)
        return _to_hex((sum(p[0] for p in top) / n, sum(p[1] for p in top) / n, sum(p[2] for p in top) / n))
    except Exception:  # noqa: BLE001
        return None


def resolve_job_background(job, attachments: list, existing_plan: dict) -> tuple[dict | None, list]:
    """解析背景色指令；若指向某张上传图，取色并把它从「产品参考图」里剔除。

    返回 (directive|None, 剔除背景参考图后的产品参考图列表)。已解析过则复用（确认生成阶段不重复解析）。
    """
    existing = existing_plan.get("background_color") if isinstance(existing_plan, dict) else None
    if isinstance(existing, dict) and existing.get("hex"):
        return existing, attachments

    directive = None
    ui_text = (existing_plan.get("background_color_input") or "").strip() if isinstance(existing_plan, dict) else ""
    if ui_text:
        directive = parse_background_directive(ui_text, source="ui", relaxed=True)
    if directive is None:
        directive = parse_background_directive(job.prompt or "", source="prompt")
    if directive is None:
        return None, attachments

    if directive["mode"] == "reference":
        idx = int(directive["ref_index"] or 0)
        if not (1 <= idx <= len(attachments)):
            return None, attachments  # 指向不存在的图：忽略，不乱猜
        att = attachments[idx - 1]
        try:
            with att.file.open("rb") as f:
                hex_ = sample_background_hex(f)
        except Exception:  # noqa: BLE001
            hex_ = None
        if not hex_:
            return None, attachments
        directive.update(
            hex=hex_,
            name_en=nearest_color_name(hex_),
            family=hue_family(hex_),
            ref_attachment_id=att.id,
        )
        if len(attachments) > 1:
            attachments = [a for i, a in enumerate(attachments) if i != idx - 1]
    return directive, attachments


def carry_background_color(plan: dict, existing_plan: dict | None) -> dict:
    """把背景色指令带进 plan，并给每镜追加负面词（白底图除外）。幂等。"""
    if not isinstance(plan, dict):
        return plan
    directive = plan.get("background_color")
    if not (isinstance(directive, dict) and directive.get("hex")):
        directive = (existing_plan or {}).get("background_color")
    if not (isinstance(directive, dict) and directive.get("hex")):
        return plan
    plan["background_color"] = directive
    neg = background_color_negative(directive)
    base_neg = (plan.get("negative_prompt") or "").strip()
    if neg and neg.split(",")[0] not in base_neg:
        plan["negative_prompt"] = f"{base_neg}, {neg}".strip(", ")
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict) or is_white_catalog_shot(shot, plan):
            continue
        extra = (shot.get("negative_extra") or "").strip()
        if neg and neg.split(",")[0] not in extra:
            shot["negative_extra"] = f"{extra}, {neg}".strip(", ")
    return rewrite_plan_scenes_for_backdrop(plan)


def is_white_catalog_shot(shot: dict, plan: dict) -> bool:
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    if (shot.get("role") or "").strip() == "white_bg_catalog":
        return True
    return idx == 2 and (plan.get("plan_template") or "") in ("tk_mx_ecommerce_9", "amazon_listing_7")


def background_color_negative(d: dict) -> str:
    name = d.get("name_en") or "the requested colour"
    drift = [x for x in ("beige", "white", "grey", "cream") if x != d.get("family")]
    parts = [
        f"background not {name}",
        "wrong background colour",
        "background colour drift between frames",
        "off-palette backdrop",
    ]
    if d.get("family") not in ("white", "grey", "beige"):
        parts.extend(f"{c} background" for c in drift)
    return ", ".join(parts)


def describe_background(d: dict) -> str:
    return f"{d.get('name_en') or 'custom colour'} ({d.get('hex')})"


def get_background_directive(plan: dict) -> dict | None:
    d = plan.get("background_color") if isinstance(plan, dict) else None
    if isinstance(d, dict) and d.get("hex"):
        return d
    # 兜底：旧任务/未经 prepare 的计划，仍可从提示词解析「颜色词/HEX」（不含图N引用）
    text = (plan.get("user_prompt") or "") if isinstance(plan, dict) else ""
    parsed = parse_background_directive(text)
    if parsed and parsed["mode"] != "reference":
        return parsed
    return None


def neutralize_scene_for_backdrop(scene_en: str, desc: str) -> str:
    """去掉场景里抢色温的词，强制墙面/背板为用户色。"""
    text = scene_en or ""
    text = re.sub(
        r"\b(warm|golden[- ]hour|sunlit amber|beige|linen|cream|terracotta|sunset|candlelit)\b",
        "neutral",
        text,
        flags=re.I,
    )
    if desc in text and "backdrop and surface" in text:
        return text
    return (
        f"{text} — keep the location idea and props, but every wall, backdrop and surface behind "
        f"the subject is {desc} (ignore any other colour named in this scene)"
    )


def rewrite_plan_scenes_for_backdrop(plan: dict) -> dict:
    """把各镜营销任务/背景策略里的场景色统一成用户背景色。"""
    d = get_background_directive(plan)
    if not d:
        return plan
    desc = describe_background(d)
    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict) or is_white_catalog_shot(shot, plan):
            continue
        task = shot.get("marketing_task")
        if isinstance(task, dict) and task.get("scene_en"):
            task["scene_en"] = neutralize_scene_for_backdrop(task["scene_en"], desc)
            shot["marketing_task"] = task
            lock = (shot.get("marketing_task_lock_en") or "").strip()
            if lock and f"backdrop and surface behind the subject is {desc}" not in lock:
                shot["marketing_task_lock_en"] = (
                    f"{lock} BACKDROP COLOUR OVERRIDE: walls/backdrop = {desc}."
                )
        bg = (shot.get("listing_background_strategy_en") or "").strip()
        if bg and desc not in bg:
            shot["listing_background_strategy_en"] = (
                f"{bg} USER BACKDROP: recolor walls/sweep to {desc}."
            )
    return plan


def background_color_prompt_block(shot: dict, plan: dict) -> tuple[str, str]:
    """返回 (前置锁定块, 文末提醒)。白底目录图/无指令 → ("", "")。"""
    d = get_background_directive(plan)
    if not d or is_white_catalog_shot(shot, plan):
        return "", ""
    desc = describe_background(d)
    lead = (
        f"BACKGROUND COLOR LOCK — USER-SPECIFIED, TOP PRIORITY FOR BACKDROP COLOUR: the background of this image "
        f"MUST be {desc}. Every wall, seamless backdrop, floor sweep, tabletop and surface behind the subject "
        f"reads clearly as this exact colour and fills at least 70% of the visible background; in a real interior "
        f"the walls/backdrop are painted or lit in this colour. This OVERRIDES any other background colour, theme "
        f"colour, palette, mood or scene description anywhere in this prompt. Props and shadows in the background "
        f"may only be tints/shades of this same hue; text and graphic accents must stay high-contrast against it. "
        f"The product keeps its own real colours — never recolour the product to match the background."
    )
    tail = (
        f"FINAL CHECK — the background colour is {desc}; not beige, white, grey or any other colour "
        f"(except where the product itself is coloured)."
    )
    return lead, tail
