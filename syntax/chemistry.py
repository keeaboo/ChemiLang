
"""KemiLang chemistry grammar: R15-R19."""

from .parse_tree import branch, optional, repetition


SPECIES_TYPES = (
    "FORML_LIT",
    "ELEM_LIT",
)


class ChemistryRules:
    """Parse chemical reactions, balancing, and conversions."""

    # R15: react ID = reaction_side yield reaction_side;
    def parse_reaction_stmt(self):
        return branch(
            "reaction_stmt", "R15",
            self.take("REACT_CHEMOP"),
            self.take("ID", context="reaction name"),
            self.take("ASSIGN_OP", context="reaction"),
            self.parse_reaction_side(),
            self.take("YIELD_CHEMOP", context="reaction"),
            self.parse_reaction_side(),
            self.take("SEMICOL_DL", context="reaction"),
        )

    # R16: species { + species }
    def parse_reaction_side(self):
        first_species = self.parse_species()
        remaining_species = []

        while self.current() == "ADD_OP":
            remaining_species.append([
                self.take("ADD_OP"),
                self.parse_species(),
            ])

        return branch(
            "reaction_side", "R16",
            first_species,
            repetition(
                "R16.additional_species",
                remaining_species,
            ),
        )

    # R17: [ COEFF_LIT ] ( FORML_LIT | ELEM_LIT )
    def parse_species(self):
        if self.current() == "COEFF_LIT":
            coefficient = optional(
                "R17.coefficient",
                [self.take("COEFF_LIT")],
            )
        else:
            coefficient = optional("R17.coefficient")

        chemical = self.take_one(
            SPECIES_TYPES,
            "reaction species",
        )

        return branch(
            "species", "R17",
            coefficient,
            chemical,
        )

    # R18: (bal | balance) ID into ID;
    def parse_balance_stmt(self):
        return branch(
            "balance_stmt", "R18",
            self.take("BAL_CHEMOP"),
            self.take("ID", context="balance statement"),
            self.take("INTO_CONN", context="balance statement"),
            self.take("ID", context="balance result"),
            self.take("SEMICOL_DL", context="balance statement"),
        )

    # R19: convert expression to unit into ID;
    def parse_convert_stmt(self):
        return branch(
            "convert_stmt", "R19",
            self.take("CONV_CHEMOP"),
            self.parse_expression(),
            self.take("TO_CONN", context="conversion"),
            self.parse_conversion_unit(),
            self.take("INTO_CONN", context="conversion"),
            self.take("ID", context="conversion result"),
            self.take("SEMICOL_DL", context="conversion"),
        )

    def parse_conversion_unit(self):
        """Require a unit, with conversion-specific error context."""
        from .expressions import UNIT_TYPES

        return branch(
            "unit", "R35",
            self.take_one(
                UNIT_TYPES,
                "conversion target unit",
            ),
        )
