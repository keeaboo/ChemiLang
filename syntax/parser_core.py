
"""KemiLang parser: program, declarations, and show statements."""

from .error_reporting import fail
from .expressions import ExpressionRules
from .parse_tree import branch, repetition, terminal
from .stream import TokenStream
from .statement_rules import StatementRules, CHANGE_TYPES
from .control_flow import ControlFlowRules
from .chemistry import ChemistryRules


DECLARATION_TYPES = (
    "NUM_DECL", "MASS_DECL", "MOLE_DECL",
    "VOL_DECL", "CONC_DECL", "TEMP_DECL",
    "ELEM_DECL", "COMP_DECL", "BOOL_DECL",
)


class Parser(
    ExpressionRules,
    StatementRules,
    ControlFlowRules,
    ChemistryRules,
):
    """Read lexer tokens and construct a grammar parse tree."""

    def __init__(self, tokens, filename="untitled.kemi"):
        self.stream = TokenStream(tokens)
        self.filename = filename

    def current(self):
        """Return the current token's type."""
        return self.stream.peek().type

    def take(self, token_type, *, context="statement"):
        """Require one particular token type."""
        return self.take_one((token_type,), context)

    def take_one(self, token_types, context):
        """Consume one token from the allowed types."""
        if self.current() not in token_types:
            fail(
                self.stream,
                list(token_types),
                context=context,
                filename=self.filename,
            )

        return terminal(self.stream.advance())

    def parse(self):
        """Parse the entire source and verify EOF."""
        result = self.parse_program()

        if not self.stream.at_end():
            fail(
                self.stream,
                ["EOF"],
                context="program",
                filename=self.filename,
            )

        return result

    # R1: program = { statement }
    def parse_program(self):
        statements = []

        while not self.stream.at_end():
            statements.append([
                self.parse_statement()
            ])

        return branch(
            "program", "R1",
            repetition("R1.statements", statements),
        )
    
    
    # R2: identify and parse a statement
    def parse_statement(self):
        kind = self.current()

        if kind in DECLARATION_TYPES:
            result = self.parse_declaration_stmt()

        elif kind == "SAMPLE_DECL":
            result = self.parse_sample_stmt()

        elif kind == "SHOW_IO":
            result = self.parse_show_stmt()

        elif kind == "CALC_STMT":
            result = self.parse_calc_stmt()

        elif kind == "SET_STMT":
            result = self.parse_set_stmt()

        elif kind in CHANGE_TYPES:
            result = self.parse_change_stmt()

        elif kind == "WHEN_COND":
            result = self.parse_conditional_stmt()

        elif kind == "REP_LOOP":
            result = self.parse_repeat_stmt()

        elif kind == "REACT_CHEMOP":
            result = self.parse_reaction_stmt()

        elif kind == "BAL_CHEMOP":
            result = self.parse_balance_stmt()

        elif kind == "CONV_CHEMOP":
            result = self.parse_convert_stmt()

        else:
            expected = (
                list(DECLARATION_TYPES)
                + [
                    "SAMPLE_DECL",
                    "SHOW_IO",
                    "CALC_STMT",
                    "SET_STMT",
                ]
                + list(CHANGE_TYPES)
                + [
                    "WHEN_COND",
                    "REP_LOOP",
                    "REACT_CHEMOP",
                    "BAL_CHEMOP",
                    "CONV_CHEMOP",
                ]
            )

            fail(
                self.stream,
                expected,
                context="statement",
                filename=self.filename,
            )

        return branch("statement", "R2", result)

    # R4: typed declaration
    def parse_declaration_stmt(self):
        return branch(
            "declaration_stmt", "R4",
            self.parse_data_type(),
            self.take("ID", context="declaration"),
            self.take("ASSIGN_OP", context="declaration"),
            self.parse_expression(),
            self.take("SEMICOL_DL", context="declaration"),
        )

    # R5: data type
    def parse_data_type(self):
        return branch(
            "data_type", "R5",
            self.take_one(
                DECLARATION_TYPES,
                "data type",
            ),
        )

    # R9: show statement
    def parse_show_stmt(self):
        return branch(
            "show_stmt", "R9",
            self.take("SHOW_IO"),
            self.parse_expression(),
            self.take(
                "SEMICOL_DL",
                context="show statement",
            ),
        )
