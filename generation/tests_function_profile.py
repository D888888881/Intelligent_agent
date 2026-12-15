"""产品功能档案：身份锁定，推断卖点可以进入文案和效果图。"""

from django.test import SimpleTestCase

from generation.services.listing_usp_distribution import _marketing_text_pool
from generation.services.product_function_profile import (
    format_function_brief_markdown,
    stamp_function_profile,
)
from generation.services.product_usage_semantics import reconcile_application_zone


class ProductFunctionProfileTests(SimpleTestCase):
    def test_package_text_locks_body_wash_and_keeps_inferred_benefits(self):
        analysis = stamp_function_profile(
            {
                "label_text_exact": "Shower Gel body wash 沐浴露",
                "visual_identity": "white pump bottle with gel",
                "spanish_headlines": ["Cabello suave", "Espuma rica"],
                "primary_function": "hair spray",
            },
            "帮我制作9张商品主图，面向 TikTok Shop 墨西哥，不要拼图",
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["zone"], "body_bath")
        self.assertEqual(profile["grade"], "A")
        self.assertIn("肤感滋润", profile["inferred_selling_points"])
        self.assertEqual(analysis["application_zone"], "body_bath")
        self.assertNotIn("Cabello suave", analysis["spanish_headlines"])
        self.assertEqual(
            reconcile_application_zone(analysis, "做一套主图"),
            "body_bath",
        )
        pool = _marketing_text_pool(
            {"locale": "es-MX", "user_prompt": ""},
            analysis,
            analysis["key_selling_points"],
        )
        self.assertTrue(any("Piel" in line or "Espuma" in line for line in pool))
        self.assertFalse(any("Cabello" in line or "cabello" in line for line in pool))
        brief = format_function_brief_markdown({"product_analysis": analysis})
        self.assertIn("推断卖点", brief)
        self.assertIn("肤感滋润", brief)

    def test_two_identities_ask_one_question_and_do_not_pick_a_side(self):
        analysis = stamp_function_profile(
            {"label_text_exact": "desodorante capilar deodorant hair"},
            "",
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["grade"], "C")
        self.assertIn("哪一种", profile["clarifying_question"])
        self.assertEqual(analysis["application_zone"], "generic")
        self.assertEqual(reconcile_application_zone(analysis, ""), "generic")

    def test_user_tool_fact_survives_listing_instructions(self):
        analysis = stamp_function_profile(
            {
                "label_text_exact": "Detector de Metales",
                "spanish_headlines": ["Detector de Metales"],
                "visual_identity": "pen shaped tool with a metal tip and a small screen",
            },
            "这是一个手持电焊机，帮我制作9张商品主图，面向 TikTok Shop 巴西站点，图中文字使用葡萄牙语，不要拼图",
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["zone"], "handheld_tool")
        self.assertTrue(profile["lock_zone"])
        self.assertIn("操作顺手", profile["inferred_selling_points"])
        self.assertEqual(reconcile_application_zone(analysis, ""), "handheld_tool")

    def test_appearance_only_still_gets_inferred_claims(self):
        analysis = stamp_function_profile(
            {
                "visual_identity": "pump bottle",
                "category": "body wash",
                "product_name_en": "shower gel",
            },
            "",
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["zone"], "body_bath")
        self.assertEqual(profile["grade"], "B")
        self.assertTrue(profile["inferred_selling_points"])

    def test_user_ice_mold_sentence_sets_drink_comparison(self):
        prompt = (
            "这是一个饮料制冰摸具，帮我分析该商品的作用，帮我制作9张商品主图，"
            "包括1张商品主图、1张商品白底图、7张商品详情图；面向 TikTok Shop 墨西哥站点，"
            "图中文字使用西班牙语，多视角展示商品，不要拼图。"
        )
        analysis = stamp_function_profile(
            {
                "spanish_headlines": ["Fácil de limpiar"],
                "visual_identity": "silicone tray",
            },
            prompt,
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["identity_name"], "饮料制冰模具")
        self.assertIn("冰块", profile["core_job"])
        self.assertNotIn("9张", profile["identity_name"])
        self.assertIn("drinking glass", profile["frame4_comparison_en"])
        self.assertNotIn("sink", profile["frame4_comparison_en"].lower())
        from generation.services.prompt_builder import _build_frame4_isolated_prompt

        text = _build_frame4_isolated_prompt(
            {"index": 4, "role": "usp_primary"},
            {"product_analysis": analysis, "user_prompt": prompt, "plan_template": "tk_mx_ecommerce_9"},
        )
        self.assertIn("drinking glass", text)
        self.assertIn("ice cubes", text)
        self.assertIn("Left half", text)
        self.assertIn("Right half", text)
        self.assertIn("benefit headline", text.lower())
        self.assertRegex(text.lower(), r"antes|despu[eé]s")
        self.assertNotIn("No selling-point text on this image", text)
        self.assertNotIn("result named on the package", text)
        self.assertNotIn("limpiar", text.lower())
        brief = format_function_brief_markdown({"product_analysis": analysis})
        self.assertIn("同一杯饮料", brief)

    def test_vague_praise_does_not_override_a_known_product(self):
        analysis = stamp_function_profile(
            {"category": "body wash", "product_name_en": "shower gel"},
            "这个很好用，帮我制作9张商品主图，不要拼图",
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["zone"], "body_bath")
        self.assertFalse(profile.get("product_named"))

    def test_ice_mold_and_packaging_conflict_asks_one_question(self):
        analysis = stamp_function_profile(
            {"label_text_exact": "desodorante deodorant"},
            "这是一个饮料制冰模具，帮我制作9张商品主图，不要拼图",
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["grade"], "C")
        self.assertIn("制冰", profile["clarifying_question"])
        self.assertIn("除臭", profile["clarifying_question"])
        self.assertNotIn("drinking glass", profile["frame4_comparison_en"])
        self.assertIn("LEFT:", profile["frame4_comparison_en"])
        self.assertEqual(analysis["application_zone"], "generic")

    def test_unnamed_product_frame4_still_has_two_states(self):
        analysis = stamp_function_profile({"visual_identity": "small gadget"}, "")
        card = analysis["product_function_profile"]["frame4_comparison_en"]
        self.assertIn("LEFT:", card)
        self.assertIn("RIGHT:", card)

    def test_style_lock_keeps_package_color_off_the_background(self):
        from generation.services.listing_visual_cohesion import build_set_style_lock

        lock = build_set_style_lock({"listing_theme_color_en": "soft green"})
        self.assertIn("soft green", lock)
        self.assertIn("stays on the package", lock)
        self.assertNotIn("pink", lock.lower())

    def test_sofa_frame4_compares_sitting_comfort_not_clean_dirty(self):
        prompt = (
            "这是一个沙发，帮我分析该商品的作用，帮我制作9张商品主图，"
            "面向 TikTok Shop 墨西哥站点，图中文字使用西班牙语，不要拼图。"
        )
        analysis = stamp_function_profile(
            {
                "product_name_en": "living room sofa",
                "visual_identity": "three seat fabric sofa",
                "category": "furniture",
            },
            prompt,
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["identity_name"], "沙发")
        self.assertIn("舒服", profile["core_job"])
        card = profile["frame4_comparison_en"]
        self.assertIn("plain hard chair", card)
        self.assertIn("sits in this sofa", card)
        self.assertIn("lower back", card)
        self.assertNotIn("dirty", card.lower())
        self.assertNotIn("stain", card.lower())
        from generation.services.prompt_builder import _build_frame4_isolated_prompt

        text = _build_frame4_isolated_prompt(
            {"index": 4, "role": "usp_primary"},
            {
                "product_analysis": analysis,
                "user_prompt": prompt,
                "plan_template": "tk_mx_ecommerce_9",
            },
        )
        self.assertIn("plain hard chair", text)
        self.assertIn("Left half", text)
        self.assertNotIn("dirty", text.lower())

    def test_sofa_cover_compares_fitted_cover_not_sitting_comfort(self):
        analysis = stamp_function_profile(
            {"product_name_en": "sofa cover", "label_text_exact": "Sofa Cover"},
            "这是一个沙发套，帮我制作9张商品主图，不要拼图",
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["identity_name"], "沙发套")
        card = profile.get("frame4_comparison_en") or ""
        self.assertNotIn("plain hard chair", card)
        self.assertIn("no cover", card)
        self.assertIn("fitted with this sofa cover", card)
        from generation.services.prompt_builder import _build_frame4_isolated_prompt

        text = _build_frame4_isolated_prompt(
            {"index": 4, "role": "usp_primary"},
            {
                "product_analysis": analysis,
                "user_prompt": "这是一个沙发套，帮我制作9张商品主图，不要拼图",
                "plan_template": "tk_mx_ecommerce_9",
            },
        )
        self.assertIn("fitted with this sofa cover", text)
        self.assertNotIn("plain hard chair", text)

    def test_callus_grinder_locks_feet_hands_not_face(self):
        from generation.services.product_usage_semantics import (
            is_callus_care,
            is_facial_exfoliation,
            reconcile_application_zone,
        )

        prompt = "这是一个角质打磨机，用来打磨脚上或者手上的角质，帮我制作9张商品主图，不要拼图"
        self.assertTrue(is_callus_care(prompt))
        self.assertFalse(is_facial_exfoliation(prompt))
        analysis = stamp_function_profile(
            {
                "label_text_exact": "Electric Callus Remover",
                "visual_identity": "handheld electric file with a round grinding head",
                "product_name_en": "callus grinder",
            },
            prompt,
        )
        profile = analysis["product_function_profile"]
        self.assertEqual(profile["zone"], "callus_care")
        self.assertTrue(profile["lock_zone"])
        self.assertEqual(profile.get("contact_site_en"), "feet or hands only")
        self.assertIn("禁止上脸", profile.get("core_job") or "")
        self.assertEqual(analysis["application_zone"], "callus_care")
        self.assertEqual(reconcile_application_zone(analysis, prompt), "callus_care")
        card = profile.get("frame4_comparison_en") or ""
        self.assertIn("heel", card.lower())
        self.assertIn("FORBIDDEN: face", card)
        self.assertNotIn("COMPARISON SUBJECT: the face", card)
        from generation.services.prompt_builder import _build_frame4_isolated_prompt

        text = _build_frame4_isolated_prompt(
            {"index": 4, "role": "usp_primary"},
            {
                "product_analysis": analysis,
                "user_prompt": prompt,
                "plan_template": "tk_mx_ecommerce_9",
            },
        )
        self.assertIn("heel", text.lower())
        self.assertIn("FORBIDDEN", text)
        self.assertNotIn("gentle exfoliation of the facial", text)

    def test_bare_keratin_word_does_not_become_face_skincare(self):
        from generation.services.product_usage_semantics import (
            is_facial_exfoliation,
            reconcile_application_zone,
        )

        self.assertFalse(is_facial_exfoliation("去角质 角质护理"))
        self.assertTrue(is_facial_exfoliation("面部去角质 脸部焕肤"))
        analysis = {
            "label_text_exact": "角质打磨机",
            "product_name_en": "keratin grinder",
        }
        self.assertEqual(
            reconcile_application_zone(analysis, "角质打磨机主图"),
            "callus_care",
        )
