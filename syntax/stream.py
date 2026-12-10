
from .diagnostics import SyntaxDiagnostic, SyntaxFailure


class TokenStream:
    """Read the existing lexer's classified tokens."""

    def __init__(self, tokens):
        self.tokens = list(tokens)

        if not self.tokens or self.tokens[-1].type != "EOF":
            raise ValueError(
                "Token stream must end with the lexer's EOF token."
            )

        self.index = 0

    def peek(self):
        return self.tokens[self.index]

    def at_end(self):
        return self.peek().type == "EOF"

    def advance(self):
        token = self.peek()

        if not self.at_end():
            self.index += 1

        return token

    def match(self, *token_types):
        if self.peek().type in token_types:
            return self.advance()

        return None

    def expect(self, token_type, *, label=None, suggestion=None):
        token = self.match(token_type)

        if token is not None:
            return token

        unexpected = self.peek()

        found = (
            "end of file"
            if unexpected.type == "EOF"
            else repr(unexpected.lexeme)
        )

        diagnostic = SyntaxDiagnostic(
            code="KEM-SYN-001",
            message=(
                f"Expected {label or token_type}, "
                f"but found {found}."
            ),
            line=unexpected.line,
            column=unexpected.col,
            end_line=unexpected.end_line,
            end_column=unexpected.end_col,
            start_offset=unexpected.pos,
            end_offset=unexpected.pos + len(unexpected.lexeme),
            found_type=unexpected.type,
            found_lexeme=unexpected.lexeme,
            expected=[token_type],
            suggestion=suggestion,
        )

        raise SyntaxFailure(diagnostic)
