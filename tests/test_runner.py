
import json
import unittest

from lexer import DEMO_OK
from parser import Program, Declaration

from syntax.runner import analyze
from syntax.parse_tree import render_tree


class TestAnalysisRunner(unittest.TestCase):

    def test_valid_program(self):
        result = analyze("mass m = 36 g;")

        self.assertTrue(result.ok)
        self.assertEqual(result.stage, "complete")
        self.assertEqual(result.errors, [])

        self.assertEqual(result.parse_tree.symbol, "<program>")
        self.assertIsInstance(result.ast, Program)
        self.assertIsInstance(
            result.ast.statements[0],
            Declaration,
        )

    def test_lexical_error(self):
        result = analyze("mass m = 36g;")

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "lexical")
        self.assertGreater(len(result.errors), 0)

        self.assertEqual(
            result.errors[0]["phase"],
            "lexical",
        )

        self.assertIsNone(result.parse_tree)
        self.assertIsNone(result.ast)

    def test_syntax_error(self):
        result = analyze(
            "mass m = ;",
            filename="invalid.kemi",
        )

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "syntax")

        self.assertEqual(
            result.errors[0]["code"],
            "KEM-SYN-101",
        )

        self.assertEqual(
            result.errors[0]["filename"],
            "invalid.kemi",
        )

        self.assertIsNone(result.ast)

    def test_derivations_disabled_by_default(self):
        result = analyze("show 2;")

        self.assertTrue(result.ok)
        self.assertIsNone(result.leftmost)
        self.assertIsNone(result.rightmost)

    def test_derivations_enabled(self):
        result = analyze(
            "show 2;",
            include_derivations=True,
        )

        self.assertTrue(result.ok)
        self.assertGreater(len(result.leftmost), 1)
        self.assertGreater(len(result.rightmost), 1)

        expected = (
            "SHOW_IO",
            "INT_LIT",
            "SEMICOL_DL",
        )

        self.assertEqual(
            result.leftmost[-1].sentential_form,
            expected,
        )

        self.assertEqual(
            result.rightmost[-1].sentential_form,
            expected,
        )

    def test_parse_tree_is_available(self):
        result = analyze("show 2;")

        output = render_tree(result.parse_tree)

        self.assertIn("<program>", output)
        self.assertIn("<show_stmt>", output)

    def test_serialized_result(self):
        result = analyze(
            "mass m = 36 g;",
            include_derivations=True,
        )

        data = result.to_dict()

        # Ensure the result can actually be encoded as JSON.
        encoded = json.dumps(data)
        decoded = json.loads(encoded)

        self.assertTrue(decoded["ok"])
        self.assertEqual(
            decoded["ast"]["node_type"],
            "Program",
        )

        self.assertEqual(
            decoded["ast"]["statements"][0]["node_type"],
            "Declaration",
        )

        self.assertIsInstance(
            decoded["parse_tree"],
            dict,
        )

        self.assertIsInstance(
            decoded["derivations"]["leftmost"],
            list,
        )

    def test_empty_program(self):
        result = analyze("")

        self.assertTrue(result.ok)
        self.assertEqual(result.ast.statements, [])

    def test_full_lexer_demo(self):
        result = analyze(DEMO_OK)

        self.assertTrue(result.ok)
        self.assertEqual(result.stage, "complete")
        self.assertGreater(len(result.ast.statements), 10)

    def test_source_must_be_text(self):
        with self.assertRaises(TypeError):
            analyze(123)


if __name__ == "__main__":
    unittest.main()
