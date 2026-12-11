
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

    elif context == "reaction species":
        code = "KEM-SYN-105"
        message = (
            "Invalid reaction species: expected a chemical "
            f"formula or element, but found {found}."
        )

    elif context == "conversion target unit":
        code = "KEM-SYN-106"
        message = (
            "Missing or invalid conversion unit: expected "
            f"a supported measurement unit, but found {found}."
        )

    elif "YIELD_CHEMOP" in expected:
        code = "KEM-SYN-107"
        message = (
            "Missing reaction separator: expected "
            f"'yield' between reactants and products, "
            f"but found {found}."
        )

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
        if context == "reaction species":
            suggestion = (
                "Provide a valid chemical symbol or formula, "
                "such as H2, O2, H2O, or NaCl."
            )

        elif context == "conversion target unit":
            suggestion = (
                "Provide a supported unit after 'to', "
                "such as g, kg, mL, L, Cel, or Fah."
            )

        elif "YIELD_CHEMOP" in expected:
            suggestion = (
                "Use 'yield' to separate reactants "
                "from products."
            )
        elif "SEMICOL_DL" in expected:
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


    # Attribute missing expressions or semicolons to
    # the previous line when parsing has crossed
    # into the following line.
    previous = (
        stream.tokens[stream.index - 1]
        if stream.index > 0
        else None
    )

    if (
        previous is not None
        and token.line > previous.end_line
        and (
            context == "expression"
            or "SEMICOL_DL" in expected
        )
    ):
        # Point to the end of the previous token
        # instead of the token on the next line.
        diagnostic.line = previous.end_line
        diagnostic.column = previous.end_col

        diagnostic.end_line = previous.end_line
        diagnostic.end_column = previous.end_col

        position = previous.pos + len(previous.lexeme)

        diagnostic.start_offset = position
        diagnostic.end_offset = position

        if context == "expression":
            diagnostic.message = (
                "Missing or invalid expression at the "
                f"end of line {previous.end_line}."
            )

        elif "SEMICOL_DL" in expected:
            diagnostic.message = (
                "Missing semicolon ';' at the "
                f"end of line {previous.end_line}."
            )


    raise SyntaxFailure(diagnostic)
