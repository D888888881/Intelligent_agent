"""Product Intelligence：品类卖点库 → 证据分级 → 按图职能分发 → 每图营销任务单。

链路：产品特征 → 功能 → 用户利益 → 购买动机；先有卖点，再决定每张图画什么。
覆盖：拖鞋/凉拖、运动鞋/休闲鞋、包袋有专库；其余品类走 generic 通用库（TK 九图）。
证据等级：
  visible    实物看得见的结构（可上图文案）
  inferred   由结构合理推断（可上图，预览标「推断」）
  confirmed  用户/包装明确写了（最高可信）
  supported  识图卖点里出现（预览标「待确认」，可上图）
  excluded   需要证据却没有 → 不采用（预览列出，提示补充）
"""

from __future__ import annotations

import re
from typing import Any

ENGINE_VERSION = "spe-v1"

EV_RANK = {"visible": 3, "confirmed": 3, "inferred": 2, "supported": 2}
EV_LABEL_ZH = {
    "visible": "实物可见",
    "confirmed": "你已写明",
    "inferred": "结构推断",
    "supported": "识图提到·待确认",
}

# ───────────────────────── 品类检测 ─────────────────────────

_SLIPPER_RE = re.compile(
    r"拖鞋|凉拖|人字拖|slipper|chancla|pantufla|flip[\s-]?flop|\bslides?\b|sandal|sandalia|house\s*shoe|mule",
    re.I,
)
_SHOE_RE = re.compile(
    r"运动鞋|跑鞋|板鞋|帆布鞋|休闲鞋|皮鞋|球鞋|sneaker|tenis|zapatill|trainer|running\s*shoe|\bshoes?\b|zapato|footwear|boot|靴|鞋",
    re.I,
)
_BAG_RE = re.compile(
    r"包包|手提包|单肩包|斜挎包|双肩包|背包|钱包|托特|手拿包|箱包|handbag|purse|\btote\b|crossbody|backpack|"
    r"bolso|mochila|shoulder\s*bag|\bbag\b",
    re.I,
)
_BAG_EXCLUDE_RE = re.compile(r"sealer|clamp|封口|真空|垃圾袋|trash\s*bag|包装", re.I)

CATEGORY_LABEL_ZH = {
    "slippers": ("鞋靴", "拖鞋 / 凉拖"),
    "shoes": ("鞋靴", "运动休闲鞋"),
    "bags": ("箱包", "包袋"),
    "generic": ("商品", "通用商品"),
}
CATEGORY_LABEL_EN = {
    "slippers": "women's house slippers / slides",
    "shoes": "casual or athletic shoes",
    "bags": "handbag / bag",
    "generic": "consumer product",
}


def _text(val: Any) -> str:
    if isinstance(val, list):
        return " ".join(str(x) for x in val)
    return str(val or "")


def _strong_blob(analysis: dict, user_prompt: str) -> str:
    return " ".join(
        [
            user_prompt or "",
            _text(analysis.get("label_text_exact")),
            _text(analysis.get("package_ocr_text")),
            _text(analysis.get("product_name_en")),
            _text(analysis.get("product_name_es")),
            _text(analysis.get("product_name_zh")),
            _text(analysis.get("upload_name_hint")),
        ]
    )


def _medium_blob(analysis: dict) -> str:
    return " ".join(
        [
            _text(analysis.get("key_selling_points")),
            _text(analysis.get("primary_function")),
            _text(analysis.get("material_texture_en")),
            _text(analysis.get("texture_description")),
            _text(analysis.get("visual_identity")),
            _text(analysis.get("identity_lock_en")),
            _text(analysis.get("product_structure_en")),
            _text(analysis.get("category")),
        ]
    )


def detect_selling_point_category(analysis: dict, user_prompt: str = "") -> str:
    """鞋包走专库；其余一律 generic，保证营销任务引擎覆盖全品类。"""
    strong = _strong_blob(analysis, user_prompt)
    medium = _medium_blob(analysis)
    blob = f"{strong} {medium}"
    if _SLIPPER_RE.search(blob):
        return "slippers"
    if _BAG_RE.search(blob) and not _BAG_EXCLUDE_RE.search(blob):
        return "bags"
    if _SHOE_RE.search(blob):
        return "shoes"
    return "generic"


# ───────────────────────── 卖点库 ─────────────────────────


def _P(**kw: Any) -> dict[str, Any]:
    base = {
        "kind": "style",
        "evidence": "visible",  # visible | inferred | claim
        "strength": 2,
        "frames": [],
        "confirm_re": "",
        "condition_re": "",
        "person_en": "",
        "pain_zh": "",
        "bullets_es": [],
        "sub_es": "",
    }
    base.update(kw)
    return base


_SLIPPER_POINTS = [
    _P(
        id="upper_style", kind="style", strength=3, frames=[1, 7],
        name_zh="鞋面款式与带型",
        feature_zh="鞋面带型/开口形态（看得见的造型）",
        function_zh="决定脚背的覆盖方式与整体外观",
        benefit_zh="一眼看懂款式，方便判断是否合自己的穿搭",
        motive_zh="想要一双好看、不随便的居家拖鞋",
        pain_zh="居家拖鞋常常样子随便，不想被人看见",
        hl_es="Un diseño que se nota", hl_en="a clean design that stands out",
        sub_es="Líneas limpias para estar en casa con estilo",
        bullets_es=["Diseño limpio", "Look actual", "Fácil de combinar"],
        visual_en="three-quarter view of the pair so the strap/upper shape and the overall silhouette read at thumbnail size",
        scene_en="bold color-block or gradient stage, or a sunlit bedroom floor edge; premium commercial light",
        camera_en="low three-quarter from the front-left at toe height; pair slightly staggered, one shoe tilted to show the strap and footbed edge",
    ),
    _P(
        id="sole_tread", kind="structure", strength=2, frames=[3, 5],
        name_zh="鞋底纹路与底部结构",
        feature_zh="鞋底纹路与底部结构",
        function_zh="底纹是抓地设计的载体（只展示，不承诺防滑）",
        benefit_zh="买家能看清鞋底做工，下单更放心",
        motive_zh="下单前想看清细节，避免买到做工敷衍的",
        pain_zh="网购只看到正面，怕鞋底做工敷衍",
        hl_es="Mira la suela de cerca", hl_en="look closely at the sole",
        sub_es="El detalle que casi nunca se muestra",
        bullets_es=["Dibujo de suela", "Bordes bien terminados", "Detalle que se ve"],
        visual_en="one shoe tilted about 60 degrees so the outsole pattern faces the lens; the second shoe soft-focus behind",
        scene_en="warm-toned clean studio surface with soft side light raking across the tread",
        camera_en="low angle, sole toward the lens, 45 degrees from the side, shallow depth of field",
    ),
    _P(
        id="sole_profile", kind="structure", strength=2, frames=[3, 4],
        name_zh="鞋底厚度与侧面轮廓",
        feature_zh="鞋底高度、脚跟起翘与侧面轮廓",
        function_zh="决定整体比例与脚下的稳定外观",
        benefit_zh="侧面一眼看出厚薄和形状，减少收货落差",
        motive_zh="想提前确认鞋底厚薄、避免买到与想象不符的",
        pain_zh="怕实物比图片更薄或更笨重",
        hl_es="Suela con presencia", hl_en="a sole with presence",
        sub_es="Mira su altura y su forma de lado",
        bullets_es=["Perfil de suela", "Forma definida", "Se ve sólida"],
        visual_en="pure side profile of one shoe showing sole height and the rise at the heel, second shoe as a soft shadow",
        scene_en="seamless pastel studio floor with a long soft shadow",
        camera_en="pure side profile at floor level, 85mm look, no tilt",
    ),
    _P(
        id="material_surface", kind="material", strength=3, frames=[3, 5],
        name_zh="材质表面与边缘做工",
        feature_zh="鞋面/鞋底的材质表面、边缘与接缝",
        function_zh="材质质感决定触感与耐看程度（只展示可见质感）",
        benefit_zh="放大看依然干净，质感经得起细看",
        motive_zh="想确认质感和做工不廉价",
        pain_zh="怕实物质感比图片廉价",
        hl_es="Acabado que se aprecia", hl_en="a finish you can see",
        sub_es="Superficie y bordes a la vista",
        bullets_es=["Superficie fina", "Bordes limpios", "Textura visible"],
        visual_en="macro crop that fills the frame with the surface texture and molded or stitched edge of the product",
        scene_en="textured stone or linen still-life stage, light raking across the surface",
        camera_en="macro 45 degrees with raking side light, razor-thin depth of field",
    ),
    _P(
        id="easy_slip_on", kind="experience", evidence="inferred", strength=3, frames=[6, 4],
        condition_re=r"拖鞋|凉拖|slipper|slide|chancla|pantufla|sandal|mule|一脚蹬|flip",
        name_zh="免系带一脚穿入",
        feature_zh="免系带、开口式结构",
        function_zh="脚直接滑入即可穿上",
        benefit_zh="穿脱不费劲，起床或回家就能穿",
        motive_zh="想要随手就穿、穿脱方便的拖鞋",
        pain_zh="早起或进门想快速换鞋，系带鞋太麻烦",
        hl_es="Ponértelas es así de fácil", hl_en="slipping them on is effortless",
        sub_es="Desliza el pie y listo, sin complicaciones",
        bullets_es=["Se calzan en segundos", "Sin agujetas", "Para el día a día"],
        visual_en="a bare foot sliding into one shoe beside the bed while the other shoe waits on the floor; the motion is caught mid-step",
        scene_en="sunlit Mexican bedroom in the morning; tiled or wood floor beside the bed; soft linen in the background",
        camera_en="low angle from floor level, 3/4 side view, foot and shoe razor sharp, background softly blurred",
        person_en="lower-body crop only: one {who}'s calves, ankles and feet in relaxed lounge-pants or pajama hem; no face",
    ),
    _P(
        id="wear_in_motion", kind="function_demo", evidence="inferred", strength=2, frames=[4, 9],
        name_zh="穿着走动的真实状态",
        feature_zh="鞋底弯折与整体形态在走动中的表现",
        function_zh="走动时看得见鞋形与鞋底的弯折",
        benefit_zh="看到穿在脚上走动的样子，更容易想象自己穿",
        motive_zh="想先看到穿起来走路的真实效果",
        pain_zh="静态图看不出穿上后的形态",
        hl_es="Listas para moverte en casa", hl_en="ready to move around the house",
        sub_es="De la cama a la cocina, sin quitártelas",
        bullets_es=["Paso natural", "Ideal para ir y venir", "Uso de todos los días"],
        visual_en="mid-stride walking, one foot lifted so the sole bend and the shoe shape are visible",
        scene_en="bright home hallway leading to a kitchen, warm tiles, morning window light",
        camera_en="side tracking shot at ankle height, gentle motion blur in the background, shoes sharp",
        person_en="lower-body crop walking: one {who}'s legs and feet in loose home trousers; no face",
    ),
    _P(
        id="home_lifestyle", kind="lifestyle", evidence="inferred", strength=3, frames=[7],
        name_zh="居家周末的生活方式",
        feature_zh="居家场景下的整体搭配外观",
        function_zh="与居家服搭配，形成放松又整洁的居家状态",
        benefit_zh="代入自己在家的周末，认同这是适合我的鞋",
        motive_zh="希望居家状态也舒服、好看",
        pain_zh="在家也想穿得整洁，但拖鞋常常拉低整体状态",
        hl_es="Tu par favorito para el fin de semana", hl_en="your favorite pair for the weekend",
        sub_es="Para estar en casa sin dejar de verte bien",
        bullets_es=["Look relajado", "Combina con tu ropa", "Para tu rutina diaria"],
        visual_en="relaxed young woman curled on a sofa or at a breakfast table, shoes clearly visible on her feet in the lower third",
        scene_en="sunny Mexican living room on a Saturday morning, plants, a coffee mug on a low table",
        camera_en="eye-level 3/4 from the side, slightly above knee height, shallow depth, shoes still readable",
        person_en="a candid {who}, 25-35, relaxed half-body to 3/4, holding a coffee mug, not looking at the camera; shoes clearly visible on her feet",
    ),
    _P(
        id="evening_payoff", kind="lifestyle", evidence="inferred", strength=2, frames=[9],
        name_zh="买后日常的收尾画面",
        feature_zh="日常居家场景中的整体效果",
        function_zh="让买家看到买下之后日常的样子",
        benefit_zh="形成「我也想要这样的日子」的购买冲动",
        motive_zh="想给日常居家增加一点小满足",
        pain_zh="日常很平淡，想要一个小改变",
        hl_es="Un gusto para tu rutina", hl_en="a small pleasure for your routine",
        sub_es="Un pequeño detalle para tus días en casa",
        bullets_es=["Tu momento en casa", "Estilo sin esfuerzo", "Listas cuando tú lo estés"],
        visual_en="seated on a balcony with legs crossed, the pair prominent in the lower foreground, warm evening light",
        scene_en="small balcony in the evening with potted plants and a warm string of light",
        camera_en="low over-the-knee angle, shallow depth, golden-hour rim light",
        person_en="a {who} seen from the waist down with legs crossed, a book or mug at hand; no face required",
    ),
    _P(
        id="colorway", kind="spec", strength=2, frames=[8, 5],
        name_zh="颜色与款式一目了然",
        feature_zh="可选颜色/配色",
        function_zh="让买家在一张图里比较颜色",
        benefit_zh="选色不纠结，减少买错颜色的顾虑",
        motive_zh="想先看清所有颜色再下单",
        pain_zh="怕色差、怕选错颜色",
        hl_es="Elige el tono que va contigo", hl_en="choose the shade that suits you",
        sub_es="Mira los colores disponibles de un vistazo",
        bullets_es=["Colores a elegir", "Combinan con todo", "Mismo diseño, tu tono"],
        visual_en="all colorways lined up from above, staggered at slight angles, one pair flipped to show the sole",
        scene_en="neutral warm linen backdrop with a thin shadow line",
        camera_en="overhead 80-90 degrees, staggered row, even soft light",
    ),
    # ── 需要证据的卖点 ──
    _P(
        id="anti_slip", kind="experience", evidence="claim", strength=3, frames=[6, 3],
        confirm_re=r"防滑|antideslizante|antiderrapante|non[\s-]?slip|anti[\s-]?slip|\bgrip\b|traction",
        name_zh="防滑",
        feature_zh="鞋底防滑纹路",
        function_zh="增加与地面的摩擦",
        benefit_zh="在湿滑地面行走更有安全感",
        motive_zh="浴室厨房地面滑，想要更安心",
        pain_zh="瓷砖地面容易打滑",
        hl_es="Pisa con más seguridad", hl_en="step with more confidence",
        sub_es="Suela pensada para agarrar mejor el piso",
        bullets_es=["Suela con agarre", "Para pisos lisos", "Más confianza al caminar"],
        visual_en="confident step across a tiled floor with the outsole pattern crisp in a low shot",
        scene_en="bright tiled kitchen or bathroom floor, soft window light",
        camera_en="very low, near floor level, 30 degrees from the side, tread in focus",
        person_en="lower-body crop: one {who}'s feet mid-step; no face",
    ),
    _P(
        id="soft_comfort", kind="experience", evidence="claim", strength=3, frames=[6, 7],
        confirm_re=r"柔软|软底|舒适|云朵|cómod|suave|\bsoft\b|comfort|cloud|cushion|plush|memory\s*foam|\beva\b",
        name_zh="柔软舒适",
        feature_zh="柔软的鞋底/鞋垫",
        function_zh="缓冲脚底压力",
        benefit_zh="站立走动时脚下更舒服",
        motive_zh="在家想让脚好好休息",
        pain_zh="一天下来脚底又累又硬",
        hl_es="Suavidad en cada paso", hl_en="softness in every step",
        sub_es="Pensadas para sentirse bien al estar en casa",
        bullets_es=["Pisada suave", "Para tus pies cansados", "Comodidad diaria"],
        visual_en="relaxed feet stepping onto a soft rug, shoes visibly cushioned, a relieved posture",
        scene_en="cozy Mexican living room with a woven rug after a long day",
        camera_en="low 3/4 from the side, shallow depth, warm tungsten light",
        person_en="lower-body crop: one {who}'s feet stepping onto a rug; relaxed posture; no face",
    ),
    _P(
        id="lightweight", kind="experience", evidence="claim", strength=2, frames=[4, 6],
        confirm_re=r"轻|ligero|liviano|lightweight|light[\s-]?weight|\beva\b",
        name_zh="轻便",
        feature_zh="轻量材质",
        function_zh="减轻脚部负担",
        benefit_zh="拿起、穿着都不费力",
        motive_zh="想要穿起来没负担的鞋",
        pain_zh="笨重的鞋穿久了累",
        hl_es="Ligeras para todo el día", hl_en="light enough for all day",
        sub_es="Se sienten fáciles al llevarlas",
        bullets_es=["Peso ligero", "Fáciles de llevar", "Sin cargar el paso"],
        visual_en="one shoe balanced on two fingertips to show how light it is",
        scene_en="bright window sill with soft morning light",
        camera_en="close eye-level, hand and shoe in focus, soft background",
        person_en="hands only: one {who}'s hand holding the shoe lightly; no face",
    ),
    _P(
        id="easy_clean", kind="function_demo", evidence="claim", strength=2, frames=[5, 6],
        confirm_re=r"防水|易清洗|水洗|lavable|waterproof|impermeable|\beva\b|bathroom|baño|regadera|shower",
        name_zh="防水易清洗",
        feature_zh="可直接水洗的材质",
        function_zh="沾水后擦洗即可",
        benefit_zh="浴室厨房都能穿，脏了好清洁",
        motive_zh="想要好打理的拖鞋",
        pain_zh="拖鞋容易脏又难洗",
        hl_es="Fáciles de limpiar", hl_en="easy to clean",
        sub_es="Un enjuague y quedan listas",
        bullets_es=["Se limpian rápido", "Para el baño", "Uso sin complicaciones"],
        visual_en="shoes rinsed under a gentle stream of water with droplets beading on the surface",
        scene_en="clean white bathroom basin edge, fresh tiles",
        camera_en="close 3/4 above, droplets in focus",
    ),
]

