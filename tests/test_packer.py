import unittest

from packing.packer import pack
from packing.parser import parse_manual


class PackingTests(unittest.TestCase):
    manual = parse_manual(
        "First one.[^b][^a][^b]\n\nSecond.[^b]\n\nLast.\n\n"
        "[^a]: Two words.\n[^b]: One."
    )
    ranking = ("P1", "P2", "P3")

    def test_baseline_strips_note_markers_and_keeps_rank_order(self):
        result = pack(self.manual, ("P3", "P1", "P2"), 3, with_notes=False)
        self.assertEqual(list(result.context.paragraphs), ["P3", "P1"])
        self.assertEqual(result.context.paragraphs["P1"], "First one.")
        self.assertEqual(result.context.notes, {})
        self.assertEqual(result.used, 3)

    def test_multiple_notes_and_exact_fit(self):
        result = pack(self.manual, self.ranking, 6, with_notes=True)
        self.assertEqual(list(result.context.notes), ["b", "a"])
        self.assertEqual([step.cost for step in result.decisions], [5, 1, 1])
        self.assertEqual([step.accepted for step in result.decisions], [True, True, False])
        self.assertEqual(result.used, 6)

    def test_skipped_group_does_not_mark_any_note_as_seen(self):
        result = pack(self.manual, self.ranking, 3, with_notes=True)
        first, second, third = result.decisions
        self.assertEqual(first.reason, "Needs 5 words, 3 available")
        self.assertEqual(second.remaining, 3)
        self.assertEqual(second.new_notes, ("b",))
        self.assertTrue(third.accepted)
        self.assertEqual(list(result.context.paragraphs), ["P2", "P3"])
        self.assertEqual(result.context.notes, {"b": "One."})
        self.assertEqual(result.used, 3)

    def test_every_budget_respects_the_cost_of_admitted_text(self):
        for budget in range(9):
            for with_notes in (False, True):
                with self.subTest(budget=budget, with_notes=with_notes):
                    result = pack(self.manual, self.ranking, budget, with_notes=with_notes)
                    context = result.context
                    texts = [*context.paragraphs.values(), *context.notes.values()]
                    self.assertEqual(result.used, len(" ".join(texts).split()))
                    self.assertLessEqual(result.used, budget)
                    self.assertEqual(len(result.decisions), len(self.ranking))

    def test_negative_budget_is_invalid(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            pack(self.manual, self.ranking, -1, with_notes=False)
