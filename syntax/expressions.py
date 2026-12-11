
"""KemiLang expression grammar: EBNF rules R20-R35."""

from .parse_tree import branch, optional, repetition


NUMBER_TYPES = (
    "INT_LIT", "FLOAT_LIT", "SCI_LIT",
)

UNIT_TYPES = (
    "G_UNIT", "KG_UNIT", "MG_UNIT",
    "ML_UNIT", "L_UNIT", "MOL_UNIT",
    "MOLPERL_UNIT", "GPERMOL_UNIT",
    "K_UNIT", "CEL_UNIT", "FAH_UNIT", "KPA_UNIT",
)

BUILTIN_TYPES = (
    "MASS_FUNC", "VOL_FUNC", "FORML_FUNC",
    "ATOMS_FUNC", "MOLMASS_FUNC", "CHECK_FUNC",
    "RNDUP_FUNC", "RNDDOWN_FUNC",
)

RELATIONAL_TYPES = (
    "EQ_RELOP", "NEQ_RELOP", "LT_RELOP",
    "GT_RELOP", "LE_RELOP", "GE_RELOP",
)

PRIMARY_TYPES = (
    "ID", "ELEM_LIT", "FORML_LIT",
    "STR_LIT", "BOOL_LIT", "LPAREN_DL",
    *NUMBER_TYPES, *BUILTIN_TYPES,
)


class ExpressionRules:
    """Expression rules shared by the main parser."""

    # R20: logical OR
    def parse_expression(self):
        left = self.parse_and_expr()
        rest = []

        while self.current() == "OR_LOGOP":
            rest.append([
                self.take("OR_LOGOP"),
                self.parse_and_expr(),
            ])

        return branch(
            "expression", "R20",
            left, repetition("R20.or_tail", rest),
        )

    # R21: logical AND
    def parse_and_expr(self):
        left = self.parse_not_expr()
        rest = []

        while self.current() == "AND_LOGOP":
            rest.append([
                self.take("AND_LOGOP"),
                self.parse_not_expr(),
            ])

        return branch(
            "and_expr", "R21",
            left, repetition("R21.and_tail", rest),
        )

    # R22: logical NOT
    def parse_not_expr(self):
        if self.current() == "NOT_LOGOP":
            return branch(
                "not_expr", "R22",
                self.take("NOT_LOGOP"),
                self.parse_not_expr(),
            )

        return branch(
            "not_expr", "R22",
            self.parse_comparison_expr(),
        )

    # R23: optional comparison
    def parse_comparison_expr(self):
        left = self.parse_sum_expr()

        if self.current() in RELATIONAL_TYPES:
            extra = optional(
                "R23.comparison",
                [self.parse_rel_op(), self.parse_sum_expr()],
            )
        else:
            extra = optional("R23.comparison")

        return branch(
            "comparison_expr", "R23",
            left, extra,
        )

    # R24: relational operators
    def parse_rel_op(self):
        return branch(
            "rel_op", "R24",
            self.take_one(
                RELATIONAL_TYPES, "relational operator",
            ),
        )

    # R25: addition and subtraction
    def parse_sum_expr(self):
        left = self.parse_product_expr()
        rest = []

        while self.current() in ("ADD_OP", "SUB_OP"):
            rest.append([
                self.take_one(
                    ("ADD_OP", "SUB_OP"), "sum operator",
                ),
                self.parse_product_expr(),
            ])

        return branch(
            "sum_expr", "R25",
            left, repetition("R25.sum_tail", rest),
        )

    # R26: multiplication, division, modulo
    def parse_product_expr(self):
        left = self.parse_unary_expr()
        rest = []

        operators = ("MUL_OP", "DIV_OP", "MOD_OP")

        while self.current() in operators:
            rest.append([
                self.take_one(
                    operators, "product operator",
                ),
                self.parse_unary_expr(),
            ])

        return branch(
            "product_expr", "R26",
            left, repetition("R26.product_tail", rest),
        )

    # R27: unary plus and minus
    def parse_unary_expr(self):
        if self.current() in ("ADD_OP", "SUB_OP"):
            sign = self.take_one(
                ("ADD_OP", "SUB_OP"), "unary operator",
            )

            return branch(
                "unary_expr", "R27",
                sign, self.parse_unary_expr(),
            )

        return branch(
            "unary_expr", "R27",
            self.parse_power_expr(),
        )

    # R28: exponentiation
    def parse_power_expr(self):
        base = self.parse_primary()

        if self.current() == "POW_OP":
            exponent = optional(
                "R28.exponent",
                [
                    self.take("POW_OP"),
                    self.parse_unary_expr(),
                ],
            )
        else:
            exponent = optional("R28.exponent")

        return branch(
            "power_expr", "R28",
            base, exponent,
        )

    # R29: primary expressions
    def parse_primary(self):
        kind = self.current()

        if kind == "ID":
            child = self.take("ID")

        elif kind in NUMBER_TYPES:
            child = self.parse_quantity()

        elif kind in (
            "ELEM_LIT", "FORML_LIT",
            "STR_LIT", "BOOL_LIT",
        ):
            child = self.take_one(
                (
                    "ELEM_LIT", "FORML_LIT",
                    "STR_LIT", "BOOL_LIT",
                ),
                "literal",
            )

        elif kind in BUILTIN_TYPES:
            child = self.parse_function_call()

        elif kind == "LPAREN_DL":
            return branch(
                "primary", "R29",
                self.take("LPAREN_DL"),
                self.parse_expression(),
                self.take(
                    "RPAREN_DL",
                    context="grouped expression",
                ),
            )

        else:
            self.take_one(PRIMARY_TYPES, "expression")

        return branch("primary", "R29", child)

    # R30: numeric quantity and optional unit
    def parse_quantity(self):
        number = self.parse_numeric_literal()

        if self.current() in UNIT_TYPES:
            unit = optional(
                "R30.unit",
                [self.parse_unit()],
            )
        else:
            unit = optional("R30.unit")

        return branch(
            "quantity", "R30",
            number, unit,
        )

    # R31: built-in function call
    def parse_function_call(self):
        return branch(
            "function_call", "R31",
            self.parse_builtin_name(),
            self.take("LPAREN_DL"),
            self.parse_argument_list(),
            self.take(
                "RPAREN_DL",
                context="function call",
            ),
        )

    # R32: function arguments
    def parse_argument_list(self):
        first = self.parse_expression()
        rest = []

        while self.current() == "COMMA_DL":
            rest.append([
                self.take("COMMA_DL"),
                self.parse_expression(),
            ])

        return branch(
            "argument_list", "R32",
            first,
            repetition("R32.argument_tail", rest),
        )

    # R33: built-in function names
    def parse_builtin_name(self):
        return branch(
            "builtin_name", "R33",
            self.take_one(
                BUILTIN_TYPES,
                "built-in function",
            ),
        )

    # R34: numeric literals
    def parse_numeric_literal(self):
        return branch(
            "numeric_literal", "R34",
            self.take_one(NUMBER_TYPES, "number"),
        )

    # R35: measurement units
    def parse_unit(self):
        return branch(
            "unit", "R35",
            self.take_one(UNIT_TYPES, "measurement unit"),
        )
