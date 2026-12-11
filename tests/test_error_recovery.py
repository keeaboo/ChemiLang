import unittest

from lexer import Lexer
from syntax.runner import analyze
from syntax.parser_core import Parser
from syntax.diagnostics import SyntaxFailure


class TestErrorRecovery(unittest.TestCase):

    def test_multiple_top_level_errors(self):
        source = (
            "mass first = ;\n"
            "show 10;\n"
            "number second = ;\n"
            "show 20;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "syntax")
        self.assertEqual(len(result.errors), 2)

        self.assertEqual(
            [error["line"] for error in result.errors],
            [1, 3],
        )

    def test_recover_after_missing_semicolon(self):
        source = (
            "number first = 5\n"
            "show 10;\n"
            "show ;\n"
            "show 20;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertEqual(len(result.errors), 2)

        codes = [
            error["code"]
            for error in result.errors
        ]

        self.assertEqual(
            codes,
            ["KEM-SYN-102", "KEM-SYN-101"],
        )

    def test_error_inside_when_block(self):
        source = (
            "when (true) {\n"
            "    show ;\n"
            "    show 2;\n"
            "}\n"
            "show ;\n"
            "show 3;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertEqual(len(result.errors), 2)

    def test_error_inside_sample(self):
        source = (
            "sample water_sample {\n"
            "    mass = ;\n"
            "    volume = 9 mL;\n"
            "}\n"
            "show ;\n"
            "show 1;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertEqual(len(result.errors), 2)

    def test_missing_brace_is_reported(self):
        result = analyze(
            "when (true) { show ;"
        )

        codes = [
            error["code"]
            for error in result.errors
        ]

        self.assertIn("KEM-SYN-101", codes)
        self.assertIn("KEM-SYN-104", codes)

    def test_no_ast_from_invalid_program(self):
        result = analyze(
            "show ; show 2;",
            include_derivations=True,
        )

        self.assertFalse(result.ok)
        self.assertIsNone(result.ast)
        self.assertIsNone(result.parse_tree)
        self.assertIsNone(result.leftmost)
        self.assertIsNone(result.rightmost)

    def test_valid_program_still_works(self):
        result = analyze(
            "mass m = 36 g; show m;",
            include_derivations=True,
        )

        self.assertTrue(result.ok)
        self.assertEqual(result.errors, [])
        self.assertIsNotNone(result.ast)
        self.assertIsNotNone(result.parse_tree)
        self.assertIsNotNone(result.leftmost)

    def test_original_parser_remains_strict(self):
        lexer = Lexer("mass first = ; show ;")
        lexer.tokenize()

        parser = Parser(lexer.parser_stream())

        with self.assertRaises(SyntaxFailure):
            parser.parse()


if __name__ == "__main__":
    unittest.main()