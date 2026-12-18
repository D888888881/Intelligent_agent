"""Image Retouch Engine：独立于九图套图生成的局部修图意图 / 编译 / 验收。

生图 = 从无到有；修图 = 在保留原图基础上完成指定变化。
本模块不注入成分图、购买路径、镜位职责表等套图营销内容。
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass, field, replace
from typing import Any

from PIL import Image, ImageChops, ImageFilter, ImageStat

logger = logging.getLogger(__name__)

# --- modes / intensity -------------------------------------------------------

MODE_SCALE = "relative_scale"
MODE_PRODUCT_FIX = "product_fix"
MODE_APPEARANCE = "appearance"
MODE_SCENE = "scene_replace"
MODE_COMPOSITION = "composition_reshape"
MODE_REGEN = "content_regen"
MODE_POLISH = "local_polish"

INTENSITY_L2 = "L2"  # local attribute
INTENSITY_L3 = "L3"  # local reshape
INTENSITY_L4 = "L4"  # composition / scene
INTENSITY_L5 = "L5"  # full-frame regen within identity

_INTENSITY_RANK = {INTENSITY_L2: 2, INTENSITY_L3: 3, INTENSITY_L4: 4, INTENSITY_L5: 5}
_RANK_TO_INTENSITY = {v: k for k, v in _INTENSITY_RANK.items()}

RETOUCH_AVOID = (
    "collage, grid, split screen, watermark, wrong SKU, redesigned packaging, "
    "altered label, Chinese text, blurry text, nearly identical copy of the base canvas, "
    "generic substitute instead of reference SKU"
)

# Near-identical acceptance: mean abs diff on downscaled luma (0–255).
# Below threshold ⇒ treat as "修了等于没修".
DEFAULT_NO_CHANGE_MAD = 4.5
STRICT_NO_CHANGE_MAD = 7.0  # scale / product_fix need more visible delta

_ENLARGE_KEYWORDS = (
    "放大", "变大", "大一点", "大一些", "大一下", "放大一点", "放大一些", "修大", "略大",
    "enlarge", "larger", "scale up", "bigger", "increase size",
)
_SHRINK_KEYWORDS = (
    "缩小", "变小", "小一点", "小一些", "小一下", "缩小一点", "缩小一些", "修小", "略小",
    "smaller", "shrink", "reduce size", "scale down",
)
_SCALE_STRONG = (
    "大幅", "大幅度", "大缩", "明显", "很多", "显著",
    "much smaller", "much larger", "significantly", "a lot",
)
_SCALE_SUBTLE = ("一点", "一下", "一些", "稍微", "适当", "略", "slightly", "a bit", "a little")

_CONSISTENCY_ISSUE = (
    "不一致", "不符", "不符合", "不对", "不像", "错了", "有误", "不匹配", "不一样",
    "和原产品", "和商品", "和参考", "产品图", "原产品", "实物",
    "mismatch", "inconsistent", "wrong product", "doesn't match", "does not match", "not the same",
)
_CONSISTENCY_ACTION = (
    "修复", "纠正", "改正", "换成", "改成", "替换", "对齐", "重塑", "重建",
    "fix", "correct", "replace", "match", "rebuild",
)

_APPEARANCE_CUES = (
    "颜色", "色差", "材质", "光泽", "纹理", "反光", "太假", "不真实", "真实一点",
    "color", "colour", "material", "gloss", "texture", "realistic", "looks fake",
)
_SCENE_CUES = (
    "换背景", "换场景", "更换背景", "更换场景", "背景换成", "场景换成", "新场景",
    "change background", "new background", "replace background", "new scene",
)
_COMPOSITION_CUES = (
    "换构图", "重新构图", "换角度", "换景别", "重新排版", "摆放", "太相似", "不一样一点",
    "recompose", "new angle", "different composition", "relayout", "make it different",
)
_REGEN_CUES = (
    "重新生成", "整图重做", "整张重做", "完全重做", "regenerate", "redo the whole",
)

_IDENTITY_NOISE_MARKERS = (
    "识图返回缺少可用商品信息",
    "raw_head=",
    "品名/包装文字/卖点为空或无法解析",
)


@dataclass
class ScaleOp:
    object: str = ""
    direction: str = "enlarge"  # enlarge | shrink
    strength: str = "default"  # subtle | default | strong


@dataclass
class EditIntent:
    mode: str = MODE_POLISH
    intensity: str = INTENSITY_L2
    user_prompt: str = ""
    scale_ops: list[ScaleOp] = field(default_factory=list)
    edit_targets: list[str] = field(default_factory=list)
    editable_regions: list[str] = field(default_factory=list)
    preserve_regions: list[str] = field(default_factory=list)
    required_outcome: str = ""
    retry_count: int = 0
    boost_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "intensity": self.intensity,
            "user_prompt": self.user_prompt,
            "scale_ops": [op.__dict__ for op in self.scale_ops],
            "edit_targets": list(self.edit_targets),
            "editable_regions": list(self.editable_regions),
            "preserve_regions": list(self.preserve_regions),
            "required_outcome": self.required_outcome,
            "retry_count": self.retry_count,
            "boost_note": self.boost_note,
        }


def scrub_identity_noise(text: str) -> str:
    raw = (text or "").strip()
    if not raw:
        return ""
    keep: list[str] = []
    for line in re.split(r"[\n\r]+", raw):
        chunk = line.strip()
        if not chunk:
            continue
        chunk = re.sub(r"raw_head\s*=\s*'[^']*'", "", chunk, flags=re.I)
        chunk = re.sub(r'raw_head\s*=\s*"[^"]*"', "", chunk, flags=re.I)
        chunk = re.sub(r"识图返回缺少可用商品信息[^。\n]*[。]?", "", chunk)
        chunk = re.sub(r"品名/包装文字/卖点为空或无法解析[。)]?", "", chunk)
        chunk = re.sub(r"\s{2,}", " ", chunk).strip(" ;；.")
        if chunk and not any(m in chunk for m in _IDENTITY_NOISE_MARKERS):
            keep.append(chunk)
    return " ".join(keep).strip()


def _has_enlarge_cue(text: str) -> bool:
    u = text or ""
    lower = u.lower()
    if any(k in u or k in lower for k in _ENLARGE_KEYWORDS):
        return True
    return bool(re.search(r"放.{0,4}大|变.{0,2}大|大.{0,2}一[点儿下些]", u))


def _has_shrink_cue(text: str) -> bool:
    u = text or ""
    lower = u.lower()
    if any(k in u or k in lower for k in _SHRINK_KEYWORDS):
        return True
    return bool(re.search(r"缩.{0,4}小|变.{0,2}小|小.{0,2}一[点儿下些]", u))


def is_scale_edit_request(user_prompt: str) -> bool:
    u = user_prompt or ""
    return bool(u.strip()) and (_has_enlarge_cue(u) or _has_shrink_cue(u))


def _scale_strength(text: str) -> str:
    u = text or ""
    lower = u.lower()
    if any(s in u for s in _SCALE_STRONG) or "much smaller" in lower or "much larger" in lower:
        return "strong"
    if any(s in u for s in _SCALE_SUBTLE) or "slightly" in lower or "a bit" in lower:
        return "subtle"
    return "default"


def scale_magnitude_phrase(direction: str, *, strength: str = "default", boost: int = 0) -> str:
    d = (direction or "").lower()
    # boost shifts subtle→default→strong once per retry
    order = ("subtle", "default", "strong")
    idx = order.index(strength) if strength in order else 1
    idx = min(2, idx + max(0, boost))
    strength = order[idx]
    if d == "enlarge":
        if strength == "strong":
            return "about 135–150% of the current apparent size (clearly larger)"
        if strength == "subtle":
            return "about 120–130% of the current apparent size (clearly larger but not huge)"
        return "about 125–135% of the current apparent size (clearly larger)"
    if strength == "strong":
        return "about 35–50% of the current apparent size (clearly smaller)"
    if strength == "subtle":
        return "about 75–82% of the current apparent size (clearly smaller but not tiny)"
    return "about 70–80% of the current apparent size (clearly smaller)"


def _clean_scale_object(obj: str) -> str:
    text = (obj or "").strip()
    text = re.sub(r"^(将|把|让|使|请|帮我|帮|把这个|这个|那个)", "", text)
    text = text.strip("的 ，,。；;、")
    if len(text) > 36:
        text = text[-36:]
    return text.strip()


def parse_scale_ops(user_prompt: str) -> list[ScaleOp]:
    u = (user_prompt or "").strip()
    if not u:
        return []
    ops: list[ScaleOp] = []
    mag_tail = (
        r"(?:一点|一些|一下|一点点|稍微|适当|略|明显|大幅|大幅度|"
        r"slightly|a\s+bit|a\s+little|significantly)?"
    )
    patterns = (
        (
            "enlarge",
            re.compile(
                r"([^\n，,。；;！!？?]{0,36}?)"
                r"(?:要|需要|请|帮我|帮)?(?:稍微|适当|略|明显|大幅|大幅度)?"
                r"(?:放大|变大|大一点|大一些|大一下|修大|enlarge|scale\s*up|make\s+(?:it\s+)?(?:bigger|larger))"
                + mag_tail,
                re.I,
            ),
        ),
        (
            "shrink",
            re.compile(
                r"([^\n，,。；;！!？?]{0,36}?)"
                r"(?:要|需要|请|帮我|帮)?(?:稍微|适当|略|明显|大幅|大幅度)?"
                r"(?:缩小|变小|小一点|小一些|小一下|修小|shrink|scale\s*down|make\s+(?:it\s+)?(?:smaller|tinier))"
                + mag_tail,
                re.I,
            ),
        ),
    )
    for direction, pat in patterns:
        for m in pat.finditer(u):
            obj = _clean_scale_object(m.group(1) or "")
            if obj and obj.lower() in {"it", "the", "this", "that"}:
                obj = ""
            ops.append(ScaleOp(object=obj, direction=direction, strength=_scale_strength(m.group(0))))

    if ops:
        seen: set[tuple[str, str]] = set()
        unique: list[ScaleOp] = []
        for op in ops:
            key = (op.object, op.direction)
            if key in seen:
                continue
            seen.add(key)
            unique.append(op)
        return unique

    has_en = _has_enlarge_cue(u)
    has_sh = _has_shrink_cue(u)
    if not has_en and not has_sh:
        return []
    strength = _scale_strength(u)
    if has_en and not has_sh:
        return [ScaleOp(direction="enlarge", strength=strength)]
    if has_sh and not has_en:
        return [ScaleOp(direction="shrink", strength=strength)]
    if re.search(r"比例|不协调|太大|太小|手", u):
        return [ScaleOp(object="the sellable product", direction="enlarge", strength=strength)]
    return [ScaleOp(direction="enlarge", strength=strength)]


def is_product_consistency_edit(user_prompt: str) -> bool:
    u = user_prompt or ""
    if not u.strip():
        return False
    lower = u.lower()
    has_issue = any(k in u or k in lower for k in _CONSISTENCY_ISSUE)
    if has_issue:
        return True
    if any(k in u or k in lower for k in _CONSISTENCY_ACTION) and re.search(
        r"结构|零件|螺丝|夹持|包装|sku|产品|商品", u, re.I
    ):
        return True
    return bool(
        re.search(
            r"(产品|商品|包装|sku|夹子|工具|手持|拿着|瓶子|牙膏|抓取).{0,16}(不一致|不对|不符|不像|错了)",
            u,
            re.I,
        )
    )


def _cue_hit(text: str, cues: tuple[str, ...]) -> bool:
    u = text or ""
    lower = u.lower()
    return any(c in u or c in lower for c in cues)


def _default_regions(mode: str) -> tuple[list[str], list[str]]:
    if mode == MODE_SCALE:
        return (
            ["scaled object(s)", "hand/product contact", "finger placement", "local occlusion", "local shadows"],
            ["background", "on-image marketing text", "unrelated props", "camera angle", "overall layout"],
        )
    if mode == MODE_PRODUCT_FIX:
        return (
            ["incorrect in-scene product/handheld item", "local contact shadows", "grip contact"],
            ["person pose", "background", "camera", "on-image marketing text", "overall layout"],
        )
    if mode == MODE_APPEARANCE:
        return (
            ["product surface color/material/finish"],
            ["silhouette", "structure", "background", "marketing text", "camera"],
        )
    if mode == MODE_SCENE:
        return (
            ["background", "environment lighting spill"],
            ["product identity", "product silhouette", "on-image marketing text placement"],
        )
    if mode in (MODE_COMPOSITION, MODE_REGEN):
        return (
            ["composition", "camera framing", "product placement", "supporting props"],
            ["SKU structure", "logo/label identity", "requested benefit message"],
        )
    return (
        ["regions named in the edit request"],
        ["everything the edit request does not mention"],
    )


def _outcome_for(mode: str, user_prompt: str, scale_ops: list[ScaleOp]) -> str:
    if mode == MODE_SCALE and scale_ops:
        bits = []
        for op in scale_ops:
            mag = scale_magnitude_phrase(op.direction, strength=op.strength)
            obj = op.object or "the named object"
            verb = "larger" if op.direction == "enlarge" else "smaller"
            bits.append(f"«{obj}» must appear clearly {verb} ({mag})")
        return "; ".join(bits)
    if mode == MODE_PRODUCT_FIX:
        return "In-scene product must match SKU reference geometry/colors; difference vs base canvas must be obvious"
    if mode == MODE_APPEARANCE:
        return "Requested appearance attribute on the product must change while structure stays locked"
    if mode == MODE_SCENE:
        return "Background/environment must match the requested scene; product identity unchanged"
    if mode == MODE_COMPOSITION:
        return "Composition/camera/placement must clearly differ from the base canvas while SKU identity stays"
    if mode == MODE_REGEN:
        return "New frame must look substantially different while preserving SKU identity and requested benefit"
    return f"Visibly apply: {(user_prompt or '')[:160]}"


def parse_edit_intent(user_prompt: str) -> EditIntent:
    """Parse natural-language retouch request into structured EditIntent."""
    user = (user_prompt or "").strip()
    scale_ops = parse_scale_ops(user) if is_scale_edit_request(user) else []

    if scale_ops:
        mode = MODE_SCALE
        intensity = INTENSITY_L3
        if any(op.strength == "strong" for op in scale_ops):
            intensity = INTENSITY_L3
        targets = [op.object for op in scale_ops if op.object] or ["object named in the edit"]
    elif is_product_consistency_edit(user):
        mode = MODE_PRODUCT_FIX
        intensity = INTENSITY_L3
        targets = ["incorrect in-scene product"]
    elif _cue_hit(user, _REGEN_CUES):
        mode = MODE_REGEN
        intensity = INTENSITY_L5
        targets = ["full frame within SKU identity"]
    elif _cue_hit(user, _SCENE_CUES):
        mode = MODE_SCENE
        intensity = INTENSITY_L4
        targets = ["background / environment"]
    elif _cue_hit(user, _COMPOSITION_CUES):
        mode = MODE_COMPOSITION
        intensity = INTENSITY_L4
        targets = ["composition / placement"]
    elif _cue_hit(user, _APPEARANCE_CUES):
        mode = MODE_APPEARANCE
        intensity = INTENSITY_L2
        targets = ["product appearance"]
    else:
        mode = MODE_POLISH
        intensity = INTENSITY_L2
        targets = ["regions named in the edit"]

    editable, preserve = _default_regions(mode)
    return EditIntent(
        mode=mode,
        intensity=intensity,
        user_prompt=user,
        scale_ops=scale_ops,
        edit_targets=targets,
        editable_regions=editable,
        preserve_regions=preserve,
        required_outcome=_outcome_for(mode, user, scale_ops),
    )


def boost_intent_for_retry(intent: EditIntent) -> EditIntent:
    """Same edit scope, stronger rebuild — do not expand preserve→editable without consent."""
    rank = _INTENSITY_RANK.get(intent.intensity, 2)
    cap = 5 if intent.mode in (MODE_REGEN, MODE_COMPOSITION, MODE_SCENE) else 4
    new_rank = min(cap, rank + 1)
    boosted_ops = list(intent.scale_ops)
    if intent.mode == MODE_SCALE:
        bumped: list[ScaleOp] = []
        for op in intent.scale_ops:
            order = ("subtle", "default", "strong")
            idx = order.index(op.strength) if op.strength in order else 1
            bumped.append(
                ScaleOp(object=op.object, direction=op.direction, strength=order[min(2, idx + 1)])
            )
        boosted_ops = bumped

    note = (
        f"RETRY {intent.retry_count + 1}: previous output was nearly identical to the base canvas. "
        "Increase visible change inside editable regions only; do not expand into preserve regions."
    )
    return replace(
        intent,
        intensity=_RANK_TO_INTENSITY.get(new_rank, intent.intensity),
        scale_ops=boosted_ops,
        retry_count=intent.retry_count + 1,
        boost_note=note,
        required_outcome=_outcome_for(intent.mode, intent.user_prompt, boosted_ops),
    )

def _ref_labels(ref_layout: str) -> tuple[str, str]:
    layout = (ref_layout or "sku_first").lower()
    if layout == "canvas_first":
        return "reference image 1 (listing frame / BASE CANVAS)", "reference image 2 (SKU packshot)"
    if layout == "canvas_only":
        return "the attached listing frame (BASE CANVAS)", "the SKU description in this prompt"
    return "reference image 2 (listing frame / BASE CANVAS)", "reference image 1 (SKU packshot)"


def _mode_title(mode: str) -> str:
    return {
        MODE_SCALE: "RELATIVE SCALE ADJUSTMENT",
        MODE_PRODUCT_FIX: "PRODUCT IDENTITY CORRECTION",
        MODE_APPEARANCE: "APPEARANCE ATTRIBUTE EDIT",
        MODE_SCENE: "SCENE / BACKGROUND REPLACE",
        MODE_COMPOSITION: "COMPOSITION RESHAPE",
        MODE_REGEN: "CONTENT REGENERATION",
        MODE_POLISH: "LOCAL POLISH",
    }.get(mode, "IMAGE EDIT")


def compile_retouch_prompt(
    intent: EditIntent,
    *,
    slot_index: int = 0,
    role: str = "",
    locale: str = "",
    identity_lock: str = "",
    ref_layout: str = "sku_first",
    image_family: str = "",
    runtime_mode: str = "standard",
) -> str:
    """Compile lean 8-module retouch prompt (no listing marketing path)."""
    frame, sku = _ref_labels(ref_layout)
    identity = scrub_identity_noise(identity_lock)
    if intent.mode == MODE_SCALE:
        identity = identity[:320] if identity else ""
    elif intent.mode == MODE_PRODUCT_FIX:
        identity = identity[:900] if identity else ""
    else:
        identity = identity[:500] if identity else ""

    parts: list[str] = []

    # 1) IMAGE EDIT TASK
    task = (
        f"IMAGE EDIT TASK — {_mode_title(intent.mode)} (intensity {intent.intensity}). "
        f"Retouch listing frame #{slot_index}"
    )
    if role:
        task += f" ({role})"
    task += ". Output ONE photorealistic full-frame image. No collage. No instructional text in the image."
    parts.append(task)

    if runtime_mode == "forced_attach":
        parts.append(
            "Both references are already attached. Generate the edited photograph now; "
            "never reply with text asking for uploads."
        )
    elif runtime_mode == "moderation_safe":
        parts.append(
            "Safe commercial listing photo, square format, no people, no hands, no faces, no nudity."
        )
    elif image_family == "gpt_image":
        parts.append("The images array already contains both references. Output the retouched image directly.")

    # 2) REFERENCE ROLES
    parts.append(
        f"REFERENCE ROLES: {sku} = authoritative SKU structure/colors/logo. "
        f"{frame} = BASE CANVAS to edit in place. "
        "Do not treat the SKU packshot as a new composition template."
    )

    # 3) EDIT TARGET
    targets = ", ".join(intent.edit_targets) if intent.edit_targets else "objects named in the user edit"
    parts.append(f"EDIT TARGET: {targets}.")
    parts.append(
        f"Primary edit request (apply visually; do NOT print as on-image text): {intent.user_prompt}"
    )

    # 4) REQUIRED CHANGE
    if intent.mode == MODE_SCALE and intent.scale_ops:
        steps = []
        for i, op in enumerate(intent.scale_ops, start=1):
            mag = scale_magnitude_phrase(op.direction, strength=op.strength)
            obj = op.object or "the object named in the primary edit"
            verb = "Enlarge" if op.direction == "enlarge" else "Shrink"
            steps.append(
                f"{i}) {verb} «{obj}» uniformly to {mag}. "
                "Do not stretch/deform parts — structure lock ≠ on-canvas size lock."
            )
        parts.append("REQUIRED CHANGE: " + " ".join(steps))
    elif intent.mode == MODE_PRODUCT_FIX:
        parts.append(
            f"REQUIRED CHANGE: Replace the wrong in-scene product with the exact SKU from {sku} "
            f"(model, shape, materials, logo, label, colors). Keep people/pose/layout from {frame}."
        )
    elif intent.mode == MODE_APPEARANCE:
        parts.append(
            "REQUIRED CHANGE: Change only the requested product appearance attribute "
            "(color/material/finish). Keep silhouette and structure identical."
        )
    elif intent.mode == MODE_SCENE:
        parts.append(
            "REQUIRED CHANGE: Replace background/environment as requested. "
            "Keep product identity and on-image marketing text placement."
        )
    elif intent.mode in (MODE_COMPOSITION, MODE_REGEN):
        parts.append(
            "REQUIRED CHANGE: Rebuild composition/camera/placement so the frame is clearly different, "
            "while preserving SKU identity and the intended benefit message."
        )
    else:
        parts.append(f"REQUIRED CHANGE: {intent.required_outcome}")

    if intent.boost_note:
        parts.append(intent.boost_note)

    # 5) EDITABLE REGION
    parts.append(
        "EDITABLE REGION (exempt from base-canvas preservation): "
        + ", ".join(intent.editable_regions)
        + "."
    )

    # 6) PRESERVE
    parts.append(
        "PRESERVE: "
        + ", ".join(intent.preserve_regions)
        + f" from {frame}."
    )
    if locale and runtime_mode != "moderation_safe":
        parts.append(
            f"ON-IMAGE TEXT: keep existing marketing copy language consistent with locale {locale}; "
            "do not rewrite headlines unless the edit request asks to change copy."
        )

    # 7) PRODUCT IDENTITY LOCK
    parts.append(
        f"PRODUCT IDENTITY LOCK: keep exact sellable SKU geometry, connections, colors, and materials from {sku}. "
        "Allowed: uniform on-canvas scale / appearance / placement changes requested above. "
        "Forbidden: redesigning parts, inventing new SKU variants."
    )
    if identity and runtime_mode != "moderation_safe":
        parts.append(f"SKU identity (when product is visible): {identity}")

    # 8) OUTPUT ACCEPTANCE
    parts.append(
        f"OUTPUT ACCEPTANCE: {intent.required_outcome}. "
        f"A nearly pixel-identical copy of {frame} is a FAILED edit. "
        f"Avoid: {RETOUCH_AVOID}."
    )

    if image_family == "banana" and intent.mode == MODE_PRODUCT_FIX:
        parts.append(
            f"Embed the SKU from {sku} into the lifestyle frame of {frame} — "
            "do not replace the whole scene with the packshot."
        )

    return " ".join(p for p in parts if p)


def mean_abs_diff(before: bytes, after: bytes, *, size: int = 64) -> float:
    """Downscaled grayscale mean absolute difference (0–255)."""
    try:
        a = Image.open(io.BytesIO(before)).convert("L").resize((size, size), Image.Resampling.BILINEAR)
        b = Image.open(io.BytesIO(after)).convert("L").resize((size, size), Image.Resampling.BILINEAR)
        diff = ImageChops.difference(a, b)
        return float(ImageStat.Stat(diff).mean[0])
    except Exception as exc:  # noqa: BLE001
        logger.warning("retouch mad failed: %s", exc)
        return 999.0


def edge_abs_diff(before: bytes, after: bytes, *, size: int = 96) -> float:
    """Edge-map MAD — more sensitive to silhouette/scale shifts."""
    try:
        def _edges(data: bytes) -> Image.Image:
            im = Image.open(io.BytesIO(data)).convert("L").resize((size, size), Image.Resampling.BILINEAR)
            return im.filter(ImageFilter.FIND_EDGES)

        diff = ImageChops.difference(_edges(before), _edges(after))
        return float(ImageStat.Stat(diff).mean[0])
    except Exception as exc:  # noqa: BLE001
        logger.warning("retouch edge mad failed: %s", exc)
        return 999.0


def no_change_threshold(intent: EditIntent) -> float:
    if intent.mode in (MODE_SCALE, MODE_PRODUCT_FIX, MODE_SCENE, MODE_COMPOSITION, MODE_REGEN):
        return STRICT_NO_CHANGE_MAD
    return DEFAULT_NO_CHANGE_MAD


@dataclass
class RetouchAcceptance:
    ok: bool
    mad: float
    edge_mad: float
    threshold: float
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "mad": round(self.mad, 3),
            "edge_mad": round(self.edge_mad, 3),
            "threshold": self.threshold,
            "reason": self.reason,
        }


def accept_retouch_result(
    before: bytes,
    after: bytes,
    intent: EditIntent,
) -> RetouchAcceptance:
    """Reject near-duplicates of the base canvas for edits that require visible change."""
    thr = no_change_threshold(intent)
    mad = mean_abs_diff(before, after)
    e_mad = edge_abs_diff(before, after)
    # Scale/product: also require some edge movement (silhouette/contact change).
    edge_floor = 3.0 if intent.mode in (MODE_SCALE, MODE_PRODUCT_FIX, MODE_COMPOSITION, MODE_REGEN) else 1.5
    if mad < thr and e_mad < edge_floor:
        return RetouchAcceptance(
            ok=False,
            mad=mad,
            edge_mad=e_mad,
            threshold=thr,
            reason=(
                f"output nearly identical to base canvas (mad={mad:.2f}<{thr}, "
                f"edge_mad={e_mad:.2f}<{edge_floor}); required: {intent.required_outcome}"
            ),
        )
    if mad < thr * 0.6:
        # Extremely close even if edges moved a little — still fail for strong modes.
        if intent.mode in (MODE_SCALE, MODE_PRODUCT_FIX, MODE_SCENE):
            return RetouchAcceptance(
                ok=False,
                mad=mad,
                edge_mad=e_mad,
                threshold=thr,
                reason=f"insufficient visible change (mad={mad:.2f}); required: {intent.required_outcome}",
            )
    return RetouchAcceptance(ok=True, mad=mad, edge_mad=e_mad, threshold=thr, reason="accepted")
