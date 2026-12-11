
"""Tests for combined lexical and syntax error recovery."""

import unittest

from lexer import Lexer
from syntax.runner import analyze
from syntax.recovery import RecoveringParser
from syntax.derivations import terminal_tokens


class TestMixedErrorRecovery(unittest.TestCase):

    def test_lexical_and_syntax_errors_together(self):
        source = (
            "mass first = 36g;\n"
            "show 10;\n"
            "number second = ;\n"
            "show 20;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "mixed")

        self.assertEqual(len(result.errors), 2)
        self.assertEqual(
            [error["phase"] for error in result.errors],
            ["lexical", "syntax"],
        )

        self.assertEqual(
            [error["line"] for error in result.errors],
            [1, 3],
        )

    def test_only_lexical_error(self):
        result = analyze(
            "mass m = 36g;\nshow 10;"
        )

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "lexical")
        self.assertEqual(len(result.errors), 1)

    def test_missing_brace_before_later_statement(self):
        source = (
            "when (true) {\n"
            "    show 10;\n"
            "show 20;\n"
            "show ;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "syntax")

        self.assertEqual(
            [error["code"] for error in result.errors],
            ["KEM-SYN-104", "KEM-SYN-101"],
        )

        self.assertEqual(
            [error["line"] for error in result.errors],
            [3, 4],
        )

    def test_valid_statement_survives_missing_brace(self):
        source = (
            "when (true) {\n"
            "    show 10;\n"
            "show 20;"
        )

        lexer = Lexer(source)
        lexer.tokenize()
        self.assertFalse(lexer.errors)

        parser = RecoveringParser(
            lexer.parser_stream()
        )
        tree = parser.parse()

        self.assertTrue(parser.diagnostics)
        self.assertEqual(
            parser.diagnostics[0].code,
            "KEM-SYN-104",
        )

        lexemes = [
            token.lexeme
            for token in terminal_tokens(tree)
        ]

        # The later statement must still be parsed.
        self.assertIn("20", lexemes)

    def test_missing_brace_before_otherwise(self):
        source = (
            "when (true) {\n"
            "    show 1;\n"
            "otherwise {\n"
            "    show 2;\n"
            "}\n"
            "show 3;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertIn(
            "KEM-SYN-104",
            [error["code"] for error in result.errors],
        )

    def test_missing_brace_before_until(self):
        source = (
            "repeat {\n"
            "    show 1;\n"
            "until (true);\n"
            "show 2;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertIn(
            "KEM-SYN-104",
            [error["code"] for error in result.errors],
        )

    def test_missing_inner_brace(self):
        source = (
            "when (true) {\n"
            "    when (false) {\n"
            "        show 1;\n"
            "    show 2;\n"
            "}\n"
            "show ;"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertIn(
            "KEM-SYN-104",
            [error["code"] for error in result.errors],
        )
        self.assertIn(
            "KEM-SYN-101",
            [error["code"] for error in result.errors],
        )

    def test_lexical_error_inside_block(self):
        source = (
            "when (true) {\n"
            "    mass m = 36g;\n"
            "    show 1;\n"
            "    show ;\n"
            "}"
        )

        result = analyze(source)

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "mixed")

        phases = [error["phase"] for error in result.errors]

        self.assertIn("lexical", phases)
        self.assertIn("syntax", phases)

    def test_valid_unindented_block(self):
        # Indentation must NOT become a grammar rule.
        source = (
            "when (true) {\n"
            "show 1;\n"
            "show 2;\n"
            "}"
        )

        result = analyze(source)

        self.assertTrue(
            result.ok,
            f"Unexpected errors: {result.errors}",
        )

    def test_valid_program_unchanged(self):
        result = analyze(
            "mass m = 36 g; show m;",
            include_derivations=True,
        )

        self.assertTrue(result.ok)
        self.assertEqual(result.stage, "complete")
        self.assertEqual(result.errors, [])
        self.assertIsNotNone(result.ast)
        self.assertIsNotNone(result.leftmost)
        self.assertIsNotNone(result.rightmost)

    def test_no_ast_when_errors_exist(self):
        result = analyze(
            "mass m = 36g; show ;",
            include_derivations=True,
        )

        self.assertFalse(result.ok)
        self.assertIsNone(result.ast)
        self.assertIsNone(result.parse_tree)
        self.assertIsNone(result.leftmost)
        self.assertIsNone(result.rightmost)


if __name__ == "__main__":
    unittest.main()
