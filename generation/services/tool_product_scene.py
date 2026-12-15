"""手持工具：工人在工件上使用。适用于全部套图模板。护理类不走这里。"""

from __future__ import annotations

import re

TOOL_WELD_KW = re.compile(
    r"电焊|点焊|焊笔|焊机|电烙铁|烙铁|焊接|"
    r"spot\s*weld|welding|welder|solder(?:ing)?|"
    r"soldador|soldadura|solda|máquina\s+de\s+solda|maquina\s+de\s+solda",
    re.I,
)
TOOL_HAMMER_KW = re.compile(
    r"锤子|榔头|羊角锤|nail\s*hammer|\bhammer\b|martillo|martelo",
    re.I,
)
TOOL_DRILL_KW = re.compile(
    r"电钻|手钻|power\s*drill|cordless\s*drill|\bdrill\b|taladro|furadeira",
    re.I,
)
TOOL_DRIVER_KW = re.compile(
    r"螺丝刀|螺丝批|起子|screwdriver|destornillador|chave\s+de\s+fenda",
    re.I,
)
TOOL_WRENCH_KW = re.compile(
    r"扳手|wrench|spanner|llave\s+inglesa|chave\s+inglesa",
    re.I,
)
TOOL_GENERIC_KW = re.compile(
    r"手持工具|电动工具|五金工具|power\s*tool|hand\s*tool|ferramenta\s+elétrica|herramienta\s+eléctrica",
    re.I,
)

_CARE_LOCK_KW = re.compile(
    r"除臭|止汗|deodorant|desodorante|精华|面霜|护肤|洗发|护发|"
    r"serum|face\s*cream|shampoo|conditioner|"
    r"筋膜环|筋膜枪|震脂|按摩枪|fascia\s*ring|massage\s*gun|用在身上",
    re.I,
)

_KIND_ORDER = ("weld", "hammer", "drill", "driver", "wrench", "generic")
_KIND_PATTERNS = {
    "weld": TOOL_WELD_KW,
    "hammer": TOOL_HAMMER_KW,
    "drill": TOOL_DRILL_KW,
    "driver": TOOL_DRIVER_KW,
    "wrench": TOOL_WRENCH_KW,
    "generic": TOOL_GENERIC_KW,
}

