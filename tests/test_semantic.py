"""Tests for KemiLang semantic analysis (scopes, types, units, chemistry)."""

import unittest

from lexer import DEMO_OK
from syntax.runner import analyze


def semantics(source, warn_unused=False):
    """Run the full pipeline and return (errors, warnings)."""
    result = analyze(source)
    assert result.ok, f"test program must be syntactically valid: {result.errors}"
    assert result.semantic_ran
    warnings = result.semantic_warnings
    if not warn_unused:
        warnings = [w for w in warnings if w["code"] != "KEM-SEM-W01"]
    return result.semantic_errors, warnings


def codes(items):
    return [item["code"] for item in items]


class TestSemanticPipeline(unittest.TestCase):

    def test_demo_program_has_no_errors(self):
        errors, warnings = semantics(DEMO_OK)
        self.assertEqual(errors, [])
        self.assertEqual(codes(warnings), ["KEM-SEM-W05"])

    def test_semantics_skipped_on_syntax_errors(self):
        result = analyze("mass m = ;")
        self.assertFalse(result.ok)
        self.assertFalse(result.semantic_ran)
        self.assertEqual(result.to_dict()["semantic"]["ran"], False)

    def test_ok_still_means_syntax_valid(self):
        result = analyze("mass m = 5;")  # syntactically fine, semantically wrong
        self.assertTrue(result.ok)
        self.assertEqual(result.stage, "complete")
        self.assertTrue(result.semantic_errors)


class TestScopes(unittest.TestCase):

    def test_undefined_variable_with_suggestion(self):
        errors, _ = semantics("number total = 1;\nshow totl;")
        self.assertEqual(codes(errors), ["KEM-SEM-001"])
        self.assertIn("total", errors[0]["suggestion"])

    def test_redeclaration(self):
        errors, _ = semantics("number a = 1;\nnumber a = 2;")
        self.assertEqual(codes(errors), ["KEM-SEM-002"])

    def test_use_in_own_initializer(self):
        errors, _ = semantics("number x = x + 1;")
        self.assertEqual(codes(errors), ["KEM-SEM-001"])

    def test_block_scope_ends_at_brace(self):
        errors, _ = semantics(
            "number a = 1;\nwhen (a > 0) { number inner = 2; show inner; }\nshow inner;"
        )
        self.assertEqual(codes(errors), ["KEM-SEM-001"])

    def test_shadowing_warns(self):
        errors, warnings = semantics(
            "number a = 1;\nwhen (a > 0) { number a = 2; show a; }"
        )
        self.assertEqual(errors, [])
        self.assertIn("KEM-SEM-W02", codes(warnings))

    def test_unused_variable_warning(self):
        _, warnings = semantics("number a = 1;", warn_unused=True)
        self.assertEqual(codes(warnings), ["KEM-SEM-W01"])


