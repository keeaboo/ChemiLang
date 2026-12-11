
"""Panic-mode syntax error recovery for KemiLang."""

from .parser_core import Parser, DECLARATION_TYPES
from .statement_rules import CHANGE_TYPES, PROPERTY_TYPES
from .diagnostics import SyntaxFailure
from .parse_tree import branch, repetition


STATEMENT_STARTS = set(DECLARATION_TYPES) | set(CHANGE_TYPES) | {
    "SAMPLE_DECL",
    "SHOW_IO",
    "CALC_STMT",
    "SET_STMT",
    "WHEN_COND",
    "REP_LOOP",
    "REACT_CHEMOP",
    "BAL_CHEMOP",
    "CONV_CHEMOP",
}


class RecoveringParser(Parser):
    """Continue syntax checking after recoverable errors."""

    def __init__(self, tokens, filename="untitled.kemi"):
        super().__init__(tokens, filename)
        self.diagnostics = []

    def _record_error(self, failure):
        """Save an error rather than immediately stopping."""
        self.diagnostics.append(failure.diagnostic)

    def _synchronize(self, start_index, scope="program"):
        """
        Skip damaged tokens until a safe parsing boundary.

        Boundaries include:
        - a semicolon
        - the next statement keyword
        - the next sample property
        - a closing brace belonging to the current scope
        """

        starts = (
            set(PROPERTY_TYPES)
            if scope == "sample"
            else STATEMENT_STARTS
        )

        nested_braces = 0

        while not self.stream.at_end():
            kind = self.current()

            # Skip braces belonging to a damaged nested structure.
            if kind == "LBRACE_DL":
                nested_braces += 1
                self.stream.advance()
                continue

            if kind == "RBRACE_DL":
                if nested_braces > 0:
                    nested_braces -= 1
                    self.stream.advance()
                    continue

                if scope in ("block", "sample"):
                    # Leave the closing brace for its owner.
                    return

                # An unmatched top-level brace is skipped.
                self.stream.advance()
                return

            if nested_braces == 0:
                # An earlier statement may have omitted its semicolon.
                # Preserve the next statement or sample field.
                if (
                    kind in starts
                    and self.stream.index > start_index
                ):
                    return

                # End of a damaged statement.
                if kind == "SEMICOL_DL":
                    self.stream.advance()
                    return

            self.stream.advance()

    # R1: recover between top-level statements
    def parse_program(self):
        statements = []

        while not self.stream.at_end():
            start_index = self.stream.index

            try:
                statement = self.parse_statement()
                statements.append([statement])

            except SyntaxFailure as failure:
                self._record_error(failure)

                self._synchronize(
                    start_index,
                    scope="program",
                )

        return branch(
            "program", "R1",
            repetition("R1.statements", statements),
        )

    # R3: recover inside brace-enclosed blocks
    def parse_block(self):
        opening = self.take(
            "LBRACE_DL",
            context="block",
        )

        statements = []

        while self.current() not in ("RBRACE_DL", "EOF"):
            start_index = self.stream.index

            try:
                statement = self.parse_statement()
                statements.append([statement])

            except SyntaxFailure as failure:
                self._record_error(failure)

                self._synchronize(
                    start_index,
                    scope="block",
                )

        closing = self.take(
            "RBRACE_DL",
            context="block",
        )

        return branch(
            "block", "R3",
            opening,
            repetition("R3.statements", statements),
            closing,
        )

    # R6: recover between sample fields
    def parse_sample_stmt(self):
        keyword = self.take("SAMPLE_DECL")
        name = self.take(
            "ID",
            context="sample declaration",
        )
        opening = self.take(
            "LBRACE_DL",
            context="sample declaration",
        )

        fields = []

        while self.current() not in ("RBRACE_DL", "EOF"):
            start_index = self.stream.index

            try:
                field = self.parse_sample_field()
                fields.append([field])

            except SyntaxFailure as failure:
                self._record_error(failure)

                self._synchronize(
                    start_index,
                    scope="sample",
                )

        closing = self.take(
            "RBRACE_DL",
            context="sample declaration",
        )

        return branch(
            "sample_stmt", "R6",
            keyword,
            name,
            opening,
            repetition("R6.sample_fields", fields),
            closing,
        )
