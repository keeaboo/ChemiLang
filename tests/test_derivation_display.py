
"""Tests for source-aware derivation display."""

import unittest

from lexer import Lexer
from syntax.parser_core import Parser
from syntax.derivations import derive
from app import app


class TestDerivationDisplay(unittest.TestCase):

    def build_tree(self, source):
        lexer = Lexer(source)
        lexer.tokenize()

        self.assertFalse(lexer.errors)

        return Parser(lexer.parser_stream()).parse()

    def test_single_line_source(self):
        tree = self.build_tree("show 2;")

        for direction in ("leftmost", "rightmost"):
            steps = list(derive(tree, direction))

            self.assertEqual(steps[0].source_line, 1)
            self.assertEqual(steps[0].source_end_line, 1)

    def test_multiline_source(self):
        tree = self.build_tree(
            "show 1;\n"
            "\n"
            "show 2;"
        )

        steps = list(derive(tree, "leftmost"))

        self.assertEqual(steps[0].source_line, 1)
        self.assertEqual(steps[0].source_end_line, 3)

        show_steps = [
            step
            for step in steps
            if step.expanded == "<show_stmt>"
        ]

        self.assertEqual(
            [step.source_line for step in show_steps],
            [1, 3],
        )

    def test_epsilon_source_line(self):
        tree = self.build_tree("show 2;")
        steps = list(derive(tree, "leftmost"))

        empty_steps = [
            step
            for step in steps
            if step.rule == "repeat-epsilon"
        ]

        self.assertTrue(empty_steps)
        self.assertTrue(
            any(step.source_line is None for step in empty_steps)
        )

    def test_flask_derivation_fields(self):
        client = app.test_client()

        response = client.post(
            "/api/analyze",
            json={"source": "show 2;"},
        )

        self.assertEqual(response.status_code, 200)

        data = response.get_json()
        rows = data["derivations"]

        directions = {
            row["direction"] for row in rows
        }

        self.assertEqual(
            directions,
            {"leftmost", "rightmost"},
        )

        steps = [
            row for row in rows
            if row.get("step") is not None
        ]

        self.assertTrue(steps)
        self.assertIn("source_span", steps[0])
        self.assertIn("compact_text", steps[0])
        self.assertIn("sentential_form", steps[0])


if __name__ == "__main__":
    unittest.main()