class TestTypesAndUnits(unittest.TestCase):

    def test_bare_number_for_quantity(self):
        errors, _ = semantics("mass m = 5;")
        self.assertEqual(codes(errors), ["KEM-SEM-017"])

    def test_wrong_dimension(self):
        errors, _ = semantics("mass m = 5 L;")
        self.assertEqual(codes(errors), ["KEM-SEM-003"])

    def test_unit_conversion_between_same_dimension_is_fine(self):
        errors, _ = semantics("mass a = 5 g;\nmass b = a + 2 kg;\nshow b;")
        self.assertEqual(errors, [])

    def test_adding_different_dimensions(self):
        errors, _ = semantics("mass a = 5 g;\nvol v = 2 L;\nshow a + v;")
        self.assertEqual(codes(errors), ["KEM-SEM-004"])

    def test_derived_dimensions(self):
        errors, _ = semantics(
            "conc c = 0.5 mol/L;\nvol v = 2 L;\ncalc n = c * v;\n"
            "mass m = 36 g;\ncalc k = m / 18 g/mol;\nshow n;\nshow k;"
        )
        self.assertEqual(errors, [])

    def test_calc_infers_mole_type(self):
        errors, _ = semantics(
            "conc c = 0.5 mol/L;\nvol v = 2 L;\ncalc n = c * v;\nmass m = n;"
        )
        self.assertEqual(codes(errors), ["KEM-SEM-003"])

    def test_condition_must_be_boolean(self):
        errors, _ = semantics("number a = 1;\nwhen (a) { show a; }")
        self.assertEqual(codes(errors), ["KEM-SEM-007"])

    def test_comparison_needs_same_dimension(self):
        errors, _ = semantics(
            "mass m = 1 g;\nvol v = 1 L;\nwhen (m > v) { show m; }"
        )
        self.assertEqual(codes(errors), ["KEM-SEM-004"])

    def test_negative_mass_and_absolute_zero(self):
        errors, _ = semantics("mass m = -5 g;\ntemp t = -300 Cel;")
        self.assertEqual(codes(errors), ["KEM-SEM-011", "KEM-SEM-011"])

    def test_negative_celsius_is_allowed(self):
        errors, _ = semantics("temp t = -20 Cel;\nshow t;")
        self.assertEqual(errors, [])

    def test_division_by_zero(self):
        errors, _ = semantics("number a = 4;\nshow a / 0;")
        self.assertEqual(codes(errors), ["KEM-SEM-012"])

    def test_adding_two_temperatures(self):
        errors, _ = semantics("temp a = 20 Cel;\ntemp b = 5 Cel;\nshow a + b;")
        self.assertEqual(codes(errors), ["KEM-SEM-004"])

    def test_element_and_compound_declarations(self):
        errors, _ = semantics("element e = H2O;\ncompound c = Co;\nshow e;\nshow c;")
        self.assertEqual(codes(errors), ["KEM-SEM-003"])


class TestStatements(unittest.TestCase):

    def test_set_unknown_variable(self):
        errors, _ = semantics("set x = 1;")
        self.assertEqual(codes(errors), ["KEM-SEM-001"])

    def test_set_type_mismatch(self):
        errors, _ = semantics("mass m = 1 g;\nset m = 2 L;")
        self.assertEqual(codes(errors), ["KEM-SEM-003"])

    def test_increase_needs_same_dimension(self):
        errors, _ = semantics("mass m = 1 g;\nincrease m by 2 L;\nshow m;")
        self.assertEqual(codes(errors), ["KEM-SEM-003"])

    def test_increase_needs_unit(self):
        errors, _ = semantics("mass m = 1 g;\nincrease m by 2;\nshow m;")
        self.assertEqual(codes(errors), ["KEM-SEM-017"])

    def test_scale_needs_plain_number(self):
        errors, _ = semantics("mass m = 1 g;\nscale m by 2 g;\nshow m;")
        self.assertEqual(codes(errors), ["KEM-SEM-004"])

    def test_scale_temperature(self):
        errors, _ = semantics("temp t = 20 Cel;\nscale t by 2;\nshow t;")
        self.assertEqual(codes(errors), ["KEM-SEM-004"])

    def test_convert_wrong_dimension(self):
        errors, _ = semantics("mass m = 1 g;\nconvert m to L into out;\nshow out;")
        self.assertEqual(codes(errors), ["KEM-SEM-006"])

    def test_convert_non_quantity(self):
        errors, _ = semantics("number n = 1;\nconvert n to g into out;\nshow out;")
        self.assertEqual(codes(errors), ["KEM-SEM-018"])

    def test_convert_result_type_flows(self):
        errors, _ = semantics(
            "vol v = 500 mL;\nconvert v to L into out;\nvol again = out;\nshow again;"
        )
        self.assertEqual(errors, [])

    def test_loop_that_never_changes_its_condition(self):
        _, warnings = semantics(
            "number n = 0;\nrepeat { show n; } until (n > 3);"
        )
        self.assertIn("KEM-SEM-W04", codes(warnings))

    def test_loop_that_changes_its_condition(self):
        _, warnings = semantics(
            "number n = 0;\nrepeat { increase n by 1; } until (n > 3);"
        )
        self.assertNotIn("KEM-SEM-W04", codes(warnings))

    def test_constant_condition(self):
        _, warnings = semantics("when (true) { show 1; }")
        self.assertIn("KEM-SEM-W03", codes(warnings))


