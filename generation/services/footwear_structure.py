"""鞋类不可变结构：鞋带/袢带条数等 → DNA + 穿着镜硬锁，降低模特上脚后的畸变。"""

from __future__ import annotations

import re
from typing import Any

_WEARING_FRAMES = frozenset({4, 6, 7, 9})

_STRAP_PATTERNS = [
    # 中文
    re.compile(r"(\d+)\s*条\s*(?:鞋带|袢带|带子|带)"),
    re.compile(r"(\d+)\s*根\s*(?:鞋带|带子)"),
    re.compile(r"(?:鞋带|袢带|带子)\s*(\d+)\s*条"),
    # 英文
    re.compile(r"(\d+)\s*(?:parallel\s+)?(?:straps?|bands?|belts?)\b", re.I),
    re.compile(r"\b(?:straps?|bands?)\s*[:=]?\s*(\d+)\b", re.I),
    re.compile(r"\b(?:with|has|featuring)\s+(\d+)\s+straps?\b", re.I),
    # 西语
    re.compile(r"(\d+)\s*(?:tiras?|correas?)\b", re.I),
]

_FOUR_WORD = re.compile(
    r"(?:four|cuatro|四)\s*(?:条|根)?\s*(?:\w+\s+){0,3}(?:straps?|bands?|belts?|tiras?|correas?|鞋带|袢带|带子|带)",
    re.I,
)
_THREE_WORD = re.compile(
    r"(?:three|tres|三)\s*(?:条|根)?\s*(?:\w+\s+){0,3}(?:straps?|bands?|belts?|tiras?|correas?|鞋带|袢带|带子|带)",
    re.I,
)
_TWO_WORD = re.compile(
    r"(?:two|dos|双|两)\s*(?:条|根)?\s*(?:\w+\s+){0,3}(?:straps?|bands?|belts?|tiras?|correas?|鞋带|袢带|带子|带)",
    re.I,
)
_ONE_WORD = re.compile(
    r"(?:single|one|una|一)\s*(?:条|根)?\s*(?:\w+\s+){0,3}(?:straps?|bands?|belts?|tiras?|correas?|鞋带|袢带|带子|带)",
    re.I,
)

_BUCKLE_PAT = re.compile(r"(\d+)\s*(?:buckles?|扣|搭扣|金属扣)", re.I)

WEARING_DISTORTION_NEGATIVE = (
    "wrong strap count, missing straps, extra straps, merged straps, fused straps, "
    "melted straps, reinvented strap layout, asymmetric strap count, "
    "warped shoe on foot, deformed upper, wrong buckle count, invented hardware, "
    "invented ankle strap, extra heel strap, gladiator conversion, fifth strap, "
    "sixth strap, random strap added around the ankle"
)


def strap_count_negative(n: int) -> str:
    """针对「多画一根」的定向负面（4→5 最常见是多了一根脚腕带）。"""
    extras = [n - 1, n + 1, n + 2]
    bits = [f"{k} straps when {n} required" for k in extras if k >= 1]
    bits.append(f"more than {n} straps")
    bits.append(f"fewer than {n} straps")
    if n <= 4:
        bits.extend(
            [
                "invented ankle strap not on the reference",
                "extra strap around the ankle",
                "heel strap that is not on the reference shoe",
                "gladiator-style extra straps",
            ]
        )
    return ", ".join(bits)


def reference_has_ankle_strap(analysis: dict, structure: dict, user_prompt: str = "") -> bool:
    blob = " ".join(
        [
            str(structure.get("strap_layout_en") or ""),
            str(analysis.get("product_structure_en") or ""),
            str(analysis.get("identity_lock_en") or ""),
            str(analysis.get("visual_identity") or ""),
            user_prompt[:400],
        ]
    ).lower()
    return bool(
        re.search(r"ankle\s*strap|heel\s*strap|绕踝|脚腕带|踝带|后跟带|gladiator", blob, re.I)
    )