_SCENES = {
    "weld": {
        "name": "handheld spot welder",
        "workpiece": "two pieces being joined",
        "action": "joins the pieces",
        "contact": "The bare welding tip touches the joint.",
        "before": "the two pieces are still separate",
        "after": "the same pieces are joined by a weld spot",
        "es": ["Soldadura de punto", "Punta de soldar", "Unión soldada", "Chispa de soldadura", "Control en la mano", "Taller de soldadura", "Listo para soldar"],
        "pt": ["Solda de ponto", "Ponta de solda", "União soldada", "Faísca de solda", "Controle na mão", "Oficina de solda", "Pronto para soldar"],
        "en": ["Spot weld", "Welding tip", "Joined pieces", "Weld spark", "Control in hand", "Weld shop", "Ready to weld"],
    },
    "hammer": {
        "name": "hammer",
        "workpiece": "a nail in wood",
        "action": "drives the nail",
        "contact": "The hammer head meets the nail.",
        "before": "the nail still stands out of the wood",
        "after": "the same nail is driven flush",
        "es": ["Clavo firme", "Golpe preciso", "Madera lista", "Control del martillo", "Trabajo de obra", "Listo para clavar", "Acabado recto"],
        "pt": ["Prego firme", "Golpe preciso", "Madeira pronta", "Controle do martelo", "Trabalho na obra", "Pronto para pregar", "Acabamento reto"],
        "en": ["Firm nail", "Precise strike", "Wood ready", "Hammer control", "Job-site work", "Ready to drive", "Flush finish"],
    },
    "drill": {
        "name": "power drill",
        "workpiece": "a screw in a board",
        "action": "drives the screw",
        "contact": "The bit stays on the screw.",
        "before": "the screw is only started",
        "after": "the same screw is driven home",
        "es": ["Tornillo firme", "Broca precisa", "Tabla lista", "Control del taladro", "Trabajo de taller", "Listo para taladrar", "Acabado limpio"],
        "pt": ["Parafuso firme", "Broca precisa", "Tábua pronta", "Controle da furadeira", "Trabalho de oficina", "Pronto para furar", "Acabamento limpo"],
        "en": ["Firm screw", "Precise bit", "Board ready", "Drill control", "Workshop job", "Ready to drill", "Clean finish"],
    },
    "driver": {
        "name": "screwdriver",
        "workpiece": "a screw",
        "action": "turns the screw",
        "contact": "The tip stays in the screw head.",
        "before": "the screw is loose",
        "after": "the same screw is seated",
        "es": ["Tornillo firme", "Punta precisa", "Agarre seguro", "Control en la mano", "Trabajo de taller", "Listo para atornillar", "Acabado limpio"],
        "pt": ["Parafuso firme", "Ponta precisa", "Encaixe firme", "Controle na mão", "Trabalho de oficina", "Pronto para parafusar", "Acabamento limpo"],
        "en": ["Firm screw", "Precise tip", "Sure fit", "Control in hand", "Workshop job", "Ready to drive", "Clean finish"],
    },
    "wrench": {
        "name": "wrench",
        "workpiece": "a bolt",
        "action": "turns the bolt",
        "contact": "The jaw grips the bolt.",
        "before": "the bolt is loose",
        "after": "the same bolt is tightened",
        "es": ["Tornillo apretado", "Agarre preciso", "Trabajo firme", "Control de la llave", "Trabajo de taller", "Listo para apretar", "Acabado seguro"],
        "pt": ["Parafuso apertado", "Encaixe preciso", "Trabalho firme", "Controle da chave", "Trabalho de oficina", "Pronto para apertar", "Acabamento seguro"],
        "en": ["Tight bolt", "Precise grip", "Firm job", "Wrench control", "Workshop job", "Ready to tighten", "Secure finish"],
    },
    "generic": {
        "name": "handheld tool",
        "workpiece": "the workpiece",
        "action": "works the piece",
        "contact": "The tool stays on the workpiece.",
        "before": "the workpiece is unfinished",
        "after": "the same workpiece is finished",
        "es": ["Trabajo firme", "Control en la mano", "Pieza lista", "Uso de taller", "Acabado limpio", "Listo para trabajar", "Herramienta precisa"],
        "pt": ["Trabalho firme", "Controle na mão", "Peça pronta", "Uso de oficina", "Acabamento limpo", "Pronto para trabalhar", "Ferramenta precisa"],
        "en": ["Firm work", "Control in hand", "Piece ready", "Workshop use", "Clean finish", "Ready to work", "Precise tool"],
    },
}


def _blob(analysis: dict, user_prompt: str = "") -> str:
    parts = [
        user_prompt or "",
        str((analysis or {}).get("upload_name_hint") or ""),
        str((analysis or {}).get("label_text_exact") or ""),
        str((analysis or {}).get("product_name_zh") or ""),
        str((analysis or {}).get("product_name_en") or ""),
        str((analysis or {}).get("product_name_es") or ""),
        str((analysis or {}).get("category") or ""),
        str((analysis or {}).get("primary_function") or "")[:400],
        str((analysis or {}).get("package_ocr_text") or "")[:400],
    ]
    return " ".join(parts)


def detect_tool_kind(analysis: dict | None, user_prompt: str = "") -> str | None:
    """输入框里的工具名优先。护理词在输入框里时，不从图片把商品改成工具。"""
    analysis = analysis or {}
    user = user_prompt or ""
    for kind in _KIND_ORDER:
        if _KIND_PATTERNS[kind].search(user):
            return kind
    if _CARE_LOCK_KW.search(user):
        return None
    evidence = _blob(analysis, "")
    for kind in _KIND_ORDER:
        if _KIND_PATTERNS[kind].search(evidence):
            return kind
    return None


def is_handheld_tool(analysis: dict | None, user_prompt: str = "") -> bool:
    return detect_tool_kind(analysis, user_prompt) is not None


