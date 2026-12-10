# SPDX-License-Identifier: GPL-3.0-only
import random
import tempfile
import unittest
from pathlib import Path

from lembra import gifts
from lembra.core import Birthday
from lembra.store import Store


class GenderTests(unittest.TestCase):
    def test_common_names_rules_and_unisex(self):
        cases = {"Maria Silva": "f", "José Maria": "m", "Raquel": "f", "Gabriel": "m",
                 "Conceição": "f", "Luca": "m", "Edilene": "f", "Cleiton": "m",
                 "Ariel": "", "Darci": "", "Xyz": "", "": ""}
        for name, expected in cases.items():
            self.assertEqual(gifts.guess_gender(name)[0], expected, name)

    def test_source_is_reported(self):
        self.assertEqual(gifts.guess_gender("Ana")[1], "lista")
        self.assertEqual(gifts.guess_gender("Rosimeire")[1], "")
        self.assertEqual(gifts.guess_gender("Edilaine")[1], "terminação")


class SuggestionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db")
        self.ana = Birthday.new("Ana Paula", 1, 1)
        self.store.save(self.ana)

    def tearDown(self):
        self.temp.cleanup()

    def test_every_combination_has_ideas_and_respects_filters(self):
        for gender in gifts.GENDERS:
            for relation in gifts.RELATIONS:
                for budget in gifts.BUDGETS:
                    result = gifts.suggest(self.ana, gender, relation, budget, random.Random(1))
                    pool = [i for i in gifts.GIFTS if i.fits(gender, budget, relation)]
                    # Quatro por rodada e variedade para sortear de novo.
                    self.assertGreaterEqual(len(pool), 8, (gender, relation, budget))
                    self.assertEqual(len(result["gifts"]), 4, (gender, relation, budget))
                    for idea in result["gifts"]:
                        self.assertTrue(idea.fits(gender, budget, relation))
                    self.assertTrue(result["moment"].fits(gender, "ate50", relation))
                    self.assertIn("Ana", result["message"])
                    self.assertNotIn("Paula", result["message"])

    def test_gendered_wording_and_items(self):
        rng = random.Random(3)
        texts = {gifts.suggest(self.ana, "f", "amigo", "ate150", rng)["message"]
                 for _ in range(30)}
        self.assertTrue(any("querida" in t for t in texts))
        self.assertFalse(any("querido" in t for t in texts))
        for _ in range(30):
            result = gifts.suggest(self.ana, "f", "par", "ate150", rng)
            self.assertNotIn("barba", " ".join(i.title for i in result["gifts"]))

    def test_no_repeats_and_reshuffle_changes(self):
        rng = random.Random(7)
        first = gifts.suggest(self.ana, "", "amigo", "ate150", rng)["gifts"]
        self.assertEqual(len({i.title for i in first}), len(first))
        rounds = {tuple(i.title for i in gifts.suggest(self.ana, "", "amigo", "ate150",
                                                         rng)["gifts"]) for _ in range(10)}
        self.assertGreater(len(rounds), 1)

    def test_work_relation_avoids_intimate_gifts(self):
        intimate = {"Passeio ou dia de spa", "Relógio ou smartwatch", "Perfume"}
        for seed in range(40):
            for budget in ("ate300", "ate500"):
                result = gifts.suggest(self.ana, "f", "trabalho", budget, random.Random(seed))
                self.assertFalse(intimate & {i.title for i in result["gifts"]})

    def test_budgets_go_up_to_500(self):
        self.assertEqual(list(gifts.BUDGETS), ["ate50", "ate150", "ate300", "ate500"])
        self.assertEqual(gifts.BUDGETS["ate500"], "R$ 300 a R$ 500")
        top = {i.title for i in gifts.GIFTS if "ate500" in i.budgets}
        self.assertGreaterEqual(len(top), 20)

    def test_unknown_treatment_only_gets_neutral_items(self):
        for seed in range(40):
            result = gifts.suggest(self.ana, "", "par", "ate500", random.Random(seed))
            for idea in [*result["gifts"], result["moment"]]:
                self.assertEqual(idea.genders, "fm", idea.title)

    def test_old_budget_from_previous_version_still_works(self):
        self.store.set("gift_profile:" + self.ana.id,
                       {"gender": "f", "relation": "amigo", "budget": "mais150"})
        self.assertEqual(gifts.load_profile(self.store, self.ana)["budget"], "ate300")
        result = gifts.suggest(self.ana, "f", "amigo", "mais150", random.Random(2))
        self.assertTrue(all(i.fits("f", "ate300", "amigo") for i in result["gifts"]))

    def test_profile_defaults_to_guess_then_persists_choice(self):
        profile = gifts.load_profile(self.store, self.ana)
        self.assertEqual((profile["gender"], profile["suggested"]), ("f", True))
        gifts.save_profile(self.store, self.ana, "", "trabalho", "ate50")
        profile = gifts.load_profile(self.store, self.ana)
        self.assertEqual((profile["gender"], profile["relation"], profile["suggested"]),
                         ("", "trabalho", False))
        with self.assertRaises(ValueError):
            gifts.save_profile(self.store, self.ana, "x", "amigo", "ate50")


if __name__ == "__main__":
    unittest.main()
