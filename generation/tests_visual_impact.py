"""首图冲击力与材质/成分主体合同。"""

from django.test import SimpleTestCase

from generation.services.prompt_builder import build_shot_generation_prompt
from generation.services.visual_impact_direction import (
    apply_visual_impact_direction,
    build_ingredient_isolated_prompt,
    build_material_isolated_prompt,
    choose_hero_impact,
)


def _base_plan(**extra):
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "沐浴露主图",
        "product_analysis": {
            "application_zone": "body_bath",
            "key_ingredients": ["Aloe vera", "Vitamin E"],
            "material_texture_en": "glossy gel and frosted bottle surface",
            "visual_identity": "pink pump bottle",
        },
        "shots": [
            {"index": 1, "role": "hero_hook"},
            {"index": 2, "role": "white_bg_catalog"},
            {
                "index": 3,
                "role": "pain_empathy",
                "frame3_variant": "product_detail_macro",
                "layout_subtype": "product_detail_macro",
            },
            {
                "index": 5,
                "role": "usp_secondary",
                "frame5_variant": "ingredient_composition",
                "layout_subtype": "ingredient_composition",
            },
        ],
    }
    plan.update(extra)
    return plan


class VisualImpactDirectionTests(SimpleTestCase):
    def test_hero_method_is_assigned_and_previewed(self):
        plan = apply_visual_impact_direction(_base_plan())
        self.assertTrue(plan.get("hero_impact_method"))
        self.assertIn("首图手法", plan.get("hero_impact_preview_zh") or "")
        hero = next(s for s in plan["shots"] if s["index"] == 1)
        self.assertIn("HERO IMPACT", hero.get("hero_visual_impact_lock") or "")
        self.assertEqual(hero.get("visual_subject"), "product")

    def test_material_shot_subject_is_texture_not_packshot(self):
        plan = apply_visual_impact_direction(_base_plan())
        detail = next(s for s in plan["shots"] if s["index"] == 3)
        self.assertEqual(detail.get("visual_subject"), "material")
        lock = detail.get("material_subject_lock_en") or ""
        self.assertIn("MATERIAL SUBJECT", lock)
        self.assertIn("70%", lock)
        prompt = build_material_isolated_prompt(plan, detail)
        self.assertIn("MATERIAL SUBJECT", prompt)
        self.assertIn("FORBIDDEN", prompt)

    def test_ingredient_shot_forbids_bottle_and_fills_frame(self):
        plan = apply_visual_impact_direction(_base_plan())
        ing = next(s for s in plan["shots"] if s["index"] == 5)
        self.assertEqual(ing.get("visual_subject"), "ingredient")
        self.assertTrue(ing.get("ingredient_composition_only"))
        lock = ing.get("ingredient_subject_lock_en") or ""
        self.assertIn("Aloe vera", lock)
        self.assertIn("75%", lock)
        self.assertIn("NO sellable product", lock)
        prompt = build_ingredient_isolated_prompt(plan, ing)
        self.assertIn("INGREDIENT SUBJECT", prompt)

    def test_hero_prompt_puts_impact_first(self):
        plan = apply_visual_impact_direction(_base_plan())
        hero = next(s for s in plan["shots"] if s["index"] == 1)
        text = build_shot_generation_prompt(hero, plan)
        self.assertTrue(
            text.startswith("HERO IMPACT") or "HERO IMPACT" in text[:400],
            msg=text[:500],
        )
        method = choose_hero_impact(plan)
        self.assertIn(method["id"], {"giant_product", "color_stage", "motion_moment", "light_sculpture"})
