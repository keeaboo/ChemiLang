from dataclasses import asdict, dataclass
from difflib import get_close_matches
from fractions import Fraction
from types import SimpleNamespace
from typing import Optional

from lexer import ELEMENTS, FormulaError, parse_formula as _lexer_parse_formula

#types
NUMBER, BOOLEAN, STRING = "number", "boolean", "string"
ELEMENT, COMPOUND = "element", "compound"
MASS, MOLE, VOLUME = "mass", "mole", "volume"
CONC, TEMP = "concentration", "temperature"
MOLARMASS, PRESSURE = "molar mass", "pressure"
SAMPLE, REACTION = "sample", "reaction"
ERROR = "<error>"  # poisoned type: suppresses cascading errors

QUANTITIES = {MASS, MOLE, VOLUME, CONC, TEMP, MOLARMASS, PRESSURE}
SCALABLE = QUANTITIES - {TEMP}  # temperatures are affine, not scalable
NUMERIC = QUANTITIES | {NUMBER}

#Declaration
DECL_TYPES = {
    "number": NUMBER, "mass": MASS, "mole": MOLE,
    "vol": VOLUME, "volume": VOLUME,
    "conc": CONC, "concentration": CONC,
    "temp": TEMP, "temperature": TEMP,
    "element": ELEMENT, "compound": COMPOUND, "boolean": BOOLEAN,
}

#Sample Properties
PROP_ALIASES = {
    "formula": "formula", "mass": "mass", "volume": "volume",
    "mole": "mole", "concentration": "concentration",
    "temperature": "temperature",
}
PROP_TYPES = {
    "formula": COMPOUND, "mass": MASS, "volume": VOLUME,
    "mole": MOLE, "concentration": CONC, "temperature": TEMP,
}

#Units
UNITS = {
    "mg": (MASS, 1e-3), "g": (MASS, 1.0), "kg": (MASS, 1e3),
    "mol": (MOLE, 1.0),
    "mL": (VOLUME, 1e-3), "L": (VOLUME, 1.0),
    "mol/L": (CONC, 1.0),
    "g/mol": (MOLARMASS, 1.0),
    "kPa": (PRESSURE, 1.0),
    "Cel": (TEMP, None), "Fah": (TEMP, None), "K": (TEMP, None),
}
DEFAULT_UNIT = {
    MASS: "g", MOLE: "mol", VOLUME: "L", CONC: "mol/L", TEMP: "Cel",
    MOLARMASS: "g/mol", PRESSURE: "kPa",
}

#Operator spellings
OP_CANON = {
    "&&": "and", "and": "and", "||": "or", "or": "or",
    "!": "not", "not": "not", "**": "^", "mod": "%",
    "=": "==", "<>": "!=",
}

#Functions
BUILTINS = {
    "mass": (1, 1, {SAMPLE}, MASS),
    "volume": (1, 1, {SAMPLE}, VOLUME),
    "formula": (1, 1, {SAMPLE}, COMPOUND),
    "atoms": (1, 1, {COMPOUND, ELEMENT}, NUMBER),
    "molar_mass": (1, 1, {COMPOUND, ELEMENT, SAMPLE}, MOLARMASS),
    "check": (1, 1, {REACTION}, BOOLEAN),
    "roundup": (1, 2, NUMERIC, None),
    "rounddown": (1, 2, NUMERIC, None),
}
#Function Sample Properties
BUILTIN_SAMPLE_PROP = {"mass": "mass", "volume": "volume", "formula": "formula"}

#Literals
LITERAL_TYPES = {
    "integer": NUMBER, "float": NUMBER, "string": STRING,
    "boolean": BOOLEAN, "formula": COMPOUND, "element": ELEMENT,
}


#Unit/Formula

def _to_kelvin(value, unit):
    if unit == "Cel":
        return value + 273.15
    if unit == "Fah":
        return (value - 32) * 5 / 9 + 273.15
    return value


def _to_base(value, unit):
    dim, factor = UNITS[unit]
    return _to_kelvin(value, unit) if dim == TEMP else value * factor


def parse_formula(text):
    """Return {element: count}; raises ValueError (the lexer's rules)."""
    try:
        return _lexer_parse_formula(text)
    except FormulaError as exc:
        raise ValueError(str(exc)) from exc


