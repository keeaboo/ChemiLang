
"""Stress tests for KemiLang syntax error recovery."""

import unittest

from lexer import Lexer
from syntax.runner import analyze
from syntax.recovery import RecoveringParser
from syntax.derivations import terminal_tokens


class TestRecoveryStress(unittest.TestCase):

    def check_errors(self, source, expected_codes):
        result = analyze(
            source,
            filename="recovery_stress.kemi",
        )

        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "syntax")

        actual_codes = [
            error["code"] for error in result.errors
        ]

        self.assertEqual(actual_codes, expected_codes)

        for error in result.errors:
            self.assertEqual(
                error["filename"],
                "recovery_stress.kemi",
            )

        return result

    def test_consecutive_errors(self):
        result = self.check_errors(
            "show ;\n"
            "show ;\n"
            "show 10;",
            ["KEM-SYN-101", "KEM-SYN-101"],
        )

        self.assertEqual(
            [error["line"] for error in result.errors],
            [1, 2],
        )

    def test_multiple_errors_inside_block(self):
        self.check_errors(
            "when (true) {\n"
            "    show ;\n"
            "    show ;\n"
            "    show 10;\n"
            "}\n"
            "show ;",
            [
                "KEM-SYN-101",
                "KEM-SYN-101",
                "KEM-SYN-101",
            ],
        )

    def test_nested_conditional_errors(self):
        self.check_errors(
            "when (true) {\n"
            "    when (false) {\n"
            "        show ;\n"
            "    }\n"
            "    show ;\n"
            "}\n"
            "show ;",
            [
                "KEM-SYN-101",
                "KEM-SYN-101",
                "KEM-SYN-101",
            ],
        )

    def test_malformed_condition_recovery(self):
        self.check_errors(
            "when (true { show 1; }\n"
            "show ;",
            [
                "KEM-SYN-103",
                "KEM-SYN-101",
            ],
        )

    def test_repeat_condition_recovery(self):
        self.check_errors(
            "repeat { show 1; } until ();\n"
            "show ;",
            [
                "KEM-SYN-101",
                "KEM-SYN-101",
            ],
        )

    def test_sample_field_recovery(self):
        self.check_errors(
            "sample water_sample {\n"
            "    mass = ;\n"
            "    volume = 9 mL;\n"
            "}\n"
            "show ;",
            [
                "KEM-SYN-101",
                "KEM-SYN-101",
            ],
        )

    def test_missing_closing_brace(self):
        self.check_errors(
            "when (true) {\n"
            "    show ;",
            [
                "KEM-SYN-101",
                "KEM-SYN-104",
            ],
        )

    def test_valid_statements_survive_recovery(self):
        source = (
            "mass first = ;\n"
            "show 10;\n"
            "number second = ;\n"
            "show 20;"
        )

        lexer = Lexer(source)
        lexer.tokenize()

        self.assertFalse(lexer.errors)

        parser = RecoveringParser(
            lexer.parser_stream(),
        )

        recovered_tree = parser.parse()

        self.assertEqual(len(parser.diagnostics), 2)

        lexemes = [
            token.lexeme
            for token in terminal_tokens(recovered_tree)
        ]

        self.assertEqual(
            lexemes,
            ["show", "10", ";", "show", "20", ";"],
        )

    def test_invalid_program_has_no_final_ast(self):
        result = analyze(
            "show ; show 10;",
            include_derivations=True,
        )

        self.assertFalse(result.ok)
        self.assertIsNone(result.ast)
        self.assertIsNone(result.leftmost)
        self.assertIsNone(result.rightmost)

    def test_valid_program_still_succeeds(self):
        result = analyze(
            "show 10; show 20;",
            include_derivations=True,
        )

        self.assertTrue(result.ok)
        self.assertEqual(result.errors, [])
        self.assertEqual(len(result.ast.statements), 2)
        self.assertIsNotNone(result.leftmost)
        self.assertIsNotNone(result.rightmost)


if __name__ == "__main__":
    unittest.main()
