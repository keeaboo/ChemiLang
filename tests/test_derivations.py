
import unittest

from lexer import Lexer, DEMO_OK
from syntax.parser_core import Parser
from syntax.derivations import (
    derive,
    format_derivation,
    terminal_tokens,
)


class TestDerivations(unittest.TestCase):

    def build_tree(self, source):
        lexer = Lexer(source)
        lexer.tokenize()

        self.assertFalse(
            lexer.errors,
            [e.attrs.get("message") for e in lexer.errors],
        )

        tree = Parser(lexer.parser_stream()).parse()
        return tree, lexer

    def verify_steps(self, source, direction):
        """Replay every expansion and verify its position."""
        tree, lexer = self.build_tree(source)
        steps = list(derive(tree, direction))

        self.assertEqual(
            steps[0].sentential_form,
            ("<program>",),
        )

        current = list(steps[0].sentential_form)

        for step in steps[1:]:
            positions = [
                index
                for index, symbol in enumerate(current)
                if symbol.startswith("<")
                and symbol.endswith(">")
            ]

            self.assertTrue(positions)

            if direction == "leftmost":
                index = positions[0]
            else:
                index = positions[-1]

            self.assertEqual(current[index], step.expanded)

            current[index:index + 1] = list(
                step.replacement
            )

            self.assertEqual(
                tuple(current),
                step.sentential_form,
            )

        expected = [
            (token.type, token.lexeme)
            for token in lexer.parser_stream()
            if token.type != "EOF"
        ]

        actual = [
            (token.type, token.lexeme)
            for token in terminal_tokens(tree)
        ]

        # The parse tree must preserve the original tokens.
        self.assertEqual(actual, expected)

        # The completed derivation must match token types.
        self.assertEqual(
            tuple(current),
            tuple(token_type for token_type, _ in expected),
        )

        return steps

    def test_leftmost_declaration(self):
        steps = self.verify_steps(
            "mass m = 36 g;",
            "leftmost",
        )

        self.assertGreater(len(steps), 10)

    def test_rightmost_declaration(self):
        self.verify_steps(
            "mass m = 36 g;",
            "rightmost",
        )

    def test_multiple_statements(self):
        source = "number n = 2; show n;"

        for direction in ("leftmost", "rightmost"):
            with self.subTest(direction=direction):
                steps = self.verify_steps(
                    source, direction
                )

                # Two statements followed by termination.
                expansions = [
                    step.rule
                    for step in steps
                    if step.expanded == "<R1.statements>"
                ]

                self.assertEqual(
                    expansions,
                    [
                        "repeat-next",
                        "repeat-next",
                        "repeat-epsilon",
                    ],
                )

    def test_optional_unit_expansions(self):
        steps = self.verify_steps(
            "number n = 2; mass m = 36 g;",
            "leftmost",
        )

        unit_steps = [
            step
            for step in steps
            if step.expanded == "<R30.unit>"
        ]

        self.assertEqual(len(unit_steps), 2)
        self.assertEqual(
            {step.rule for step in unit_steps},
            {"option-present", "option-epsilon"},
        )

    def test_reaction_coefficients(self):
        steps = self.verify_steps(
            "react water_form = 2H2 + O2 yield 2H2O;",
            "rightmost",
        )

        coefficient_steps = [
            step for step in steps
            if step.expanded == "<R17.coefficient>"
        ]

        self.assertEqual(len(coefficient_steps), 3)
        self.assertEqual(
            sum(s.rule == "option-present" for s in coefficient_steps),
            2,
        )
        self.assertEqual(
            sum(s.rule == "option-epsilon" for s in coefficient_steps),
            1,
        )

    def test_nested_control_flow(self):
        source = (
            "when (true) { "
            "repeat { show 1; } until (true); "
            "} otherwise { show 2; }"
        )

        self.verify_steps(source, "leftmost")
        self.verify_steps(source, "rightmost")

    def test_empty_program(self):
        tree, _ = self.build_tree("")

        for direction in ("leftmost", "rightmost"):
            steps = list(derive(tree, direction))

            self.assertEqual(
                steps[-1].sentential_form,
                (),
            )
            self.assertEqual(
                steps[-1].rule,
                "repeat-epsilon",
            )

    def test_formatted_output(self):
        tree, _ = self.build_tree("show 2;")
        output = format_derivation(
            derive(tree, "leftmost")
        )

        self.assertIn("0. <program>", output)
        self.assertIn("[R1]", output)
        self.assertIn("→ ε", output)
        self.assertIn("⇒", output)

    def test_invalid_direction(self):
        tree, _ = self.build_tree("show 2;")

        with self.assertRaises(ValueError):
            list(derive(tree, "middle"))

    def test_complete_lexer_demo(self):
        for direction in ("leftmost", "rightmost"):
            with self.subTest(direction=direction):
                self.verify_steps(DEMO_OK, direction)


if __name__ == "__main__":
    unittest.main()
