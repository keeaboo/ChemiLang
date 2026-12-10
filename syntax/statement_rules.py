
"""KemiLang sample and basic statement grammar: R6-R8, R10-R12."""

from .parse_tree import branch, repetition


PROPERTY_TYPES = (
    "FORML_PROP", "MASS_PROP", "VOL_PROP",
    "MOLE_PROP", "CONC_PROP", "TEMP_PROP",
)

CHANGE_TYPES = (
    "INC_STMT", "DEC_STMT", "SCALE_STMT",
)


class StatementRules:
    """Grammar rules shared with the main Parser class."""

    # R6: sample declaration
    def parse_sample_stmt(self):
        sample_keyword = self.take("SAMPLE_DECL")
        name = self.take("ID", context="sample declaration")
        opening = self.take("LBRACE_DL", context="sample declaration")

        fields = []

        while self.current() not in ("RBRACE_DL", "EOF"):
            fields.append([
                self.parse_sample_field()
            ])

        closing = self.take(
            "RBRACE_DL",
            context="sample declaration",
        )

        return branch(
            "sample_stmt", "R6",
            sample_keyword,
            name,
            opening,
            repetition("R6.sample_fields", fields),
            closing,
        )

    # R7: sample field
    def parse_sample_field(self):
        return branch(
            "sample_field", "R7",
            self.parse_property_name(),
            self.take("ASSIGN_OP", context="sample field"),
            self.parse_expression(),
            self.take("SEMICOL_DL", context="sample field"),
        )

    # R8: property name
    def parse_property_name(self):
        return branch(
            "property_name", "R8",
            self.take_one(
                PROPERTY_TYPES,
                "sample property",
            ),
        )

    # R10: calculate
    def parse_calc_stmt(self):
        return branch(
            "calc_stmt", "R10",
            self.take("CALC_STMT"),
            self.take("ID", context="calculation"),
            self.take("ASSIGN_OP", context="calculation"),
            self.parse_expression(),
            self.take("SEMICOL_DL", context="calculation"),
        )

    # R11: set
    def parse_set_stmt(self):
        return branch(
            "set_stmt", "R11",
            self.take("SET_STMT"),
            self.take("ID", context="assignment"),
            self.take("ASSIGN_OP", context="assignment"),
            self.parse_expression(),
            self.take("SEMICOL_DL", context="assignment"),
        )

    # R12: increase, decrease, scale
    def parse_change_stmt(self):
        return branch(
            "change_stmt", "R12",
            self.take_one(
                CHANGE_TYPES,
                "change operation",
            ),
            self.take("ID", context="change statement"),
            self.take("BY_CONN", context="change statement"),
            self.parse_expression(),
            self.take("SEMICOL_DL", context="change statement"),
        )