_SHOE_POINTS = [
    _P(
        id="upper_style", kind="style", strength=3, frames=[1, 7],
        name_zh="鞋型与整体造型",
        feature_zh="鞋型轮廓、配色与整体设计",
        function_zh="决定上脚后的整体风格",
        benefit_zh="一眼看清风格，容易判断是否合自己的穿搭",
        motive_zh="想要一双好看又耐看的鞋",
        pain_zh="网购怕款式与想象不一致",
        hl_es="Un estilo que se nota", hl_en="a style that stands out",
        sub_es="Silueta definida para tu día a día",
        bullets_es=["Silueta definida", "Diseño actual", "Fácil de combinar"],
        visual_en="three-quarter view where the toe box, side panels and sole line read at thumbnail size",
        scene_en="bold color-block stage with a hard floor shadow",
        camera_en="low three-quarter from the front, one shoe tilted, the other staggered behind",
    ),
    _P(
        id="sole_tread", kind="structure", strength=2, frames=[3, 5],
        name_zh="鞋底纹路与结构",
        feature_zh="鞋底花纹与边缘结构",
        function_zh="底纹是抓地设计的载体（只展示，不承诺防滑）",
        benefit_zh="看清做工，下单更放心",
        motive_zh="想确认鞋底做工",
        pain_zh="只看到鞋面，怕鞋底敷衍",
        hl_es="Mira la suela de cerca", hl_en="look closely at the sole",
        sub_es="El detalle que casi nunca se muestra",
        bullets_es=["Dibujo de suela", "Bordes limpios", "Detalle visible"],
        visual_en="one shoe tilted so the outsole pattern faces the lens",
        scene_en="warm studio surface with raking light",
        camera_en="low angle with the sole toward the lens, 45 degrees from the side",
    ),
    _P(
        id="upper_material", kind="material", strength=3, frames=[3, 5],
        name_zh="鞋面材质与走线",
        feature_zh="鞋面材质、走线与鞋孔",
        function_zh="材质与走线决定质感与耐看度",
        benefit_zh="放大看依然干净，质感可信",
        motive_zh="想确认材质和做工不廉价",
        pain_zh="怕材质比图片廉价",
        hl_es="Materiales que se ven bien", hl_en="materials that look right up close",
        sub_es="Costuras y superficie a la vista",
        bullets_es=["Costuras limpias", "Superficie fina", "Textura visible"],
        visual_en="macro crop of the upper surface, stitch lines and eyelets filling the frame",
        scene_en="stone or linen still-life stage with raking light",
        camera_en="macro 45 degrees with side light",
    ),
    _P(
        id="closure_fit", kind="function_demo", evidence="inferred", strength=2, frames=[4, 6],
        condition_re=r"lace|cordón|agujeta|系带|魔术贴|velcro|buckle|slip[\s-]?on|一脚蹬",
        name_zh="鞋带/鞋口的穿着结构",
        feature_zh="系带、魔术贴或一脚蹬结构",
        function_zh="用来调整松紧、固定脚部",
        benefit_zh="穿上后能按自己的脚型调整",
        motive_zh="想要穿着稳、能调松紧的鞋",
        pain_zh="鞋不跟脚、容易松或夹",
        hl_es="Ajuste a tu medida", hl_en="fit that adjusts to you",
        sub_es="Tú decides qué tan firme la llevas",
        bullets_es=["Cierre ajustable", "Se queda en su lugar", "Calce a tu gusto"],
        visual_en="hands tying or adjusting the closure with the shoe on the foot, close crop",
        scene_en="doorstep bench or hallway at the start of the day",
        camera_en="close angle from above the toe, foot and fingers sharp",
        person_en="lower-body crop: one {who}'s hands adjusting the shoe on the foot; no face",
    ),
    _P(
        id="daily_outfit", kind="lifestyle", evidence="inferred", strength=3, frames=[7],
        name_zh="日常穿搭",
        feature_zh="与日常服装的搭配外观",
        function_zh="与牛仔/休闲装自然搭配",
        benefit_zh="代入自己的日常穿搭，认同这是适合我的鞋",
        motive_zh="想要一双能天天穿的鞋",
        pain_zh="好看的鞋不好搭，好搭的鞋不好看",
        hl_es="Tu par para todos los días", hl_en="your pair for every day",
        sub_es="Combínalas con lo que ya tienes",
        bullets_es=["Look casual", "Combinan con jeans", "Para tu rutina"],
        visual_en="candid street moment, shoes visible in the lower third with a jeans-and-tee outfit",
        scene_en="sunny Mexican street or plaza with warm walls and plants",
        camera_en="eye-level 3/4 walking toward the camera, shoes readable",
        person_en="a candid {who}, 25-35, half-body to 3/4, mid-stride, not looking at the camera; shoes clearly visible",
    ),
    _P(
        id="street_payoff", kind="lifestyle", evidence="inferred", strength=2, frames=[9],
        name_zh="出门日常画面",
        feature_zh="外出场景下的整体效果",
        function_zh="让买家看到穿它出门的样子",
        benefit_zh="形成想穿着它出门的购买冲动",
        motive_zh="想让日常出行更有状态",
        pain_zh="日常通勤和出行缺少一点亮点",
        hl_es="Dale estilo a tu día", hl_en="give your day some style",
        sub_es="Un detalle que acompaña cada salida",
        bullets_es=["Listas para salir", "Estilo sin esfuerzo", "Para cada plan"],
        visual_en="sitting on a cafe step with the shoes prominent in the foreground, warm light",
        scene_en="cafe terrace in late afternoon light",
        camera_en="low over-the-knee angle, shallow depth, golden hour",
        person_en="a {who} seen from the waist down seated at a cafe step; no face required",
    ),
    _P(
        id="walking_stride", kind="function_demo", evidence="inferred", strength=2, frames=[4],
        name_zh="走动时的鞋形表现",
        feature_zh="走动时鞋底弯折与整体形态",
        function_zh="展示穿着走动的状态",
        benefit_zh="看到穿起来走路的真实样子",
        motive_zh="想看穿上脚的真实效果",
        pain_zh="静态图看不出穿上后的样子",
        hl_es="Listas para caminar", hl_en="ready to walk",
        sub_es="Mira cómo se ven en movimiento",
        bullets_es=["Paso natural", "Se ven bien en uso", "Para tu día"],
        visual_en="mid-stride walk, one foot lifted so the sole bend and the shoe shape are visible",
        scene_en="sunlit pavement with a long shadow",
        camera_en="side tracking shot at ankle height with soft background motion",
        person_en="lower-body crop walking: one {who}'s legs and feet; no face",
    ),
    _P(
        id="colorway", kind="spec", strength=2, frames=[8, 5],
        name_zh="颜色与款式一目了然",
        feature_zh="可选颜色/配色",
        function_zh="让买家在一张图里比较颜色",
        benefit_zh="选色不纠结",
        motive_zh="想看清所有颜色再下单",
        pain_zh="怕色差、怕选错颜色",
        hl_es="Elige el tono que va contigo", hl_en="choose the shade that suits you",
        sub_es="Mira los colores disponibles de un vistazo",
        bullets_es=["Colores a elegir", "Combinan con todo", "Mismo diseño, tu tono"],
        visual_en="all colorways lined up from above, staggered, one pair flipped to show the sole",
        scene_en="neutral warm linen backdrop",
        camera_en="overhead 80-90 degrees, staggered row",
    ),
    _P(
        id="cushioning", kind="experience", evidence="claim", strength=3, frames=[6],
        confirm_re=r"缓震|减震|amortigu|cushion|\bair\b|boost|foam|soft sole",
        name_zh="缓震脚感",
        feature_zh="中底缓震材料",
        function_zh="缓冲落地冲击",
        benefit_zh="走久了脚下更轻松",
        motive_zh="想要走得久也不累的鞋",
        pain_zh="走一天脚底酸痛",
        hl_es="Pasos más amortiguados", hl_en="more cushioned steps",
        sub_es="Pensadas para acompañarte todo el día",
        bullets_es=["Pisada amortiguada", "Para caminar más", "Menos impacto"],
        visual_en="a confident stride on pavement with the midsole visible in a crisp low shot",
        scene_en="city sidewalk in morning light",
        camera_en="low side tracking, midsole in focus",
        person_en="lower-body crop mid-stride: one {who}'s legs and feet; no face",
    ),
    _P(
        id="breathable", kind="experience", evidence="claim", strength=2, frames=[3, 6],
        confirm_re=r"透气|breathable|transpirable|\bmesh\b|malla",
        name_zh="透气",
        feature_zh="透气网布/镂空结构",
        function_zh="让空气更容易流通",
        benefit_zh="脚在里面更清爽",
        motive_zh="想要夏天也不闷脚的鞋",
        pain_zh="穿久了闷脚",
        hl_es="Más fresco en cada paso", hl_en="fresher with every step",
        sub_es="Material pensado para dejar pasar el aire",
        bullets_es=["Material transpirable", "Para días cálidos", "Pie más fresco"],
        visual_en="macro on the breathable panel with light passing through the weave",
        scene_en="bright airy studio with warm backlight",
        camera_en="macro 45 degrees with backlight through the mesh",
    ),
]

