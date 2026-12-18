"""纯颜色虚拟背景：仅用户选择 solid_virtual 时才整套锁棚拍。"""

from generation.services.background_mode_enforce import apply_background_mode_enforcement


def test_random_mode_does_not_inject_solid_lock():
    plan = {
        "background_mode": "random",
        "listing_theme_color_en": "soft pink",
        "shots": [
            {
                "index": 6,
                "role": "trust_proof",
                "background_mode_lock_en": "BACKGROUND MODE LOCK — USER SELECTED solid_virtual. leftover",
                "listing_background_strategy_en": "BACKGROUND — Virtual studio ONLY. leftover",
            }
        ],
    }
    out = apply_background_mode_enforcement(plan)
    assert not out.get("background_mode_lock_en")
    shot = out["shots"][0]
    assert not shot.get("background_mode_lock_en")


def test_solid_virtual_user_choice_locks_non_white_frames():
    plan = {
        "background_mode": "solid_virtual",
        "listing_theme_color_en": "coral",
        "shots": [
            {"index": 1, "role": "hero_hook"},
            {"index": 2, "role": "white_bg_catalog"},
            {"index": 7, "role": "ease_objection", "marketing_task": {"scene_en": "cozy bathroom"}},
        ],
    }
    out = apply_background_mode_enforcement(plan)
    assert out.get("background_mode_lock_en")
    assert "solid_virtual" in out["background_mode_lock_en"]
    s1 = next(s for s in out["shots"] if s["index"] == 1)
    assert s1.get("background_mode_lock_en")
    s2 = next(s for s in out["shots"] if s["index"] == 2)
    assert not s2.get("background_mode_lock_en")
