import json
import unittest
from dataclasses import replace
from pathlib import Path

from packing.parser import load_questions, parse_manual
from packing.report import build_data, render_report


DATA = Path(__file__).resolve().parents[1] / "data"


class ReportDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manual = parse_manual((DATA / "manual.md").read_text(encoding="utf-8"))
        cls.questions = load_questions(
            (DATA / "questions.json").read_text(encoding="utf-8"), cls.manual
        )
        cls.data = build_data(cls.manual, cls.questions)

    def test_every_run_accounts_for_only_admitted_evidence(self):
        for q in self.data["questions"]:
            for mode in ("plain", "grouped"):
                for budget, run in enumerate(q[mode]):
                    with self.subTest(q=q["id"], mode=mode, budget=budget):
                        self.assertEqual([s["id"] for s in run["steps"]], list(q["ranking"]))
                        accepted = [s for s in run["steps"] if not s["reason"]]
                        notes = [ref for s in accepted for ref in s["notes"]]
                        self.assertEqual(len(notes), len(set(notes)))
                        self.assertEqual(run["used"], sum(s["cost"] for s in accepted))
                        self.assertLessEqual(run["used"], budget)
                        if mode == "plain":
                            self.assertFalse(notes)
                self.assertTrue(all(not s["reason"] for s in q[mode][-1]["steps"]))

    def test_budget_range_is_bounded_by_the_evidence(self):
        data = build_data(self.manual, self.questions, 100_000)
        self.assertEqual(data["budget"], 100_000)
        self.assertEqual(data["questions"], self.data["questions"])
        self.assertEqual(len(data["questions"][2]["grouped"]), 35)

    def test_expected_answer_only_changes_grading(self):
        altered = replace(self.questions[0], expected_answer="Friday")
        run = build_data(self.manual, [altered])["questions"][0]["grouped"][18]
        self.assertEqual(run["answer"], "Monday")
        self.assertEqual(run["status"], "mismatch")

    def test_report_distinguishes_missing_evidence_and_incorrect_answers(self):
        q1, _, q3 = self.data["questions"]
        self.assertEqual(q1["plain"][18]["status"], "mismatch")
        self.assertEqual(q1["grouped"][18]["status"], "match")
        self.assertEqual(q3["grouped"][20]["status"], "missing")

    def test_report_is_self_contained_and_reproducible(self):
        html = render_report(self.manual, self.questions)
        self.assertEqual(render_report(self.manual, self.questions), html)
        self.assertIn('<input id="budget"', html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn("{{DATA}}", html)
        self.assertNotIn("{{STYLE}}", html)
        self.assertNotIn("{{SCRIPT}}", html)

    def test_fixture_text_cannot_close_the_json_element(self):
        text = "Question </script><b>one</b> & two"
        question = replace(self.questions[0], question=text)
        html = render_report(self.manual, [question], 20)
        self.assertNotIn(text, html)
        payload = html.split('<script id="report-data" type="application/json">')[1]
        decoded = json.loads(payload.split("</script>")[0])
        self.assertEqual(decoded["questions"][0]["question"], text)
        self.assertEqual(decoded["budget"], 20)
