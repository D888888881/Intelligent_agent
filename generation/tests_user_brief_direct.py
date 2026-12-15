"""完整提示词直出：检测、拆镜、不走 TK 模板。"""

from generation.services.intent import detect_plan_template, resolve_generation_params, wants_user_brief_direct
from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.user_brief_direct import (
    build_user_brief_direct_plan,
    infer_image_count_from_brief,
    looks_like_complete_user_brief,
)

SAMPLE = """
请按照亚马逊高级运营的高转化作图思路，为一款**3件装女士交叉美背文胸**设计一套完整的产品营销图，主要用于 TikTok Shop México。
产品销售规格为3件装：Negro、Beige claro、Blanco。
共需输出9张图片，包括1张主图和8张附图。
所有图片要求：
1:1正方形比例。
不要九宫格拼图。
图片营销文案统一使用墨西哥西班牙语。

一、主图要求
主图只展示实际销售的3件女士交叉美背文胸产品本身，不需要包装盒。
西班牙语可选文案：BRASIER CON ESPALDA CRUZADA

二、8张附图设计方向
1. 核心卖点与三件套价值展示图
西班牙语主文案：Comodidad y estilo en cada detalle
辅助文案：Espalda cruzada · Escote en V · 3 piezas

2. 平滑面料与立体罩杯质感展示图
西班牙语主文案：Suavidad que se siente

3. X形交叉美背设计展示图
西班牙语主文案：Elegancia en la espalda

4. 可调节细肩带与宽幅下围细节展示图
西班牙语主文案：Ajusta a tu medida

5. V领版型与文胸结构展示图
西班牙语主文案：Un diseño que combina contigo

6. 真实穿着与肩带调节使用展示图
西班牙语主文案：Comodidad que va contigo

7. 日常穿搭与多场景生活方式展示图
西班牙语主文案：Tu básico para cada día

8. 黑杏白三色组合与SKU规格展示图
西班牙语主文案：3 colores, un solo set

三、西班牙语营销文案要求
所有图片中的营销文案必须符合墨西哥消费者习惯。

四、整体视觉风格
国际高端女士内衣商业摄影。

五、产品一致性及合规要求
严格以真实产品参考图为准，不得擅自改变交叉结构。
"""


def test_detect_complete_brief():
    assert looks_like_complete_user_brief(SAMPLE)
    assert wants_user_brief_direct(SAMPLE)
    assert infer_image_count_from_brief(SAMPLE) == 9
    assert detect_plan_template(SAMPLE, 9) == "user_brief_direct"


def test_resolve_prefers_direct_over_tk_marketplace():
    count, tpl = resolve_generation_params(
        SAMPLE,
        image_count=9,
        plan_template="auto",
        marketplace_id="tk_shop_mx",
    )
    assert tpl == "user_brief_direct"
    assert count == 9


def test_build_plan_splits_nine_frames():
    plan = build_user_brief_direct_plan(
        SAMPLE,
        9,
        "3-pack cross-back bras Negro/Beige/Blanco",
        {},
        reference_attachment_count=1,
    )
    assert plan["plan_template"] == "user_brief_direct"
    assert len(plan["shots"]) == 9
    assert "主图" in (plan["shots"][0].get("intent_zh") or "")
    assert "Comodidad y estilo" in (plan["shots"][1].get("headline_es") or "")
    assert plan.get("aspect_ratio") == "1:1"
    assert "Spanish" in (plan.get("on_image_language") or "")

    prompt = build_shot_generation_prompt(plan["shots"][2], plan, attach_reference=True)
    assert "user_brief_direct" in prompt
    assert "Elegancia en la espalda" in prompt or "交叉美背" in prompt
    assert "white catalog" not in prompt.lower() or "do NOT apply" in prompt


def test_short_prompt_not_direct():
    short = "帮我做9张TK墨西哥主图，图中文字使用西班牙语，不要拼图"
    assert not looks_like_complete_user_brief(short)
