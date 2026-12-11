
"""Panic-mode recovery for KemiLang lexical and syntax errors."""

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
    """Collect errors while continuing to later statements."""

    def __init__(self, tokens, filename="untitled.kemi"):
        super().__init__(tokens, filename)
        self.diagnostics = []
        self._statement_columns = []

    def parse_statement(self):
        """Remember indentation for possible brace recovery."""
        self._statement_columns.append(self.stream.peek().col)

        try:
            return super().parse_statement()
        finally:
            self._statement_columns.pop()

    def _record_error(self, failure):
        """Avoid duplicate syntax messages for lexical ERROR tokens."""
        if self.current() != "ERROR":
            self.diagnostics.append(failure.diagnostic)

    def _missing_brace(self, context):
        """Report a closing brace without consuming another token."""
        try:
            self.take("RBRACE_DL", context=context)
        except SyntaxFailure as failure:
            self._record_error(failure)

    def _has_plausible_closing_brace(self, opening, owner_col):
        """
        Look ahead for a closing brace at the current level.

        Indentation is a recovery clue, not a grammar rule.
        """
        depth = 0

        for token in self.stream.tokens[self.stream.index:]:
            if token.type == "LBRACE_DL":
                depth += 1

            elif token.type == "RBRACE_DL":
                if depth > 0:
                    depth -= 1
                else:
                    return (
                        token.line == opening.line
                        or token.col >= owner_col
                    )

        return False

    def _looks_like_missing_brace(
        self, opening, owner_col, body_indented, scope
    ):
        token = self.stream.peek()

        # These keywords require a previously closed block.
        if scope == "block" and token.type in (
            "OTHWS_COND", "UNT_LOOP"
        ):
            return True

        # For later statements, use a conservative dedent clue.
        if not body_indented:
            return False

        if token.type not in STATEMENT_STARTS:
            return False

        if token.line <= opening.line:
            return False

        if token.col > owner_col:
            return False

        return not self._has_plausible_closing_brace(
            opening, owner_col
        )

    def _synchronize(self, start_index, scope="program"):
        """Skip damaged tokens until parsing can safely resume."""

        starts = (
            set(PROPERTY_TYPES) | STATEMENT_STARTS
            if scope == "sample"
            else STATEMENT_STARTS
        )

        nested_braces = 0

        while not self.stream.at_end():
            kind = self.current()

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
                    return

                self.stream.advance()
                return

            if nested_braces == 0:
                # Preserve structural keywords for brace recovery.
                if (
                    scope == "block"
                    and kind in ("OTHWS_COND", "UNT_LOOP")
                ):
                    return

                # Stop before the next recognizable statement.
                if (
                    kind in starts
                    and self.stream.index > start_index
                ):
                    return

                if kind == "SEMICOL_DL":
                    self.stream.advance()
                    return

            self.stream.advance()

    def _parse_scope(self, opening, scope, parse_item):
        """
        Parse statements or sample fields until the scope closes.

        Returns (items, closing_brace). The closing brace is None
        if recovery detected that it was missing.
        """
        opener = opening.token
        owner_col = (
            self._statement_columns[-1]
            if self._statement_columns
            else opener.col
        )

        body_indented = False
        items = []

        while self.current() not in ("RBRACE_DL", "EOF"):
            token = self.stream.peek()

            if self._looks_like_missing_brace(
                opener, owner_col, body_indented, scope
            ):
                context = (
                    "block"
                    if scope == "block"
                    else "sample declaration"
                )
                self._missing_brace(context)
                return items, None

            if (
                token.line > opener.line
                and token.col > owner_col
            ):
                body_indented = True

            start_index = self.stream.index

            try:
                items.append([parse_item()])
            except SyntaxFailure as failure:
                self._record_error(failure)
                self._synchronize(start_index, scope)

        context = (
            "block"
            if scope == "block"
            else "sample declaration"
        )

        # A lower-indented brace may belong to an outer scope.
        if self.current() == "RBRACE_DL":
            closer = self.stream.peek()

            belongs_to_outer = (
                closer.line > opener.line
                and closer.col < owner_col
            )

            if not belongs_to_outer:
                return items, self.take(
                    "RBRACE_DL",
                    context=context,
                )

        self._missing_brace(context)
        return items, None

    # R1: complete program with recovery
    def parse_program(self):
        statements = []

        while not self.stream.at_end():
            start_index = self.stream.index

            try:
                statements.append([
                    self.parse_statement()
                ])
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

    # R3: brace-enclosed block with recovery
    def parse_block(self):
        opening = self.take(
            "LBRACE_DL",
            context="block",
        )

        statements, closing = self._parse_scope(
            opening,
            "block",
            self.parse_statement,
        )

        children = [
            opening,
            repetition("R3.statements", statements),
        ]

        if closing is not None:
            children.append(closing)

        return branch("block", "R3", *children)

    # R6: sample declaration with recovery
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

        fields, closing = self._parse_scope(
            opening,
            "sample",
            self.parse_sample_field,
        )

        children = [
            keyword,
            name,
            opening,
            repetition("R6.sample_fields", fields),
        ]

        if closing is not None:
            children.append(closing)

        return branch("sample_stmt", "R6", *children)