def _workpiece(kind: str, text: str) -> str:
    low = text.lower()
    if kind == "weld":
        if re.search(r"镍|nickel", text, re.I):
            return "a nickel strip on a battery"
        if re.search(r"钢|steel", text, re.I):
            return "a steel sheet"
        if re.search(r"铁片|iron\s*sheet", text, re.I):
            return "an iron sheet"
        return _SCENES["weld"]["workpiece"]
    if kind == "hammer" and re.search(r"钉|nail|prego|clavo", low):
        return "a nail in wood"
    return _SCENES[kind]["workpiece"]


def tool_scene(analysis: dict | None, user_prompt: str = "") -> dict | None:
    kind = detect_tool_kind(analysis, user_prompt)
    if not kind:
        return None
    scene = dict(_SCENES[kind])
    scene["kind"] = kind
    scene["workpiece"] = _workpiece(kind, _blob(analysis, user_prompt))
    return scene


def _has_tip_cover(analysis: dict | None, user_prompt: str = "") -> bool:
    return bool(
        re.search(
            r"保护壳|保护套|笔帽|头部保护|tip\s*cap|protective\s*cap|pen\s*cap",
            _blob(analysis, user_prompt),
            re.I,
        )
    )


def tool_identity_lock_en(analysis: dict | None = None, user_prompt: str = "") -> str:
    scene = tool_scene(analysis, user_prompt) or {}
    bare = ""
    if scene.get("kind") == "weld":
        bare = (
            " In working photos the welding tip is bare and joins the pieces. "
            "A cover over the tip in a reference photo stays off the tip."
        )
    return (
        "REFERENCE TOOL — One unit. The body copies the main product photo: "
        "silhouette, screen, buttons, grip, color blocks, and the printed mark. "
        "Spec sheets and accessory photos do not change that body. "
        "Its colors are only the colors on that one unit."
        f"{bare} "
        "The tool body stays that unit."
    )


def tool_core_function_en(analysis: dict | None, user_prompt: str = "") -> str:
    scene = tool_scene(analysis, user_prompt)
    if not scene:
        return ""
    duty = scene["contact"]
    if scene["kind"] == "weld":
        duty = (
            "This tool is a handheld spot welder. It joins pieces with a weld spot. "
            + scene["contact"]
        )
    return (
        f"{tool_identity_lock_en(analysis, user_prompt)} "
        f"CORE FUNCTION — {duty} "
        "Most frames show this tool alone. A worker appears only in the in-use frames. "
        "Marketing words are only this frame's selling line."
    )


def tool_frame4_card(analysis: dict | None, user_prompt: str = "") -> str:
    scene = tool_scene(analysis, user_prompt)
    if not scene:
        return ""
    return (
        f"{tool_identity_lock_en(analysis, user_prompt)} "
        "ONE photo of that same reference tool. "
        f"COMPARISON SUBJECT: {scene['workpiece']}. "
        f"LEFT: {scene['before']}. "
        f"RIGHT: {scene['after']}. "
        "The tool lies whole beside the workpiece. No person and no hands. "
        "UNCHANGED: the tool shape from the reference. "
        "One short benefit caption is allowed. No antes/después comparison labels."
    )


def _copy_lang(plan: dict) -> str:
    loc = str((plan or {}).get("locale") or "").lower()
    if loc.startswith("pt"):
        return "pt"
    if loc.startswith("en"):
        return "en"
    return "es"


def tool_headline(plan: dict, index: int) -> str:
    scene = tool_scene(plan.get("product_analysis") or {}, plan.get("user_prompt") or plan.get("subject_lock") or "")
    if not scene:
        return ""
    bank = scene[_copy_lang(plan)]
    if index <= 0:
        index = 1
    return bank[(index - 1) % len(bank)]


