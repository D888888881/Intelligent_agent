"""类目创意插件：换提问方式，不填死画面答案。"""

from __future__ import annotations

import re

# 七种手法里，第一版主推三种；其余作为辅助。
METHOD_LABELS_ZH = {
    "function_viz": "功能视觉化",
    "pain_viz": "痛点视觉化",
    "metaphor": "视觉隐喻",
    "space": "空间创意",
    "action": "动作创意",
    "photo_language": "摄影语言",
    "story": "视觉叙事",
}

_STORAGE_RE = re.compile(
    r"收纳|置物|整理盒|storage|organizer|rack|shelf|drawer|bin|"
    r"organizador|estante|caja\s+de\s+almacen",
    re.I,
)

CATEGORY_PLUGINS: dict[str, dict] = {
    "body_care": {
        "id": "body_care",
        "label_zh": "美妆个护",
        "core_question_zh": "它作用在哪个部位，带来什么看得见的使用感受？",
        "primary_methods": ("function_viz", "photo_language", "pain_viz"),
        "support_methods": ("metaphor", "space"),
        "allowed_visuals_zh": [
            "液体、泡沫或膏体质地特写",
            "取液、按压、涂抹动作",
            "真实使用部位",
            "浴室或洗漱台光线",
            "包装已写明的原料",
        ],
        "forbidden_visuals_zh": [
            "包装未写明的功效",
            "错误使用部位",
            "用干净脏对比冒充护理结果",
        ],
        "metaphor_ok_zh": ["水感", "泡沫质地", "柔光护理空间"],
        "metaphor_forbid_zh": ["暗示不存在的加热、微电流、红光"],
        "main_direction_templates": {
            "function_viz": (
                "用水感、泡沫或质地把核心护理任务拍出来",
                "Show the core care job through water, foam, or product texture",
            ),
            "photo_language": (
                "用特写、侧光和浅景深突出质地与瓶身",
                "Use close-up, side light, and shallow depth to show texture and the bottle",
            ),
            "pain_viz": (
                "用使用前后同一部位的真实变化表现需求",
                "Show the real change on the same body area before and after use",
            ),
        },
        "photo_language_en": (
            "Prefer close-up and medium shots, soft side light or steam-soft bathroom light, "
            "shallow depth on texture, product large in frame."
        ),
    },
    "sofa": {
        "id": "sofa",
        "label_zh": "沙发",
        "core_question_zh": "人坐上去舒不舒服？",
        "primary_methods": ("pain_viz", "action", "space"),
        "support_methods": ("photo_language", "function_viz"),
        "allowed_visuals_zh": [
            "普通硬椅坐得难受，对本沙发放松",
            "靠背、坐深、面料特写",
            "客厅前中后层次",
        ],
        "forbidden_visuals_zh": [
            "干净沙发对脏沙发",
            "治疗腰痛承诺",
            "另一件在售沙发当对比品",
        ],
        "metaphor_ok_zh": ["承托与放松", "居家停靠"],
        "metaphor_forbid_zh": ["画出不存在的医疗矫正结构"],
        "main_direction_templates": {
            "pain_viz": (
                "对比普通硬椅难受和坐进本沙发后的放松",
                "Compare stiff sitting on a plain hard chair with relaxed sitting in this sofa",
            ),
            "action": (
                "通过坐、靠、伸展表现真实坐感",
                "Show real sitting comfort through sit, lean, and settle poses",
            ),
            "space": (
                "让沙发与客厅层次互相呼应，突出本体",
                "Place the sofa in a living-room depth that keeps the product dominant",
            ),
        },
        "photo_language_en": (
            "Prefer medium and wide living-room shots, eye-level or slight low angle, "
            "soft window light, clear foreground-midground-background depth."
        ),
    },
    "sofa_cover": {
        "id": "sofa_cover",
        "label_zh": "沙发套",
        "core_question_zh": "套上之后，沙发外观怎么变？",
        "primary_methods": ("pain_viz", "function_viz", "action"),
        "support_methods": ("photo_language", "space"),
        "allowed_visuals_zh": [
            "同一只沙发未套上和套上",
            "面料花色与贴合",
            "安装过程",
        ],
        "forbidden_visuals_zh": [
            "坐感对比",
            "干净脏对比",
            "画成另一张沙发",
        ],
        "metaphor_ok_zh": ["焕新外观", "贴合包裹"],
        "metaphor_forbid_zh": ["暗示不存在的防水或医疗功能"],
        "main_direction_templates": {
            "pain_viz": (
                "同一只沙发，未套上与套上本套后的外观变化",
                "Show the same sofa bare, then fitted with this cover",
            ),
            "function_viz": (
                "突出套上后的面料、花色与贴合",
                "Highlight the fitted fabric, pattern, and snug cover fit",
            ),
            "action": (
                "展示套上与整理的真实动作",
                "Show the real action of fitting and smoothing the cover",
            ),
        },
        "photo_language_en": (
            "Prefer clear before/after sofa views, fabric close-ups, even living-room light, "
            "the cover pattern readable and dominant."
        ),
    },
    "handheld_tool": {
        "id": "handheld_tool",
        "label_zh": "手持工具",
        "core_question_zh": "它在工件上完成了什么？",
        "primary_methods": ("function_viz", "action", "photo_language"),
        "support_methods": ("pain_viz",),
        "allowed_visuals_zh": [
            "手持接触工件",
            "未完成到完成的工件结果",
            "刀头、焊点或夹持特写",
            "工位光线",
        ],
        "forbidden_visuals_zh": [
            "护理部位",
            "虚构配件功能",
            "每张都加人",
        ],
        "metaphor_ok_zh": ["精确接触", "完成瞬间"],
        "metaphor_forbid_zh": ["画成另一种工具"],
        "main_direction_templates": {
            "function_viz": (
                "把工具在工件上的真实结果拍清楚",
                "Make the real result on the workpiece unmistakable",
            ),
            "action": (
                "只在使用镜里展示手持与接触点",
                "Show grip and contact only in the in-use frames",
            ),
            "photo_language": (
                "用中景与特写交替，突出机身与接触点",
                "Alternate medium shots and close-ups on the body and contact point",
            ),
        },
        "photo_language_en": (
            "Prefer workshop medium shots and tip/contact close-ups, hard practical light, "
            "product silhouette locked to the reference."
        ),
    },
    "storage": {
        "id": "storage",
        "label_zh": "收纳家居",
        "core_question_zh": "它改善了哪一段生活空间？",
        "primary_methods": ("pain_viz", "space", "function_viz"),
        "support_methods": ("photo_language", "action"),
        "allowed_visuals_zh": [
            "凌乱到归位",
            "分类摆放",
            "开合取放",
            "承重与结构",
        ],
        "forbidden_visuals_zh": [
            "伪造容量",
            "看不出结构的假整齐",
        ],
        "metaphor_ok_zh": ["空间秩序", "模块组合"],
        "metaphor_forbid_zh": ["暗示不存在的自动收纳机制"],
        "main_direction_templates": {
            "pain_viz": (
                "用真实凌乱到归位表现收纳价值",
                "Show real clutter becoming ordered storage",
            ),
            "space": (
                "用空间层次和分类摆放突出利用率",
                "Use spatial layers and sorted placement to show usable capacity",
            ),
            "function_viz": (
                "拍清开合、取放与承重结构",
                "Show opening, access, and load-bearing structure clearly",
            ),
        },
        "photo_language_en": (
            "Prefer top-down and three-quarter home shots, even daylight, "
            "clear before/after organization and readable compartments."
        ),
    },
    "generic": {
        "id": "generic",
        "label_zh": "通用商品",
        "core_question_zh": "它最核心的用途，怎样用画面说清楚？",
        "primary_methods": ("function_viz", "photo_language", "pain_viz"),
        "support_methods": ("space",),
        "allowed_visuals_zh": [
            "完整外观",
            "真实使用",
            "看得见的结构细节",
        ],
        "forbidden_visuals_zh": [
            "未证实功效",
            "另一种商品",
        ],
        "metaphor_ok_zh": [],
        "metaphor_forbid_zh": ["任何会改写产品结构的隐喻"],
        "main_direction_templates": {
            "function_viz": (
                "把核心用途拍成看得见的使用结果",
                "Show the core use as a visible result",
            ),
            "photo_language": (
                "用清晰商业摄影突出外形与材质",
                "Use clean commercial photography to show shape and material",
            ),
            "pain_viz": (
                "只在真实功能成立时做前后对比",
                "Use before/after only when the real function supports it",
            ),
        },
        "photo_language_en": (
            "Prefer clear product-led shots, soft commercial light, readable structure, "
            "one main subject per frame."
        ),
    },
}

