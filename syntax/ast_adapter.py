
"""Convert a complete KemiLang grammar parse tree into Louise's AST."""

from parser import (
    Program, Block, Declaration, SampleField, SampleDecl, Show,
    SetStmt, Calc, Change, When, Repeat, Species, React,
    Balance, Convert, BinOp, UnaryOp, Literal, Quantity,
    Identifier, Call,
)


def _location(node):
    """Find the first source token in a grammar subtree."""
    if node.token is not None:
        return {"line": node.token.line, "col": node.token.col}

    for child in node.children:
        loc = _location(child)
        if loc is not None:
            return loc

    return None


def _position(node):
    return _location(node) or {"line": 0, "col": 0}


def _repetitions(node):
    """Yield each occurrence from an EBNF repetition helper."""
    while node.rule == "repeat-next":
        yield node.children[:-1]
        node = node.children[-1]

    if node.rule != "repeat-epsilon":
        raise ValueError(
            f"Unexpected repetition structure: {node.rule}"
        )


def _value(node):
    """Convert an expression grammar node into an AST expression."""
    symbol = node.symbol

    # Logical OR/AND, addition/subtraction,
    # multiplication/division/modulo
    if symbol in (
        "<expression>",
        "<and_expr>",
        "<sum_expr>",
        "<product_expr>",
    ):
        result = _value(node.children[0])

        for operator, operand in _repetitions(node.children[1]):
            result = BinOp(
                op=operator.token.lexeme,
                left=result,
                right=_value(operand),
                **_position(operator),
            )

        return result

    # Logical NOT
    if symbol == "<not_expr>":
        if len(node.children) == 2:
            operator, operand = node.children
            return UnaryOp(
                op=operator.token.lexeme,
                operand=_value(operand),
                **_position(operator),
            )

        return _value(node.children[0])

    # Comparison operators
    if symbol == "<comparison_expr>":
        left = _value(node.children[0])
        choice = node.children[1]

        if choice.children:
            relational_operator, right = choice.children
            operator = relational_operator.children[0]

            return BinOp(
                op=operator.token.lexeme,
                left=left,
                right=_value(right),
                **_position(operator),
            )

        return left

    # Unary positive and negative operators
    if symbol == "<unary_expr>":
        if len(node.children) == 2:
            operator, operand = node.children

            return UnaryOp(
                op=operator.token.lexeme,
                operand=_value(operand),
                **_position(operator),
            )

        return _value(node.children[0])

    # Exponentiation
    if symbol == "<power_expr>":
        base = _value(node.children[0])
        choice = node.children[1]

        if choice.children:
            operator, exponent = choice.children

            return BinOp(
                op=operator.token.lexeme,
                left=base,
                right=_value(exponent),
                **_position(operator),
            )

        return base

    # Parenthesized expressions or basic values
    if symbol == "<primary>":
        if len(node.children) == 3:
            return _value(node.children[1])

        return _value(node.children[0])

    # Variable reference
    if symbol == "ID":
        return Identifier(
            name=node.token.lexeme,
            **_position(node),
        )

    # Literal values
    if symbol in (
        "INT_LIT", "FLOAT_LIT", "SCI_LIT",
        "STR_LIT", "BOOL_LIT",
        "FORML_LIT", "ELEM_LIT",
    ):
        tok = node.token

        kinds = {
            "INT_LIT": "integer",
            "FLOAT_LIT": "float",
            "SCI_LIT": "float",
            "STR_LIT": "string",
            "BOOL_LIT": "boolean",
            "FORML_LIT": "formula",
            "ELEM_LIT": "element",
        }

        if tok.type in ("INT_LIT", "FLOAT_LIT", "SCI_LIT"):
            value = tok.attrs.get(
                "value",
                float(tok.lexeme)
                if tok.type != "INT_LIT"
                else int(tok.lexeme),
            )

        elif tok.type == "STR_LIT":
            value = tok.attrs.get("value", tok.lexeme[1:-1])

        elif tok.type == "BOOL_LIT":
            value = tok.attrs.get(
                "value",
                tok.lexeme == "true",
            )

        else:
            value = tok.lexeme

        return Literal(
            kind=kinds[tok.type],
            value=value,
            **_position(node),
        )

    # Numeric quantity with an optional unit
    if symbol == "<quantity>":
        number = _value(node.children[0].children[0])
        unit_choice = node.children[1]

        unit = (
            unit_choice.children[0].children[0].token.lexeme
            if unit_choice.children
            else ""
        )

        return Quantity(
            value=number,
            unit=unit,
            **_position(node),
        )

    # Built-in function call
    if symbol == "<function_call>":
        name = node.children[0].children[0].token.lexeme
        arguments = node.children[2]

        args = [_value(arguments.children[0])]

        for _, expression in _repetitions(arguments.children[1]):
            args.append(_value(expression))

        return Call(
            func=name,
            args=args,
            **_position(node),
        )

    raise ValueError(
        f"Unsupported expression node: {symbol}"
    )


