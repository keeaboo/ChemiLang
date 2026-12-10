
"""Human-readable syntax error reporting for KemiLang."""

from difflib import get_close_matches

from .diagnostics import (
    SyntaxDiagnostic,
    SyntaxFailure,
)


START_WORDS = (
    "number", "mass", "mole", "vol", "volume",
    "conc", "concentration", "temp", "temperature",
    "element", "compound", "boolean", "sample",
    "show", "calc", "calculate", "set",
    "increase", "decrease", "scale", "when",
    "repeat", "react", "bal", "balance", "convert",
)


def fail(
    stream,
    expected: list[str],
    *,
    context: str,
    filename="untitled.kemi",
    suggestion=None,
    code="KEM-SYN-001",
):
    token = stream.peek()

    found = (
        "end of file"
        if token.type == "EOF"
        else repr(token.lexeme)
    )

    if context == "expression":
        message = (
            "Missing or invalid expression: expected "
            "a number, identifier, chemical value, "
            f"function call, or grouped expression, but found {found}."
        )
        code = "KEM-SYN-101"

    elif "SEMICOL_DL" in expected:
        message = (
            f"Missing semicolon: expected ';' "
            f"to finish {context}, but found {found}."
        )
        code = "KEM-SYN-102"

    elif "RPAREN_DL" in expected:
        message = (
            f"Unclosed parentheses in {context}: "
            f"expected ')', but found {found}."
        )
        code = "KEM-SYN-103"

    elif "RBRACE_DL" in expected:
        message = (
            f"Unclosed block in {context}: "
            f"expected '}}', but found {found}."
        )
        code = "KEM-SYN-104"

    else:
        message = (
            f"{context}: expected "
            f"{', '.join(expected)}, but found {found}."
        )

    if suggestion is None:
        if "SEMICOL_DL" in expected:
            suggestion = "Add ';' to finish the statement."

        elif "RPAREN_DL" in expected:
            suggestion = "Close the expression with ')'."

        elif "RBRACE_DL" in expected:
            suggestion = "Close the block with '}'."

        elif context == "expression":
            suggestion = (
                "Add a number, variable, formula, "
                "or function call before this token."
            )

        elif "ID" in expected:
            suggestion = "Provide a valid identifier."

        elif context == "statement" and token.type == "ID":
            matches = get_close_matches(
                token.lexeme,
                START_WORDS,
                n=1,
                cutoff=0.7,
            )

            if matches:
                suggestion = f"Did you mean '{matches[0]}'?"

    diagnostic = SyntaxDiagnostic(
        code=code,
        message=message,
        line=token.line,
        column=token.col,
        end_line=token.end_line,
        end_column=token.end_col,
        start_offset=token.pos,
        end_offset=token.pos + len(token.lexeme),
        found_type=token.type,
        found_lexeme=token.lexeme,
        expected=expected,
        suggestion=suggestion,
        filename=filename,
    )

    raise SyntaxFailure(diagnostic)