_BAG_POINTS = [
    _P(
        id="silhouette_style", kind="style", strength=3, frames=[1, 7],
        name_zh="包型与整体造型",
        feature_zh="包型轮廓、配色与整体设计",
        function_zh="决定背上身后的整体风格",
        benefit_zh="一眼看清风格，容易判断是否合自己的穿搭",
        motive_zh="想要一只好看又耐看的包",
        pain_zh="网购怕包型与想象不一致",
        hl_es="Un diseño que se nota", hl_en="a design that stands out",
        sub_es="Silueta clara para tu look de todos los días",
        bullets_es=["Silueta definida", "Diseño actual", "Fácil de combinar"],
        visual_en="three-quarter view where the silhouette, flap or handles and the hardware read at thumbnail size",
        scene_en="bold color-block stage with a hard shadow",
        camera_en="low three-quarter from the front-right, bag standing at a slight diagonal",
    ),
    _P(
        id="hardware_zipper", kind="structure", strength=2, frames=[3, 5],
        name_zh="五金与拉链细节",
        feature_zh="拉链、扣件与金属五金",
        function_zh="决定开合方式与质感",
        benefit_zh="看清五金和开合方式，做工更可信",
        motive_zh="想确认五金和拉链不廉价",
        pain_zh="怕五金做工粗糙",
        hl_es="Detalles que se sienten", hl_en="hardware you can see",
        sub_es="Cierres y herrajes a la vista",
        bullets_es=["Cierre visible", "Herrajes definidos", "Acabado limpio"],
        visual_en="macro on the zipper pull, clasp and metal hardware with the edge of the bag behind",
        scene_en="dark velvet or stone stage with a single rim light",
        camera_en="macro 30 degrees with a hard rim light",
    ),
    _P(
        id="material_grain", kind="material", strength=3, frames=[3, 5],
        name_zh="材质纹理与车线",
        feature_zh="面料/皮料纹理与车线",
        function_zh="材质与车线决定质感",
        benefit_zh="放大看依然干净，质感可信",
        motive_zh="想确认质感不廉价",
        pain_zh="怕材质比图片廉价",
        hl_es="Textura que se aprecia", hl_en="texture you can appreciate",
        sub_es="Costuras y superficie a la vista",
        bullets_es=["Costuras limpias", "Superficie fina", "Textura visible"],
        visual_en="macro of the grain and stitching filling the frame",
        scene_en="linen or stone still-life stage with raking light",
        camera_en="macro 45 degrees with raking side light",
    ),
    _P(
        id="open_interior", kind="function_demo", evidence="inferred", strength=2, frames=[4, 6],
        name_zh="开口与内部分区",
        feature_zh="开口方式与内部空间",
        function_zh="打开后能看到内部分区与可放物品",
        benefit_zh="看到能放什么、怎么放，更容易判断是否够用",
        motive_zh="想先看清里面能放什么",
        pain_zh="怕包内空间与想象不符",
        hl_es="Mira por dentro", hl_en="look inside",
        sub_es="Así se ve por dentro, listo para tu día",
        bullets_es=["Interior visible", "Todo en su lugar", "Apertura práctica"],
        visual_en="the bag open at a slight angle with everyday items (phone, wallet, keys) placed beside it, interior visible",
        scene_en="clean tabletop with morning window light",
        camera_en="45 degrees from above looking into the opening, bag corner crisp",
        person_en="hands only: one {who}'s hands placing a wallet inside; no face",
    ),
    _P(
        id="carry_strap", kind="experience", evidence="inferred", strength=3, frames=[6],
        condition_re=r"strap|asa|correa|肩带|斜挎|crossbody|shoulder|手提|handle",
        name_zh="肩带/提手的背法",
        feature_zh="肩带或提手的结构与背法",
        function_zh="决定背负方式与上身效果",
        benefit_zh="看到上身时的比例和背法，更容易判断是否合适",
        motive_zh="想先看到背在身上的样子",
        pain_zh="静态图看不出上身效果",
        hl_es="Cárgala como más te guste", hl_en="carry it your way",
        sub_es="Mira cómo se ve al llevarla contigo",
        bullets_es=["Se ve bien al hombro", "Proporción natural", "Para tu día"],
        visual_en="worn on the shoulder or crossbody mid-stride, strap and bag proportion clearly visible",
        scene_en="sunlit Mexican street with warm walls, soft shadows",
        camera_en="3/4 side from hip height following the walk",
        person_en="a candid {who}, 25-35, half-body, walking; the bag worn naturally; face optional",
    ),
    _P(
        id="daily_carry", kind="lifestyle", evidence="inferred", strength=3, frames=[7],
        name_zh="日常通勤/出行的生活方式",
        feature_zh="日常场景下的整体搭配",
        function_zh="与日常穿搭自然搭配",
        benefit_zh="代入自己的日常，认同这是适合我的包",
        motive_zh="想要一只每天都能背的包",
        pain_zh="好看的包不实用，实用的包不好看",
        hl_es="Tu compañera de todos los días", hl_en="your everyday companion",
        sub_es="Para tu rutina, del trabajo al fin de semana",
        bullets_es=["Look versátil", "Para cada día", "Combina con todo"],
        visual_en="candid cafe or street moment with the bag at the elbow and the outfit visible",
        scene_en="cafe terrace or plaza in warm afternoon light",
        camera_en="eye-level 3/4, shallow depth, bag still readable",
        person_en="a candid {who}, 25-35, half-body to 3/4, not looking at the camera; the bag clearly visible",
    ),
    _P(
        id="outfit_payoff", kind="lifestyle", evidence="inferred", strength=2, frames=[9],
        name_zh="搭配收尾画面",
        feature_zh="与穿搭整体呈现",
        function_zh="作为整体造型的点睛之笔",
        benefit_zh="形成想拥有同款造型的购买冲动",
        motive_zh="想给日常穿搭加一个亮点",
        pain_zh="穿搭缺一件点睛的配饰",
        hl_es="El toque final a tu look", hl_en="the finishing touch to your look",
        sub_es="Un detalle que completa tu estilo",
        bullets_es=["Look completo", "Estilo sin esfuerzo", "Para cada plan"],
        visual_en="bag on a chair beside a coat and sunglasses, warm window light",
        scene_en="bright apartment entryway or cafe table in golden light",
        camera_en="low 3/4 with shallow depth, golden rim light",
        person_en="",
    ),
    _P(
        id="colorway", kind="spec", strength=2, frames=[8, 5],
        name_zh="颜色与款式一目了然",
        feature_zh="可选颜色/配色",
        function_zh="让买家在一张图里比较颜色",
        benefit_zh="选色不纠结",
        motive_zh="想看清所有颜色再下单",
        pain_zh="怕色差、怕选错颜色",
        hl_es="Elige el tono que va contigo", hl_en="choose the shade that suits you",
        sub_es="Mira los colores disponibles de un vistazo",
        bullets_es=["Colores a elegir", "Combinan con todo", "Mismo diseño, tu tono"],
        visual_en="all colorways lined up from slightly above, staggered",
        scene_en="neutral warm backdrop",
        camera_en="overhead 70-85 degrees, staggered row",
    ),
    _P(
        id="capacity", kind="experience", evidence="claim", strength=3, frames=[4, 6],
        confirm_re=r"容量|大容量|capacidad|spacious|amplio|roomy|capacity",
        name_zh="容量",
        feature_zh="较大的内部空间",
        function_zh="可放日常物品",
        benefit_zh="日常随身物品能一次装下",
        motive_zh="想要一只装得下日常物品的包",
        pain_zh="出门东西多，包太小装不下",
        hl_es="Cabe lo que necesitas", hl_en="fits what you need",
        sub_es="Espacio para tu día completo",
        bullets_es=["Espacio para lo esencial", "Todo en un solo lugar", "Para tu rutina"],
        visual_en="everyday items (tablet, wallet, bottle) laid out beside the open bag",
        scene_en="clean tabletop in morning window light",
        camera_en="overhead 60 degrees on the open bag and its contents",
    ),
    _P(
        id="water_resist", kind="experience", evidence="claim", strength=2, frames=[3, 6],
        confirm_re=r"防水|防泼水|impermeable|waterproof|water[\s-]?resist",
        name_zh="防水",
        feature_zh="防水面料",
        function_zh="防止雨水渗透",
        benefit_zh="下雨天也不用担心",
        motive_zh="想要雨天也放心的包",
        pain_zh="下雨天担心里面东西被淋湿",
        hl_es="Lista para cualquier día", hl_en="ready for any day",
        sub_es="Material pensado para el clima cambiante",
        bullets_es=["Resiste el agua", "Para días de lluvia", "Más tranquilidad"],
        visual_en="water droplets beading on the bag surface",
        scene_en="rainy window light",
        camera_en="macro 30 degrees on beading droplets",
    ),
]

