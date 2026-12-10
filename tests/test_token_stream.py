
import unittest

from lexer import Lexer
from syntax.diagnostics import SyntaxFailure
from syntax.stream import TokenStream


def make_stream(source):
    lexer = Lexer(source)
    lexer.tokenize()

    if lexer.errors:
        raise AssertionError(
            f"Unexpected lexical errors: {len(lexer.errors)}"
        )

    return TokenStream(lexer.parser_stream())


class TestTokenStream(unittest.TestCase):

    def test_lexer_tokens_are_reused(self):
        stream = make_stream("mass m = 36 g;")

        self.assertEqual(
            [token.type for token in stream.tokens],
            [
                "MASS_DECL",
                "ID",
                "ASSIGN_OP",
                "INT_LIT",
                "G_UNIT",
                "SEMICOL_DL",
                "EOF",
            ],
        )

    def test_token_navigation(self):
        stream = make_stream("mass m = 36 g;")

        stream.expect("MASS_DECL")
        stream.expect("ID")
        stream.expect("ASSIGN_OP")
        stream.expect("INT_LIT")
        stream.expect("G_UNIT")
        stream.expect("SEMICOL_DL")

        self.assertTrue(stream.at_end())

    def test_missing_value_diagnostic(self):
        stream = make_stream("mass m = ;")

        stream.expect("MASS_DECL")
        stream.expect("ID")
        stream.expect("ASSIGN_OP")

        with self.assertRaises(SyntaxFailure) as result:
            stream.expect(
                "INT_LIT",
                label="a numeric value after '='",
                suggestion="Write a value before ';'.",
            )

        diagnostic = result.exception.diagnostic

        self.assertEqual(diagnostic.line, 1)
        self.assertEqual(diagnostic.column, 10)
        self.assertEqual(diagnostic.found_type, "SEMICOL_DL")

    def test_keyword_aliases(self):
        for source in (
            "temp t = 300 K;",
            "temperature t = 300 K;",
        ):
            with self.subTest(source=source):
                stream = make_stream(source)
                self.assertEqual(
                    stream.peek().type,
                    "TEMP_DECL",
                )


if __name__ == "__main__":
    unittest.main()