def _nullspace(matrix, ncols):
    """Rational nullspace basis of a matrix (Gauss-Jordan over Fractions)."""
    rows = [[Fraction(x) for x in row] for row in matrix]
    pivots, r = [], 0

    for c in range(ncols):
        if r == len(rows):
            break
        p = next((i for i in range(r, len(rows)) if rows[i][c] != 0), None)
        if p is None:
            continue
        rows[r], rows[p] = rows[p], rows[r]
        pivot = rows[r][c]
        rows[r] = [x / pivot for x in rows[r]]
        for i in range(len(rows)):
            if i != r and rows[i][c] != 0:
                f = rows[i][c]
                rows[i] = [a - f * b for a, b in zip(rows[i], rows[r])]
        pivots.append(c)
        r += 1

    basis = []
    for free in (c for c in range(ncols) if c not in pivots):
        v = [Fraction(0)] * ncols
        v[free] = Fraction(1)
        for row_index, pivot_col in enumerate(pivots):
            v[pivot_col] = -rows[row_index][free]
        basis.append(v)
    return basis


#dataclasses

@dataclass
class SemanticDiagnostic:
    code: str
    message: str
    line: int
    column: int
    end_line: Optional[int] = None
    end_column: Optional[int] = None
    suggestion: Optional[str] = None
    severity: str = "error"
    phase: str = "semantic"
    filename: str = "untitled.kemi"

    def to_dict(self):
        return asdict(self)


@dataclass
class Symbol:
    name: str
    type: str
    kind: str  # "variable" | "sample" | "reaction"
    line: int
    col: int
    depth: int = 0
    used: bool = False
    data: object = None  # reactions: parsed species

    def to_dict(self):
        return {
            "name": self.name, "type": self.type, "kind": self.kind,
            "line": self.line, "column": self.col,
            "scope_depth": self.depth, "used": self.used,
        }


@dataclass
class SemanticResult:
    ok: bool
    errors: list
    warnings: list
    symbols: list


class Scope:
    def __init__(self, parent=None):
        self.parent = parent
        self.depth = 0 if parent is None else parent.depth + 1
        self.symbols = {}

    def lookup(self, name):
        scope = self
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None

    def visible_names(self):
        names, scope = [], self
        while scope is not None:
            names.extend(scope.symbols)
            scope = scope.parent
        return names


#AST

def _names_in(node):
    kind = type(node).__name__
    if kind == "Identifier":
        return {node.name}
    if kind == "BinOp":
        return _names_in(node.left) | _names_in(node.right)
    if kind == "UnaryOp":
        return _names_in(node.operand)
    if kind == "Call":
        return set().union(*[_names_in(a) for a in node.args])
    return set()


def _assigned_in(statements):
    """Names a block may modify (used for the infinite-loop heuristic)."""
    out = set()
    for s in statements:
        kind = type(s).__name__
        if kind in ("SetStmt", "Calc", "Change"):
            out.add(s.name)
        elif kind in ("Convert", "Balance"):
            out.add(s.target)
        elif kind == "When":
            out |= _assigned_in(s.then_block.statements)
            if s.otherwise is not None:
                out |= _assigned_in(s.otherwise.statements)
        elif kind == "Repeat":
            out |= _assigned_in(s.body.statements)
    return out


def _at(line, col):
    return SimpleNamespace(line=line, col=col)


#Semantic Analyzer