# 全品类兜底库：非鞋包走这里；文案用 {product}/{who} 占位，建池时替换
_GENERIC_POINTS = [
    _P(
        id="hero_look", kind="style", strength=3, frames=[1, 7],
        name_zh="外形一眼看懂",
        feature_zh="产品整体外形与主视觉特征",
        function_zh="让买家在缩略图就认出是什么、好不好看",
        benefit_zh="三秒内看懂产品，减少误点与跳出",
        motive_zh="想快速确认这是不是自己要找的东西",
        pain_zh="列表里产品糊成一团，点进去才发现不对",
        hl_es="Se ve claro al instante", hl_en="clear at a glance",
        sub_es="El producto tal como es, sin misterio",
        bullets_es=["Diseño legible", "Presencia en miniatura", "Fácil de reconocer"],
        visual_en="hero three-quarter of {product} filling the frame so silhouette and main colors read at thumbnail size",
        scene_en="bold color-block or soft gradient studio stage; premium commercial light",
        camera_en="slightly elevated three-quarter, product centered, crisp edges, shallow backdrop",
    ),
    _P(
        id="structure_detail", kind="structure", strength=3, frames=[3, 5],
        name_zh="结构与做工细节",
        feature_zh="接口、边缘、按键/泵头/盖子等可见结构",
        function_zh="证明不是随便拍的糊图，做工经得起细看",
        benefit_zh="买家能检查细节，下单更放心",
        motive_zh="网购最怕细节翻车",
        pain_zh="只看到正面大图，怕做工敷衍",
        hl_es="Detalle que se nota", hl_en="detail you can inspect",
        sub_es="Acercamiento a la construcción real",
        bullets_es=["Bordes limpios", "Estructura visible", "Acabado cuidado"],
        visual_en="tight crop on a real structural detail of {product} (edge, joint, cap, seam, or control) — not a full packshot",
        scene_en="clean still-life surface with soft raking light across the detail",
        camera_en="macro to close-up 45 degrees, shallow depth, detail razor sharp",
    ),
    _P(
        id="material_surface", kind="material", strength=3, frames=[3, 5],
        name_zh="材质表面质感",
        feature_zh="可见材质表面、纹理与反光",
        function_zh="材质质感决定触感预期与档次感",
        benefit_zh="放大仍干净，质感经得起细看",
        motive_zh="想确认不是廉价塑料感",
        pain_zh="怕实物质感比图片廉价",
        hl_es="Textura que se aprecia", hl_en="a finish you can see",
        sub_es="Superficie y material a la vista",
        bullets_es=["Textura real", "Acabado limpio", "Se ve de cerca"],
        visual_en="macro crop filling the frame with the true surface texture of {product}",
        scene_en="neutral still-life stage, light raking across the surface grain",
        camera_en="macro with raking side light, razor-thin depth of field",
    ),
    _P(
        id="in_use_demo", kind="function_demo", strength=3, frames=[4, 6],
        name_zh="真实使用中的状态",
        feature_zh="产品被正确拿着/涂用/操作的瞬间",
        function_zh="示范怎么用，而不是摆拍静物",
        benefit_zh="买家立刻明白使用方式，降低不会用的顾虑",
        motive_zh="想看清买回家怎么用",
        pain_zh="说明书看不懂，怕买了不会用",
        hl_es="Así se usa de verdad", hl_en="this is how it is used",
        sub_es="Un momento real de uso, sin poses falsas",
        bullets_es=["Uso real", "Fácil de entender", "Sin misterio"],
        visual_en="mid-action correct use of {product} on a person or with hands — natural motion, product clearly readable",
        scene_en="believable everyday place matching how {product} is used; soft natural light",
        camera_en="eye-level or slight high angle, product sharp, action frozen mid-use",
        person_en="a candid {who}, 25-40, hands and product sharp, face optional; natural gesture using {product}",
    ),
    _P(
        id="everyday_benefit", kind="experience", evidence="inferred", strength=3, frames=[6, 4],
        name_zh="用后可感知的好处",
        feature_zh="由产品功能带来的日常体验",
        function_zh="把功能翻译成买家能感到的结果",
        benefit_zh="让买家想象用了之后更轻松/更安心",
        motive_zh="想确认买了真的有用",
        pain_zh="怕买回家没什么感觉",
        hl_es="Se nota en el día a día", hl_en="you feel it day to day",
        sub_es="El beneficio que importa después de usarlo",
        bullets_es=["Resultado tangible", "Para el día a día", "Más tranquilidad"],
        visual_en="a short after-use or during-use moment that makes the benefit of {product} feel real — no lab claims, no numbers",
        scene_en="quiet everyday interior matching the product's use context",
        camera_en="intimate medium close-up, shallow depth, warm honest light",
        person_en="a relaxed {who} mid-routine with {product} visible and in use",
    ),
    _P(
        id="target_lifestyle", kind="lifestyle", strength=3, frames=[7, 9],
        name_zh="适合我的生活方式",
        feature_zh="目标人群的日常场景与穿搭/习惯",
        function_zh="让买家感到「这是给我这种人用的」",
        benefit_zh="产生身份认同，愿意点进详情并下单",
        motive_zh="想买符合自己生活方式的东西",
        pain_zh="怕买到不适合自己人群的产品",
        hl_es="Hecho para tu rutina", hl_en="made for your routine",
        sub_es="Una escena en la que te reconoces",
        bullets_es=["Para tu día", "Estilo de vida", "Te identifica"],
        visual_en="lifestyle frame of the target buyer with {product} naturally present — about WHO uses it, not a how-to macro",
        scene_en="aspirational but believable daily environment for this product category",
        camera_en="eye-level 3/4 portrait-to-half-body, product readable, candid not posed catalog",
        person_en="a candid {who}, 25-40, relaxed half-body, {product} clearly visible as part of their routine",
    ),
    _P(
        id="colorway", kind="spec", strength=2, frames=[8],
        name_zh="颜色与款式选择",
        feature_zh="可售颜色/款式一览",
        function_zh="消除「只有一种吗/颜色对不对」的疑虑",
        benefit_zh="选色轻松，降低下单犹豫",
        motive_zh="想一次看清有哪些颜色可选",
        pain_zh="怕买错颜色或不知道有没有别的色",
        hl_es="Elige tu tono", hl_en="pick your shade",
        sub_es="Colores y opciones a la vista",
        bullets_es=["Opciones claras", "Color tal cual", "Fácil de elegir"],
        visual_en="sellable colourways of {product} arranged cleanly — never invent colours not in the uploads",
        scene_en="seamless studio surface matching the set backdrop colour",
        camera_en="top-down or slight high angle, even light, each unit sharp",
    ),
    _P(
        id="purchase_support", kind="spec", strength=3, frames=[8, 5],
        name_zh="购买决策信息（规格/净含量/数量）",
        feature_zh="净含量、规格、包装数量或配件一目了然",
        function_zh="回答下单前「多少量/含什么」的疑虑",
        benefit_zh="规格清楚，减少买错规格的担心",
        motive_zh="想确认净含量、规格或套装内容再下单",
        pain_zh="详情看不到规格，怕买小了或买错套装",
        hl_es="Lo esencial para decidir", hl_en="the essentials to decide",
        sub_es="Cantidad, formato y lo que incluye",
        bullets_es=["Formato claro", "Cantidad visible", "Sin sorpresas"],
        visual_en=(
            "purchase-decision still life of {product}: net content / pack size / kit contents "
            "readable from the real packaging or a clean labeled layout — NOT a fake multi-colour grid"
        ),
        scene_en="clean seamless studio or soft still-life stage",
        camera_en="slight high angle or front three-quarter, packaging text readable, even light",
    ),
    _P(
        id="purchase_payoff", kind="lifestyle", strength=2, frames=[9, 7],
        name_zh="买回家后的日常画面",
        feature_zh="收尾促单的生活化结果画面",
        function_zh="把「拥有它」变成可想象的日常",
        benefit_zh="强化下单冲动，留下愉悦余韵",
        motive_zh="想象买回家后的小确幸",
        pain_zh="详情看到最后仍犹豫要不要买",
        hl_es="Para disfrutarlo cada día", hl_en="enjoy it every day",
        sub_es="El momento que llega después de comprar",
        bullets_es=["Después de comprar", "Rutina feliz", "Vale la pena"],
        visual_en="warm after-purchase daily moment with {product} in natural use — aspirational but real",
        scene_en="cozy everyday setting that fits the product, golden soft light",
        camera_en="eye-level medium shot, inviting depth, product still readable",
        person_en="a content {who} in a quiet daily moment with {product}",
    ),
]

_KB: dict[str, list[dict]] = {
    "slippers": _SLIPPER_POINTS,
    "shoes": _SHOE_POINTS,
    "bags": _BAG_POINTS,
    "generic": _GENERIC_POINTS,
}

# 提示词只用英文，避免中文字符被画到图上
_EN: dict[str, tuple[str, str]] = {
    "upper_style": ("a clean, recognizable design", "the buyer reads the style at a glance and can judge whether it suits their outfits"),
    "sole_tread": ("outsole tread detail", "the buyer can inspect the sole craftsmanship before buying"),
    "sole_profile": ("sole height and side profile", "the buyer sees thickness and shape from the side, so there are no surprises on delivery"),
    "material_surface": ("material surface and edge finish", "the finish still looks clean when enlarged"),
    "easy_slip_on": ("easy slip-on, no laces", "slip the foot in and go; no fuss when getting up or coming home"),
    "wear_in_motion": ("worn and walking", "seeing it on a moving foot helps the buyer picture wearing it"),
    "home_lifestyle": ("a relaxed weekend at home", "the target buyer pictures her own weekend and feels this is for her"),
    "evening_payoff": ("the after-purchase daily moment", "the buyer wants that small pleasure in their own routine"),
    "colorway": ("every color at a glance", "choosing a color feels easy and low-risk"),
    "anti_slip": ("a grippy outsole", "more confident steps on smooth floors"),
    "soft_comfort": ("a soft underfoot feel", "feet feel looked after during long days at home"),
    "lightweight": ("a light feel", "easy to carry and easy to wear"),
    "easy_clean": ("easy to clean", "a quick rinse and they are ready again"),
    "upper_material": ("upper material and stitching", "quality that holds up to a close look"),
    "closure_fit": ("an adjustable closure", "the buyer can tune the fit to their own foot"),
    "daily_outfit": ("an everyday outfit pair", "the buyer sees it working with clothes they already own"),
    "street_payoff": ("a day out with a bit of style", "the buyer pictures wearing it out the door"),
    "walking_stride": ("worn and walking", "seeing the shoe in motion shows its real shape"),
    "cushioning": ("a cushioned step", "walking longer feels easier"),
    "breathable": ("breathable material", "feet feel fresher"),
    "silhouette_style": ("a clear, recognizable silhouette", "the buyer reads the style at a glance"),
    "hardware_zipper": ("zipper and hardware detail", "visible hardware that feels well made"),
    "material_grain": ("material grain and stitching", "quality that holds up to a close look"),
    "open_interior": ("an open, visible interior", "the buyer sees what fits and how it is organized"),
    "carry_strap": ("how it is carried on the body", "the buyer sees real proportions when worn"),
    "daily_carry": ("an everyday companion", "the target buyer sees it fitting into her routine"),
    "outfit_payoff": ("the finishing touch to a look", "the buyer imagines the complete outfit"),
    "capacity": ("room for the essentials", "daily items fit in one place"),
    "water_resist": ("ready for rainy days", "less worry when the weather turns"),
    "hero_look": ("a clear, recognizable product look", "the buyer knows what it is in three seconds"),
    "structure_detail": ("visible structure and craft", "the buyer can inspect real construction before buying"),
    "in_use_demo": ("shown in real use", "the buyer understands how to use it immediately"),
    "everyday_benefit": ("a day-to-day benefit you can feel", "the buyer imagines life getting easier after using it"),
    "target_lifestyle": ("a lifestyle that feels like theirs", "the target buyer thinks: this is for someone like me"),
    "purchase_payoff": ("the after-purchase daily moment", "the buyer wants that small pleasure in their own routine"),
    "stated_claim": ("a stated product promise made visible", "the on-image story matches what packaging or the seller already said"),
    "purchase_support": (
        "clear pack size / net content / kit info",
        "the buyer can decide quantity and format without guessing",
    ),
    "core_benefit_hero": (
        "the strongest verified purchase reason",
        "the buyer instantly understands why this SKU is worth clicking",
    ),
}

# ───────────────────────── 岗位定义 ─────────────────────────

FRAME_GOALS = {
    1: ("首图：产品主导高点击", "Product-dominant scroll-stopper: what it is + one verified reason to click — NO model lifestyle"),
    3: ("第一核心购买理由", "ONE concrete verified purchase reason — not a vague tooth/water splash and not a craft macro"),
    4: (
        "价值证明：正确使用",
        "Show correct real use (hands OK); default NOT before/after; NOT a second smiling portrait",
    ),
    5: ("品质/成分/质地物证", "Different proof: ingredient (if verified), paste/orifice macro, or structure — NOT another squeeze twin of frame 4"),
    6: ("使用利益体验", "Felt benefit after use — one angle only; NOT a twin of frame 7 smile-hold"),
    7: ("人群或场景代入", "Audience immersion OR scene — must differ from frame 6; tools prefer hands"),
    8: ("购买规格决策", "Verified net content / quantity / kit in Spanish (Contenido neto)"),
    9: ("使用步骤或转化收尾", "Usage step sequence OR close — NOT another hand-hold twin of frames 4/5"),
}

FRAME_DIFFERS_EN = {
    1: "NOT a white catalog packshot; NOT a copy of frame 2.",
    3: "NOT a lifestyle room; NOT a full-product packshot.",
    4: "NOT a catalog packshot; if value-demo: no before/after split; if before/after: illustrative only, no medical claims.",
    5: "NOT a clone of frame 2 or frame 8.",
    6: "NOT a before/after split; NOT frame 7's candid audience portrait; NOT a packshot.",
    7: "NOT frame 6's single-action close-up; this frame is about WHO uses it and their lifestyle, not how it works.",
    8: "NOT a white-background clone of frame 2.",
    9: "NOT frame 7's portrait; NOT a plain product-only hero.",
}

# 分配顺序：体验/生活方式等稀缺类型先选
ASSIGN_ORDER = (6, 7, 4, 8, 5, 3, 9, 1)

_DEFAULT_PREFS: dict[int, list[str]] = {
    1: ["style", "structure"],
    3: ["material", "structure"],
    4: ["function_demo", "experience"],
    5: ["structure", "spec", "material"],
    6: ["experience", "function_demo"],
    7: ["lifestyle", "style"],
    8: ["spec", "style"],
    9: ["lifestyle", "style", "experience"],
}


