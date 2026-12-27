from __future__ import annotations

import unittest

from scripts.code.hp_progression import (
    calculate_max_hp,
    get_base_hp,
    get_evolution_stage_multiplier,
    scale_hp_on_level_up,
)
from scripts.code.power_calculation import (
    BUFF_POWER_MULTIPLIER,
    MAX_ACTIVE_SKILLS,
    calculate_max_pokemon_power,
    calculate_pokemon_power,
    calculate_pokemon_power_breakdown,
    calculate_pokemon_power_by_rarity,
    count_buffs,
)
from scripts.code.skill_xp_progression import (
    MAX_SKILL_TOTAL_XP,
    SKILL_MAX_CAP_POKEMON_LEVEL,
    SKILL_MAX_LEVEL,
    SKILL_MIN_LEVEL,
    apply_skill_xp,
    max_skill_level_for_pokemon,
    skill_total_xp,
    skill_xp_progress_ratio,
    skill_xp_required_for_next_level,
)
from scripts.code.xp_progression import (
    MAX_LEVEL,
    MIN_LEVEL,
    apply_xp,
    xp_progress_ratio,
    xp_required_for_next_level,
)


class TestXpProgression(unittest.TestCase):
    def test_xp_required_monotonic_and_zero_at_max(self) -> None:
        self.assertEqual(xp_required_for_next_level(MIN_LEVEL), 20)
        self.assertEqual(xp_required_for_next_level(MAX_LEVEL), 0)
        for lvl in range(MIN_LEVEL, MAX_LEVEL - 1):
            self.assertGreater(
                xp_required_for_next_level(lvl + 1),
                xp_required_for_next_level(lvl),
            )

    def test_apply_xp_single_and_multi_level_overflow(self) -> None:
        # Lv.1 needs 20 XP; 120% (24 XP) levels up to Lv.2 with 4 XP leftover
        res = apply_xp(level=1, current_xp=0, gained_xp=24)
        self.assertEqual(res.old_level, 1)
        self.assertEqual(res.new_level, 2)
        self.assertEqual(res.xp, 4)
        self.assertEqual(res.levels_gained, 1)
        self.assertFalse(res.reached_max_level)

        # Multi-level gain: Lv.1 (20) + Lv.2 (43) = 63; gaining 70 reaches Lv.3 with 7 XP
        needed_1 = xp_required_for_next_level(1)
        needed_2 = xp_required_for_next_level(2)
        multi = apply_xp(level=1, current_xp=0, gained_xp=needed_1 + needed_2 + 7)
        self.assertEqual(multi.new_level, 3)
        self.assertEqual(multi.xp, 7)
        self.assertEqual(multi.levels_gained, 2)

    def test_apply_xp_lucky_egg_multiplier_and_max_cap(self) -> None:
        res = apply_xp(level=1, current_xp=0, gained_xp=10, buffs="Lucky Egg:5")
        self.assertEqual(res.new_level, 1)
        self.assertEqual(res.xp, 15)

        capped = apply_xp(level=98, current_xp=0, gained_xp=999999)
        self.assertEqual(capped.new_level, MAX_LEVEL)
        self.assertEqual(capped.xp, 0)
        self.assertEqual(capped.xp_to_next, 0)
        self.assertTrue(capped.reached_max_level)

        already_max = apply_xp(level=MAX_LEVEL, current_xp=10, gained_xp=500)
        self.assertEqual(already_max.new_level, MAX_LEVEL)
        self.assertEqual(already_max.xp, 0)

    def test_xp_progress_ratio(self) -> None:
        self.assertAlmostEqual(xp_progress_ratio(1, 10), 0.5)
        self.assertEqual(xp_progress_ratio(1, 999), 1.0)
        self.assertEqual(xp_progress_ratio(1, -5), 0.0)
        self.assertEqual(xp_progress_ratio(MAX_LEVEL, 0), 1.0)


class TestHpProgression(unittest.TestCase):
    def test_stage_multipliers_and_base_hp(self) -> None:
        self.assertEqual(get_evolution_stage_multiplier(0), 1.0)
        self.assertEqual(get_evolution_stage_multiplier(1), 1.0)
        self.assertEqual(get_evolution_stage_multiplier(2), 1.15)
        self.assertEqual(get_evolution_stage_multiplier(3), 1.25)
        self.assertEqual(get_evolution_stage_multiplier(5), 1.25)

        self.assertEqual(get_base_hp("Common"), 20)
        self.assertEqual(get_base_hp("Mythical"), 60)
        self.assertEqual(get_base_hp("UnknownRarity"), 20)

    def test_calculate_max_hp_grows_with_level_rarity_and_stage(self) -> None:
        self.assertEqual(calculate_max_hp(1, "Common", stage=1), 20)
        self.assertEqual(calculate_max_hp(1, "Common", stage=2), 23)
        self.assertEqual(calculate_max_hp(1, "Common", stage=3), 25)

        hp_lv1 = calculate_max_hp(1, "Starter", stage=1)
        hp_lv10 = calculate_max_hp(10, "Starter", stage=1)
        hp_lv99 = calculate_max_hp(99, "Starter", stage=1)
        self.assertLess(hp_lv1, hp_lv10)
        self.assertLess(hp_lv10, hp_lv99)
        self.assertGreater(
            calculate_max_hp(10, "Legendary", stage=1),
            calculate_max_hp(10, "Common", stage=1),
        )

    def test_scale_hp_on_level_up_preserves_missing_hp(self) -> None:
        old_max = calculate_max_hp(1, "Common", stage=1)
        new_max = calculate_max_hp(5, "Common", stage=1)
        new_hp, computed_max = scale_hp_on_level_up(
            current_hp=old_max - 4,
            old_max_hp=old_max,
            new_level=5,
            rarity="Common",
            stage=1,
        )
        self.assertEqual(computed_max, new_max)
        self.assertEqual(new_hp, new_max - 4)


