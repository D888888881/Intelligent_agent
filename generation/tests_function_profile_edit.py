"""产品功能理解手改。"""

from django.test import SimpleTestCase

from generation.services.function_profile_edit import apply_manual_function_profile_edits
from generation.services.product_function_profile import (
    format_function_brief_markdown,
    stamp_function_profile,
)


class FunctionProfileEditTests(SimpleTestCase):
    def test_manual_edit_locks_and_updates_brief(self):
        plan = {
            "plan_template": "tk_mx_ecommerce_9",
            "product_analysis": {
                "product_function_profile": {
                    "grade": "B",
                    "zone": "generic",
                    "identity_name": "上传的商品",
                    "category_l1": "商品",
                    "category_l2": "待确认",
                    "form": "以实拍为准",
                    "core_job": "完成包装或外形所对应的用途",
                    "mechanism": "按看得见的结构使用",
                    "image_direction": "完整外观",
                    "inferred_selling_points": ["外观清楚"],
                    "limitations": ["不写治愈类承诺"],
                }
            },
        }
        plan = apply_manual_function_profile_edits(
            plan,
            {
                "identity_name": "塑性震脂筋膜环",
                "category_l2": "身体震动护理",
                "core_job": "双手握住贴在身上震动护理",
                "mechanism": "坐姿握持，设备不承重",
                "inferred_selling_points": "双握孔好握、屏显可见、贴身护理",
                "on_image_claims_es": "Doble agarre, Pantalla visible",
                "frame4_zh": "坐姿贴身使用，禁止撑地",
            },
        )
        profile = plan["product_analysis"]["product_function_profile"]
        self.assertTrue(profile["user_locked"])
        self.assertEqual(profile["identity_name"], "塑性震脂筋膜环")
        self.assertIn("双握孔好握", profile["inferred_selling_points"])
        self.assertIn("Doble agarre", profile["on_image_claims_es"])
        brief = format_function_brief_markdown(plan)
        self.assertIn("塑性震脂筋膜环", brief)
        self.assertIn("双握孔好握", brief)

        # stamp 不能冲掉手改
        stamped = stamp_function_profile(plan["product_analysis"], "帮我制作9张主图")
        self.assertTrue(stamped["product_function_profile"]["user_locked"])
        self.assertEqual(stamped["product_function_profile"]["identity_name"], "塑性震脂筋膜环")
        self.assertIn("双握孔好握", stamped["key_selling_points"])
