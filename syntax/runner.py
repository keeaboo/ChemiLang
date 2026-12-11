
"""Coordinate KemiLang lexical and syntax analysis."""

from dataclasses import asdict, dataclass, field, fields, is_dataclass

from lexer import Lexer, fmt_attrs

from .parser_core import Parser
from .recovery import RecoveringParser
from .ast_adapter import to_ast
from .derivations import derive
from .diagnostics import SyntaxFailure
from .semantic import SemanticAnalyzer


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

    # Semantic analysis runs only on syntactically valid programs.
    # `ok` keeps meaning "lexically and syntactically valid".
    semantic_ran: bool = False
    semantic_errors: list = field(default_factory=list)
    semantic_warnings: list = field(default_factory=list)
    symbols: list = field(default_factory=list)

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
            "semantic": {
                "ran": self.semantic_ran,
                "ok": self.semantic_ran and not self.semantic_errors,
                "errors": self.semantic_errors,
                "warnings": self.semantic_warnings,
                "symbols": self.symbols,
            },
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
    """Run lexical and syntax checks, collecting both error types."""

    if not isinstance(source, str):
        raise TypeError("Source code must be a string.")

    # 1. Lexical analysis always scans the whole source.
    lexer = Lexer(source)
    lexer.tokenize()

    tokens = [
        {
            **token.to_dict(),
            "details": fmt_attrs(token),
        }
        for token in lexer.tokens
        if token.type != "EOF"
    ]

    lexical_errors = [
        _lexical_error(error, filename)
        for error in lexer.errors
    ]

    # 2. Continue into syntax analysis even if lexical
    # errors exist. RecoveringParser handles ERROR tokens.
    parser = RecoveringParser(
        lexer.parser_stream(),
        filename=filename,
    )

    tree = None
    unrecoverable_errors = []

    try:
        tree = parser.parse()

    except SyntaxFailure as failure:
        unrecoverable_errors.append(
            failure.diagnostic.to_dict()
        )

    # 3. Collect all syntax diagnostics.
    syntax_errors = [
        diagnostic.to_dict()
        for diagnostic in parser.diagnostics
    ]

    syntax_errors.extend(unrecoverable_errors)

    # 4. Combine and sort errors by source position.
    all_errors = sorted(
        lexical_errors + syntax_errors,
        key=lambda error: (
            error["start_offset"],
            0 if error["phase"] == "lexical" else 1,
        ),
    )

    # 5. Return all detected errors without generating
    # a misleading complete AST or formal derivation.
    if all_errors:
        if lexical_errors and syntax_errors:
            stage = "mixed"
        elif lexical_errors:
            stage = "lexical"
        else:
            stage = "syntax"

        return AnalysisResult(
            ok=False,
            stage=stage,
            tokens=tokens,
            errors=all_errors,
        )

    # 6. Only a completely valid program reaches this point.
    ast = to_ast(tree)
    semantic = SemanticAnalyzer(filename).analyze(ast)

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

    return AnalysisResult(
        ok=True,
        stage="complete",
        tokens=tokens,
        errors=[],
        parse_tree=tree,
        ast=ast,
        leftmost=leftmost,
        rightmost=rightmost,
        semantic_ran=True,
        semantic_errors=semantic.errors,
        semantic_warnings=semantic.warnings,
        symbols=semantic.symbols,
    )