class TestSkillXpProgression(unittest.TestCase):
    def test_max_skill_level_scaling(self) -> None:
        self.assertEqual(max_skill_level_for_pokemon(1), SKILL_MIN_LEVEL)
        self.assertEqual(max_skill_level_for_pokemon(SKILL_MAX_CAP_POKEMON_LEVEL), SKILL_MAX_LEVEL)
        self.assertEqual(max_skill_level_for_pokemon(99), SKILL_MAX_LEVEL)
        self.assertGreater(max_skill_level_for_pokemon(35), 1)
        self.assertLess(max_skill_level_for_pokemon(35), SKILL_MAX_LEVEL)

    def test_apply_skill_xp_respects_pokemon_level_cap(self) -> None:
        # At pokemon_level=1, max skill level is 1 so no level-up occurs
        capped = apply_skill_xp(level=1, current_xp=0, gained_xp=100, pokemon_level=1)
        self.assertEqual(capped.new_level, 1)
        self.assertEqual(capped.xp, 0)
        self.assertTrue(capped.reached_max_level)

        # At pokemon_level=70, skill can advance freely
        needed_1 = skill_xp_required_for_next_level(1)
        leveled = apply_skill_xp(level=1, current_xp=0, gained_xp=needed_1 + 5, pokemon_level=70)
        self.assertEqual(leveled.new_level, 2)
        self.assertEqual(leveled.xp, 5)
        self.assertEqual(leveled.levels_gained, 1)

    def test_skill_total_xp_and_ratio(self) -> None:
        self.assertEqual(skill_total_xp(1, 0), 0)
        self.assertEqual(skill_total_xp(2, 5), skill_xp_required_for_next_level(1) + 5)
        self.assertEqual(skill_total_xp(SKILL_MAX_LEVEL, 999), MAX_SKILL_TOTAL_XP)
        self.assertAlmostEqual(skill_xp_progress_ratio(1, 10), 0.5)
        self.assertEqual(skill_xp_progress_ratio(SKILL_MAX_LEVEL, 0), 1.0)


class TestPowerCalculation(unittest.TestCase):
    def test_count_buffs_counts_only_positive_entries(self) -> None:
        self.assertEqual(count_buffs("+Attack, +Defense, -Poison, Amulet Coin:500"), 2)
        self.assertEqual(count_buffs(["+Speed", "-Burn", "Life Orb"]), 1)
        self.assertEqual(count_buffs(3), 3)
        self.assertEqual(count_buffs(-2), 0)

    def test_power_breakdown_multipliers_and_caps(self) -> None:
        base = calculate_pokemon_power_breakdown(20, [0], stage=1, buffs="")
        self.assertEqual(base.power, 20)
        self.assertEqual(base.skill_count, 1)

        # More skills up to MAX_ACTIVE_SKILLS increase power; extra skills beyond 4 are ignored
        four_skills = calculate_pokemon_power(20, [0, 0, 0, 0])
        six_skills = calculate_pokemon_power(20, [0, 0, 0, 0, 999, 999])
        self.assertEqual(four_skills, six_skills)
        self.assertGreater(four_skills, base.power)

        # Positive buff, Life Orb, and Choice Band stack multiplicatively
        buffed = calculate_pokemon_power_breakdown(
            100,
            [0],
            stage=2,
            buffs="+Attack, Life Orb, Choice Band:2",
        )
        expected_buff_mult = BUFF_POWER_MULTIPLIER * 1.5 * 1.25
        self.assertEqual(buffed.buff_count, 1)
        self.assertAlmostEqual(buffed.buff_multiplier, round(expected_buff_mult, 3))
        self.assertEqual(buffed.power, round(100 * 1.15 * expected_buff_mult))

    def test_power_by_rarity_and_max_power(self) -> None:
        p1 = calculate_pokemon_power_by_rarity("Common", 1, [0], stage=1)
        self.assertEqual(p1, 20)
        max_common = calculate_max_pokemon_power("Common", total_abilities_count=MAX_ACTIVE_SKILLS)
        max_mythical = calculate_max_pokemon_power(
            "Mythical", total_abilities_count=MAX_ACTIVE_SKILLS
        )
        self.assertGreater(max_mythical, max_common)


if __name__ == "__main__":
    unittest.main()
