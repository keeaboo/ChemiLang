
import unittest

from lexer import Lexer
from syntax.parser_core import Parser
from syntax.parse_tree import render_tree
from syntax.diagnostics import SyntaxFailure


class TestControlFlow(unittest.TestCase):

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
            filename="control_flow_test.kemi",
        )

        return parser.parse()

    def test_when_statement(self):
        tree = self.parse_source(
            'when (true) { show "Ready"; }'
        )

        output = render_tree(tree)

        self.assertIn("<conditional_stmt>", output)
        self.assertIn("<block>", output)
        self.assertIn("WHEN_COND", output)

    def test_when_otherwise(self):
        tree = self.parse_source(
            'when (true) { show "Yes"; } '
            'otherwise { show "No"; }'
        )

        output = render_tree(tree)

        self.assertIn("OTHWS_COND", output)
        self.assertIn("<conditional_stmt>", output)

    def test_nested_when(self):
        tree = self.parse_source(
            'when (true) { '
            'when (false) { show "A"; } '
            'otherwise { show "B"; } '
            '}'
        )

        output = render_tree(tree)

        self.assertEqual(
            output.count("<conditional_stmt>"),
            2,
        )

    def test_empty_block(self):
        tree = self.parse_source(
            "when (true) { }"
        )

        self.assertIn(
            "repeat-epsilon",
            render_tree(tree),
        )

    def test_repeat_until(self):
        tree = self.parse_source(
            'repeat { show "Step"; } until (true);'
        )

        output = render_tree(tree)

        self.assertIn("<repeat_stmt>", output)
        self.assertIn("UNT_LOOP", output)

    def test_nested_repeat(self):
        tree = self.parse_source(
            'repeat { '
            'repeat { show "Inner"; } until (true); '
            '} until (true);'
        )

        self.assertEqual(
            render_tree(tree).count("<repeat_stmt>"),
            2,
        )

    def test_missing_closing_brace(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source(
                'when (true) { show "Hello";'
            )

        self.assertEqual(
            result.exception.diagnostic.code,
            "KEM-SYN-104",
        )

    def test_missing_closing_parenthesis(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source(
                'when (true { show "Hello"; }'
            )

        self.assertEqual(
            result.exception.diagnostic.code,
            "KEM-SYN-103",
        )

    def test_missing_repeat_semicolon(self):
        with self.assertRaises(SyntaxFailure) as result:
            self.parse_source(
                'repeat { show "Hello"; } until (true)'
            )

        self.assertEqual(
            result.exception.diagnostic.code,
            "KEM-SYN-102",
        )

    def test_when_requires_braces(self):
        with self.assertRaises(SyntaxFailure):
            self.parse_source(
                'when (true) show "Hello";'
            )


if __name__ == "__main__":
    unittest.main()
