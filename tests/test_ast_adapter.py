
import unittest

from lexer import Lexer, DEMO_OK
from syntax.parser_core import Parser
from syntax.ast_adapter import to_ast

from parser import (
    Program, Declaration, SampleDecl, Show,
    Calc, SetStmt, Change, When, Repeat,
    React, Balance, Convert,
    BinOp, UnaryOp, Quantity, Call, Literal,
)


class TestASTAdapter(unittest.TestCase):

    def build_ast(self, source):
        lexer = Lexer(source)
        lexer.tokenize()

        self.assertFalse(
            lexer.errors,
            [e.attrs.get("message") for e in lexer.errors],
        )

        tree = Parser(lexer.parser_stream()).parse()
        return to_ast(tree)

    def test_empty_program(self):
        result = self.build_ast("")

        self.assertIsInstance(result, Program)
        self.assertEqual(result.statements, [])

    def test_declaration_with_unit(self):
        result = self.build_ast("mass m = 36 g;")
        declaration = result.statements[0]

        self.assertIsInstance(declaration, Declaration)
        self.assertEqual(declaration.name, "m")
        self.assertEqual(declaration.decl_type, "mass")
        self.assertIsInstance(declaration.value, Quantity)
        self.assertEqual(declaration.value.unit, "g")
        self.assertEqual(declaration.value.value.value, 36)
        self.assertEqual(declaration.line, 1)
        self.assertEqual(declaration.col, 1)

    def test_declaration_without_unit(self):
        result = self.build_ast("number n = 2;")
        declaration = result.statements[0]

        self.assertEqual(declaration.value.unit, "")
        self.assertEqual(declaration.value.value.value, 2)

    def test_arithmetic_precedence(self):
        result = self.build_ast(
            "number total = 2 + 3 * 4;"
        )

        expression = result.statements[0].value

        self.assertIsInstance(expression, BinOp)
        self.assertEqual(expression.op, "+")
        self.assertIsInstance(expression.right, BinOp)
        self.assertEqual(expression.right.op, "*")

    def test_right_associative_exponent(self):
        result = self.build_ast("show 2 ^ 3 ^ 2;")
        expression = result.statements[0].value

        self.assertEqual(expression.op, "^")
        self.assertIsInstance(expression.right, BinOp)
        self.assertEqual(expression.right.op, "^")

    def test_unary_precedence(self):
        result = self.build_ast("show -2 ^ 2;")
        expression = result.statements[0].value

        self.assertIsInstance(expression, UnaryOp)
        self.assertEqual(expression.op, "-")
        self.assertIsInstance(expression.operand, BinOp)
        self.assertEqual(expression.operand.op, "^")

    def test_boolean_expression(self):
        result = self.build_ast(
            "boolean ready = true && !false;"
        )

        expression = result.statements[0].value

        self.assertIsInstance(expression, BinOp)
        self.assertEqual(expression.op, "&&")
        self.assertIsInstance(expression.right, UnaryOp)
        self.assertEqual(expression.right.op, "!")

    def test_function_call(self):
        result = self.build_ast("show atoms(H2O);")
        statement = result.statements[0]

        self.assertIsInstance(statement, Show)
        self.assertIsInstance(statement.value, Call)
        self.assertEqual(statement.value.func, "atoms")
        self.assertEqual(len(statement.value.args), 1)
        self.assertIsInstance(statement.value.args[0], Literal)

    def test_sample(self):
        result = self.build_ast(
            "sample water_sample { "
            "formula = H2O; "
            "mass = 9 g; "
            "}"
        )

        sample = result.statements[0]

        self.assertIsInstance(sample, SampleDecl)
        self.assertEqual(sample.name, "water_sample")
        self.assertEqual(len(sample.properties), 2)
        self.assertEqual(sample.properties[0].prop, "formula")
        self.assertEqual(sample.properties[1].prop, "mass")

    def test_calculation_assignment_and_change(self):
        result = self.build_ast(
            "number n = 10;"
            "calc doubled = n * 2;"
            "set n = 15;"
            "increase n by 5;"
        )

        self.assertIsInstance(result.statements[1], Calc)
        self.assertIsInstance(result.statements[2], SetStmt)
        self.assertIsInstance(result.statements[3], Change)
        self.assertEqual(result.statements[3].op, "increase")

    def test_nested_control_flow(self):
        result = self.build_ast(
            "when (true) { "
            "repeat { show 1; } until (true); "
            "} otherwise { show 0; }"
        )

        conditional = result.statements[0]

        self.assertIsInstance(conditional, When)
        self.assertIsInstance(
            conditional.then_block.statements[0],
            Repeat,
        )
        self.assertIsNotNone(conditional.otherwise)

    def test_chemistry_statements(self):
        result = self.build_ast(
            "react water_form = 2H2 + O2 yield 2H2O;"
            "bal water_form into balanced_water;"
            "convert 500 mL to L into liquid_volume;"
        )

        reaction, balance, conversion = result.statements

        self.assertIsInstance(reaction, React)
        self.assertEqual(reaction.reactants[0].coeff, 2)
        self.assertEqual(reaction.reactants[1].coeff, 1)
        self.assertEqual(reaction.products[0].formula, "H2O")

        self.assertIsInstance(balance, Balance)
        self.assertEqual(balance.source, "water_form")

        self.assertIsInstance(conversion, Convert)
        self.assertEqual(conversion.unit, "L")
        self.assertEqual(conversion.target, "liquid_volume")

    def test_complete_demo(self):
        result = self.build_ast(DEMO_OK)

        self.assertIsInstance(result, Program)
        self.assertGreater(len(result.statements), 10)

        types = {type(stmt) for stmt in result.statements}

        for expected in (
            Declaration, SampleDecl, React, Balance,
            Convert, Calc, Show, Repeat, When,
        ):
            self.assertIn(expected, types)


if __name__ == "__main__":
    unittest.main()
