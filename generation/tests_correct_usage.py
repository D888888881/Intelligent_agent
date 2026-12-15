"""正确用法合同：筋膜环等贴身器具禁止平板支撑。"""

from django.test import SimpleTestCase

from generation.services.action_planning.engine import apply_action_planning
from generation.services.correct_usage_contract import (
    apply_correct_usage_contract,
    build_correct_usage_contract,
    format_usage_preview_markdown,
    usage_conflicts_text,
)
from generation.services.listing_human_cast import apply_mandated_human_casts
from generation.services.product_function_profile import (
    extract_named_product,
    stamp_function_profile,
    user_product_facts,
)
from generation.services.product_usage_semantics import reconcile_application_zone
PROMPT = (
    "这款产品是一个塑性震脂筋膜环，分析该商品的作用和卖点，帮我制作9张商品主图，"
    "包括1张商品主图、1张商品白底图、7张商品详情图；面向 TikTok Shop 墨西哥站点，"
    "图中文字使用西班牙语，多视角展示商品，不要拼图。这个产品是用在身上的"
)


class CorrectUsageContractTests(SimpleTestCase):
    def test_named_product_and_zone_from_user_prompt(self):
        facts = user_product_facts(PROMPT)
        self.assertIn("筋膜环", facts)
        self.assertNotIn("分析该商品的作用", facts)
        self.assertEqual(extract_named_product(PROMPT), "塑性震脂筋膜环")
        analysis = stamp_function_profile(
            {
                "visual_identity": "dual-loop B-shaped device with LED screen and buttons",
                "label_text_exact": "Body Sculpting Vibration Fascia Ring",
            },
            PROMPT,
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["zone"], "body_care_device")
        self.assertTrue(profile["lock_zone"])
        self.assertIn("筋膜环", profile["identity_name"])
        self.assertEqual(analysis["application_zone"], "body_care_device")
        self.assertEqual(reconcile_application_zone(analysis, PROMPT), "body_care_device")
        self.assertIsInstance(analysis.get("correct_usage"), dict)
        self.assertFalse(analysis["correct_usage"]["load_bearing"])

    def test_usage_contract_forbids_plank_and_sets_pose(self):
        contract = build_correct_usage_contract(
            {"label_text_exact": "塑性震脂筋膜环"},
            PROMPT,
        )
        self.assertIsNotNone(contract)
        self.assertIn("plank", contract["forbidden_en"])
        self.assertIn("sits", contract["pose_en"].lower())
        self.assertTrue(usage_conflicts_text("model doing a plank with the ring on the floor"))
        self.assertFalse(usage_conflicts_text("adult sits and presses the device to the arm"))

    def test_frame7_human_and_action_use_correct_pose(self):
        analysis = stamp_function_profile(
            {
                "visual_identity": "dual grip ring with screen P4",
                "product_name_en": "fascia vibration ring",
            },
            PROMPT,
        )
        plan = {
            "plan_template": "tk_mx_ecommerce_9",
            "user_prompt": PROMPT,
            "product_analysis": analysis,
            "shots": [
                {
                    "index": 7,
                    "role": "ease_objection",
                    "prompt_en": "Beautiful model using the product as plank push-up handles on the floor",
                    "human_cast_mode": "full",
                },
                {
                    "index": 6,
                    "role": "trust_quality",
                    "human_cast_mode": "hands",
                },
            ],
        }
        plan = apply_mandated_human_casts(plan)
        plan = apply_action_planning(plan)
        plan = apply_correct_usage_contract(plan)
        shot7 = next(s for s in plan["shots"] if s["index"] == 7)
        human = (shot7.get("human_cast_mandatory_en") or "").lower()
        self.assertIn("sits", human)
        self.assertIn("plank", human)
        self.assertNotIn("plank push-up", (shot7.get("prompt_en") or "").lower())
        action = (shot7.get("product_action_lock_en") or "").lower()
        self.assertTrue("sits" in action or "correct usage" in action)
        preview = format_usage_preview_markdown(plan)
        self.assertIn("正确用法", preview)
        self.assertIn("承重·否", preview)

    def test_fat_burn_not_in_allowed_claims(self):
        analysis = stamp_function_profile({}, PROMPT)
        claims = " ".join(analysis["product_function_profile"].get("on_image_claims_es") or [])
        self.assertIn("Doble agarre", claims)
        self.assertNotIn("grasa", claims.lower())
        self.assertNotIn("quema", claims.lower())
