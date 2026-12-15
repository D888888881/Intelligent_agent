"""创意引擎 + 类目插件：主创意受功能档案约束。"""

from django.test import SimpleTestCase

from generation.services.creative_engine.category_plugins import resolve_plugin_id
from generation.services.creative_engine.intelligence import (
    apply_creative_intelligence,
    format_creative_intelligence_markdown,
)
from generation.services.product_function_profile import stamp_function_profile


def _shots():
    roles = [
        (1, "hero_hook"),
        (2, "white_bg_catalog"),
        (3, "pain_empathy"),
        (4, "usp_primary"),
        (5, "usp_secondary"),
        (6, "ease_objection"),
        (7, "ease_objection"),
        (8, "value_stack"),
        (9, "conversion_close"),
    ]
    return [{"index": i, "role": r} for i, r in roles]


class CreativeIntelligenceTests(SimpleTestCase):
    def test_body_wash_uses_body_care_plugin(self):
        analysis = stamp_function_profile(
            {
                "label_text_exact": "Body Wash Shower Gel",
                "visual_identity": "pump bottle of gel",
            },
            "帮我制作9张商品主图，不要拼图",
        )
        plan = {
            "plan_template": "tk_mx_ecommerce_9",
            "visual_batch_index": 0,
            "product_analysis": analysis,
            "shots": _shots(),
        }
        self.assertEqual(resolve_plugin_id(plan), "body_care")
        plan = apply_creative_intelligence(plan)
        brief = plan["creative_intelligence"]
        self.assertEqual(brief["plugin_id"], "body_care")
        self.assertEqual(brief["grade"], "A")
        self.assertIn(brief["main_method"], ("function_viz", "photo_language", "pain_viz"))
        self.assertEqual(plan["shots"][1]["creative_method"], "structure")
        self.assertIn("FFFFFF", plan["shots"][1]["creative_visual_task_en"])
        self.assertEqual(plan["shots"][3]["creative_method"], "pain_viz")
        md = format_creative_intelligence_markdown(plan)
        self.assertIn("视觉创意策划", md)
        self.assertIn("美妆个护", md)

    def test_sofa_plugin_keeps_sitting_compare_on_frame4(self):
        analysis = stamp_function_profile(
            {"product_name_en": "living room sofa", "visual_identity": "fabric sofa"},
            "这是一个沙发，帮我制作9张商品主图，不要拼图",
        )
        plan = {
            "plan_template": "tk_mx_ecommerce_9",
            "product_analysis": analysis,
            "shots": _shots(),
        }
        plan = apply_creative_intelligence(plan)
        brief = plan["creative_intelligence"]
        self.assertEqual(brief["plugin_id"], "sofa")
        self.assertIn("硬椅", plan["shots"][3]["creative_visual_task_zh"])
        self.assertNotIn("脏", brief["main_direction_zh"])

    def test_sofa_cover_plugin_uses_fitted_cover_compare(self):
        analysis = stamp_function_profile(
            {"product_name_en": "sofa cover", "label_text_exact": "Sofa Cover"},
            "这是一个沙发套，帮我制作9张商品主图，不要拼图",
        )
        plan = {
            "plan_template": "tk_mx_ecommerce_9",
            "product_analysis": analysis,
            "shots": _shots(),
        }
        plan = apply_creative_intelligence(plan)
        self.assertEqual(plan["creative_intelligence"]["plugin_id"], "sofa_cover")
        self.assertIn("没有套", plan["shots"][3]["creative_visual_task_zh"])

    def test_grade_c_does_not_spread_metaphor(self):
        analysis = stamp_function_profile(
            {"label_text_exact": "desodorante capilar deodorant hair"},
            "",
        )
        plan = {
            "plan_template": "tk_mx_ecommerce_9",
            "product_analysis": analysis,
            "shots": _shots(),
        }
        plan = apply_creative_intelligence(plan)
        brief = plan["creative_intelligence"]
        self.assertEqual(brief["grade"], "C")
        self.assertEqual(brief["metaphor_zh"], [])
        self.assertIn("不做创意发散", "；".join(brief["forbidden_visuals_zh"]))