class SemanticAnalyzer:
    """Check a KemiLang AST for scope, type, unit, and chemistry errors."""

    def __init__(self, filename="untitled.kemi", *, warn_unused=True):
        self.filename = filename
        self.warn_unused = warn_unused

    # ---- entry point

    def analyze(self, program):
        self.errors, self.warnings = [], []
        self.symbols = []
        self.node_types = {}  # id(expression node) -> type
        self.scope = Scope()

        for statement in program.statements:
            self._stmt(statement)
        self._close_scope()

        key = lambda d: (d.line, d.column)
        return SemanticResult(
            ok=not self.errors,
            errors=[d.to_dict() for d in sorted(self.errors, key=key)],
            warnings=[d.to_dict() for d in sorted(self.warnings, key=key)],
            symbols=[s.to_dict() for s in self.symbols],
        )

    #report

    def _report(self, where, code, message, suggestion, severity, length):
        line = getattr(where, "line", 0)
        col = getattr(where, "col", 0)
        diagnostic = SemanticDiagnostic(
            code=code, message=message, line=line, column=col,
            end_line=line if length else None,
            end_column=col + length if length else None,
            suggestion=suggestion, severity=severity,
            filename=self.filename,
        )
        (self.errors if severity == "error" else self.warnings).append(diagnostic)

    def _error(self, where, code, message, suggestion=None, length=None):
        self._report(where, code, message, suggestion, "error", length)

    def _warn(self, where, code, message, suggestion=None, length=None):
        self._report(where, code, message, suggestion, "warning", length)

    #scopes and symbols

    def _open_scope(self):
        self.scope = Scope(self.scope)

    def _close_scope(self):
        if self.warn_unused:
            for sym in self.scope.symbols.values():
                if not sym.used:
                    self._warn(
                        _at(sym.line, sym.col), "KEM-SEM-W01",
                        f"{sym.kind.capitalize()} '{sym.name}' is declared but never used.",
                        length=len(sym.name),
                    )
        self.scope = self.scope.parent

    def _declare(self, node, name, type_, kind, data=None):
        existing = self.scope.symbols.get(name)
        if existing is not None:
            self._error(
                node, "KEM-SEM-002",
                f"'{name}' is already declared in this scope (line {existing.line}).",
                "Choose another name, or use 'set' to change the existing value.",
            )
            return None

        outer = self.scope.parent.lookup(name) if self.scope.parent else None
        if outer is not None:
            self._warn(
                node, "KEM-SEM-W02",
                f"'{name}' shadows the {outer.kind} declared on line {outer.line}.",
            )

        sym = Symbol(
            name, type_, kind, getattr(node, "line", 0),
            getattr(node, "col", 0), self.scope.depth, data=data,
        )
        self.scope.symbols[name] = sym
        self.symbols.append(sym)
        return sym

    def _undefined(self, node, name):
        close = get_close_matches(name, self.scope.visible_names(), n=1, cutoff=0.7)
        self._error(
            node, "KEM-SEM-001", f"'{name}' is not declared.",
            f"Did you mean '{close[0]}'?" if close else
            f"Declare '{name}' before using it.",
            length=len(name),
        )

    #constants

    def _const_raw(self, node):
        """(value, unit) for a literal, quantity, or signed literal, else None."""
        kind = type(node).__name__
        if kind == "Literal" and node.kind in ("integer", "float"):
            return float(node.value), ""
        if kind == "Quantity":
            inner = self._const_raw(node.value)
            if inner is None:
                return None
            if node.unit and node.unit not in UNITS:
                return None
            return inner[0], node.unit
        if kind == "UnaryOp" and node.op in ("-", "+"):
            inner = self._const_raw(node.operand)
            if inner is None:
                return None
            return (-inner[0] if node.op == "-" else inner[0]), inner[1]
        return None

    def _base(self, node):
        raw = self._const_raw(node)
        if raw is None:
            return None
        value, unit = raw
        return _to_base(value, unit) if unit else value

    def _check_physical(self, node, type_, subject):
        raw = self._const_raw(node)
        if raw is None:
            return
        value, unit = raw
        if type_ == TEMP and unit:
            if _to_kelvin(value, unit) < -1e-9:
                self._error(node, "KEM-SEM-011", f"{subject}: temperature is below absolute zero.")
        elif type_ in (MASS, MOLE, VOLUME, CONC, MOLARMASS, PRESSURE) and value < 0:
            self._error(node, "KEM-SEM-011", f"{subject}: {type_} cannot be negative.")

    #assignment

    @staticmethod
    def _assignable(target, source):
        return target == source or (target == COMPOUND and source == ELEMENT)

    def _check_assignment(self, value_node, target, vtype, subject):
        if ERROR in (target, vtype):
            return False
        if self._assignable(target, vtype):
            self._check_physical(value_node, target, subject)
            return True
        if target in QUANTITIES and vtype == NUMBER:
            self._error(
                value_node, "KEM-SEM-017",
                f"{subject} is a {target}, so its value needs a unit.",
                f"Add a unit, for example '5 {DEFAULT_UNIT[target]}'.",
            )
        else:
            self._error(
                value_node, "KEM-SEM-003",
                f"Type mismatch: {subject} expects {target} but the value is {vtype}.",
            )
        return False

    def _bind(self, node, name, vtype, value_node):
        """Declare `name` if new; otherwise check the assignment."""
        sym = self.scope.lookup(name)
        if sym is None:
            self._declare(node, name, vtype, "variable")
        elif sym.kind != "variable":
            self._error(node, "KEM-SEM-013", f"'{name}' is a {sym.kind}, not a variable.")
        else:
            self._check_assignment(value_node, sym.type, vtype, f"'{name}'")

    #statements

    def _stmt(self, node):
        handler = getattr(self, f"_stmt_{type(node).__name__}", None)
        if handler is None:
            self._error(node, "KEM-SEM-900", f"Unsupported statement: {type(node).__name__}.")
            return
        handler(node)

    def _block(self, block):
        self._open_scope()
        for statement in block.statements:
            self._stmt(statement)
        self._close_scope()

    def _stmt_Declaration(self, n):
        target = DECL_TYPES.get(n.decl_type.lower())
        vtype = self._expr(n.value)  # evaluated first: `number x = x + 1` is an error
        if target is None:
            self._error(n, "KEM-SEM-900", f"Unknown data type '{n.decl_type}'.")
            return
        self._check_assignment(n.value, target, vtype, f"'{n.name}'")
        self._declare(n, n.name, target, "variable")

    def _stmt_SampleDecl(self, n):
        seen = {}
        for field in n.properties:
            vtype = self._expr(field.value)
            key = PROP_ALIASES.get(field.prop.lower())
            if key is None:
                self._error(field, "KEM-SEM-015", f"Unknown sample property '{field.prop}'.",
                            f"Valid properties: {', '.join(sorted(set(PROP_ALIASES.values())))}.")
                continue
            if key in seen:
                self._error(field, "KEM-SEM-016",
                            f"Property '{key}' is set twice in sample '{n.name}'.")
                continue
            seen[key] = field
            self._check_assignment(field.value, PROP_TYPES[key], vtype,
                                   f"sample property '{field.prop}'")

        if "formula" not in seen:
            self._warn(n, "KEM-SEM-W06", f"Sample '{n.name}' has no formula.")

        if all(k in seen for k in ("mole", "concentration", "volume")):
            mol, conc, vol = (self._base(seen[k].value) for k in ("mole", "concentration", "volume"))
            if None not in (mol, conc, vol):
                expected = conc * vol
                if abs(mol - expected) > 1e-6 * max(1.0, abs(expected)):
                    self._warn(
                        n, "KEM-SEM-W07",
                        f"Sample '{n.name}': moles ({mol:g} mol) do not equal "
                        f"concentration x volume ({expected:g} mol).",
                    )

        self._declare(n, n.name, SAMPLE, "sample", data=frozenset(seen))

    def _stmt_Show(self, n):
        self._expr(n.value)

    def _stmt_SetStmt(self, n):
        vtype = self._expr(n.value)
        sym = self.scope.lookup(n.name)
        if sym is None:
            self._undefined(n, n.name)
        elif sym.kind != "variable":
            self._error(n, "KEM-SEM-013", f"Cannot assign to {sym.kind} '{n.name}'.")
        else:
            self._check_assignment(n.value, sym.type, vtype, f"'{n.name}'")

    def _stmt_Calc(self, n):
        vtype = self._expr(n.value)
        if vtype != ERROR and vtype not in NUMERIC:
            self._error(n.value, "KEM-SEM-003",
                        f"'calc' needs a numeric or measured result, but this is {vtype}.")
            vtype = ERROR
        self._bind(n, n.name, vtype, n.value)

    def _stmt_Change(self, n):
        vtype = self._expr(n.value)
        sym = self.scope.lookup(n.name)
        if sym is None:
            self._undefined(n, n.name)
            return
        if sym.kind != "variable" or sym.type not in NUMERIC:
            self._error(n, "KEM-SEM-019",
                        f"Cannot {n.op} '{n.name}': it is a {sym.type} {sym.kind}.")
            return
        if vtype == ERROR:
            return

        op = n.op.lower()
        if op.startswith("scale"):
            if vtype != NUMBER:
                self._error(n.value, "KEM-SEM-004",
                            f"'scale' needs a plain number factor, but this is {vtype}.")
            elif sym.type == TEMP:
                self._error(n, "KEM-SEM-004", "Temperatures cannot be scaled.",
                            "Use 'increase' or 'decrease', or work in kelvin.")
        elif vtype != sym.type:
            if sym.type in QUANTITIES and vtype == NUMBER:
                self._error(n.value, "KEM-SEM-017",
                            f"'{n.name}' is a {sym.type}, so the change needs a unit.",
                            f"Add a unit, for example '5 {DEFAULT_UNIT[sym.type]}'.")
            else:
                self._error(n.value, "KEM-SEM-003",
                            f"Cannot {n.op} {sym.type} '{n.name}' by a {vtype}.")

    def _condition(self, node, what):
        ctype = self._expr(node)
        if ctype not in (BOOLEAN, ERROR):
            self._error(node, "KEM-SEM-007", f"The {what} must be boolean, but this is {ctype}.",
                        "Use a comparison such as 'x > 0'.")
            return None
        if type(node).__name__ == "Literal" and node.kind == "boolean":
            return bool(node.value)
        return None

    def _stmt_When(self, n):
        constant = self._condition(n.condition, "'when' condition")
        if constant is not None:
            self._warn(n.condition, "KEM-SEM-W03",
                       f"Condition is always {'true' if constant else 'false'}.")
        self._block(n.then_block)
        if n.otherwise is not None:
            self._block(n.otherwise)

    def _stmt_Repeat(self, n):
        self._block(n.body)
        constant = self._condition(n.condition, "'until' condition")

        if constant is False:
            self._warn(n.condition, "KEM-SEM-W03", "Condition is always false: the loop never ends.")
        elif constant is True:
            self._warn(n.condition, "KEM-SEM-W03", "Condition is always true: the loop runs once.")
        else:
            names = _names_in(n.condition)
            if names and not (names & _assigned_in(n.body.statements)):
                self._warn(
                    n.condition, "KEM-SEM-W04",
                    "No variable in the 'until' condition is changed inside the loop; "
                    "it may never end.",
                )

    #chemistry

    def _formula(self, node, text):
        try:
            return parse_formula(text)
        except ValueError as exc:
            self._error(node, "KEM-SEM-010", f"Invalid chemical formula '{text}': {exc}.",
                        length=len(text))
            return None

    def _stmt_React(self, n):
        sides = {}
        for label, species_list in (("reactants", n.reactants), ("products", n.products)):
            parsed, seen = [], set()
            for sp in species_list:
                if sp.coeff < 1:
                    self._error(sp, "KEM-SEM-016", "A reaction coefficient must be at least 1.")
                if sp.formula in seen:
                    self._warn(sp, "KEM-SEM-W09",
                               f"'{sp.formula}' appears more than once among the {label}.",
                               "Combine them into a single species with a larger coefficient.")
                seen.add(sp.formula)
                composition = self._formula(sp, sp.formula)
                if composition is not None:
                    parsed.append((sp.coeff, composition))
            sides[label] = parsed

        complete = (len(sides["reactants"]) == len(n.reactants)
                    and len(sides["products"]) == len(n.products))
        data = {**sides, "balanced": False} if complete else None
        self._declare(n, n.name, REACTION, "reaction", data=data)

    def _stmt_Balance(self, n):
        src = self.scope.lookup(n.source)
        data = None
        if src is None:
            self._undefined(n, n.source)
        elif src.kind != "reaction":
            self._error(n, "KEM-SEM-013", f"'{n.source}' is a {src.kind}; only reactions can be balanced.")
        else:
            src.used = True
            data = src.data
            if data is not None:
                self._check_balanceable(n, n.source, data)

        target = self.scope.lookup(n.target)
        if target is None:
            balanced = {**data, "balanced": True} if data else None
            self._declare(n, n.target, REACTION, "reaction", data=balanced)
        elif target.kind != "reaction":
            self._error(n, "KEM-SEM-013",
                        f"'{n.target}' is a {target.kind}; a balanced reaction needs a reaction name.")

    def _check_balanceable(self, node, name, data):
        if data["balanced"]:
            self._warn(node, "KEM-SEM-W05", f"Reaction '{name}' is already balanced.")
            return

        reactants, products = data["reactants"], data["products"]
        left = {e for _, comp in reactants for e in comp}
        right = {e for _, comp in products for e in comp}

        if left != right:
            only = sorted(left ^ right)
            self._error(
                node, "KEM-SEM-014",
                f"Reaction '{name}' cannot be balanced: element(s) {', '.join(only)} "
                "appear on only one side.",
            )
            return

        def totals(side):
            out = {}
            for coeff, comp in side:
                for e, c in comp.items():
                    out[e] = out.get(e, 0) + coeff * c
            return out

        if totals(reactants) == totals(products):
            self._warn(node, "KEM-SEM-W05",
                       f"Reaction '{name}' is already balanced as written.")
            return

        species = reactants + products
        sign = [1] * len(reactants) + [-1] * len(products)
        matrix = [[s * comp.get(e, 0) for s, (_, comp) in zip(sign, species)]
                  for e in sorted(left)]
        basis = _nullspace(matrix, len(species))

        if not basis:
            self._error(node, "KEM-SEM-014",
                        f"Reaction '{name}' has no integer balancing solution.")
        elif len(basis) == 1:
            v = basis[0]
            if not (all(x > 0 for x in v) or all(x < 0 for x in v)):
                self._error(node, "KEM-SEM-014",
                            f"Reaction '{name}' has no solution with all-positive coefficients.")

    def _stmt_Convert(self, n):
        vtype = self._expr(n.value)
        info = UNITS.get(n.unit)
        result = ERROR

        if info is None:
            close = get_close_matches(n.unit, UNITS, n=1, cutoff=0.6)
            self._error(n, "KEM-SEM-005", f"Unknown unit '{n.unit}'.",
                        f"Did you mean '{close[0]}'?" if close else None)

        if vtype != ERROR:
            if vtype not in QUANTITIES:
                self._error(n.value, "KEM-SEM-018",
                            f"Only measured quantities can be converted, but this is {vtype}.")
            elif info is not None:
                if info[0] != vtype:
                    self._error(n, "KEM-SEM-006",
                                f"Cannot convert {vtype} to '{n.unit}', which measures {info[0]}.")
                else:
                    result = vtype
                    if type(n.value).__name__ == "Quantity" and n.value.unit == n.unit:
                        self._warn(n, "KEM-SEM-W08", f"Value is already in '{n.unit}'.")

        self._bind(n, n.target, result, n.value)

    #expressions

    def _expr(self, node):
        handler = getattr(self, f"_expr_{type(node).__name__}", None)
        if handler is None:
            self._error(node, "KEM-SEM-900", f"Unsupported expression: {type(node).__name__}.")
            return ERROR
        result = handler(node)
        self.node_types[id(node)] = result
        return result

    def _expr_Literal(self, n):
        result = LITERAL_TYPES.get(n.kind)
        if result is None:
            self._error(n, "KEM-SEM-900", f"Unknown literal kind '{n.kind}'.")
            return ERROR
        if n.kind == "formula" and self._formula(n, str(n.value)) is None:
            return ERROR
        if n.kind == "element" and str(n.value) not in ELEMENTS:
            self._error(n, "KEM-SEM-010", f"'{n.value}' is not an element symbol.")
            return ERROR
        return result

    def _expr_Quantity(self, n):
        vtype = self._expr(n.value)
        if not n.unit:
            return vtype
        info = UNITS.get(n.unit)
        if info is None:
            close = get_close_matches(n.unit, UNITS, n=1, cutoff=0.6)
            self._error(n, "KEM-SEM-005", f"Unknown unit '{n.unit}'.",
                        f"Did you mean '{close[0]}'?" if close else None,
                        length=len(n.unit))
            return ERROR
        return info[0] if vtype != ERROR else ERROR

    def _expr_Identifier(self, n):
        sym = self.scope.lookup(n.name)
        if sym is None:
            self._undefined(n, n.name)
            return ERROR
        sym.used = True
        return sym.type

    def _expr_UnaryOp(self, n):
        t = self._expr(n.operand)
        if t == ERROR:
            return ERROR
        op = OP_CANON.get(n.op.lower(), n.op)
        if op == "not":
            if t != BOOLEAN:
                self._error(n, "KEM-SEM-004", f"'not' needs a boolean, but this is {t}.")
                return ERROR
            return BOOLEAN
        if t not in NUMERIC:
            self._error(n, "KEM-SEM-004", f"Unary '{n.op}' needs a number or quantity, but this is {t}.")
            return ERROR
        return t

    def _expr_BinOp(self, n):
        lt, rt = self._expr(n.left), self._expr(n.right)
        op = OP_CANON.get(n.op.lower(), n.op)

        if op in ("/", "%"):
            divisor = self._const_raw(n.right)
            if divisor is not None and divisor[0] == 0:
                self._error(n.right, "KEM-SEM-012", "Division by zero.")

        if ERROR in (lt, rt):
            return ERROR

        def bad(hint=None):
            self._error(n, "KEM-SEM-004",
                        f"Operator '{n.op}' cannot be applied to {lt} and {rt}.", hint)
            return ERROR

        numeric = lt in NUMERIC and rt in NUMERIC

        if op in ("and", "or"):
            return BOOLEAN if lt == rt == BOOLEAN else bad("Logical operators need boolean operands.")

        if op in ("+", "-"):
            if lt == rt and lt in NUMERIC:
                if lt == TEMP and op == "+":
                    return bad("Adding two temperatures is not meaningful; use 'increase' instead.")
                return lt
            return bad("Use two numbers, or two quantities measuring the same property."
                       if numeric else None)

        if op == "*":
            if lt == rt == NUMBER:
                return NUMBER
            if lt == NUMBER and rt in SCALABLE:
                return rt
            if rt == NUMBER and lt in SCALABLE:
                return lt
            if {lt, rt} == {CONC, VOLUME}:
                return MOLE
            if {lt, rt} == {MOLE, MOLARMASS}:
                return MASS
            return bad("Supported: number x quantity, concentration x volume = mole, "
                       "mole x molar mass = mass.")

        if op == "/":
            if lt == rt == NUMBER:
                return NUMBER
            if rt == NUMBER and lt in SCALABLE:
                return lt
            if lt == rt and lt in SCALABLE:
                return NUMBER
            if lt == MOLE and rt == VOLUME:
                return CONC
            if lt == MOLE and rt == CONC:
                return VOLUME
            if lt == MASS and rt == MOLARMASS:
                return MOLE
            if lt == MASS and rt == MOLE:
                return MOLARMASS
            return bad("Supported: quantity / number, same-kind ratio, mole / volume, "
                       "mole / concentration, mass / molar mass, mass / mole.")

        if op in ("%", "^"):
            return NUMBER if lt == rt == NUMBER else bad(f"'{n.op}' needs two plain numbers.")

        if op in ("<", ">", "<=", ">="):
            return BOOLEAN if (lt == rt and lt in NUMERIC) else bad(
                "Compare two numbers, or two quantities of the same kind.")

        if op in ("==", "!="):
            comparable = lt == rt or {lt, rt} == {ELEMENT, COMPOUND}
            if comparable and lt not in (SAMPLE, REACTION):
                return BOOLEAN
            return bad("Both sides must have the same type.")

        self._error(n, "KEM-SEM-900", f"Unsupported operator '{n.op}'.")
        return ERROR

    def _expr_Call(self, n):
        arg_types = [self._expr(a) for a in n.args]
        spec = BUILTINS.get(n.func)
        if spec is None:
            close = get_close_matches(n.func, BUILTINS, n=1, cutoff=0.6)
            self._error(n, "KEM-SEM-008", f"Unknown function '{n.func}'.",
                        f"Did you mean '{close[0]}'?" if close else None)
            return ERROR

        low, high, accepted, result = spec
        if not low <= len(n.args) <= high:
            expected = str(low) if low == high else f"{low} to {high}"
            self._error(n, "KEM-SEM-009",
                        f"'{n.func}' takes {expected} argument(s), but got {len(n.args)}.")
            return ERROR
        if ERROR in arg_types:
            return ERROR

        first = arg_types[0]
        if first not in accepted:
            self._error(
                n.args[0], "KEM-SEM-009",
                f"'{n.func}' expects {' or '.join(sorted(accepted))}, but this is {first}.",
            )
            return ERROR
        for extra, t in zip(n.args[1:], arg_types[1:]):
            if t != NUMBER:
                self._error(extra, "KEM-SEM-009",
                            f"Extra argument of '{n.func}' must be a plain number, but this is {t}.")
                return ERROR

        prop = BUILTIN_SAMPLE_PROP.get(n.func)
        arg = n.args[0]
        if prop and type(arg).__name__ == "Identifier":
            sym = self.scope.lookup(arg.name)
            if sym is not None and sym.kind == "sample" and prop not in (sym.data or ()):
                self._warn(arg, "KEM-SEM-W10",
                           f"Sample '{arg.name}' has no '{prop}' property for {n.func}().")

        return first if result is None else result


def analyze_semantics(program, filename="untitled.kemi", *, warn_unused=True):
    """Convenience wrapper: analyze one AST Program."""
    return SemanticAnalyzer(filename, warn_unused=warn_unused).analyze(program)
