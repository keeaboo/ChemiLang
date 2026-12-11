
import unittest

from lexer import Lexer
from syntax.parser_core import Parser
from syntax.parse_tree import render_tree
from syntax.diagnostics import SyntaxFailure


class TestStatementRules(unittest.TestCase):

    def parse_source(self, source):
        lexer = Lexer(source)
        lexer.tokenize()

        self.assertFalse(
            lexer.errors,
            [error.attrs.get("message") for error in lexer.errors],
        )

        parser = Parser(lexer.parser_stream())
        return parser.parse()

    def test_sample_declaration(self):
        tree = self.parse_source(
            "sample water_sample { "
            "formula = H2O; "
            "mass = 9 g; "
            "}"
        )

        output = render_tree(tree)

        self.assertIn("<sample_stmt>", output)
        self.assertIn("<sample_field>", output)
        self.assertIn("FORML_PROP", output)
        self.assertIn("MASS_PROP", output)

    def test_empty_sample(self):
        tree = self.parse_source("sample empty_flask { }")

        self.assertIn("<sample_stmt>", render_tree(tree))

    def test_calculation(self):
        tree = self.parse_source(
            "calc total = 10 g + 5 g;"
        )

        self.assertIn("<calc_stmt>", render_tree(tree))

    def test_assignment(self):
        tree = self.parse_source(
            "mass sample_mass = 10 g;"
            "set sample_mass = 20 g;"
        )

        self.assertIn("<set_stmt>", render_tree(tree))

    def test_change_statements(self):
        tree = self.parse_source(
            "mass sample_mass = 10 g;"
            "increase sample_mass by 5 g;"
            "decrease sample_mass by 2 g;"
            "scale sample_mass by 2;"
        )

        output = render_tree(tree)

        self.assertEqual(
            output.count("<change_stmt>"),
            3,
        )

    def test_missing_sample_value(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source(
                "sample s { mass = ; }"
            )

        self.assertEqual(
            result.exception.diagnostic.code,
            "KEM-SYN-101",
        )


if __name__ == "__main__":
    unittest.main()