def tool_intro(plan: dict, headline: str) -> str:
    scene = tool_scene(plan.get("product_analysis") or {}, plan.get("user_prompt") or plan.get("subject_lock") or "")
    if not scene:
        return ""
    lang = _copy_lang(plan)
    if scene.get("kind") == "weld":
        if lang == "pt":
            return f"{headline}. O trabalhador solda a peça com a ponta descoberta."
        if lang == "en":
            return f"{headline}. The worker joins the pieces with the bare welding tip."
        return f"{headline}. El trabajador suelda la pieza con la punta descubierta."
    if lang == "pt":
        return f"{headline}. O trabalhador usa a ferramenta na peça."
    if lang == "en":
        return f"{headline}. The worker uses the tool on the workpiece."
    return f"{headline}. El trabajador usa la herramienta en la pieza."


def apply_tool_scene_locks(plan: dict) -> dict:
    """开跑前最后写入。全部套图模板的工具类都是工人加工件。"""
    from generation.services.listing_bundle import is_listing_ecommerce_plan

    if not is_listing_ecommerce_plan(plan):
        return plan
    analysis = dict(plan.get("product_analysis") or {})
    profile = analysis.get("product_function_profile") or {}
    if profile.get("grade") == "C":
        return plan
    if profile.get("lock_zone") and profile.get("zone") not in ("handheld_tool", ""):
        return plan
    user = (plan.get("user_prompt") or plan.get("subject_lock") or "")[:800]
    scene = tool_scene(analysis, user)
    if not scene:
        return plan

    from generation.services.product_usage_semantics import normalize_product_usage_analysis

    analysis = normalize_product_usage_analysis(analysis, user)
    analysis["tool_kind"] = scene["kind"]
    analysis["application_zone"] = "handheld_tool"
    plan["product_analysis"] = analysis
    from generation.services.product_function_profile import effect_frames_clause

    plan["listing_core_function_en"] = tool_core_function_en(analysis, user) + effect_frames_clause(analysis)
    plan["identity_lock"] = f"{tool_identity_lock_en(analysis, user)} {(plan.get('identity_lock') or '')}".strip()
    plan["sku_strict_guard_en"] = tool_identity_lock_en(analysis, user)
    if scene["kind"] == "weld":
        analysis["primary_function"] = "Handheld spot welder. It joins pieces with a bare welding tip."
        analysis["category"] = "spot welder"
        analysis["product_name_en"] = "handheld spot welder"
        for key in ("spanish_headlines", "portuguese_headlines", "english_headlines", "key_selling_points_es"):
            if re.search(r"detector|detec|金属探测", str(analysis.get(key) or ""), re.I):
                analysis[key] = []
        label = str(analysis.get("label_text_exact") or "")
        if re.search(r"detector|detec", label, re.I):
            analysis["label_text_exact"] = ""
        plan["product_analysis"] = analysis
    from generation.services.product_sku_guard import WRONG_PRODUCT_NEGATIVE

    plan["negative_prompt"] = (
        (plan.get("negative_prompt") or "").replace(WRONG_PRODUCT_NEGATIVE, "")
    ).strip(" ,")
    explicit_colors = re.search(
        r"多色|几种颜色|多个颜色|配色|colorways|multiple\s+colors",
        user,
        re.I,
    )
    if not explicit_colors:
        plan["single_sku_listing"] = True
        plan["variant_count"] = 1
        plan["multi_variant_listing"] = False
        plan.pop("variant_family_lock_en", None)
        plan.pop("variants_catalog_en", None)
        analysis["product_variants"] = []
        plan["product_analysis"] = analysis
    plan["listing_product_pose_diversity_en"] = ""
    plan["listing_angle_diversity_lock_en"] = ""
    plan["camera_roster"] = {}
    plan["listing_product_pose_roster"] = {}
    worker = (
        "IN-USE FRAME — An adult male worker in work clothes at a workshop or job site. "
        f"He uses that same reference tool on {scene['workpiece']}. {scene['contact']} "
        "His hand holds the grip only. The tool body keeps the reference outline."
    )
    alone = (
        f"{tool_identity_lock_en(analysis, user)} "
        "PRODUCT ONLY — This frame shows the tool alone. No person, no hands, and no fingers. "
        "The whole tool is visible and matches the reference outline."
    )
    plan["listing_human_mandate_en"] = (
        "TOOL LISTING — Only the in-use frames show a worker. "
        "Every other frame is the tool alone, with no person and no hands."
    )
    tpl = (plan.get("plan_template") or "").strip()
    catalog_index = 1 if tpl == "amazon_listing_7" else 2
    for shot in plan.get("shots") or []:
        try:
            idx = int(shot.get("index") or 0)
        except (TypeError, ValueError):
            continue
        role = (shot.get("role") or "").strip()
        shot["product_usage_zone_en"] = scene["name"]
        shot["hero_sku_mandatory_en"] = tool_identity_lock_en(analysis, user)
        shot["keep_reference_geometry"] = True
        geom = "Camera distance may change. The tool body, parts, and colors stay the one reference unit."
        shot["orientation_lock"] = geom
        shot["product_pose_lock_en"] = geom
        if not explicit_colors:
            for key in (
                "variant_label",
                "variant_index",
                "featured_variant_index",
                "variant_identity_extra",
                "variant_style_en",
                "variant_in_frame_position",
                "multi_variant_catalog_en",
                "use_all_reference_images",
            ):
                shot.pop(key, None)
        extra_neg = (shot.get("negative_extra") or "").replace(WRONG_PRODUCT_NEGATIVE, "")
        shot["negative_extra"] = extra_neg.strip(" ,")
        if idx == catalog_index or role == "white_bg_catalog":
            shot["human_cast_mode"] = "none"
            shot["human_cast_mandatory"] = False
            shot.pop("human_cast_mandatory_en", None)
            shot["headline_es"] = ""
            shot["subhead_es"] = ""
            shot["tk_frame_role_preamble_en"] = "White catalog. One unit of the reference tool. No person."
            shot["tk_frame_role_supremacy_en"] = shot["tk_frame_role_preamble_en"]
            shot["prompt_en"] = (
                "Pure white catalog. One unit of the reference tool, upright. "
                "Same body and colors as the reference photo."
            )
            shot["orientation_lock"] = "One upright unit. Body geometry matches the reference."
            shot["product_pose_lock_en"] = shot["orientation_lock"]
            continue
        if idx == 4 or role == "usp_primary":
            card = tool_frame4_card(analysis, user)
            shot["human_cast_mode"] = "none"
            shot["human_cast_mandatory"] = False
            shot.pop("human_cast_mandatory_en", None)
            shot["frame4_model_lock_en"] = alone
            shot["frame4_scene_lock_en"] = card
            shot["frame4_subject_lock_en"] = card
            shot["product_usage_frame_lock_en"] = card
            shot["prompt_en"] = card
            shot["tk_frame_role_preamble_en"] = alone
            shot["tk_frame_role_supremacy_en"] = alone
            continue
        headline = tool_headline(plan, idx)
        if headline:
            shot["headline_es"] = headline
            shot["subhead_es"] = tool_intro(plan, headline)
            shot["assigned_primary_message_es"] = headline
            shot["prompt_es"] = headline
        in_use = idx == 6 or role == "ease_objection"
        if tpl != "amazon_listing_7" and idx == 7:
            in_use = True
        if in_use:
            text = f"{tool_identity_lock_en(analysis, user)} {worker}"
            shot["human_cast_mode"] = "full"
            shot["human_cast_mandatory"] = True
            shot["human_cast_mandatory_en"] = text
        else:
            text = alone
            if idx == 8 and scene["kind"] == "weld" and _has_tip_cover(analysis, user):
                text = f"{text} The separate tip cover rests beside the welder."
            shot["human_cast_mode"] = "none"
            shot["human_cast_mandatory"] = False
            shot.pop("human_cast_mandatory_en", None)
        shot["product_usage_frame_lock_en"] = text
        shot["tk_frame_role_preamble_en"] = text
        shot["tk_frame_role_supremacy_en"] = text
        shot["prompt_en"] = text
        shot.pop("frame6_benefit_lock_en", None)
        shot.pop("human_cast_encourage_en", None)
    return plan