def is_footwear_plan(plan: dict) -> bool:
    from generation.services.fashion_accessories import text_matches_fashion_accessories

    analysis = plan.get("product_analysis") or {}
    blob = " ".join(
        [
            str(analysis.get("category") or ""),
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("product_name_zh") or ""),
            str(plan.get("user_prompt") or "")[:400],
        ]
    )
    if not text_matches_fashion_accessories(blob):
        return False
    # 包类不算鞋类穿着结构
    if re.search(r"\b(bag|handbag|purse|tote|backpack|crossbody|钱包|箱包|手提包)\b", blob, re.I):
        if not re.search(r"shoe|sandal|heel|slipper|sneaker|boot|鞋|拖鞋|凉鞋|高跟", blob, re.I):
            return False
    return bool(
        re.search(
            r"shoe|sandal|heel|slipper|sneaker|boot|loafer|pump|footwear|鞋|拖鞋|凉鞋|高跟|运动鞋|靴",
            blob,
            re.I,
        )
    )


def _blob(analysis: dict, user_prompt: str = "") -> str:
    fs = analysis.get("footwear_structure") or {}
    fs_bits = []
    if isinstance(fs, dict):
        fs_bits = [str(v) for v in fs.values() if v is not None and str(v).strip()]
    return " ".join(
        [
            *fs_bits,
            str(analysis.get("product_structure_en") or ""),
            str(analysis.get("identity_lock_en") or ""),
            str(analysis.get("visual_identity") or ""),
            str(analysis.get("material_surface_en") or ""),
            (user_prompt or "")[:800],
        ]
    )


def _word_count_to_int(blob: str) -> int | None:
    if _FOUR_WORD.search(blob):
        return 4
    if _THREE_WORD.search(blob):
        return 3
    if _TWO_WORD.search(blob):
        return 2
    if _ONE_WORD.search(blob):
        return 1
    return None


def parse_strap_count(analysis: dict, user_prompt: str = "") -> int | None:
    """解析可见鞋带/袢带条数。优先识图结构化字段。"""
    fs = analysis.get("footwear_structure")
    if isinstance(fs, dict):
        for key in ("strap_count", "straps", "band_count"):
            raw = fs.get(key)
            if raw is None or raw == "":
                continue
            try:
                n = int(raw)
                if 1 <= n <= 12:
                    return n
            except (TypeError, ValueError):
                m = re.search(r"(\d+)", str(raw))
                if m:
                    n = int(m.group(1))
                    if 1 <= n <= 12:
                        return n

    blob = _blob(analysis, user_prompt)
    for pat in _STRAP_PATTERNS:
        m = pat.search(blob)
        if m:
            n = int(m.group(1))
            if 1 <= n <= 12:
                return n
    return _word_count_to_int(blob)


def parse_buckle_count(analysis: dict, user_prompt: str = "") -> int | None:
    fs = analysis.get("footwear_structure")
    if isinstance(fs, dict) and fs.get("buckle_count") is not None:
        try:
            n = int(fs["buckle_count"])
            if 0 <= n <= 12:
                return n
        except (TypeError, ValueError):
            pass
    m = _BUCKLE_PAT.search(_blob(analysis, user_prompt))
    if m:
        return int(m.group(1))
    return None


def build_footwear_structure(analysis: dict, user_prompt: str = "") -> dict[str, Any]:
    """归一化鞋类结构卡，写入 plan / DNA。"""
    analysis = dict(analysis or {})
    existing = analysis.get("footwear_structure") if isinstance(analysis.get("footwear_structure"), dict) else {}
    strap_n = parse_strap_count(analysis, user_prompt)
    buckle_n = parse_buckle_count(analysis, user_prompt)

    layout = str(
        existing.get("strap_layout_en")
        or existing.get("layout_en")
        or ""
    ).strip()
    if not layout and strap_n:
        layout = f"{strap_n} distinct straps/bands across the upper, clearly separated (not merged)"

    closure = str(existing.get("closure_type_en") or "").strip()
    heel = str(existing.get("heel_type_en") or "").strip()
    toe = str(existing.get("toe_shape_en") or "").strip()

    # 从结构文补一句
    structure = str(analysis.get("product_structure_en") or "").strip()
    if structure and not heel and re.search(r"stiletto|block heel|flat|楔|高跟|平跟", structure, re.I):
        heel = re.search(
            r"(stiletto|block heel|kitten heel|wedge|flat|platform)[^\.,;]{0,40}",
            structure,
            re.I,
        )
        heel = heel.group(0).strip() if heel else ""

    out = {
        "strap_count": strap_n,
        "buckle_count": buckle_n,
        "strap_layout_en": layout[:200],
        "closure_type_en": closure[:80],
        "heel_type_en": heel[:80],
        "toe_shape_en": toe[:80],
        "structure_summary_en": structure[:280],
    }
    return {k: v for k, v in out.items() if v not in (None, "")}


