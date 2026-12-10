
import unittest

from lexer import Lexer
from syntax.parser_core import Parser
from syntax.diagnostics import SyntaxFailure
from syntax.parse_tree import render_tree


class TestGrammarParser(unittest.TestCase):

    def parse_source(self, source):
        lexer = Lexer(source)
        lexer.tokenize()

        self.assertEqual(
            [error.attrs["message"] for error in lexer.errors],
            [],
            "The lexer should accept this test input.",
        )

        parser = Parser(
            lexer.parser_stream(),
            filename="test.kemi",
        )

        return parser.parse()

    def test_mass_declaration(self):
        tree = self.parse_source(
            "mass m = 36 g;"
        )

        output = render_tree(tree)

        self.assertIn("<program>", output)
        self.assertIn("<declaration_stmt>", output)
        self.assertIn("MASS_DECL", output)
        self.assertIn("G_UNIT", output)

    def test_temperature_declaration(self):
        tree = self.parse_source(
            "temperature room = 25 Cel;"
        )

        self.assertIn(
            "CEL_UNIT",
            render_tree(tree),
        )

    def test_arithmetic_expression(self):
        tree = self.parse_source(
            "number result = (3 + 4) * 2;"
        )

        output = render_tree(tree)

        self.assertIn("<sum_expr>", output)
        self.assertIn("<product_expr>", output)
        self.assertIn("MUL_OP", output)

    def test_boolean_expression(self):
        tree = self.parse_source(
            "boolean ready = true && !false;"
        )

        output = render_tree(tree)

        self.assertIn("AND_LOGOP", output)
        self.assertIn("NOT_LOGOP", output)

    def test_multiple_statements(self):
        tree = self.parse_source(
            "mass m = 36 g; show m;"
        )

        self.assertEqual(tree.symbol, "<program>")

    def test_missing_expression(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source("mass m = ;")

        diagnostic = result.exception.diagnostic

        self.assertEqual(
            diagnostic.code,
            "KEM-SYN-101",
        )

        self.assertEqual(diagnostic.column, 10)

    def test_missing_semicolon(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source("mass m = 36 g")

        diagnostic = result.exception.diagnostic

        self.assertEqual(
            diagnostic.code,
            "KEM-SYN-102",
        )

    def test_unclosed_parenthesis(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source("show (3 + 2;")

        diagnostic = result.exception.diagnostic

        self.assertEqual(
            diagnostic.code,
            "KEM-SYN-103",
        )


if __name__ == "__main__":
    unittest.main()
