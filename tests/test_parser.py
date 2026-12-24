import json
import unittest

from packing.models import Paragraph, Question
from packing.parser import load_questions, parse_manual


class ManualTests(unittest.TestCase):
    def test_paragraph_order_wrapping_and_distinct_direct_references(self):
        manual = parse_manual(
            "Read[^b] this\r\nfirst.[^a-1][^b]\r\n \r\nNext.\r\n\r\n"
            "[^a-1]: First note.\r\n[^b]: Second note."
        )
        self.assertEqual(list(manual.paragraphs), ["P1", "P2"])
        self.assertEqual(
            manual.paragraphs["P1"], Paragraph("P1", "Read this first.", ("b", "a-1"))
        )
        self.assertEqual(manual.paragraphs["P2"], Paragraph("P2", "Next.", ()))
        self.assertEqual(manual.notes, {"a-1": "First note.", "b": "Second note."})

    def test_invalid_manuals(self):
        cases = [
            ("[^a]: Only a note.", "no paragraphs"),
            ("Text.[^missing]", "P1: undefined footnote"),
            ("Text.[^bad id]", "P1: malformed"),
            ("Text.[^oops", "P1: malformed"),
            ("[^a]\n\n[^a]: Note.", "missing paragraph text"),
            ("Text.\n\n[^a]: A\n[^a]: B", "duplicate footnote"),
            ("Text.\n\n[^a]: ", "requires plain text"),
            ("Text.\n\n[^a]: Another.[^b]", "requires plain text"),
            ("Text.\n\n[^a]: First line.\n  Continuation.", "blank line"),
        ]
        for source, error in cases:
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, error):
                parse_manual(source)


class QuestionTests(unittest.TestCase):
    manual = parse_manual("One.\n\nTwo.")
    row = {
        "id": "Q1",
        "question": "How many?",
        "ranking": ["P2", "P1"],
        "expected_answer": "Two",
    }

    def test_preserves_retrieval_order(self):
        self.assertEqual(
            load_questions(json.dumps([self.row]), self.manual),
            [Question("Q1", "How many?", ("P2", "P1"), "Two")],
        )

    def test_invalid_questions(self):
        cases = [
            ([], "non-empty array"),
            ([self.row, self.row], "Duplicate question id"),
            ([self.row | {"id": "bad id"}], "invalid id"),
            ([self.row | {"expected_answer": ""}], "expected_answer"),
            ([self.row | {"ranking": []}], "non-empty ranking"),
            ([self.row | {"ranking": ["P9"]}], "Q1: unknown paragraph"),
            ([self.row | {"ranking": ["P1", "P1"]}], "duplicate paragraph"),
        ]
        for rows, error in cases:
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, error):
                load_questions(json.dumps(rows), self.manual)