class TestSamples(unittest.TestCase):

    def test_duplicate_property(self):
        errors, _ = semantics(
            "sample s { formula = H2O; mass = 1 g; mass = 2 g; }"
        )
        self.assertEqual(codes(errors), ["KEM-SEM-016"])

    def test_property_type(self):
        errors, _ = semantics("sample s { formula = H2O; mass = 1 L; }")
        self.assertEqual(codes(errors), ["KEM-SEM-003"])

    def test_missing_formula_warning(self):
        _, warnings = semantics("sample s { mass = 1 g; }")
        self.assertIn("KEM-SEM-W06", codes(warnings))

    def test_inconsistent_moles(self):
        _, warnings = semantics(
            "sample s { formula = H2O; mole = 5 mol; concentration = 1 mol/L; volume = 2 L; }"
        )
        self.assertIn("KEM-SEM-W07", codes(warnings))

    def test_builtins_on_samples(self):
        errors, _ = semantics(
            "sample s { formula = H2O; mass = 9 g; }\n"
            "mass m = mass(s);\ncompound f = formula(s);\nshow m;\nshow f;"
        )
        self.assertEqual(errors, [])

    def test_builtin_wrong_argument(self):
        errors, _ = semantics("number n = 1;\nshow mass(n);")
        self.assertEqual(codes(errors), ["KEM-SEM-009"])

    def test_builtin_missing_property_warning(self):
        _, warnings = semantics("sample s { formula = H2O; }\nshow mass(s);")
        self.assertIn("KEM-SEM-W10", codes(warnings))

    def test_atoms_returns_number(self):
        errors, _ = semantics(
            "compound w = H2O;\nnumber n = atoms(w);\nshow n;"
        )
        self.assertEqual(errors, [])


class TestChemistry(unittest.TestCase):

    def test_balance_ok(self):
        errors, warnings = semantics(
            "react r = H2 + O2 yield H2O;\nbal r into b;\nshow b;"
        )
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_balance_missing_element(self):
        errors, _ = semantics(
            "react r = H2 + O2 yield NaCl;\nbal r into b;\nshow b;"
        )
        self.assertEqual(codes(errors), ["KEM-SEM-014"])

    def test_balance_no_positive_solution(self):
        # Zero-sum nullspace: C appears with different ratios and cannot match.
        errors, _ = semantics(
            "react r = CO + O2 yield CO2 + H2O;\nbal r into b;\nshow b;"
        )
        self.assertEqual(codes(errors), ["KEM-SEM-014"])

    def test_balance_non_reaction(self):
        errors, _ = semantics("number n = 1;\nbal n into b;")
        self.assertEqual(codes(errors), ["KEM-SEM-013"])

    def test_already_balanced_warns(self):
        _, warnings = semantics(
            "react r = 2H2 + O2 yield 2H2O;\nbal r into b;\nshow b;"
        )
        self.assertEqual(codes(warnings), ["KEM-SEM-W05"])

    def test_zero_coefficient(self):
        result = analyze("react r = 0H2 + O2 yield H2O;")
        # The lexer may reject this earlier; if it reaches semantics, it is an error.
        if result.ok:
            self.assertIn("KEM-SEM-016", codes(result.semantic_errors))

    def test_check_returns_boolean(self):
        errors, _ = semantics(
            "react r = 2H2 + O2 yield 2H2O;\nwhen (check(r)) { show 1; }"
        )
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