def footwear_immutable_points(structure: dict) -> list[str]:
    points: list[str] = []
    n = structure.get("strap_count")
    if n:
        points.append(
            f"FOOTWEAR STRAPS — Exactly {n} straps/bands on each shoe; never merge, drop or invent straps "
            f"(not {max(1, n - 1)}, not {n + 1})."
        )
        if structure.get("strap_layout_en"):
            points.append(f"Strap layout: {structure['strap_layout_en']}.")
    b = structure.get("buckle_count")
    if b is not None:
        points.append(f"Hardware/buckles: keep exactly {b} visible buckle(s)/closures as on reference.")
    if structure.get("heel_type_en"):
        points.append(f"Heel type stays: {structure['heel_type_en']}.")
    if structure.get("toe_shape_en"):
        points.append(f"Toe shape stays: {structure['toe_shape_en']}.")
    if structure.get("closure_type_en"):
        points.append(f"Closure type stays: {structure['closure_type_en']}.")
    return points


def build_wearing_structure_lock_en(
    structure: dict,
    *,
    frame_index: int,
    has_ankle_strap: bool = False,
) -> str:
    n = structure.get("strap_count")
    lines = [
        f"FOOTWEAR STRUCTURE LOCK (frame {frame_index}, worn/on-foot) — OVERRIDES SCENE AND FASHION STYLE: "
        "The shoe on the foot is a COPY of the reference packshot SKU, not a redesigned sandal."
    ]
    if n:
        wrong_hi = n + 1
        lines.append(
            f"STRAP COUNT IS NON-NEGOTIABLE: EXACTLY {n} straps/bands on each shoe "
            f"(say it: one, two, … {n} — STOP). "
            f"FORBIDDEN: {wrong_hi} straps, {n + 2} straps, or any extra band. "
            f"Do not fuse straps, do not melt straps into the upper, do not invent straps."
        )
        if not has_ankle_strap:
            lines.append(
                "NO ANKLE STRAP / NO HEEL STRAP — the reference has none. "
                "Do not wrap an extra strap around the ankle when the shoe is worn "
                "(that is the usual bug that turns 4 straps into 5)."
            )
        else:
            lines.append(
                "Ankle/heel strap may appear ONLY if it exists on the reference, and still counts inside "
                f"the total of exactly {n} straps."
            )
    if structure.get("strap_layout_en"):
        lines.append(f"Layout must match: {structure['strap_layout_en']}.")
    if structure.get("buckle_count") is not None:
        lines.append(
            f"Keep exactly {structure['buckle_count']} buckle(s)/hardware pieces matching the reference."
        )
    if structure.get("heel_type_en"):
        lines.append(f"Heel: {structure['heel_type_en']}.")
    lines.append(
        "POSE RULE FOR STRUCTURE — Keep the foot nearly still (standing or seated). "
        "Slight 3/4 side or gentle top-down so every strap is separately countable. "
        "FORBIDDEN for this shoe: extreme mid-stride toe-point, dancing kick, or steep foreshortening "
        "that invents or merges straps. The product structure matters more than a dramatic step."
    )
    return " ".join(lines)