def _frame_prefs(idx: int, shot: dict) -> list[str]:
    if idx == 3:
        v3 = (shot.get("frame3_variant") or "").strip()
        if v3 == "benefit_solve_visual":
            return ["experience", "function_demo", "material", "structure"]
        return ["material", "structure"]
    if idx == 5:
        v5 = (shot.get("frame5_variant") or "").strip()
        if v5 == "material_composition":
            return ["material", "structure"]
        if v5 == "specs_features":
            return ["spec", "structure"]
        if v5 == "usage_steps":
            return ["function_demo", "experience"]
        if v5 == "category_compare":
            return ["structure", "style", "material"]
    return list(_DEFAULT_PREFS.get(idx, ["style"]))


def _is_material_frame(shot: dict) -> bool:
    if shot.get("material_composition_only") or shot.get("ingredient_composition_only"):
        return True
    for key in ("frame3_variant", "frame5_variant", "layout_subtype"):
        if (shot.get(key) or "").strip() in ("product_detail_macro", "material_composition"):
            return True
    return False


# ───────────────────────── 卖点池构建 ─────────────────────────


def _who(analysis: dict) -> str:
    g = (analysis.get("model_cast_gender") or "").strip().lower()
    if g == "male":
        return "man"
    if g == "any":
        return "adult"
    return "woman"


def _sellable_colorway_count(analysis: dict) -> int:
    """可售配色数。勿用 primary_colors 长度——那常是「鞋面黑+五金金」零件色，不是多色套装。"""
    variants = analysis.get("product_variants") or []
    if isinstance(variants, list) and len(variants) >= 2:
        # 有明确多图/多 SKU 才算多色
        labels = []
        for v in variants:
            if not isinstance(v, dict):
                continue
            label = (
                str(v.get("variant_label") or v.get("color") or v.get("color_en") or "")
                .strip()
                .lower()
            )
            if label:
                labels.append(label)
        if len(set(labels)) >= 2:
            return len(set(labels))
        return len(variants)
    for key in ("available_colorways", "colorways", "sellable_colors"):
        raw = analysis.get(key) or []
        if isinstance(raw, list) and len(raw) >= 2:
            return len(raw)
    return 1


def _product_noun_en(analysis: dict) -> str:
    from generation.services.prompt_variables import safe_product_noun_en

    return safe_product_noun_en(analysis, fallback="the product")


def _stated_claim_texts(analysis: dict, user_prompt: str = "") -> list[str]:
    """包装/用户/识图里已经写出的卖点短句，供 generic 动态建点。"""
    out: list[str] = []
    # V3.1：包装品名上的差异化标示优先（如 Probiotic）
    strong = _strong_blob(analysis, user_prompt)
    if re.search(r"probiotic|probi[oó]tico|益生菌", strong, re.I):
        out.append("Probiotic toothpaste")
    if re.search(r"brightening\s+white|whitening|blanque|美白|亮白", strong, re.I):
        claim = "Brightening white toothpaste"
        if claim not in out:
            out.append(claim)
    for src in (
        analysis.get("key_selling_points"),
        (analysis.get("product_function_profile") or {}).get("inferred_selling_points")
        if isinstance(analysis.get("product_function_profile"), dict)
        else None,
        analysis.get("on_image_claims_en"),
    ):
        if isinstance(src, list):
            for item in src:
                text = str(item or "").strip()
                if text and text not in out:
                    out.append(text[:80])
        elif isinstance(src, str) and src.strip():
            for part in re.split(r"[,，/;；|、]", src):
                text = part.strip()
                if text and text not in out:
                    out.append(text[:80])
    prompt = (user_prompt or "").strip()
    if prompt and len(out) < 2:
        # 提示词里常见「主打/卖点/功效」短句；保守截取，避免整段提示词当卖点
        for m in re.finditer(
            r"(?:主打|卖点|功效|特点|特色)\s*[:：]?\s*([^,，。；;\n]{2,40})",
            prompt,
        ):
            text = m.group(1).strip()
            if text and text not in out:
                out.append(text[:80])
    return out[:4]


def _fill_product_tokens(pt: dict, *, noun: str, who: str) -> dict:
    for key in (
        "visual_en",
        "scene_en",
        "camera_en",
        "person_en",
        "hl_en",
        "sub_es",
        "feature_zh",
        "benefit_zh",
    ):
        val = pt.get(key) or ""
        if isinstance(val, str) and ("{product}" in val or "{who}" in val):
            pt[key] = val.replace("{product}", noun).replace("{who}", who)
    return pt


def _is_oral_care_product(analysis: dict, user_prompt: str = "") -> bool:
    blob = f"{_strong_blob(analysis, user_prompt)} {_medium_blob(analysis)}".lower()
    return bool(
        re.search(
            r"toothpaste|tooth\s*paste|oral\s*care|mouthwash|dental|牙膏|牙刷|口腔|漱口水",
            blob,
            re.I,
        )
    )


def _is_packaged_consumable(analysis: dict, user_prompt: str = "") -> bool:
    """牙膏/洗护等包装消费品：主图应卖功效，图8应卖规格而非配色。"""
    if _is_oral_care_product(analysis, user_prompt):
        return True
    blob = f"{_strong_blob(analysis, user_prompt)} {_medium_blob(analysis)}".lower()
    return bool(
        re.search(
            r"cream|serum|lotion|shampoo|soap|detergent|cleaner|spray|gel|"
            r"面霜|精华|乳液|洗发水|沐浴露|洗洁精|清洁剂|喷雾",
            blob,
            re.I,
        )
    )


# 禁止再当万能首图标题（历史写死导致多套图雷同）
_BANNED_GENERIC_HEADLINES_ES = frozenset(
    {
        "lo que promete, se ve",
        "lo que promete se ve",
        "lo esencial de un vistazo",
        "el beneficio que ya está escrito",
        # V3.1：内部职责元文案，禁止上图
        "lo esencial para decidir",
        "detalle que se nota",
        "así se usa de verdad",
        "se nota en el día a día",
        "resultado que se nota",
        "claridad al elegir",
        "tu razón para elegirlo",
        "elegirlo tiene sentido",
        "hecho para tu rutina",
        "para disfrutarlo cada día",
        "el beneficio que buscas",
        "diferencia al usarlo",
        "listo para tu día",
    }
)

# 按卖点关键词映射西语短标题（无匹配则走哈希轮换模板）
_CLAIM_HEADLINE_RULES: list[tuple[str, str, str, list[str]]] = [
    (r"probiotic|probi[oó]tico|益生菌", "Pasta con probióticos", "Fórmula con probióticos", ["Probióticos", "Cuidado", "Diario"]),
    (r"white|blanq|美白|whiten|manchas|brighten", "Blanqueamiento visible", "Sonrisa más luminosa", ["Blanquea", "Visible", "Diario"]),
    (r"fresh|aliento|清新|breath|mint|menta", "Aliento fresco", "Frescura que se siente", ["Fresco", "Limpio", "Diario"]),
    (r"clean|limpia|清洁|plaque|sarro", "Limpieza que se nota", "Boca más limpia al instante", ["Limpia", "Suave", "Eficaz"]),
    (r"hydrat|humect|补水|moistur|seco", "Hidratación que se siente", "Piel/labios más cómodos", ["Hidrata", "Suave", "Confort"]),
    (r"matte|mate|dura|larga|long.?wear|持久", "Acabado que dura", "Se mantiene en tu rutina", ["Dura", "Firme", "Nítido"]),
    (r"waterproof|a.?prueba|防水|sweat", "Resiste tu día", "Listo para el ritmo real", ["Resiste", "Firme", "Práctico"]),
    (r"soft|suave|柔|gentle", "Suave al usarlo", "Confort desde el primer uso", ["Suave", "Cómodo", "Diario"]),
    (r"capacity|容量|espacio|space|hold|carga", "Cabe lo esencial", "Espacio que se aprovecha", ["Cabe", "Orden", "Práctico"]),
    (r"comfort|舒适|cómod|cushion", "Comodidad real", "Se siente en cada uso", ["Cómodo", "Ligero", "Diario"]),
    (r"fast|rápid|quick|速|instant", "Resultado al instante", "Listo cuando lo necesitas", ["Rápido", "Claro", "Fácil"]),
    (r"kit|set|套装|incluye|pack", "Todo en un set", "Lo que recibes, claro", ["Set", "Completo", "Listo"]),
    (r"precise|preciso|精细|fine|line|línea", "Trazo preciso", "Control en cada detalle", ["Preciso", "Fino", "Nítido"]),
]

_FALLBACK_HEADLINES_ES = (
    ("Hecho para tu rutina", "El beneficio principal, claro", ["Claro", "Útil", "Real"]),
    ("Tu razón para elegirlo", "Se entiende en un vistazo", ["Razón", "Claro", "Compra"]),
    ("El beneficio que buscas", "Pensado para el uso diario", ["Beneficio", "Diario", "Útil"]),
    ("Resultado que se nota", "Sin promesas vacías", ["Se nota", "Claro", "Real"]),
    ("Claridad al elegir", "Producto y beneficio juntos", ["Claro", "Directo", "Útil"]),
    ("Listo para tu día", "Encaja en tu rutina", ["Listo", "Diario", "Fácil"]),
    ("Diferencia al usarlo", "El valor se entiende rápido", ["Diferencia", "Uso", "Claro"]),
    ("Elegirlo tiene sentido", "Beneficio principal visible", ["Sentido", "Visible", "Real"]),
)


def _pick_spanish_headline_from_analysis(analysis: dict | None, *, index: int = 1) -> str:
    if not isinstance(analysis, dict):
        return ""
    headlines = analysis.get("spanish_headlines") or analysis.get("spanish_customer_needs") or []
    if not isinstance(headlines, list):
        return ""
    cleaned = []
    for h in headlines:
        text = str(h or "").strip()
        if not text or len(text) > 56:
            continue
        if text.casefold() in _BANNED_GENERIC_HEADLINES_ES:
            continue
        cleaned.append(text)
    if not cleaned:
        return ""
    return cleaned[(max(index, 1) - 1) % len(cleaned)][:56]


def _headline_es_from_claim(
    claim: str,
    *,
    analysis: dict | None = None,
    index: int = 1,
) -> tuple[str, str, list[str], str]:
    """按真实卖点生成西语短标题，避免全站复用同一句。返回 (hl_es, sub_es, bullets, hl_en)。"""
    from_analysis = _pick_spanish_headline_from_analysis(analysis, index=index)
    if from_analysis:
        # 禁止 Beneficio/Claro/Real 占位；按标题语义给具体副句/要点
        blob = f"{from_analysis} {claim or ''}".lower()
        if re.search(r"probi", blob, re.I):
            sub, bullets = (
                "Cuidado con probióticos para una higiene bucal que se siente distinta.",
                ["Fórmula probiótica", "Equilibrio bucal", "Uso diario"],
            )
        elif re.search(r"blanc|blanque|luminos|brill", blob, re.I):
            sub, bullets = (
                "Ayuda a una sonrisa más luminosa con el cepillado de cada día.",
                ["Aspecto más blanco", "Brillo suave", "Uso cotidiano"],
            )
        elif re.search(r"aliento|fresc|menta", blob, re.I):
            sub, bullets = (
                "Deja un aliento más fresco para hablar y sonreír con confianza.",
                ["Aliento más neutro", "Frescura mentolada", "Sensación limpia"],
            )
        else:
            sub, bullets = (
                f"{from_analysis}: un beneficio concreto que se nota en el uso diario.",
                ["Limpieza clara", "Sensación fresca", "Hábito sencillo"],
            )
        return (from_analysis, sub[:110], bullets, (claim or from_analysis)[:48])

    blob = f"{claim} ".lower()
    for pattern, hl, sub, bullets in _CLAIM_HEADLINE_RULES:
        if re.search(pattern, blob, re.I):
            return hl, sub, bullets, (claim or hl)[:48]

    # 稳定哈希轮换：同一卖点标题稳定，不同卖点不同标题（避免进程间 hash 随机）
    import hashlib

    digest = hashlib.md5(((claim or "").strip().casefold() or f"idx-{index}").encode("utf-8")).hexdigest()
    seed = int(digest[:8], 16)
    hl, sub, bullets = _FALLBACK_HEADLINES_ES[seed % len(_FALLBACK_HEADLINES_ES)]
    # 若卖点很短且像西/葡，直接当标题（比万能句更好）
    raw = (claim or "").strip()
    if 3 <= len(raw) <= 40 and re.search(r"[áéíóúñü]|^(el|la|un|una|tu|más|sin)\b", raw, re.I):
        hl = raw[:56]
    return hl, sub, bullets, (claim or hl)[:48]


