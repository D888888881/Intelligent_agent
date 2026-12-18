"""包装品材质门闸 + 单权威：牙膏不得走皮料/grain。"""

from generation.services.packaged_surface_gate import (
    apply_packaged_surface_gate,
    build_packaged_material_contract,
    is_packaged_consumable_plan,
    scrub_leather_language,
)
from generation.services.product_consistency import build_product_dna
from generation.services.prompt_conflict_resolver import resolve_prompt_conflicts
from generation.services.visual_impact_direction import build_material_contract


def _toothpaste_plan(**extra):
    plan = {
        "plan_template": "tk_mx_ecommerce_9",
        "user_prompt": "牙膏九张图",
        "product_analysis": {
            "category": "toothpaste",
            "product_name_en": "whitening toothpaste",
            "application_zone": "oral",
            "key_selling_points": ["fresh breath"],
            "primary_colors": ["blue", "white"],
        },
        "shots": [
            {
                "index": 3,
                "role": "pain_empathy",
                "frame3_variant": "product_detail_macro",
                "visual_subject": "material",
                "material_subject_lock_en": (
                    "MATERIAL SUBJECT FRAME — weave, grain, coating, stitching. leather texture."
                ),
                "frame_registry_role": "surface_or_print_detail",
                "marketing_task": {"name_en": "print finish", "visual_en": "tube surface"},
            },
            {
                "index": 5,
                "role": "usp_secondary",
                "frame5_variant": "material_composition",
                "material_composition_only": True,
                "composition_mandate": "macro of leather grain and stitching",
            },
        ],
    }
    plan.update(extra)
    return plan


def test_detects_toothpaste_as_packaged():
    assert is_packaged_consumable_plan(_toothpaste_plan())


def test_material_contract_has_no_leather_grain():
    contract = build_material_contract(_toothpaste_plan())
    lock = contract["lock_en"].lower()
    assert "leather" not in lock or "not leather" in lock or "never" in lock
    assert "weave, grain" not in lock
    assert "laminat" in lock or "packag" in lock or "tube" in lock


def test_packaged_contract_builder():
    c = build_packaged_material_contract(_toothpaste_plan())
    assert "PACKAGED SURFACE" in c["lock_en"]
    assert "leather" in c["negative"].lower()


def test_apply_gate_rewrites_frame3_and_5():
    plan = apply_packaged_surface_gate(_toothpaste_plan())
    assert plan.get("packaged_surface_gate") is True
    s3 = plan["shots"][0]
    assert "PACKAGED SURFACE" in (s3.get("material_subject_lock_en") or "")
    assert "leather texture" not in (s3.get("material_subject_lock_en") or "").lower()
    s5 = plan["shots"][1]
    assert not s5.get("material_composition_only")
    assert "leather" not in (s5.get("composition_mandate") or "").lower()


def test_scrub_leather_language():
    out = scrub_leather_language("show leather grain and weave stitching on the upper")
    assert "leather" not in out.lower() or "packaging" in out.lower()


def test_packaged_dna_has_no_screw_strap_sole():
    dna = build_product_dna(
        {
            "category": "toothpaste",
            "product_name_en": "toothpaste",
            "application_zone": "oral",
        },
        "牙膏",
    )
    assert dna.get("profile") == "packaged"
    blob = " ".join(dna.get("immutable_structure") or []).lower()
    assert "cap" in blob or "pack" in blob
    assert "do not invent" in blob and "footwear" in blob
    # 不应出现「必须保留 N 颗螺丝」这类鞋五金约束
    assert "exact screw" not in blob
    assert "outsole" not in blob
    fp = (dna.get("fingerprint_en") or "").lower()
    assert "inventing leather" in fp or "leather/fabric" in fp


def test_resolver_strips_matrix_when_registry_present():
    text = (
        "FRAME REGISTRY — Index 3 role=surface. "
        "MATRIX LOCK index=3 role=pain_empathy pillar=性价比. "
        "Show the tube print."
    )
    out, warnings = resolve_prompt_conflicts(
        text,
        {"index": 3, "frame_registry_role": "surface"},
        _toothpaste_plan(),
    )
    assert "MATRIX LOCK" not in out
    assert any("matrix_lock" in w for w in warnings)


def test_resolver_scrubs_leather_on_toothpaste_prompt():
    text = "MATERIAL SUBJECT — weave, grain, coating. black leather surface of the product."
    out, warnings = resolve_prompt_conflicts(
        text,
        {"index": 3, "frame3_variant": "product_detail_macro"},
        _toothpaste_plan(),
    )
    assert "black leather" not in out.lower()
    assert any("leather" in w or "packaged" in w for w in warnings)