def _species(node):
    """Convert a chemical species into Louise's Species node."""
    choice, chemical = node.children

    coefficient = (
        int(choice.children[0].token.lexeme)
        if choice.children
        else 1
    )

    return Species(
        coeff=coefficient,
        formula=chemical.token.lexeme,
        **_position(node),
    )


def _reaction_side(node):
    """Convert all chemical species on one reaction side."""
    items = [_species(node.children[0])]

    for _, species in _repetitions(node.children[1]):
        items.append(_species(species))

    return items


def _block(node):
    """Convert a brace-enclosed block."""
    statements = [
        _statement(items[0])
        for items in _repetitions(node.children[1])
    ]

    return Block(
        statements=statements,
        **_position(node),
    )


def _statement(node):
    """Convert an R2 statement into an AST statement."""
    if node.symbol == "<statement>":
        node = node.children[0]

    children = node.children
    symbol = node.symbol
    at = _position(node)

    # Declaration
    if symbol == "<declaration_stmt>":
        return Declaration(
            decl_type=children[0].children[0].token.lexeme,
            name=children[1].token.lexeme,
            value=_value(children[3]),
            **at,
        )

    # Sample
    if symbol == "<sample_stmt>":
        properties = []

        for (field,) in _repetitions(children[3]):
            properties.append(
                SampleField(
                    prop=field.children[0].children[0].token.lexeme,
                    value=_value(field.children[2]),
                    **_position(field),
                )
            )

        return SampleDecl(
            name=children[1].token.lexeme,
            properties=properties,
            **at,
        )

    # Show
    if symbol == "<show_stmt>":
        return Show(
            value=_value(children[1]),
            **at,
        )

    # Calculate
    if symbol == "<calc_stmt>":
        return Calc(
            name=children[1].token.lexeme,
            value=_value(children[3]),
            **at,
        )

    # Set
    if symbol == "<set_stmt>":
        return SetStmt(
            name=children[1].token.lexeme,
            value=_value(children[3]),
            **at,
        )

    # Increase, decrease, or scale
    if symbol == "<change_stmt>":
        return Change(
            op=children[0].token.lexeme,
            name=children[1].token.lexeme,
            value=_value(children[3]),
            **at,
        )

    # When/otherwise
    if symbol == "<conditional_stmt>":
        otherwise_option = children[5]

        return When(
            condition=_value(children[2]),
            then_block=_block(children[4]),
            otherwise=(
                _block(otherwise_option.children[1])
                if otherwise_option.children
                else None
            ),
            **at,
        )

    # Repeat/until
    if symbol == "<repeat_stmt>":
        return Repeat(
            body=_block(children[1]),
            condition=_value(children[4]),
            **at,
        )

    # Chemical reaction
    if symbol == "<reaction_stmt>":
        return React(
            name=children[1].token.lexeme,
            reactants=_reaction_side(children[3]),
            products=_reaction_side(children[5]),
            **at,
        )

    # Balancing
    if symbol == "<balance_stmt>":
        return Balance(
            source=children[1].token.lexeme,
            target=children[3].token.lexeme,
            **at,
        )

    # Conversion
    if symbol == "<convert_stmt>":
        return Convert(
            value=_value(children[1]),
            unit=children[3].children[0].token.lexeme,
            target=children[5].token.lexeme,
            **at,
        )

    raise ValueError(
        f"Unsupported statement node: {symbol}"
    )


def to_ast(tree):
    """Convert a complete <program> grammar tree into an AST."""
    if tree.symbol != "<program>":
        raise ValueError(
            "AST conversion requires a complete <program> tree"
        )

    statements = [
        _statement(items[0])
        for items in _repetitions(tree.children[0])
    ]

    return Program(
        statements=statements,
        **_position(tree),
    )