def _dynamic_stated_claim_point(
    claim: str,
    *,
    noun: str,
    who: str,
    index: int,
    analysis: dict | None = None,
) -> dict:
    short = claim[:36]
    frames = [1, 6, 3] if index == 1 else [6, 3, 5]
    hl_es, sub_es, bullets_es, hl_en = _headline_es_from_claim(claim, analysis=analysis, index=index)
    pt = _P(
        id=f"stated_claim_{index}",
        kind="experience" if index > 1 else "style",
        evidence="claim",
        strength=4 if index == 1 else 3,
        frames=frames,
        name_zh=f"已声明卖点：{short}",
        feature_zh=claim,
        function_zh="把已声明的卖点落到单图证明",
        benefit_zh="买家看到的承诺与包装/文案一致，更可信",
        motive_zh="想确认写出来的卖点是否靠谱",
        pain_zh="怕图上文案和包装对不上",
        hl_es=hl_es,
        hl_en=hl_en or "the stated benefit made visible",
        sub_es=sub_es,
        bullets_es=bullets_es,
        visual_en=(
            f"a clear visual proof moment for «{short}» on {{product}}, "
            "without numbers or medical-style claims"
        ),
        scene_en="clean commercial set matching how {product} is used",
        camera_en="product-forward medium shot, benefit readable without clutter",
        person_en="",
        confirm_re=re.escape(claim[:24]) if len(claim) >= 4 else "",
    )
    pt["evidence_level"] = "confirmed"
    pt["evidence_zh"] = EV_LABEL_ZH["confirmed"]
    return _fill_product_tokens(pt, noun=noun, who=who)


def _core_benefit_hero_point(analysis: dict, *, noun: str, who: str, claim: str = "") -> dict:
    """包装消费品主图：用已验证购买理由，而不是「看得清」。"""
    short = (claim or analysis.get("primary_function") or "oral clean feel")[:48]
    short = str(short).strip() or "the verified product benefit"
    hl_es, sub_es, bullets_es, hl_en = _headline_es_from_claim(short, analysis=analysis, index=1)
    pt = _P(
        id="core_benefit_hero",
        kind="style",
        strength=4,
        frames=[1],
        name_zh="核心购买理由（主图）",
        feature_zh=short,
        function_zh="主图同时完成识别 + 最强购买理由",
        benefit_zh="三秒内既认出商品，又理解为什么值得点开",
        motive_zh="想立刻知道这款解决什么问题",
        pain_zh="主图只有外观，看不出买它的理由",
        hl_es=hl_es,
        hl_en=hl_en or "the key benefit at a glance",
        sub_es=sub_es,
        bullets_es=bullets_es,
        visual_en=(
            f"hero of {{product}} filling 55–70% of frame; packaging readable; "
            f"visual story supports «{short}» without inventing medical claims"
        ),
        scene_en="bold commercial stage that keeps the SKU dominant",
        camera_en="angle that best reveals the real pack structure; not a forced generic 45°",
        person_en="",
    )
    pt["evidence_level"] = "confirmed" if claim else "inferred"
    pt["evidence_zh"] = EV_LABEL_ZH[pt["evidence_level"]]
    return _fill_product_tokens(pt, noun=noun, who=who)


def build_selling_point_pool(analysis: dict, user_prompt: str = "") -> dict[str, Any]:
    """返回 {category, points, excluded}。points 已带证据等级。"""
    cat = detect_selling_point_category(analysis, user_prompt) or "generic"
    templates = _KB.get(cat) or _KB["generic"]

    strong = _strong_blob(analysis, user_prompt)
    medium = _medium_blob(analysis)
    who = _who(analysis)
    noun = _product_noun_en(analysis)
    multi_color = _sellable_colorway_count(analysis) >= 2
    packaged = cat == "generic" and _is_packaged_consumable(analysis, user_prompt)
    claims = _stated_claim_texts(analysis, user_prompt) if cat == "generic" else []
    points: list[dict] = []
    excluded: list[dict] = []

    for tpl in templates:
        pt = dict(tpl)
        # generic 单色：不上 colorway（避免牙膏出现「配色/三角度当颜色」）；鞋包仍可走单色三角度
        if pt["id"] == "colorway" and not multi_color and cat == "generic":
            continue
        # 包装消费品：主图不用「看得清」当购买理由
        if pt["id"] == "hero_look" and packaged:
            continue
        cond = pt.get("condition_re") or ""
        if cond and not re.search(cond, f"{strong} {medium}", re.I):
            continue

        ev = pt["evidence"]
        if ev == "claim":
            cre = pt.get("confirm_re") or ""
            if cre and re.search(cre, strong, re.I):
                level = "confirmed"
            elif cre and re.search(cre, medium, re.I):
                level = "supported"
            else:
                pt["evidence_level"] = "excluded"
                excluded.append(pt)
                continue
        elif ev == "inferred":
            level = "inferred"
        else:
            level = "visible"
        pt["evidence_level"] = level
        pt["evidence_zh"] = EV_LABEL_ZH[level]
        pt = _fill_product_tokens(pt, noun=noun, who=who)

        if pt["id"] == "colorway":
            pt["multi_colorway"] = True
            pt["visual_en"] = (
                f"only the uploaded sellable colourways of {noun} lined up from above, staggered — "
                "never invent colours that were not in the reference uploads"
            )
        # 鞋包专库里的 colorway 单色逻辑仍走下方（仅 generic 跳过了单色）
        points.append(pt)

    # 鞋包专库：保留原单色 colorway 文案改写
    if cat in ("slippers", "shoes", "bags"):
        for pt in points:
            if pt.get("id") != "colorway":
                continue
            multi = _sellable_colorway_count(analysis) >= 2
            pt["multi_colorway"] = multi
            if not multi:
                pt["hl_es"] = "Un tono que combina con todo"
                pt["hl_en"] = "a shade that goes with everything"
                pt["sub_es"] = "Mira el color tal como es"
                pt["bullets_es"] = ["Color tal cual", "Fácil de combinar", "Tono versátil"]
                pt["visual_en"] = (
                    f"ONLY the uploaded single colourway of {noun}: the same unit shown from three angles "
                    "in a row (front three-quarter, side, sole) — never invent extra colours"
                )
                pt["scene_en"] = "seamless studio surface matching the set backdrop colour"
                pt["name_zh"] = "颜色与款式一目了然（单色）"

    # generic：已声明卖点 + 包装消费品核心购买理由主图
    if cat == "generic":
        for i, claim in enumerate(claims[:2], start=1):
            points.append(
                _dynamic_stated_claim_point(
                    claim, noun=noun, who=who, index=i, analysis=analysis
                )
            )
        if packaged:
            points.append(
                _core_benefit_hero_point(
                    analysis, noun=noun, who=who, claim=(claims[0] if claims else "")
                )
            )
            # 确保有 purchase_support（模板已有；若被过滤则补一条）
            if not any(p.get("id") == "purchase_support" for p in points):
                for tpl in _GENERIC_POINTS:
                    if tpl["id"] == "purchase_support":
                        pt = _fill_product_tokens(dict(tpl), noun=noun, who=who)
                        pt["evidence_level"] = "visible"
                        pt["evidence_zh"] = EV_LABEL_ZH["visible"]
                        points.append(pt)
                        break

    return {"category": cat, "points": points, "excluded": excluded}


def _category_label_zh(cat: str, analysis: dict | None = None) -> tuple[str, str]:
    base = CATEGORY_LABEL_ZH.get(cat) or CATEGORY_LABEL_ZH["generic"]
    if cat != "generic" or not isinstance(analysis, dict):
        return base
    fine = (
        str(analysis.get("category") or "").strip()
        or str(analysis.get("product_name_zh") or "").strip()
        or str(analysis.get("product_name_en") or "").strip()
    )
    if fine:
        return ("商品", fine[:24])
    return base


# ───────────────────────── 分发 ─────────────────────────


def _score(pt: dict, idx: int, prefs: list[str]) -> int:
    kind = pt["kind"]
    if kind in prefs:
        rank = (len(prefs) - prefs.index(kind)) * 10
    else:
        rank = 0
    s = rank + (6 if idx in pt.get("frames", []) else 0)
    s += int(pt.get("strength", 2)) * 2 + EV_RANK.get(pt.get("evidence_level", "inferred"), 1)
    pid = str(pt.get("id") or "")
    # 主图优先已验证购买理由；图8优先规格决策，而不是外观/配色
    if idx == 1 and pid in ("core_benefit_hero", "stated_claim_1"):
        s += 20
    if idx == 1 and pid == "hero_look":
        s -= 12
    if idx == 8 and pid == "purchase_support":
        s += 18
    if idx == 8 and pid == "colorway" and not pt.get("multi_colorway"):
        s -= 15
    return s


def distribute_selling_points(plan: dict, pool: dict) -> dict[int, dict]:
    shots = {int(s.get("index") or 0): s for s in plan.get("shots") or [] if isinstance(s, dict)}
    points = list(pool["points"])
    used: set[str] = set()
    assign: dict[int, dict] = {}
    # V2 + Info Matrix：图3/5/6/9 严禁复用同一卖点；experience 不得铺满 4+6+7+9
    hard_mutex_frames = {1, 3, 5, 6, 8, 9}
    experience_frames_used = 0
    max_experience_frames = 2

    for idx in ASSIGN_ORDER:
        shot = shots.get(idx)
        if not shot:
            continue
        prefs = _frame_prefs(idx, shot)
        # Info Matrix 主题优先
        matrix_kinds = shot.get("allowed_point_kinds")
        if isinstance(matrix_kinds, list) and matrix_kinds:
            prefs = [str(k) for k in matrix_kinds if str(k).strip()]
        theme = (shot.get("info_theme_id") or "").strip()
        if _is_material_frame(shot) or theme in (
            "structure_macro",
            "texture_macro",
            "paste_orifice",
            "fabric_macro",
            "hardware_stitch",
            "verified_ingredient",
            "ports_controls",
        ):
            prefs = ["material", "structure", "function"]
        if idx == 8 or theme == "spec_decision":
            prefs = ["spec", "structure"]
        if idx == 3 or theme == "core_benefit":
            prefs = ["experience", "style", "function"]
        if idx == 5 or theme in ("paste_orifice", "texture_macro", "structure_macro"):
            prefs = ["material", "structure", "function"]
        if idx == 6 or theme == "felt_benefit":
            prefs = ["experience", "function"]
        # V3.1：usage_steps 必须独立，禁止与 conversion/kit 共用 spec 优先（否则图7变成「Lo esencial…」）
        if theme == "usage_steps":
            prefs = ["function", "experience"]
        elif theme in ("kit_contents",):
            prefs = ["spec", "function", "structure"]
        elif theme in ("conversion_close", "claim_summary") or idx == 9:
            prefs = ["lifestyle", "experience", "function", "style"]
        if theme in ("operate_hands", "correct_use", "capacity_load", "job_result"):
            prefs = ["function", "experience"]

        avail = [p for p in points if p["id"] not in used]
        # 限制 experience 类占镜数量
        if experience_frames_used >= max_experience_frames and idx in (4, 6, 7, 9):
            non_exp = [p for p in avail if p.get("kind") != "experience"]
            if non_exp:
                avail = non_exp
                prefs = [k for k in prefs if k != "experience"] or ["function", "structure", "spec"]

        # 图1：优先已验证卖点
        if idx == 1:
            preferred = [
                p
                for p in avail
                if str(p.get("id") or "").startswith("stated_claim")
                or p.get("id") == "core_benefit_hero"
            ]
            if preferred:
                avail = preferred + [p for p in avail if p not in preferred]

        # V3.1：主题绑定优先 point id
        from generation.services.listing_display_copy import THEME_PREFERRED_POINT_IDS

        theme_ids = THEME_PREFERRED_POINT_IDS.get(theme) or ()
        if theme_ids:
            ranked = [p for p in avail if p.get("id") in theme_ids]
            if ranked:
                # 按 theme_ids 顺序
                order = {pid: i for i, pid in enumerate(theme_ids)}
                ranked.sort(key=lambda p: order.get(str(p.get("id")), 99))
                avail = ranked + [p for p in avail if p not in ranked]

        in_pref = [p for p in avail if p["kind"] in prefs]
        # usage_steps / spec：若有主题命中 id，直接用
        if theme_ids:
            hit = [p for p in avail if p.get("id") in theme_ids]
            if hit:
                in_pref = hit
        pick_from = in_pref or avail
        duplicate = False
        if not pick_from:
            if idx in hard_mutex_frames and avail:
                pick_from = avail
            else:
                pick_from = [p for p in points if p["kind"] in prefs] or points
                duplicate = True
        if not pick_from:
            continue
        best = max(pick_from, key=lambda p: _score(p, idx, prefs))
        # 主题命中时优先第一个 theme id
        if theme_ids:
            for pid in theme_ids:
                cand = next((p for p in pick_from if p.get("id") == pid), None)
                if cand:
                    best = cand
                    break
        picked = dict(best)
        picked["duplicate"] = duplicate
        picked["off_preference"] = (best["kind"] not in prefs) and not duplicate
        picked["info_theme_id"] = theme
        assign[idx] = picked
        if not duplicate:
            used.add(best["id"])
        if best.get("kind") == "experience" and idx in (4, 6, 7, 9):
            experience_frames_used += 1
    return assign