_BODY_CARE_ZONES = frozenset(
    {
        "body_bath",
        "body_deo",
        "skin_face",
        "callus_care",
        "body_care_device",
        "hair",
        "oral",
        "body_hand",
        "hand_wash",
        "nail_fungus",
    }
)


def resolve_plugin_id(plan: dict) -> str:
    analysis = plan.get("product_analysis") or {}
    profile = analysis.get("product_function_profile") or {}
    identity = str(profile.get("identity_name") or "")
    core = str(profile.get("core_job") or "")
    zone = str(profile.get("zone") or analysis.get("application_zone") or "")
    blob = " ".join(
        [
            identity,
            core,
            zone,
            str(analysis.get("category") or ""),
            str(analysis.get("product_name_en") or ""),
            str(analysis.get("label_text_exact") or ""),
            str(plan.get("user_prompt") or "")[:300],
        ]
    )
    if identity == "沙发套" or "沙发套" in identity or re.search(r"sofa\s*cover|slipcover", blob, re.I):
        return "sofa_cover"
    if identity == "沙发" or (re.search(r"沙发|sofa|couch", blob, re.I) and "套" not in identity):
        if not re.search(r"沙发套|sofa\s*cover|slipcover", blob, re.I):
            return "sofa"
    if zone == "handheld_tool" or identity == "手持工具":
        return "handheld_tool"
    if zone in _BODY_CARE_ZONES:
        return "body_care"
    if _STORAGE_RE.search(blob):
        return "storage"
    return "generic"


def get_category_plugin(plan: dict) -> dict:
    plugin_id = resolve_plugin_id(plan)
    return dict(CATEGORY_PLUGINS.get(plugin_id) or CATEGORY_PLUGINS["generic"])
