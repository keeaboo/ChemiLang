
import unittest

from lexer import Lexer, DEMO_OK
from syntax.parser_core import Parser
from syntax.parse_tree import render_tree
from syntax.diagnostics import SyntaxFailure


class TestChemistryParser(unittest.TestCase):

    def parse_source(self, source):
        lexer = Lexer(source)
        lexer.tokenize()

        self.assertFalse(
            lexer.errors,
            [
                error.attrs.get("message")
                for error in lexer.errors
            ],
        )

        parser = Parser(
            lexer.parser_stream(),
            filename="chemistry_test.kemi",
        )

        return parser.parse(), lexer

    def test_reaction_with_coefficients(self):
        tree, _ = self.parse_source(
            "react water_form = 2H2 + O2 yield 2H2O;"
        )

        output = render_tree(tree)

        self.assertIn("<reaction_stmt>", output)
        self.assertIn("<reaction_side>", output)
        self.assertIn("<species>", output)
        self.assertEqual(output.count("COEFF_LIT"), 2)
        self.assertIn("YIELD_CHEMOP", output)

    def test_reaction_without_coefficients(self):
        tree, _ = self.parse_source(
            "react water_form = H2 + O2 yield H2O;"
        )

        output = render_tree(tree)

        self.assertIn("<reaction_stmt>", output)
        self.assertNotIn("COEFF_LIT '", output)
        self.assertIn("R17.coefficient", output)

    def test_reaction_with_grouped_formula(self):
        tree, _ = self.parse_source(
            "react r = 2Ca(OH)2 yield CaO;"
        )

        output = render_tree(tree)

        self.assertIn("COEFF_LIT '2'", output)
        self.assertIn("FORML_LIT 'Ca(OH)2'", output)

    def test_balance_statement(self):
        tree, _ = self.parse_source(
            "react r = H2 + O2 yield H2O;"
            "bal r into balanced_r;"
            "balance r into second_result;"
        )

        output = render_tree(tree)

        self.assertEqual(
            output.count("<balance_stmt>"),
            2,
        )

    def test_volume_conversion(self):
        tree, _ = self.parse_source(
            "convert 500 mL to L into liquid_volume;"
        )

        output = render_tree(tree)

        self.assertIn("<convert_stmt>", output)
        self.assertIn("ML_UNIT", output)
        self.assertIn("L_UNIT", output)
        self.assertIn("TO_CONN", output)
        self.assertIn("INTO_CONN", output)

    def test_temperature_conversion(self):
        tree, _ = self.parse_source(
            "convert 25 Cel to Fah into fahrenheit;"
        )

        output = render_tree(tree)

        self.assertIn("CEL_UNIT", output)
        self.assertIn("FAH_UNIT", output)

    def test_missing_reaction_species(self):
        with self.assertRaises(SyntaxFailure):
            self.parse_source(
                "react r = H2 + yield H2O;"
            )

    def test_missing_conversion_unit(self):
        with self.assertRaises(SyntaxFailure):
            self.parse_source(
                "convert 500 mL to into result;"
            )

    def test_missing_balance_semicolon(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source(
                "bal r into balanced_r"
            )

        self.assertEqual(
            result.exception.diagnostic.code,
            "KEM-SYN-102",
        )

    def test_complete_lexer_demo(self):
        tree, lexer = self.parse_source(DEMO_OK)

        self.assertEqual(tree.symbol, "<program>")

        # Verify that every significant source token
        # appears in the completed formal parse tree.
        leaves = []

        def collect(node):
            if node.token is not None:
                leaves.append(
                    (node.token.type, node.token.lexeme)
                )

            for child in node.children:
                collect(child)

        collect(tree)

        expected = [
            (token.type, token.lexeme)
            for token in lexer.parser_stream()
            if token.type != "EOF"
        ]

        self.assertEqual(leaves, expected)


if __name__ == "__main__":
    unittest.main()