def coverage_report(pool: dict, assign: dict[int, dict]) -> dict[str, Any]:
    assigned_ids = {p["id"] for p in assign.values()}
    core = [p for p in pool["points"] if int(p.get("strength", 2)) >= 3]
    missing_core = [p for p in core if p["id"] not in assigned_ids]
    dup = [idx for idx, p in assign.items() if p.get("duplicate")]
    ids = [p["id"] for p in assign.values()]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    return {
        "missing_core_zh": [p["name_zh"] for p in missing_core],
        "duplicate_frames": sorted(dup),
        "repeated_ids": repeated,
        "assigned": {idx: p["id"] for idx, p in sorted(assign.items())},
    }


# ───────────────────────── 营销任务单 ─────────────────────────


def _lang_mode(plan: dict) -> str:
    from generation.services.listing_copy_language import is_portuguese_listing
    from generation.services.listing_usp_distribution import _uses_spanish_copy

    if is_portuguese_listing(plan):
        return "pt"
    if _uses_spanish_copy(plan):
        return "es"
    return "other"


def _evidence_grade_letter(level: str | None) -> str:
    """A=可直接观察 B=用户/包装参数 C=有依据功能 D=推断 E=禁止。"""
    return {
        "visible": "A",
        "confirmed": "B",
        "supported": "C",
        "inferred": "D",
        "excluded": "E",
    }.get(str(level or "").strip(), "D")


def _evidence_rule_en(pt: dict) -> str:
    lvl = pt.get("evidence_level")
    grade = _evidence_grade_letter(lvl)
    if lvl in ("visible",) or grade == "A":
        return (
            f"Evidence grade {grade}: visible structural fact. Show it truthfully; "
            "do not add any benefit that is not visible."
        )
    if lvl == "inferred" or grade == "D":
        return (
            f"Evidence grade {grade}: reasonable inference from structure. Show it as a behavior or moment, "
            "never as a lab-style performance claim, never with numbers."
        )
    if grade == "E" or lvl == "excluded":
        return (
            f"Evidence grade {grade}: FORBIDDEN claim. Do not visualise or print this benefit."
        )
    return (
        f"Evidence grade {grade}: stated by the seller or the packaging. You may present it, "
        "but never add numbers, certifications, or medical-style promises."
    )


def _build_task(idx: int, pt: dict, shot: dict, plan: dict, mode: str) -> dict[str, Any]:
    goal_zh, goal_en = FRAME_GOALS.get(idx, ("", ""))
    hl_es = pt["hl_es"]
    if mode == "pt":
        from generation.services.listing_copy_language import localize_on_image_line

        hl_es = localize_on_image_line(hl_es, plan) or hl_es
    en_pair = _EN.get(pt["id"])
    if not en_pair and str(pt.get("id") or "").startswith("stated_claim"):
        en_pair = _EN.get("stated_claim")
    if not en_pair:
        en_pair = (pt.get("hl_en") or pt["id"], pt.get("benefit_zh") or "")
    task = {
        "index": idx,
        "point_id": pt["id"],
        "point_name_zh": pt["name_zh"],
        "kind": pt["kind"],
        "name_en": en_pair[0],
        "benefit_en": en_pair[1],
        "evidence_level": pt.get("evidence_level"),
        "evidence_zh": pt.get("evidence_zh"),
        "goal_zh": goal_zh,
        "goal_en": goal_en,
        "feature_zh": pt["feature_zh"],
        "function_zh": pt["function_zh"],
        "benefit_zh": pt["benefit_zh"],
        "motive_zh": pt["motive_zh"],
        "pain_zh": pt.get("pain_zh") or "",
        # 消费者看完后的认知（优先 Frame Registry；此处先放利益句，registry 会覆盖复读）
        "consumer_takeaway_zh": pt.get("benefit_zh") or "",
        "consumer_takeaway_en": en_pair[1] or "",
        "evidence_grade": _evidence_grade_letter(pt.get("evidence_level")),
        "visual_en": pt["visual_en"],
        "scene_en": pt["scene_en"],
        "camera_en": pt["camera_en"],
        "person_en": pt.get("person_en") or "",
        "headline_es": hl_es,
        "headline_en": pt.get("hl_en") or "",
        "duplicate": bool(pt.get("duplicate")),
    }
    return task


def _scene_with_user_backdrop(scene_en: str, plan: dict, shot: dict) -> str:
    """用户指定了背景色：场景只保留“在哪里/什么道具”，墙面与背板统一为用户色。"""
    from generation.services.background_color import (
        describe_background,
        get_background_directive,
        is_white_catalog_shot,
        neutralize_scene_for_backdrop,
    )

    d = get_background_directive(plan)
    if not d or is_white_catalog_shot(shot, plan):
        return scene_en
    return neutralize_scene_for_backdrop(scene_en, describe_background(d))