def build_wearing_pose_override_en(structure: dict, *, frame_index: int) -> str:
    """覆盖易导致加脚腕带的迈步/动感构图。"""
    n = structure.get("strap_count") or "the reference"
    if frame_index == 6:
        return (
            f"WEARING POSE (structure-safe) — Lower-body or feet crop: foot resting in the shoe, "
            f"weight settled, ready-to-walk but NOT a flying mid-stride. "
            f"Show the full strap set ({n} straps) clearly. "
            f"FORBIDDEN: high kick, blurred motion step, toe pointed straight at camera."
        )
    if frame_index == 7:
        return (
            f"WEARING POSE (structure-safe) — Candid seated or standing with feet planted; "
            f"shoes fully readable in the lower third with exactly {n} straps each. "
            f"FORBIDDEN: action stride that redesigns the sandal."
        )
    return (
        f"WEARING POSE (structure-safe) — Calm on-foot presentation; keep exactly {n} straps visible and faithful."
    )


def fidelity_structure_hint(structure: dict) -> str:
    """塞进质检 prompt，强制部件数一票否决。"""
    if not structure:
        return ""
    bits = []
    if structure.get("strap_count"):
        bits.append(
            f"MUST have exactly {structure['strap_count']} straps/bands per shoe; "
            "any other count is CRITICAL failure (type=part_count)."
        )
    if structure.get("buckle_count") is not None:
        bits.append(f"Buckle/hardware count must be {structure['buckle_count']}.")
    if structure.get("strap_layout_en"):
        bits.append(f"Strap layout: {structure['strap_layout_en']}.")
    return "FOOTWEAR STRUCTURE QA: " + " ".join(bits) if bits else ""


def shot_is_wearing_frame(shot: dict, plan: dict) -> bool:
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    if idx in _WEARING_FRAMES:
        mode = (shot.get("human_cast_mode") or "").strip().lower()
        if mode in ("full", "face", "hands", "hair") or shot.get("human_cast_mandatory"):
            return True
        # 即使 human none，图 6/7 卖点任务常是穿着
        task = shot.get("marketing_task") or {}
        person = str(task.get("person_en") or "")
        visual = str(task.get("visual_en") or "")
        if re.search(r"foot|feet|wear|worn|ankle|calf|stride|shoe on", f"{person} {visual}", re.I):
            return True
    return False


