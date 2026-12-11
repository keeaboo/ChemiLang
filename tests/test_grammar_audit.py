
"""Integration audit for the complete KemiLang syntax analyzer."""

import json
import unittest
from dataclasses import fields

from lexer import Lexer, DEMO_OK
from parser import Node, Stub

from syntax.runner import analyze
from syntax.derivations import terminal_tokens


def walk_tree(node):
    """Visit every node in the formal parse tree."""
    yield node

    for child in node.children:
        yield from walk_tree(child)


def walk_ast(value):
    """Visit every AST node, including nested statements."""
    if isinstance(value, list):
        for item in value:
            yield from walk_ast(item)

    elif isinstance(value, Node):
        yield value

        for field in fields(value):
            yield from walk_ast(
                getattr(value, field.name)
            )


class TestGrammarAudit(unittest.TestCase):

    def valid_result(self, source, **options):
        result = analyze(source, **options)

        self.assertTrue(
            result.ok,
            f"Analysis failed: {result.errors}",
        )

        return result

    def test_all_35_grammar_rules(self):
        # DEMO_OK covers most rules.
        # The added set statement covers R11.
        source = DEMO_OK + "\nset total = 8 g;"

        result = self.valid_result(source)

        actual_rules = {
            node.rule
            for node in walk_tree(result.parse_tree)
        }

        expected_rules = {
            f"R{number}"
            for number in range(1, 36)
        }

        missing = expected_rules - actual_rules

        self.assertFalse(
            missing,
            f"Grammar rules not exercised: {sorted(missing)}",
        )

    def test_all_statement_categories(self):
        source = DEMO_OK + "\nset total = 8 g;"
        result = self.valid_result(source)

        found = {
            node.children[0].symbol
            for node in walk_tree(result.parse_tree)
            if node.symbol == "<statement>"
        }

        expected = {
            "<declaration_stmt>",
            "<sample_stmt>",
            "<show_stmt>",
            "<calc_stmt>",
            "<set_stmt>",
            "<change_stmt>",
            "<conditional_stmt>",
            "<repeat_stmt>",
            "<reaction_stmt>",
            "<balance_stmt>",
            "<convert_stmt>",
        }

        self.assertEqual(found, expected)

    def test_parse_tree_preserves_lexer_tokens(self):
        source = DEMO_OK

        lexer = Lexer(source)
        lexer.tokenize()

        self.assertFalse(lexer.errors)

        result = self.valid_result(source)

        expected = [
            (token.type, token.lexeme, token.pos)
            for token in lexer.parser_stream()
            if token.type != "EOF"
        ]

        actual = [
            (token.type, token.lexeme, token.pos)
            for token in terminal_tokens(result.parse_tree)
        ]

        self.assertEqual(actual, expected)

    def test_both_derivations_match(self):
        source = "mass m = 36 g; show m;"

        result = self.valid_result(
            source,
            include_derivations=True,
        )

        lexer = Lexer(source)
        lexer.tokenize()

        expected = tuple(
            token.type
            for token in lexer.parser_stream()
            if token.type != "EOF"
        )

        self.assertEqual(
            result.leftmost[0].sentential_form,
            ("<program>",),
        )

        self.assertEqual(
            result.rightmost[0].sentential_form,
            ("<program>",),
        )

        self.assertEqual(
            result.leftmost[-1].sentential_form,
            expected,
        )

        self.assertEqual(
            result.rightmost[-1].sentential_form,
            expected,
        )

    def test_ast_contains_no_stubs(self):
        result = self.valid_result(DEMO_OK)

        ast_nodes = list(walk_ast(result.ast))

        self.assertGreater(len(ast_nodes), 10)

        for node in ast_nodes:
            self.assertNotIsInstance(node, Stub)

    def test_comments_are_ignored_by_parser(self):
        source = "# A comment\nshow 2;"

        result = self.valid_result(source)

        # The runner retains comments in its lexer output.
        token_types = [
            token["type"]
            for token in result.tokens
        ]

        self.assertIn("LINE_CMT", token_types)

        # But comments are not part of the grammar tree.
        tree_tokens = [
            token.type
            for token in terminal_tokens(result.parse_tree)
        ]

        self.assertNotIn("LINE_CMT", tree_tokens)

    def test_additional_grammar_alternatives(self):
        examples = (
            "react r = H + O yield H2O;",
            "show 1 || 0;",
            "show 5 % 2;",
            "show roundup(1.2);",
            "when (true) { }",
            "sample empty_sample { }",
        )

        for source in examples:
            with self.subTest(source=source):
                self.valid_result(source)

    def test_errors_are_classified_correctly(self):
        examples = (
            ("mass m = 36g;", "lexical", None),
            ("mass m = ;", "syntax", "KEM-SYN-101"),
            ("show (2 + 3;", "syntax", "KEM-SYN-103"),
            (
                "when (true) { show 2;",
                "syntax",
                "KEM-SYN-104",
            ),
            (
                "convert 500 mL to into result;",
                "syntax",
                "KEM-SYN-106",
            ),
        )

        for source, stage, code in examples:
            with self.subTest(source=source):
                result = analyze(
                    source,
                    filename="audit.kemi",
                )

                self.assertFalse(result.ok)
                self.assertEqual(result.stage, stage)
                self.assertTrue(result.errors)

                self.assertIsNone(result.ast)
                self.assertIsNone(result.parse_tree)

                if code is not None:
                    self.assertEqual(
                        result.errors[0]["code"],
                        code,
                    )

    def test_serialization_of_complete_program(self):
        result = self.valid_result(DEMO_OK)
        data = result.to_dict()

        serialized = json.dumps(data)
        decoded = json.loads(serialized)

        self.assertTrue(decoded["ok"])
        self.assertEqual(decoded["stage"], "complete")
        self.assertEqual(
            decoded["ast"]["node_type"],
            "Program",
        )

    def test_derivation_step_limit(self):
        # The runner currently propagates the limit error.
        with self.assertRaises(ValueError):
            analyze(
                "show 2;",
                include_derivations=True,
                max_derivation_steps=2,
            )


if __name__ == "__main__":
    unittest.main()
