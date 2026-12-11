
"""Coordinate KemiLang lexical and syntax analysis."""

from dataclasses import asdict, dataclass, fields, is_dataclass

from lexer import Lexer

from .parser_core import Parser
from .recovery import RecoveringParser
from .ast_adapter import to_ast
from .derivations import derive
from .diagnostics import SyntaxFailure


def _serialize_ast(value):
    """Convert Louise's AST dataclasses into JSON-compatible data."""

    if isinstance(value, list):
        return [_serialize_ast(item) for item in value]

    if is_dataclass(value):
        result = {"node_type": type(value).__name__}

        for field in fields(value):
            result[field.name] = _serialize_ast(
                getattr(value, field.name)
            )

        return result

    return value


def _lexical_error(token, filename):
    """Represent a lexer error in a consistent diagnostic format."""

    return {
        "phase": "lexical",
        "message": token.attrs.get(
            "message", "Unrecognized source text."
        ),
        "line": token.line,
        "column": token.col,
        "end_line": token.end_line,
        "end_column": token.end_col,
        "start_offset": token.pos,
        "end_offset": token.pos + len(token.lexeme),
        "found_type": token.type,
        "found_lexeme": token.lexeme,
        "expected": [],
        "suggestion": None,
        "filename": filename,
    }


@dataclass
class AnalysisResult:
    """Hold the results of analyzing one KemiLang program."""

    ok: bool
    stage: str
    tokens: list
    errors: list

    parse_tree: object = None
    ast: object = None

    leftmost: list | None = None
    rightmost: list | None = None

    def to_dict(self):
        """Prepare the result for JSON or a future Flask endpoint."""

        return {
            "ok": self.ok,
            "stage": self.stage,
            "tokens": self.tokens,
            "errors": self.errors,
            "parse_tree": (
                self.parse_tree.to_dict()
                if self.parse_tree is not None
                else None
            ),
            "ast": (
                _serialize_ast(self.ast)
                if self.ast is not None
                else None
            ),
            "derivations": {
                "leftmost": (
                    [asdict(step) for step in self.leftmost]
                    if self.leftmost is not None
                    else None
                ),
                "rightmost": (
                    [asdict(step) for step in self.rightmost]
                    if self.rightmost is not None
                    else None
                ),
            },
        }


def analyze(
    source,
    filename="untitled.kemi",
    include_derivations=False,
    max_derivation_steps=10000,
):
    """Run the complete KemiLang analysis pipeline."""

    if not isinstance(source, str):
        raise TypeError("Source code must be a string.")

    # 1. Lexical analysis
    lexer = Lexer(source)
    lexer.tokenize()

    tokens = [
        token.to_dict()
        for token in lexer.tokens
        if token.type != "EOF"
    ]

    # 2. Stop if lexical errors exist.
    if lexer.errors:
        return AnalysisResult(
            ok=False,
            stage="lexical",
            tokens=tokens,
            errors=[
                _lexical_error(error, filename)
                for error in lexer.errors
            ],
        )

    # 3. Syntax analysis with error recovery
    try:
        parser = RecoveringParser(
            lexer.parser_stream(),
            filename=filename,
        )

        tree = parser.parse()

    except SyntaxFailure as failure:
        # Fallback for an unrecoverable syntax error.
        errors = [
            diagnostic.to_dict()
            for diagnostic in parser.diagnostics
        ]

        errors.append(failure.diagnostic.to_dict())

        return AnalysisResult(
            ok=False,
            stage="syntax",
            tokens=tokens,
            errors=errors,
        )

    # Report all recovered errors together.
    if parser.diagnostics:
        return AnalysisResult(
            ok=False,
            stage="syntax",
            tokens=tokens,
            errors=[
                diagnostic.to_dict()
                for diagnostic in parser.diagnostics
            ],
        )

    # 4. Convert the grammar parse tree into Louise's AST.
    ast = to_ast(tree)

    # 5. Generate derivations only when requested.
    leftmost = None
    rightmost = None

    if include_derivations:
        leftmost = list(
            derive(
                tree,
                "leftmost",
                max_steps=max_derivation_steps,
            )
        )

        rightmost = list(
            derive(
                tree,
                "rightmost",
                max_steps=max_derivation_steps,
            )
        )

    # 6. Return the completed result.
    return AnalysisResult(
        ok=True,
        stage="complete",
        tokens=tokens,
        errors=[],
        parse_tree=tree,
        ast=ast,
        leftmost=leftmost,
        rightmost=rightmost,
    )
