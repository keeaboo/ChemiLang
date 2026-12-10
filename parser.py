"""Chemilang syntax analyzer (single file). Python 3.10+.

Usage:
    python chemi_parser.py --demo
    python chemi_parser.py program.chemi
    python chemi_parser.py --test
"""
import argparse
import sys
from dataclasses import dataclass, fields, is_dataclass
from typing import List, Optional

from lexer import tokenize, DEMO_OK, BUILTIN_TOKEN, PROPERTY_TOKEN, UNIT_TOKEN

#AST NODES
@dataclass(kw_only=True)
class Node:
    line: int = 0
    col: int = 0

#structure
@dataclass
class Program(Node):
    statements: List[Node]


@dataclass
class Block(Node):
    statements: List[Node]


@dataclass
class Stub(Node):
    """Placeholder produced by temporary stubs. Should not exist in the final parser."""
    note: str = ""


#statements
@dataclass
class Declaration(Node):
    decl_type: str          #DECL: number, mass, vol, mole, conc, temp, element, compound, sample
    name: str
    value: Node


@dataclass
class SampleField(Node):
    prop: str               #property: formula, mass, volume, mole, temperature, concentration
    value: Node


@dataclass
class SampleDecl(Node):
    name: str
    properties: List[SampleField]


@dataclass
class Show(Node):
    value: Node


@dataclass
class SetStmt(Node):
    name: str
    value: Node


@dataclass
class Calc(Node):
    name: str
    value: Node


@dataclass
class Change(Node):
    op: str                 #increase, decrease, scale
    name: str
    value: Node


@dataclass
class When(Node):              #if-else
    condition: Node
    then_block: Block
    otherwise: Optional[Block] = None


@dataclass
class Repeat(Node):         #loop
    body: Block
    condition: Node         #if true, loop stops


@dataclass
class Species(Node):
    coeff: int              #no coeff = 1
    formula: str            #formula or element


@dataclass
class React(Node):
    name: str
    reactants: List[Species]
    products: List[Species]


@dataclass
class Balance(Node):
    source: str
    target: str


@dataclass
class Convert(Node):
    value: Node
    unit: str               #units: L, g, Cel, ...
    target: str


#expressions
@dataclass
class BinOp(Node):
    op: str                 #binary operators: +, -, /, ....
    left: Node
    right: Node


@dataclass
class UnaryOp(Node):
    op: str                 #unary operators: !, +, -
    operand: Node


@dataclass
class Literal(Node):
    kind: str               #literals: integer, float, string, boolean, formula, element
    value: object           #python value, formulas/elements


@dataclass
class Quantity(Node):
    value: Literal          #integer, float
    unit: str               #units


@dataclass
class Identifier(Node):
    name: str


@dataclass
class Call(Node):
    func: str               #built-in functions
    args: List[Node]


#printer of AST
def dump(node, indent=0):
    pad = "  " * indent
    if isinstance(node, list):
        return "\n".join(dump(n, indent) for n in node) if node else pad + "[]"
    if not is_dataclass(node):
        return f"{pad}{node!r}"
    simple, children = [], []
    for f in fields(node):
        if f.name in ("line", "col"):
            continue
        v = getattr(node, f.name)
        is_node_list = isinstance(v, list) and v and all(isinstance(x, Node) for x in v)
        if isinstance(v, Node) or is_node_list:
            children.append((f.name, v))
        else:
            simple.append(f"{f.name}={v!r}")
    out = f"{pad}{type(node).__name__}({', '.join(simple)})  @{node.line}:{node.col}"
    for name, v in children:
        out += f"\n{pad}  .{name}:\n" + dump(v, indent + 2)
    return out

#PARSER BASE

#Tokens