def apply_footwear_structure_locks(plan: dict) -> dict:
    """写入结构卡，并给穿着镜加硬锁。"""
    if not isinstance(plan, dict) or not is_footwear_plan(plan):
        return plan

    analysis = dict(plan.get("product_analysis") or {})
    user = (plan.get("user_prompt") or "")[:1500]
    structure = build_footwear_structure(analysis, user)
    if not structure:
        return plan

    analysis["footwear_structure"] = structure
    plan["product_analysis"] = analysis
    plan["footwear_structure"] = structure

    # 同步进 DNA immutable
    dna = plan.get("product_dna")
    if isinstance(dna, dict):
        immut = list(dna.get("immutable_structure") or [])
        for p in footwear_immutable_points(structure):
            if p not in immut:
                immut.insert(0, p)
        dna["immutable_structure"] = immut[:14]
        dna["footwear_structure"] = structure
        from generation.services.product_consistency import render_dna_fingerprint

        dna["fingerprint_en"] = render_dna_fingerprint(dna)
        plan["product_dna"] = dna
        plan["product_dna_fingerprint_en"] = dna["fingerprint_en"]

    preview_bits = []
    if structure.get("strap_count"):
        preview_bits.append(f"鞋带/袢带 {structure['strap_count']} 条")
    if structure.get("buckle_count") is not None:
        preview_bits.append(f"扣件 {structure['buckle_count']}")
    if preview_bits:
        plan["footwear_structure_preview_zh"] = "**【鞋类结构锁】** " + "、".join(preview_bits) + "（穿着镜强制一致）"

    has_ankle = reference_has_ankle_strap(analysis, structure, user)
    structure["has_ankle_strap"] = has_ankle
    plan["footwear_structure"] = structure

    for shot in plan.get("shots") or []:
        if not isinstance(shot, dict):
            continue
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        # 图 6/7 强制上锁；其它穿着镜同样处理
        if idx not in (6, 7) and not shot_is_wearing_frame(shot, plan):
            continue
        if idx not in _WEARING_FRAMES and idx not in (6, 7):
            continue

        lock = build_wearing_structure_lock_en(
            structure, frame_index=idx, has_ankle_strap=has_ankle
        )
        shot["footwear_structure_lock_en"] = lock
        shot["footwear_strap_qa"] = bool(structure.get("strap_count"))

        if structure.get("strap_count") and idx in (6, 7):
            pose_override = build_wearing_pose_override_en(structure, frame_index=idx)
            shot["fashion_model_pose_lock_en"] = pose_override
            # 覆盖营销任务里易致畸变的迈步描写
            task = shot.get("marketing_task")
            if isinstance(task, dict):
                n = structure["strap_count"]
                task["visual_en"] = (
                    f"foot resting in the shoe, calm 3/4 view, every strap separately countable — "
                    f"EXACTLY {n} straps matching the reference packshot; no invented ankle strap"
                )
                if not has_ankle:
                    task["visual_en"] += "; no strap wrapped around the ankle"
                person = (task.get("person_en") or "").strip()
                # 弱化 mid-stride / walking 动作词
                person = re.sub(
                    r"mid-stride|walking|stride|kicking|running",
                    "standing/seated",
                    person,
                    flags=re.I,
                )
                if f"{n} strap" not in person.lower():
                    person = (
                        f"{person}; shoes on feet with exactly {n} straps identical to reference"
                    ).strip("; ")
                task["person_en"] = person
                shot["marketing_task"] = task
                # 整段重建任务单锁，避免旧「迈步」文案残留
                try:
                    from generation.services.selling_point_engine import _task_block_en

                    roster = {
                        int(s.get("index") or 0): s.get("marketing_task")
                        for s in (plan.get("shots") or [])
                        if isinstance(s, dict) and isinstance(s.get("marketing_task"), dict)
                    }
                    usage = (shot.get("usage_product_integrity_lock_en") or "").strip()
                    body = _task_block_en(task, plan, shot, roster)
                    shot["marketing_task_lock_en"] = (
                        f"{usage} {lock} {body}".strip() if usage else f"{lock} {body}"
                    )
                except Exception:  # noqa: BLE001
                    usage = (shot.get("usage_product_integrity_lock_en") or "").strip()
                    shot["marketing_task_lock_en"] = (
                        f"{usage} {lock} {shot.get('marketing_task_lock_en') or ''}".strip()
                    )

        neg = (shot.get("negative_extra") or "").strip()
        extra_neg = WEARING_DISTORTION_NEGATIVE
        if structure.get("strap_count"):
            extra_neg = f"{extra_neg}, {strap_count_negative(int(structure['strap_count']))}"
        if "wrong strap count" not in neg.lower():
            shot["negative_extra"] = f"{neg}, {extra_neg}".strip(", ")
        elif structure.get("strap_count") and "five straps when four" not in neg.lower():
            shot["negative_extra"] = f"{neg}, {strap_count_negative(int(structure['strap_count']))}".strip(", ")

        # 强制挂参考图：穿着态必须以原鞋为结构真相
        shot["reference_mode"] = "identity"
        shot.setdefault("reference_attachment_indices", [0])
        shot.setdefault("reference_modes", ["identity"])
        shot["reference_purpose_hint_en"] = (
            "Attached reference = strap-count and structure truth. "
            "Copy the exact number and layout of straps onto the foot; do not redesign the sandal."
        )

    return plan


def shot_needs_footwear_strap_qa(shot: dict, plan: dict, *, has_reference: bool) -> bool:
    """图 6/7 等穿着镜：有鞋带条数时自动做条数质检（不依赖总质检开关）。"""
    if not has_reference:
        return False
    if not shot.get("footwear_strap_qa"):
        return False
    fw = plan.get("footwear_structure") or {}
    if not isinstance(fw, dict) or not fw.get("strap_count"):
        return False
    try:
        idx = int(shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    return idx in (6, 7) or shot_is_wearing_frame(shot, plan)