def _task_block_en(task: dict, plan: dict, shot: dict, roster: dict[int, dict]) -> str:
    if not isinstance(task, dict):
        return ""
    try:
        idx = int(task.get("index") or shot.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    others = "; ".join(
        f"#{i}={(t or {}).get('name_en') or (t or {}).get('point_name_zh') or 'point'}"
        for i, t in sorted((roster or {}).items())
        if i != idx and isinstance(t, dict)
    )
    name = (task.get("name_en") or task.get("point_name_zh") or "verified product point").strip()
    benefit = (task.get("benefit_en") or task.get("benefit_zh") or "the verified benefit").strip()
    goal = (task.get("goal_en") or task.get("goal_zh") or "Prove one selling point").strip()
    visual = (task.get("visual_en") or "show the hero SKU clearly").strip()
    scene = (task.get("scene_en") or "clean commercial setting").strip()
    camera = (task.get("camera_en") or "commercial product angle").strip()
    person = (task.get("person_en") or "").strip()
    takeaway = (task.get("consumer_takeaway_en") or benefit or "").strip()
    lines = [
        f"MARKETING TASK — Frame {idx}. Mission: {goal}.",
        f"THE ONE SELLING POINT THIS FRAME PROVES: «{name}» — {benefit}.",
        f"SHOW IT BY: {visual}.",
        f"CONSUMER TAKEAWAY: after this frame the buyer should conclude — {takeaway}.",
        f"SCENE: {_scene_with_user_backdrop(scene, plan, shot)}.",
        f"CAMERA: {camera}.",
    ]
    if person:
        lines.append(f"PERSON: {person}.")
    elif idx in (1, 3, 5, 8):
        lines.append("PERSON: none — product and setting only.")
    lines.append(_evidence_rule_en(
        {"evidence_level": task.get("evidence_level")}
    ))
    diff = FRAME_DIFFERS_EN.get(idx)
    if diff:
        lines.append(f"DIFFERENT FROM OTHER FRAMES: {diff}")
    if others:
        lines.append(f"Other frames own other selling points ({others}); do not restate them here.")
    return " ".join(lines)


def _apply_copy(shot: dict, task: dict, pt: dict, plan: dict, mode: str) -> None:
    idx = task["index"]
    hl = task["headline_es"]
    # V3.1：拦截元文案标题，留给 display_copy 层重写
    if (hl or "").strip().casefold() in _BANNED_GENERIC_HEADLINES_ES:
        from generation.services.listing_display_copy import (
            _THEME_FALLBACK_ES,
            extract_net_content_label,
            is_meta_headline,
        )

        theme = (shot.get("info_theme_id") or "").strip()
        if theme == "spec_decision":
            hl = extract_net_content_label(plan.get("product_analysis") or {}, plan.get("user_prompt") or "")
        elif theme == "usage_steps":
            hl = "Modo de uso"
        else:
            from generation.services.listing_display_copy import _fallback_for_family, resolve_copy_family
            from generation.services.listing_llm_display_copy import is_universal_filler

            fam = resolve_copy_family(plan.get("product_analysis") or {}, plan.get("user_prompt") or "")
            hl = _THEME_FALLBACK_ES.get(theme) or _fallback_for_family(fam, theme) or "Producto real"
            if is_meta_headline(str(hl)) or is_universal_filler(str(hl)):
                hl = _fallback_for_family(fam, theme) or "Producto real"
        task["headline_es"] = hl
    if mode == "other":
        shot["selling_point_headline_concept_en"] = task["headline_en"]
        return

    sub = pt.get("sub_es") or ""
    bullets = list(pt.get("bullets_es") or [])[:3]
    if mode == "pt":
        from generation.services.listing_copy_language import localize_on_image_line

        sub = localize_on_image_line(sub, plan) or sub
        bullets = [localize_on_image_line(b, plan) or b for b in bullets]

    shot["assigned_primary_message_es"] = hl
    shot["key_message_es"] = hl
    shot["prompt_es"] = hl
    shot["headline_es"] = hl[:56]
    shot["exclusive_usp_en"] = f"Frame {idx} owns selling point «{task['name_en']}»: {task['headline_en']}"

    if idx == 4:
        from generation.services.listing_copy_language import frame4_caption_lock_en

        lock = frame4_caption_lock_en(plan, hl)
        shot["subhead_es"] = ""
        shot["icon_bullets_es"] = []
        shot["on_image_text_density"] = "caption"
        shot["frame4_no_text_lock_en"] = lock
        shot["on_image_text_layout_en"] = lock
        shot["usp_message_lock"] = lock
        shot["on_image_text_required_en"] = lock
        shot["on_image_text_non_negotiable_en"] = lock
        return

    from generation.services.listing_tk_frame_role import MEDIUM_RICH_LAYOUT_EN

    shot["subhead_es"] = sub[:60]
    shot["icon_bullets_es"] = [b[:28] for b in bullets]
    req = (
        f"MANDATORY RICH TYPOGRAPHY — Headline «{shot['headline_es']}»; "
        f"Subhead «{shot['subhead_es']}»; icons {shot['icon_bullets_es']}. "
        f"{MEDIUM_RICH_LAYOUT_EN}"
    )
    shot["on_image_text_required_en"] = req
    shot["on_image_text_non_negotiable_en"] = req
    shot["usp_message_lock"] = (
        f"USP MESSAGE LOCK — Primary line for this frame only: «{hl}». "
        "Typography must be readable and dominant vs background."
    )


def apply_selling_point_engine(plan: dict, *, job=None) -> dict:
    """TK 九图：卖点池 → 分发 → 每图营销任务单。全品类（鞋包专库 + 其余 generic）。"""
    if not isinstance(plan, dict):
        return plan
    if (plan.get("plan_template") or "").strip() != "tk_mx_ecommerce_9":
        return plan

    analysis = dict(plan.get("product_analysis") or {})
    user_prompt = (plan.get("user_prompt") or "")[:1500]
    if job is not None and not user_prompt:
        user_prompt = (getattr(job, "prompt", None) or "")[:1500]
    pool = build_selling_point_pool(analysis, user_prompt)
    if not pool["category"] or not pool["points"]:
        return plan

    assign = distribute_selling_points(plan, pool)
    if not assign:
        return plan

    mode = _lang_mode(plan)
    roster = {}
    tasks: dict[int, dict] = {}
    shots_by_idx = {int(s.get("index") or 0): s for s in plan.get("shots") or [] if isinstance(s, dict)}
    cat_label = _category_label_zh(pool["category"], analysis)

    for idx, pt in assign.items():
        shot = shots_by_idx.get(idx)
        if not shot:
            continue
        tasks[idx] = _build_task(idx, pt, shot, plan, mode)
        roster[idx] = tasks[idx]

    # 图4 若走 before/after 转化路由，不交给营销任务整段接管（避免冲掉对比契约）
    f4_variant = (plan.get("frame4_variant_id") or "").strip()
    takeover = {6, 7}
    if f4_variant != "before_after_visual":
        takeover.add(4)
    TAKEOVER = takeover
    for idx, task in tasks.items():
        shot = shots_by_idx[idx]
        pt = assign[idx]
        material_frame = _is_material_frame(shot)
        shot["marketing_task"] = task
        shot["selling_point_id"] = pt["id"]
        shot["marketing_pillar_zh"] = task["goal_zh"]
        shot["image_goal_zh"] = (
            f"{task['goal_zh']}｜主卖点：{task['point_name_zh']}（{task['evidence_zh']}）"
        )
        shot["scene_zh"] = f"{task['benefit_zh']}"
        shot["consumer_question"] = task["motive_zh"]
        shot["marketing_task_camera_locked"] = True
        shot["orientation_lock"] = task["camera_en"]
        shot["placement_lock"] = (
            f"PLACEMENT — follow this frame's marketing task: {task['visual_en']}."
        )
        shot["product_pose_lock_en"] = f"PRODUCT POSE — {task['visual_en']}."

        # 人物：Info Matrix human_budget 优先，禁止 4/6/7/9 一律 full
        budget = (shot.get("human_budget") or "").strip().lower()
        if budget == "none" or idx in (1, 3, 5, 8):
            shot["human_cast_mode"] = "none"
            shot["human_cast_mandatory"] = False
            shot.pop("human_cast_mandatory_en", None)
            shot["marketing_task_person_locked"] = True
        elif budget == "hands":
            shot["human_cast_mode"] = "hands"
            shot["human_cast_mandatory"] = False
            shot["human_cast_mandatory_en"] = (
                "HANDS ONLY — " + (task.get("person_en") or "Hands using the SKU.") + "."
            )
            shot["marketing_task_person_locked"] = True
            shot.pop("fashion_model_pose_lock_en", None)
        elif budget == "partial":
            shot["human_cast_mode"] = "partial"
            shot["human_cast_mandatory"] = False
            if task.get("person_en"):
                shot["human_cast_mandatory_en"] = "PARTIAL HUMAN — " + task["person_en"] + "."
            shot["marketing_task_person_locked"] = True
            shot.pop("fashion_model_pose_lock_en", None)
        elif budget == "full" or (task["person_en"] and idx in (4, 6, 7, 9) and not budget):
            shot["human_cast_mode"] = "full"
            shot["human_cast_mandatory"] = True
            shot["human_cast_mandatory_en"] = "MANDATORY HUMAN — " + (task.get("person_en") or "Target buyer with SKU.") + "."
            shot["marketing_task_person_locked"] = True
            shot.pop("fashion_model_pose_lock_en", None)
        # 姿态主题：矩阵 pose 覆盖营销任务 pose 复读
        pose_theme = (shot.get("product_pose_theme") or "").strip()
        if pose_theme:
            shot["product_pose_lock_en"] = (
                f"PRODUCT POSE THEME — {pose_theme}. Follow Info Matrix pose; "
                f"marketing visual cue: {task['visual_en']}. "
                "Do not keep every frame as the same upright packshot."
            )

        if not material_frame:
            _apply_copy(shot, task, pt, plan, mode)
            shot["marketing_task_lock_en"] = _task_block_en(task, plan, shot, roster)
        else:
            shot["marketing_task_lock_en"] = ""
            shot["selling_point_headline_concept_en"] = task["headline_en"]

        # 主图：钉死已分配卖点，禁止模型从包装 OCR 另编一句
        if idx == 1 and not material_frame:
            claim = (task.get("headline_es") or task.get("headline_en") or "").strip()
            # 拦历史万能句：若仍落到禁用标题，按卖点重算
            if claim.casefold() in _BANNED_GENERIC_HEADLINES_ES:
                regen_hl, _, _, _ = _headline_es_from_claim(
                    str(pt.get("feature_zh") or pt.get("name_zh") or claim),
                    analysis=analysis,
                    index=1,
                )
                if regen_hl and regen_hl.casefold() not in _BANNED_GENERIC_HEADLINES_ES:
                    claim = regen_hl
                    task["headline_es"] = claim
                    shot["headline_es"] = claim[:56]
                    shot["marketing_task"] = task
            shot["hero_verified_claim_lock_en"] = (
                "VERIFIED HERO CLAIM — Index 1 on-image claim is already assigned by Product Intelligence. "
                f"Render exactly: «{claim}». "
                "Do NOT invent a different headline from packaging OCR. "
                "Copy density: one headline + one short subline + 2–3 proof tags only."
            )
            impact = (shot.get("hero_visual_impact_lock") or "").strip()
            if claim and "VERIFIED HERO CLAIM" not in impact:
                shot["hero_visual_impact_lock"] = f"{impact} {shot['hero_verified_claim_lock_en']}".strip()

        if idx in TAKEOVER and not material_frame:
            shot["marketing_task_owns_prompt"] = True
        else:
            shot.pop("marketing_task_owns_prompt", None)

        # 图 8 / colorway：单色 SKU 禁止多色并排
        if pt.get("id") == "colorway" and not pt.get("multi_colorway"):
            shot["sku_single_colorway_lock_en"] = (
                "SINGLE SKU ONLY — Only the uploaded colour. "
                "Three angles of the same unit are OK; inventing other colourways is forbidden."
            )
            neg = (shot.get("negative_extra") or "").strip()
            if "invented colorways" not in neg.lower():
                from generation.services.fashion_accessories import FRAME8_INVENTED_COLORWAY_NEGATIVE

                shot["negative_extra"] = f"{neg}, {FRAME8_INVENTED_COLORWAY_NEGATIVE}".strip(", ")

    cov = coverage_report(pool, assign)
    plan["selling_point_engine"] = {
        "version": ENGINE_VERSION,
        "category": pool["category"],
        "category_label_zh": "/".join(cat_label),
        "points": [
            {k: p[k] for k in ("id", "name_zh", "kind", "evidence_level", "evidence_zh", "benefit_zh")}
            for p in pool["points"]
        ],
        "excluded": [
            {"id": p["id"], "name_zh": p["name_zh"], "need_zh": f"请补充：{p['name_zh']}的依据（写在提示词或包装上）"}
            for p in pool["excluded"]
        ],
        "coverage": cov,
    }
    _upgrade_function_profile(plan, pool, cat_label=cat_label)
    plan["selling_point_preview_zh"] = format_selling_point_preview(plan, tasks)
    return plan


def _upgrade_function_profile(
    plan: dict, pool: dict, *, cat_label: tuple[str, str] | None = None
) -> None:
    analysis = dict(plan.get("product_analysis") or {})
    profile = analysis.get("product_function_profile")
    if not isinstance(profile, dict) or profile.get("user_locked"):
        return
    cat = pool["category"]
    l1, l2 = cat_label or _category_label_zh(cat, analysis)
    profile = dict(profile)
    profile["category_l1"] = l1
    profile["category_l2"] = l2
    profile["identity_name"] = profile.get("identity_name") if profile.get("product_named") and profile.get("identity_name") and profile.get("identity_name") != "上传的商品" else l2
    visible = [p["name_zh"] for p in pool["points"] if p.get("evidence_level") == "visible"]
    inferred = [p["name_zh"] for p in pool["points"] if p.get("evidence_level") in ("inferred", "supported")]
    confirmed = [p["name_zh"] for p in pool["points"] if p.get("evidence_level") == "confirmed"]
    profile["inferred_selling_points"] = (confirmed + inferred + visible)[:8]
    profile["verified_facts"] = (profile.get("verified_facts") or [])[:2] + [
        "可见结构：" + "、".join(visible[:4])
    ]
    profile["image_direction"] = (
        "按卖点分图：结构/材质特写、使用演示、生活方式、颜色款式"
        if cat == "generic"
        else "按卖点分图：结构/材质特写、穿着体验、生活方式、颜色款式"
    )
    profile["selling_point_engine"] = True
    analysis["product_function_profile"] = profile
    plan["product_analysis"] = analysis


def format_selling_point_preview(plan: dict, tasks: dict[int, dict] | None = None) -> str:
    eng = plan.get("selling_point_engine") or {}
    if not eng:
        return ""
    lines = [f"【卖点挖掘与分发 · {eng.get('category_label_zh')}】"]
    pts = eng.get("points") or []
    if pts:
        lines.append("- 可用卖点（特征→利益，附证据）：")
        for p in pts:
            lines.append(f"  · {p['name_zh']}（{p['evidence_zh']}）→ {p['benefit_zh']}")
    ex = eng.get("excluded") or []
    if ex:
        lines.append(
            "- 未采用（缺依据，不会写进画面文案）："
            + "、".join(e["name_zh"] for e in ex)
            + "。如果产品确实具备，请在提示词里写明，我会纳入。"
        )
    if tasks is None:
        tasks = {}
        for s in plan.get("shots") or []:
            t = s.get("marketing_task")
            if isinstance(t, dict):
                tasks[int(s.get("index") or 0)] = t
    if tasks:
        lines.append("- 每张图的营销任务：")
        for idx in sorted(tasks):
            t = tasks[idx]
            who = "有人" if t.get("person_en") else "无人"
            flag = "（复用）" if t.get("duplicate") else ""
            lines.append(
                f"  · 第 {idx} 张｜{t['goal_zh']}｜卖点：{t['point_name_zh']}{flag}｜{who}｜标题：{t['headline_es']}"
            )
    cov = eng.get("coverage") or {}
    miss = cov.get("missing_core_zh") or []
    lines.append(
        "- 覆盖检查：" + ("核心卖点均已分配。" if not miss else "未分配的核心卖点：" + "、".join(miss) + "。")
    )
    rep = cov.get("repeated_ids") or []
    lines.append("- 重复检查：" + ("无重复卖点。" if not rep else "有卖点被复用：" + "、".join(rep) + "。"))
    return "\n".join(lines)


# ───────────────────────── 提示词 ─────────────────────────


def _text_instruction(shot: dict, plan: dict) -> str:
    density = (shot.get("on_image_text_density") or "").strip()
    req = (shot.get("on_image_text_required_en") or "").strip()
    if req and density != "none":
        return req
    concept = (shot.get("selling_point_headline_concept_en") or "").strip()
    if concept:
        lock = plan.get("on_image_language_lock_en") or ""
        return (
            f"ON-IMAGE TEXT — one bold headline in the on-image language of this listing expressing: "
            f"«{concept}». {lock}"
        ).strip()
    return ""


def build_marketing_task_prompt(shot: dict, plan: dict, *, attach_reference: bool = False) -> str:
    """图 4/6/7 由营销任务单完整驱动的提示词。"""
    from generation.services.listing_copy_language import on_image_language_lock_clause
    from generation.services.product_sku_guard import build_sku_anchor_block

    task = shot.get("marketing_task") or {}
    lock = (shot.get("marketing_task_lock_en") or "").strip()
    parts: list[str] = [lock]

    # 跨批次换脸换衣：任务单接管提示词时也必须带上（尤其图 7）
    cast_lock = (shot.get("model_cast_lock_en") or "").strip()
    if cast_lock and cast_lock not in lock:
        parts.insert(0, cast_lock)
    for key in (
        "human_cast_hair_en",
        "human_cast_body_en",
        "fashion_model_pose_lock_en",
        "usage_product_integrity_lock_en",
        "footwear_structure_lock_en",
        "background_mode_lock_en",
        "listing_background_strategy_en",
    ):
        block = (shot.get(key) or "").strip()
        if block and block not in " ".join(parts):
            parts.append(block)
    # 保真锁放最前：全品类使用保真 → 鞋带锁 → 背景模式
    mode_lock = (plan.get("background_mode_lock_en") or "").strip()
    if mode_lock:
        parts = [p for p in parts if p != mode_lock]
        parts.insert(0, mode_lock)
    fw_lock = (shot.get("footwear_structure_lock_en") or "").strip()
    if fw_lock:
        parts = [p for p in parts if p != fw_lock]
        parts.insert(0, fw_lock)
    usage_lock = (shot.get("usage_product_integrity_lock_en") or "").strip()
    if usage_lock:
        parts = [p for p in parts if p != usage_lock]
        parts.insert(0, usage_lock)

    lang_lock = plan.get("on_image_language_lock_en") or on_image_language_lock_clause(plan)
    text = _text_instruction(shot, plan)
    if text:
        parts.append(text)
    if lang_lock:
        parts.append(lang_lock)

    style = (plan.get("listing_style_lock_en") or "").strip()
    if style:
        parts.append(style)
    design = (plan.get("listing_design_system_en") or "").strip()
    if design:
        parts.append(design)

    from generation.services.product_sku_guard import primary_product_noun_en

    noun = plan.get("product_category_anchor_en") or primary_product_noun_en(
        plan.get("product_analysis") or {}, plan.get("user_prompt") or ""
    )
    parts.append(
        f"STRICT SKU — the hero object is ONLY {noun}. Every product shown must be this exact SKU "
        "from the reference; props must support the scene and never replace or compete with it."
    )
    if attach_reference:
        parts.append(
            "REFERENCE — The attached photo is the SKU truth (shape, colors, structure). "
            "Generate the final listing image directly; never answer with text-only refusals."
        )
    parts.append("Single photograph, square 1:1, not a collage or grid. Polished commercial photography.")
    neg = (shot.get("negative_extra") or plan.get("negative_prompt") or "").strip()
    if neg:
        parts.append(f"Avoid: {neg}")
    text = " ".join(p for p in parts if p).strip() if task else ""
    if not text:
        return ""
    from generation.services.background_color import background_color_prompt_block
    from generation.services.background_mode_enforce import solid_virtual_prompt_block

    bg_lead, bg_tail = background_color_prompt_block(shot, plan)
    if bg_lead and "BACKGROUND COLOR LOCK" not in text:
        text = f"{bg_lead} {text} {bg_tail}".strip()
    sv_lead, sv_tail = solid_virtual_prompt_block(shot, plan)
    if sv_lead and "SOLID VIRTUAL BACKGROUND LOCK" not in text:
        text = f"{sv_lead} {text} {sv_tail}".strip()
    return text
