import unittest
from pathlib import Path

from packing.answers import answer
from packing.packer import pack
from packing.parser import load_questions, parse_manual


DATA = Path(__file__).resolve().parents[1] / "data"


class ManualScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (DATA / "manual.md").read_text(encoding="utf-8")
        cls.manual = parse_manual(cls.source)
        questions = (DATA / "questions.json").read_text(encoding="utf-8")
        cls.questions = {q.id: q for q in load_questions(questions, cls.manual)}

    def compare(self, qid, budget=18):
        q = self.questions[qid]
        plain = pack(self.manual, q.ranking, budget, with_notes=False)
        grouped = pack(self.manual, q.ranking, budget, with_notes=True)
        return plain, grouped

    def test_fixture_counts(self):
        self.assertEqual(len(self.manual.paragraphs), 8)
        self.assertEqual(len(self.manual.notes), 3)
        self.assertEqual(len(self.questions), 3)

    def test_empty_context_and_partial_kit_evidence(self):
        for qid in self.questions:
            for result in self.compare(qid, budget=0):
                self.assertEqual(answer(qid, result.context), "Insufficient evidence")
        _, grouped = self.compare("Q2", budget=17)
        self.assertEqual(answer("Q2", grouped.context), "Insufficient evidence")

    def assert_expected_answer(self, qid, result):
        self.assertEqual(answer(qid, result.context), self.questions[qid].expected_answer)

    def test_weekend_exception_changes_the_answer(self):
        plain, grouped = self.compare("Q1")
        self.assertFalse(plain.context.notes)
        self.assertIn("seven days", answer("Q1", plain.context).lower())
        self.assertEqual(list(grouped.context.notes), ["weekend"])
        self.assert_expected_answer("Q1", grouped)

    def test_answer_follows_the_admitted_note_text(self):
        manual = parse_manual(self.source.replace("Monday", "Tuesday"))
        q = self.questions["Q1"]
        result = pack(manual, q.ranking, 18, with_notes=True)
        self.assertEqual(answer(q.id, result.context), "Tuesday")

    def test_shared_inspection_note_is_charged_once(self):
        plain, grouped = self.compare("Q2")
        self.assertEqual(list(grouped.context.paragraphs), ["P2", "P3"])
        self.assertEqual(list(grouped.context.notes), ["inspection"])
        self.assertEqual([d.cost for d in grouped.decisions[:2]], [12, 6])
        self.assertEqual(grouped.used, 18)
        for result in (plain, grouped):
            self.assert_expected_answer("Q2", result)

    def test_oversized_group_is_skipped_and_later_evidence_still_fits(self):
        plain, grouped = self.compare("Q3")
        skipped = grouped.decisions[0]
        self.assertEqual(skipped.paragraph_id, "P4")
        self.assertEqual((skipped.cost, skipped.remaining), (20, 18))
        self.assertFalse(skipped.accepted)
        self.assertTrue(skipped.reason)
        self.assertEqual(list(grouped.context.paragraphs), ["P5", "P6"])
        self.assertFalse(grouped.context.notes)
        self.assertEqual(grouped.used, 14)
        for result in (plain, grouped):
            self.assert_expected_answer("Q3", result)

    def test_larger_budget_admits_outdoor_group_and_displaces_indoor_answer(self):
        plain, grouped = self.compare("Q3", budget=20)
        self.assertEqual(list(grouped.context.paragraphs), ["P4"])
        self.assertEqual(list(grouped.context.notes), ["outdoor"])
        self.assert_expected_answer("Q3", plain)
        self.assertEqual(answer("Q3", grouped.context), "Insufficient evidence")
