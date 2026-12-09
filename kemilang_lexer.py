import argparse
import json
import sys

#elements of periodic table
_ELEMENT_DATA = (
    "H Hydrogen;He Helium;Li Lithium;Be Beryllium;B Boron;C Carbon;N Nitrogen;O Oxygen;"
    "F Fluorine;Ne Neon;Na Sodium;Mg Magnesium;Al Aluminium;Si Silicon;P Phosphorus;"
    "S Sulfur;Cl Chlorine;Ar Argon;K Potassium;Ca Calcium;Sc Scandium;Ti Titanium;"
    "V Vanadium;Cr Chromium;Mn Manganese;Fe Iron;Co Cobalt;Ni Nickel;Cu Copper;Zn Zinc;"
    "Ga Gallium;Ge Germanium;As Arsenic;Se Selenium;Br Bromine;Kr Krypton;Rb Rubidium;"
    "Sr Strontium;Y Yttrium;Zr Zirconium;Nb Niobium;Mo Molybdenum;Tc Technetium;"
    "Ru Ruthenium;Rh Rhodium;Pd Palladium;Ag Silver;Cd Cadmium;In Indium;Sn Tin;"
    "Sb Antimony;Te Tellurium;I Iodine;Xe Xenon;Cs Caesium;Ba Barium;La Lanthanum;"
    "Ce Cerium;Pr Praseodymium;Nd Neodymium;Pm Promethium;Sm Samarium;Eu Europium;"
    "Gd Gadolinium;Tb Terbium;Dy Dysprosium;Ho Holmium;Er Erbium;Tm Thulium;"
    "Yb Ytterbium;Lu Lutetium;Hf Hafnium;Ta Tantalum;W Tungsten;Re Rhenium;Os Osmium;"
    "Ir Iridium;Pt Platinum;Au Gold;Hg Mercury;Tl Thallium;Pb Lead;Bi Bismuth;"
    "Po Polonium;At Astatine;Rn Radon;Fr Francium;Ra Radium;Ac Actinium;Th Thorium;"
    "Pa Protactinium;U Uranium;Np Neptunium;Pu Plutonium;Am Americium;Cm Curium;"
    "Bk Berkelium;Cf Californium;Es Einsteinium;Fm Fermium;Md Mendelevium;No Nobelium;"
    "Lr Lawrencium;Rf Rutherfordium;Db Dubnium;Sg Seaborgium;Bh Bohrium;Hs Hassium;"
    "Mt Meitnerium;Ds Darmstadtium;Rg Roentgenium;Cn Copernicium;Nh Nihonium;"
    "Fl Flerovium;Mc Moscovium;Lv Livermorium;Ts Tennessine;Og Oganesson"
)
ELEMENTS = dict(item.split() for item in _ELEMENT_DATA.split(";"))
assert len(ELEMENTS) == 118

#data types
DECL_TYPES = {"number", "mass", "mole", "vol", "volume", "conc", "concentration",
              "temp", "temperature", "element", "compound", "boolean"}

#programming statements and control flow
KEYWORDS = DECL_TYPES | {
    "sample", "show", "calc", "calculate", "set", "increase", "decrease", "scale",
    "when", "otherwise", "repeat", "until",
    "react", "yield", "bal", "balance", "convert", "to", "into", "by",
}

#built-in functions
BUILTINS = {"mass", "volume", "formula", "atoms", "molar_mass", "check",
            "roundup", "rounddown"}

NOISE_WORDS = {"goto"}
BOOLEANS = {"true", "false"}
PROPERTY_NAMES = {"formula", "mass", "volume", "mole", "concentration", "temperature"}
ALL_RESERVED = KEYWORDS | BUILTINS | NOISE_WORDS | BOOLEANS

#units of measurement
UNIT_INFO = {
    "g": ("Gram", "mass"), "kg": ("Kilogram", "mass"), "mg": ("Milligram", "mass"),
    "mL": ("Millilitre", "volume"), "L": ("Litre", "volume"),
    "mol": ("Mole", "amount of substance"),
    "mol/L": ("Molar concentration", "concentration"),
    "g/mol": ("Molar mass", "molar mass"),
    "K": ("Kelvin", "temperature"), "Cel": ("Degree Celsius", "temperature"), "Fah": ("Degree Fahrenheit", "temperature"),
    "kPa": ("Kilopascal", "pressure"),
}
UNIT_WORDS = {"g", "kg", "mg", "mL", "L", "mol", "K", "kPa", "Cel", "Fah"}
UNIT_SPELLINGS = ("g/mol", "mol/L", "kPa", "kg", "mg", "mL", "mol", "Cel", "Fah", "K", "L", "g")


def is_digit(c):
    return "0" <= c <= "9"


def is_letter(c):
    return ("a" <= c <= "z") or ("A" <= c <= "Z")


def is_word_char(c):
    return is_letter(c) or is_digit(c) or c == "_"


def match_unit(s, pos):
    for u in UNIT_SPELLINGS:
        end = pos + len(u)
        if s[pos:end] == u and not (end < len(s) and is_word_char(s[end])):
            return u
    return None


def scan_word(s, pos):
    j = pos + 1
    while j < len(s) and is_word_char(s[j]):
        j += 1
    return j


def scan_leading_dot_number(s, pos):
    j = pos + 1
    while j < len(s) and is_digit(s[j]):
        j += 1
    return j if (s[pos:pos + 1] == "." and j > pos + 1) else pos


def is_symbol_shape(text):
    if len(text) == 1:
        return "A" <= text <= "Z"
    return len(text) == 2 and "A" <= text[0] <= "Z" and "a" <= text[1] <= "z"


def is_two_uppercase(text):
    return len(text) == 2 and "A" <= text[0] <= "Z" and "A" <= text[1] <= "Z"


UNIT_ALIASES = {
    "g": "g", "gram": "g", "grams": "g", "gm": "g",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg",
    "mg": "mg", "milligram": "mg", "milligrams": "mg",
    "ml": "mL", "millilitre": "mL", "milliliter": "mL", "millilitres": "mL", "milliliters": "mL",
    "l": "L", "litre": "L", "liter": "L", "litres": "L", "liters": "L",
    "mol": "mol", "mole": "mol", "moles": "mol",
    "k": "K", "kelvin": "K",
    "kpa": "kPa",
    "cel": "Cel", "celsius": "Cel", "fah": "Fah", "fahrenheit": "Fah",
}
SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉"
STMT_KEYWORDS = DECL_TYPES | {"sample", "show", "calc", "calculate", "set", "increase", "decrease",
                              "scale", "when", "otherwise", "repeat", "until", "react", "bal",
                              "balance", "convert"}

WS = " \t\r\n\f\v"
BAD_OPS = {
    "+=": "compound assignment is not supported: use 'increase x by ...;'",
    "-=": "compound assignment is not supported: use 'decrease x by ...;'",
    "*=": "compound assignment is not supported: use 'scale x by ...;'",
    "/=": "compound assignment is not supported: write 'set x = x / ...;'",
    "%=": "compound assignment is not supported: write 'set x = x % ...;'",
    "^=": "compound assignment is not supported: write 'set x = x ^ ...;'",
    "**": "'**' is not an operator: use '^' for exponentiation",
    "<>": "'<>' is not an operator: use '!=' for not-equal",
    "=<": "'=<' is not an operator: use '<=' for less-than-or-equal",
    "=>": "'=>' is not an operator: use '>=' for greater-than-or-equal",
    "//": "'//' does not start a comment: line comments start with '#'",
    "/*": "'/*' does not start a comment: block comments are written #* ... *#",
    "*#": "stray '*#': no block comment is open (block comments are written #* ... *#)",
}
_DQ = 'write strings with straight double quotes ("...")'
QUOTE_HINTS = {
    "'": f"single quotes are not used in KemiLang: {_DQ}",
    "\u2018": f"curly single quote (pasted from a document?): {_DQ}",
    "\u2019": f"curly single quote (pasted from a document?): {_DQ}",
    "\u201c": f"curly double quote (pasted from a document?): {_DQ}",
    "\u201d": f"curly double quote (pasted from a document?): {_DQ}",
    "\u00a0": "non-breaking space U+00A0 (pasted from a web page or document?): replace it with a normal space",
    "°": "the degree sign is not used: write 'Cel' or 'Fah' (e.g. 25 Cel)",
}

MAX_IDENTIFIER = 30

TWO_CHAR = {"==": "EQ", "!=": "NEQ", "<=": "LE", ">=": "GE", "&&": "AND", "||": "OR"}
ONE_CHAR = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD", "^": "POW",
            "=": "ASSIGN", "<": "LT", ">": "GT", "!": "NOT",
            ";": "SEMICOL", "(": "LPAREN", ")": "RPAREN", "{": "LBRACE",
            "}": "RBRACE", "[": "LBRACK", "]": "RBRACK", ",": "COMMA"}

UNIT_TOKEN = {
    "g": "G_UNIT", "kg": "KG_UNIT", "mg": "MG_UNIT",
    "mL": "ML_UNIT", "L": "L_UNIT", "mol": "MOL_UNIT",
    "mol/L": "MOLPERL_UNIT", "g/mol": "GPERMOL_UNIT",
    "K": "K_UNIT", "Cel": "CEL_UNIT", "Fah": "FAH_UNIT", "kPa": "KPA_UNIT",
}

KEYWORD_TOKEN = {
    "number": "NUM_DECL", "mass": "MASS_DECL",
    "vol": "VOL_DECL", "volume": "VOL_DECL", "mole": "MOLE_DECL",
    "conc": "CONC_DECL", "concentration": "CONC_DECL",
    "temp": "TEMP_DECL", "temperature": "TEMP_DECL",
    "element": "ELEM_DECL", "compound": "COMP_DECL",
    "boolean": "BOOL_DECL", "sample": "SAMPLE_DECL",
    "show": "SHOW_IO",
    "calc": "CALC_STMT", "calculate": "CALC_STMT", "set": "SET_STMT",
    "increase": "INC_STMT", "decrease": "DEC_STMT", "scale": "SCALE_STMT",
    "when": "WHEN_COND", "otherwise": "OTHWS_COND",
    "repeat": "REP_LOOP", "until": "UNT_LOOP",
    "react": "REACT_CHEMOP", "yield": "YIELD_CHEMOP",
    "bal": "BAL_CHEMOP", "balance": "BAL_CHEMOP", "convert": "CONV_CHEMOP",
    "to": "TO_CONN", "into": "INTO_CONN", "by": "BY_CONN",
}

SHORT_FORMS = {"volume": "vol", "concentration": "conc", "temperature": "temp",
               "calculate": "calc", "balance": "bal"}

BUILTIN_TOKEN = {
    "mass": "MASS_FUNC", "volume": "VOL_FUNC", "formula": "FORML_FUNC",
    "atoms": "ATOMS_FUNC", "molar_mass": "MOLMASS_FUNC", "check": "CHECK_FUNC",
    "roundup": "RNDUP_FUNC", "rounddown": "RNDDOWN_FUNC",
}

PROPERTY_TOKEN = {
    "formula": "FORML_PROP", "mass": "MASS_PROP", "volume": "VOL_PROP",
    "mole": "MOLE_PROP", "concentration": "CONC_PROP", "temperature": "TEMP_PROP",
}

SYMBOL_TOKEN = {
    "ADD": "ADD_OP", "SUB": "SUB_OP", "MUL": "MUL_OP", "DIV": "DIV_OP",
    "MOD": "MOD_OP", "POW": "POW_OP", "ASSIGN": "ASSIGN_OP",
    "LT": "LT_RELOP", "GT": "GT_RELOP", "LE": "LE_RELOP", "GE": "GE_RELOP",
    "EQ": "EQ_RELOP", "NEQ": "NEQ_RELOP",
    "NOT": "NOT_LOGOP", "AND": "AND_LOGOP", "OR": "OR_LOGOP",
    "SEMICOL": "SEMICOL_DL", "LPAREN": "LPAREN_DL", "RPAREN": "RPAREN_DL",
    "LBRACE": "LBRACE_DL", "RBRACE": "RBRACE_DL", "LBRACK": "LBRACK_DL", "RBRACK": "RBRACK_DL", "COMMA": "COMMA_DL",
    "STRING": "STR_LIT", "ELEMENT": "ELEM_LIT", "FORMULA": "FORML_LIT",
    "COEFFICIENT": "COEFF_LIT", "IDENTIFIER": "ID",
    "LINE_COMMENT": "LINE_CMT", "BLOCK_COMMENT": "BLOCK_CMT",
}


def specific_type(group, lexeme):
    """Map an internal token group to its specific NAME_CATEGORY type."""
    if group == "KEYWORD":
        return KEYWORD_TOKEN[lexeme]
    if group == "BUILTIN":
        return BUILTIN_TOKEN[lexeme]
    if group == "PROPERTY":
        return PROPERTY_TOKEN[lexeme]
    if group == "UNIT":
        return UNIT_TOKEN[lexeme]
    if group == "BOOLEAN":
        return "BOOL_LIT"
    if group == "NUMBER":
        if "e" in lexeme or "E" in lexeme:
            return "SCI_LIT"
        return "FLOAT_LIT" if "." in lexeme else "INT_LIT"
    if group == "NOISE_WORD":
        return lexeme.upper() + "_NOISE"
    return SYMBOL_TOKEN.get(group, group)


#CHEMICAL FORMULA
class FormulaError(Exception):
    pass


def parse_formula(text):
    pos, n = 0, len(text)

    def count():
        nonlocal pos
        st = pos
        while pos < n and "0" <= text[pos] <= "9":
            pos += 1
        if st == pos:
            return 1
        if text[st] == "0":
            raise FormulaError(f"count '{text[st:pos]}' must be a positive integer without leading zero")
        return int(text[st:pos])

    def seq(depth):
        nonlocal pos
        atoms, items = {}, 0
        while pos < n:
            c = text[pos]
            if c == "(":
                pos += 1
                inner = seq(depth + 1)
                if pos >= n or text[pos] != ")":
                    raise FormulaError("unclosed '('")
                pos += 1
                k = count()
                for sym, v in inner.items():
                    atoms[sym] = atoms.get(sym, 0) + v * k
                items += 1
            elif c == ")":
                if depth == 0:
                    raise FormulaError("unmatched ')'")
                break
            elif "A" <= c <= "Z":
                has_lower = pos + 1 < n and "a" <= text[pos + 1] <= "z"
                two = text[pos:pos + 2]
                if has_lower and two in ELEMENTS:
                    sym = two
                elif not has_lower and c in ELEMENTS:
                    sym = c
                else:
                    bad = two if has_lower else c
                    raise FormulaError(f"unknown element symbol '{bad}' (symbols are case-sensitive)")
                pos += len(sym)
                atoms[sym] = atoms.get(sym, 0) + count()
                items += 1
            elif c in SUBSCRIPTS:
                raise FormulaError(f"unicode subscript '{c}': write subscripts as plain digits (e.g. H2O)")
            else:
                raise FormulaError(f"unexpected '{c}' (element symbols start with an uppercase letter)")
        if items == 0:
            raise FormulaError("empty group")
        return atoms

    atoms = seq(0)
    if pos != n:
        raise FormulaError("unmatched ')'")
    return atoms


def valid_formula(text):
    try:
        parse_formula(text)
        return True
    except FormulaError:
        return False


#TOKENS
class Token:
    def __init__(self, type_, lexeme, line, col, attrs=None, pos=0, end_line=0, end_col=0, group=None):
        self.type = type_                 # specific type, e.g. SEMICOL_DL, G_UNIT
        self.group = group or type_       # coarse internal category, e.g. SEMICOL, UNIT, KEYWORD
        self.lexeme = lexeme
        self.line = line
        self.col = col
        self.attrs = attrs if attrs is not None else {}
        self.pos = pos
        self.end_line = end_line
        self.end_col = end_col

    def to_dict(self):
        return {"type": self.type, "group": self.group, "lexeme": self.lexeme,
                "value": self.attrs.get("value", self.lexeme),
                "line": self.line, "col": self.col,
                "end_line": self.end_line, "end_col": self.end_col, "pos": self.pos,
                "attrs": self.attrs}


#LEXER
# NOTE: all state-tracking logic inside Lexer compares tok.group (the coarse category,
# e.g. "SEMICOL", "UNIT", "KEYWORD"). tok.type (e.g. "SEMICOL_DL", "G_UNIT") is only for
# output and tests. Mixing the two silently breaks the checks.
class Lexer:
    def __init__(self, source):
        if source.startswith("\ufeff"):
            source = source[1:]
        self.src = source
        self.i = 0
        self.tokens = []
        self.sig = []
        self.errors = []
        self.declared = set()
        self._line_starts = [0]
        for idx, ch in enumerate(source):
            if ch == "\n":
                self._line_starts.append(idx + 1)
        #context state
        self.ctx = None
        self.stmt_kind = None
        self.stmt_count = 0
        self.expect_decl = False
        self.decl_kind = None
        self.sample_pending = False
        self.in_sample = False
        self.sample_depth = 0
        self.depth = 0
        self.pending_prop = None

    def linecol(self, pos):
        lo, hi = 0, len(self._line_starts)
        while lo < hi:
            mid = (lo + hi) // 2
            if self._line_starts[mid] <= pos:
                lo = mid + 1
            else:
                hi = mid
        ln = lo - 1
        return ln + 1, pos - self._line_starts[ln] + 1

    def prev_allows_group(self):
        prev = self.sig[-1] if self.sig else None
        if prev is None:
            return False
        return (prev.group in ("ASSIGN", "ADD", "COEFFICIENT")
                or (prev.group == "KEYWORD" and prev.lexeme == "yield"))

    def peek_nonspace(self, pos):
        n = len(self.src)
        while pos < n and self.src[pos] in WS:
            pos += 1
        return self.src[pos] if pos < n else ""

    def peek_after_nonspace(self, pos):
        n = len(self.src)
        while pos < n and self.src[pos] in WS:
            pos += 1
        return self.src[pos:pos + 2]

    def parser_stream(self):
        return [t for t in self.tokens if not t.group.endswith("COMMENT") and t.group != "NOISE_WORD"]

    @staticmethod
    def generic_illegal(ch):
        return not (ch.isspace() or ch.isalnum() or ch in ONE_CHAR or ch in "\"#&|._" or ch in QUOTE_HINTS)

    def add(self, type_, lexeme, start, **attrs):
        line, col = self.linecol(start)
        end_line, end_col = self.linecol(start + len(lexeme))
        tok = Token(specific_type(type_, lexeme), lexeme, line, col, attrs, start,
                    end_line, end_col, group=type_)
        self.tokens.append(tok)
        if type_ in ("LINE_COMMENT", "BLOCK_COMMENT") or attrs.get("suffix"):
            return tok
        self.sig.append(tok)
        self._update_state(tok)
        return tok

    def error(self, start, end, msg):
        end = max(end, start + 1)
        tok = self.add("ERROR", self.src[start:end], start, message=msg)
        self.errors.append(tok)
        self.i = end

    def _update_state(self, tok):
        t = tok.group                      # coarse group, NOT tok.type
        if (t == "KEYWORD" and self.ctx and tok.lexeme in STMT_KEYWORDS
                and tok.lexeme != "yield"):
            self.stmt_kind, self.stmt_count = None, 0
            self.ctx, self.pending_prop = None, None
            tok.attrs["note"] = "previous statement is missing its ';' (chemical context reset)"
        is_decl_kw = t == "KEYWORD" and tok.lexeme in (DECL_TYPES | {"calc", "calculate", "react", "sample", "into"})
        self.expect_decl = is_decl_kw
        if is_decl_kw:
            self.decl_kind = tok.lexeme

        if t in ("SEMICOL", "LBRACE", "RBRACE"):
            self.stmt_kind, self.stmt_count = None, 0
            self.ctx, self.pending_prop = None, None
            if t == "LBRACE":
                self.depth += 1
                if self.sample_pending:
                    self.in_sample, self.sample_depth, self.sample_pending = True, self.depth, False
            elif t == "RBRACE":
                if self.in_sample and self.depth == self.sample_depth:
                    self.in_sample = False
                self.depth = max(0, self.depth - 1)
            return

        if self.stmt_count == 0 and t == "KEYWORD" and tok.lexeme in ("element", "compound", "react"):
            self.stmt_kind = tok.lexeme
        self.stmt_count += 1

        if t == "PROPERTY":
            self.pending_prop = tok.lexeme
        if t == "ASSIGN" and self.ctx is None:
            if self.stmt_kind in ("element", "compound"):
                self.ctx = "decl"
            elif self.stmt_kind == "react":
                self.ctx = "react"
            elif self.pending_prop == "formula":
                self.ctx = "decl"

    #MAIN LOOP
    def tokenize(self):
        s, n = self.src, len(self.src)
        while self.i < n:
            c = s[self.i]
            if c in WS:
                self.i += 1
            elif c == "#":
                self.lex_comment()
            elif c == '"':
                self.lex_string()
            elif is_digit(c):
                self.lex_number()
            elif is_letter(c):
                self.lex_word()
            elif c == "(" and self.ctx and self.prev_allows_group():
                self.lex_formula(self.i, strict=True)        # (NH4)2SO4
            else:
                self.lex_symbol()
        self.add("EOF", "", self.i)
        return self.tokens

    #COMMENTS & STRINGS
    def lex_comment(self):
        s, i = self.src, self.i
        if s[i + 1:i + 2] == "*":
            end = s.find("*#", i + 2)
            if end == -1:
                self.error(i, len(s), "unterminated block comment (missing '*#')")
                return
            self.add("BLOCK_COMMENT", s[i:end + 2], i)
            self.i = end + 2
        else:
            end = s.find("\n", i)
            end = len(s) if end == -1 else end
            self.add("LINE_COMMENT", s[i:end], i)
            self.i = end

    def lex_string(self):
        s, i = self.src, self.i
        j = i + 1
        while j < len(s) and s[j] not in '"\n':
            j += 1
        if j >= len(s) or s[j] != '"':
            self.error(i, j, "unterminated string literal (strings cannot span lines)" if j < len(s)
                       else "unterminated string literal (missing closing '\"')")
            return
        self.add("STRING", s[i:j + 1], i, value=s[i + 1:j])
        self.i = j + 1

    #NUMBERS / COEFFICIENTS
    def lex_number(self):
        s, i, n = self.src, self.i, len(self.src)
        j = i
        while j < n and "0" <= s[j] <= "9":
            j += 1
        malformed = False
        if j < n and s[j] == ".":
            if j + 1 < n and "0" <= s[j + 1] <= "9":
                j += 1
                while j < n and "0" <= s[j] <= "9":
                    j += 1
            else:
                j += 1
                malformed = True
        if not malformed and j + 1 < n and s[j] == "." and "0" <= s[j + 1] <= "9":
            k = j
            while k < n and ("0" <= s[k] <= "9" or s[k] == "."):
                k += 1
            self.error(i, k, f"malformed number '{s[i:k]}' (only one decimal point is allowed)")
            return
        text = s[i:j]
        nxt = s[j] if j < n else ""

        if malformed:
            self.error(i, j, f"malformed number '{text}' (digits required after the decimal point)")
            return

        #reaction coefficient
        if self.ctx == "react":
            if "." in text:
                self.error(i, j, f"reaction coefficient '{text}' must be a positive integer")
            elif int(text) == 0:
                self.error(i, j, "reaction coefficient must be a positive integer (0 is not allowed)")
            else:
                self.add("COEFFICIENT", text, i, value=int(text), attached=(nxt.isalpha() or nxt == "("))
                self.i = j
            return

        #scientific notation: 1e3, 1.5E-3, 6.02e+23
        scientific = False
        if nxt in ("e", "E"):
            k = j + 1
            if k < n and s[k] in "+-":
                k += 1
            d = k
            while k < n and is_digit(s[k]):
                k += 1
            if k > d:                          # at least one exponent digit
                j, scientific = k, True
                text = s[i:j]
                nxt = s[j] if j < n else ""
                if float(text) == float("inf"):
                    self.error(i, j, f"number '{text}' is out of range")
                    return

        #number glued to a unit or name
        if nxt.isalpha() or nxt == "_" or nxt == "°":
            k = j
            while k < n and (s[k].isalnum() or s[k] in "_°"):
                k += 1
            glued = s[i:k]
            suffix = s[j:k]
            unit = match_unit(suffix + " ", 0)
            unit_like = (unit is not None and len(unit) == len(suffix)) or suffix.lower() in UNIT_ALIASES
            if suffix.startswith("°"):
                msg = f"'{glued}': the degree sign is not used: write '{text} Cel' or '{text} Fah'"
            elif unit_like:
                msg = f"'{glued}': a number and its unit must be separated by whitespace (write '{text} {suffix}')"
            elif suffix[0].isupper() and valid_formula(suffix):
                msg = f"'{glued}': reaction coefficients like '{glued}' are only allowed inside a react statement"
            else:
                msg = f"'{glued}': a name cannot start with a digit (separate '{text}' from '{suffix}' or rename it)"
            self.error(i, k, msg)
            return

        if scientific:
            mant, exp = text.lower().split("e")
            self.add("NUMBER", text, i, value=float(text), mantissa=float(mant), exponent=int(exp))
        else:
            value = float(text) if "." in text else int(text)
            self.add("NUMBER", text, i, value=value)
        self.i = j

    #WORD
    def lex_word(self):
        s, i = self.src, self.i
        end = scan_word(s, i)
        word = s[i:end]
        prev = self.sig[-1] if self.sig else None
        after_number = prev is not None and prev.group == "NUMBER"
        after_to = prev is not None and prev.group == "KEYWORD" and prev.lexeme == "to"

        #legal identifier
        if self.expect_decl:
            kind = self.decl_kind
            if word in ALL_RESERVED:
                return self.error(i, end, f"'{word}' is a reserved word and cannot be used as an identifier")
            if word in UNIT_WORDS:
                return self.error(i, end, f"'{word}' is a reserved unit symbol and cannot be used as an identifier")
            if len(word) > MAX_IDENTIFIER:
                return self.error(i, end, f"identifier exceeds {MAX_IDENTIFIER} characters ({len(word)})")
            self.add("IDENTIFIER", word, i, declared_as=kind)
            self.declared.add(word)
            self.i = end
            if kind == "sample":
                self.sample_pending = True
            return

        #measurement unit
        if after_number or after_to:
            u = match_unit(s, i)
            if u:
                name, qty = UNIT_INFO[u]
                self.add("UNIT", u, i, name=name, quantity=qty)
                self.i = i + len(u)
                return

        #legal spelling of units
        if (after_number or after_to) and self.ctx != "react":
            fix = UNIT_ALIASES.get(word.lower())
            if fix and word not in self.declared and word not in UNIT_WORDS:
                return self.error(i, end, f"unknown unit '{word}': did you mean '{fix}'? "
                                          f"(units are case-sensitive: g kg mg mL L mol mol/L g/mol K Cel Fah kPa)")

        ctx = self.ctx

        #identifiers (declared names are identifiers everywhere except inside a react equation)
        if word in self.declared and ctx != "react":
            self.add("IDENTIFIER", word, i)
            self.i = end
            return

        #reserved words
        kind = self.classify_reserved(word, end)
        if kind:
            tok_type, attrs = kind
            short = SHORT_FORMS.get(word)
            if tok_type == "KEYWORD" and short:
                #temperature -> temp + erature (noise)
                self.add("KEYWORD", short, i, long_form=word)
                self.add("NOISE_WORD", word[len(short):], i + len(short), suffix=True)
            else:
                self.add(tok_type, word, i, **attrs)
            self.i = end
            return

        #units without a front
        if word in UNIT_WORDS and word != "K":
            if (len(self.sig) >= 2 and self.sig[-1].group == "DIV"
                    and self.sig[-2].group == "UNIT" and self.sig[-2].lexeme in ("mol", "g")):
                combo = {"mol": "mol/L", "g": "g/mol"}[self.sig[-2].lexeme]
                return self.error(i, end, f"'{word}' is a reserved unit symbol; composite units are "
                                          f"written without spaces (e.g. '{combo}')")
            return self.error(i, end, f"'{word}' is a reserved unit symbol: write it after a number "
                                      f"(e.g. 5 {word}) or after 'to'")

        #chemistry
        if ctx:
            if word[0].isupper():
                self.lex_formula(i, strict=True)
                return
            cands = [c for c in dict.fromkeys([word.capitalize(), word.upper()]) if valid_formula(c)]
            if cands:
                hints = " or ".join(f"'{c}' ({self.describe(c)})" for c in cands)
                return self.error(i, end, f"'{word}' is not a chemical symbol: symbols are case-sensitive. "
                                          f"Did you mean {hints}?")
            if ctx == "react":
                return self.error(i, end, f"expected a chemical formula in the reaction, found '{word}'")
        elif word[0].isupper():
            if self.lex_formula(i, strict=False):
                return

        #else
        if len(word) > MAX_IDENTIFIER:
            return self.error(i, end, f"identifier exceeds {MAX_IDENTIFIER} characters ({len(word)})")
        self.add("IDENTIFIER", word, i)
        self.i = end

    def classify_reserved(self, word, end):
        nxt2 = self.peek_after_nonspace(end)
        nxt = nxt2[:1]
        if word in BOOLEANS:
            return "BOOLEAN", {"value": word == "true"}
        if word in NOISE_WORDS:
            return "NOISE_WORD", {}
        if self.in_sample and word in PROPERTY_NAMES and nxt == "=" and nxt2 != "==":
            return "PROPERTY", {}
        if word in BUILTINS and nxt == "(":
            return "BUILTIN", {}
        if word in KEYWORDS:
            return "KEYWORD", {}
        if word in BUILTINS:
            return "BUILTIN", {"note": "built-in function name used without '(' "}
        return None

    #CHEMICAL FORMULAS
    def scan_formula_run(self, i):
        s, n, j, depth = self.src, len(self.src), i, 0
        while j < n:
            c = s[j]
            if ("a" <= c <= "z") or ("A" <= c <= "Z") or ("0" <= c <= "9") or c == "_" or c in SUBSCRIPTS:
                j += 1
            elif c == "(":
                depth += 1
                j += 1
            elif c == ")":
                if depth == 0:
                    break
                depth -= 1
                j += 1
            else:
                break
        return j

    @staticmethod
    def describe(text):
        if is_symbol_shape(text) and text in ELEMENTS:
            return f"element {ELEMENTS[text].lower()}"
        atoms = parse_formula(text)
        return "formula with " + ", ".join(f"{k}{v}" for k, v in atoms.items())

    def lex_formula(self, i, strict):
        j = self.scan_formula_run(i)
        text = self.src[i:j]
        try:
            atoms = parse_formula(text)
        except FormulaError as e:
            if strict:
                self.error(i, j, f"invalid chemical formula '{text}': {e}")
                return True
            return False

        single = is_symbol_shape(text)
        attrs = {}
        if single:
            attrs.update(symbol=text, name=ELEMENTS[text])
            tok_type = "ELEMENT"
        else:
            attrs.update(atoms=dict(atoms), total_atoms=sum(atoms.values()))
            tok_type = "FORMULA"

        #case-sensitivity
        alt = None
        if single and len(text) == 2 and valid_formula(text.upper()):
            alt = text.upper()
        elif not single and is_two_uppercase(text) and (text[0] + text[1].lower()) in ELEMENTS:
            alt = text[0] + text[1].lower()
        if alt:
            attrs["case_note"] = f"'{text}' = {self.describe(text)}; '{alt}' would be {self.describe(alt)}"

        if text == "K" and tok_type == "ELEMENT":
            attrs["note"] = "K is potassium here (Kelvin only directly after a number)"
        if self.stmt_kind == "element" and tok_type == "FORMULA":
            attrs["warning"] = "'element' declaration expects a single element symbol; use 'compound'"

        self.add(tok_type, text, i, **attrs)
        self.i = j
        return True

    #OPERATORS & DELIMITERS
    def lex_symbol(self):
        s, i, n = self.src, self.i, len(self.src)
        two = s[i:i + 2]
        c = s[i]
        if self.ctx == "react" and two in ("=>", "->"):
            self.error(i, i + 2, f"'{two}' is not a reaction arrow: use the keyword 'yield'")
        elif two in BAD_OPS:
            self.error(i, i + 2, BAD_OPS[two])
        elif two in TWO_CHAR:
            self.add(TWO_CHAR[two], two, i)
            self.i = i + 2
        elif c in ONE_CHAR:
            self.add(ONE_CHAR[c], c, i)
            self.i = i + 1
        elif c == "&":
            self.error(i, i + 1, "single '&' is not an operator (did you mean '&&'?)")
        elif c == "|":
            self.error(i, i + 1, "single '|' is not an operator (did you mean '||'?)")
        elif c == ".":
            dot_end = scan_leading_dot_number(s, i)
            if dot_end > i:
                bad = s[i:dot_end]
                self.error(i, dot_end, f"'{bad}': a number needs a digit before the decimal point "
                                       f"(write 0{bad})")
            else:
                self.error(i, i + 1, "stray '.'")
        elif c == "_":
            self.error(i, i + 1, "identifiers must start with a letter, not '_'")
        elif c in QUOTE_HINTS:
            self.error(i, i + 1, QUOTE_HINTS[c])
        elif c.isalpha():
            self.error(i, i + 1, f"non-ASCII letter {c!r}: names use only A-Z, a-z, 0-9 and '_'")
        else:
            j = i + 1
            while j < n and self.generic_illegal(s[j]):
                j += 1
            run = s[i:j]
            self.error(i, j, f"illegal character {run!r}" if len(run) == 1 else f"illegal characters {run!r}")


def tokenize(source):
    lx = Lexer(source)
    lx.tokenize()
    return lx


#OUTPUT
def fmt_attrs(tok):
    a = tok.attrs
    parts = []
    if tok.group == "FORMULA":
        parts.append("atoms: " + " ".join(f"{k}:{v}" for k, v in a["atoms"].items()))
    elif tok.group == "ELEMENT":
        parts.append(a["name"])
    elif tok.group == "UNIT":
        parts.append(f"{a['name']} [{a['quantity']}]")
    elif tok.group == "COEFFICIENT":
        parts.append(f"value={a['value']}")
    elif tok.group == "NUMBER":
        parts.append(f"value={a['value']}")
        if "exponent" in a:
            parts.append(f"mantissa={a['mantissa']} exponent={a['exponent']}")
    elif tok.group == "STRING":
        parts.append(f"value={a['value']!r}")
    elif tok.group == "ERROR":
        parts.append(a["message"])
    for k in ("long_form", "case_note", "note", "warning"):
        if k in a:
            parts.append(("! " if k == "warning" else "") + (f"long form '{a[k]}'" if k == "long_form" else a[k]))
    return " | ".join(parts)


def print_table(lexer, hide_noise=False):
    rows = [t for t in lexer.tokens if not (hide_noise and t.group == "NOISE_WORD")]
    print(f"{'LINE:COL':<9} {'TOKEN TYPE':<20} {'LEXEME':<22} ATTRIBUTES")
    print("-" * 106)
    for t in rows:
        lex = t.lexeme.replace("\n", "\\n")
        if len(lex) > 20:
            lex = lex[:17] + "..."
        print(f"{t.line}:{t.col:<7} {t.type:<20} {lex:<22} {fmt_attrs(t)}")
    print("-" * 106)
    counts = {}
    for t in lexer.tokens:
        if t.type != "EOF":
            counts[t.type] = counts.get(t.type, 0) + 1
    print("Summary: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    if lexer.errors:
        print(f"\n{len(lexer.errors)} lexical error(s):")
        for e in lexer.errors:
            print(f"  line {e.line}, col {e.col}: {e.attrs['message']}")
    else:
        print("\nNo lexical errors.")


#DEMO
DEMO_OK = '''# KemiLang demo
number trials = 3;
number avogadro = 6.02e23;
mass sample_mass = 36 g;
mass tiny = 1.5e-3 g;
conc solution = 0.5 mol/L;
temp t1 = 298.15 K;
temp t2 = 25 Cel;
temperature t3 = 77 Fah;

element cobalt = Co;
compound carbon_monoxide = CO;
compound water = H2O;
compound salt = NaCl;
compound lime = Ca(OH)2;
compound fertilizer = (NH4)2SO4;

sample water_sample {
    formula = H2O;
    mass = 9 g;
    volume = 9 mL;
}

#* block comment:
   validates and balances the reaction *#

react water_form = 2H2 + O2 yield 2H2O;
bal water_form into balanced_water;
convert 500 mL to L into liquid_volume;
calc ratio = 36 g / 18 g/mol;
calculate squared = 5 ^ 2;
show mass(water_sample);
show atoms(water);
show "Mass in grams";
mass total = 0 g;

repeat {
    increase total by 5 g;
} until (total >= 15 g);

when (total > 10 g && !(total == 0 g)) {
    show total;
}
otherwise {
    show check(water_form);
}
'''

DEMO_ERRORS = '''mass m = 36g;
compound a = h2o;
compound b = Xy2;
element c = K;
react r = 0H2 + O2 yield H2O;
react s = 2.5H2 + O2 yield H2O;
number g = 3;
compound d = Ca(OH;
temp t = 25Cel;
show a & b;
show 5.;
mass m2 = 36 G;
temp t2 = 25 cel;
temp t4 = 25 °C;
compound u = H₂O;
react w = H2 + O2 => H2O;
number big = 1e999;
compound v = H2O
show v;
#* never closed
'''


#SELF-TESTS
def _kinds(src, hide=("EOF",)):
    return [(t.type, t.lexeme) for t in tokenize(src).tokens if t.type not in hide]


def run_selftest():
    passed = 0

    def check(name, got, want):
        nonlocal passed
        assert got == want, f"FAIL {name}\n  got : {got}\n  want: {want}"
        passed += 1
        print(f"  ok  {name}")

    def err(src):
        return [e.attrs["message"] for e in tokenize(src).errors]

    #formulas and elements, case sensitivity
    check("H2O formula", _kinds("compound w = H2O;")[3], ("FORML_LIT", "H2O"))
    check("CO2 formula", _kinds("compound w = CO2;")[3], ("FORML_LIT", "CO2"))
    check("NaCl formula", _kinds("compound w = NaCl;")[3], ("FORML_LIT", "NaCl"))
    check("Co is an element", _kinds("element e = Co;")[3], ("ELEM_LIT", "Co"))
    check("CO is a formula", _kinds("compound e = CO;")[3], ("FORML_LIT", "CO"))
    lx = tokenize("compound e = CO;")
    check("CO atoms", lx.tokens[3].attrs["atoms"], {"C": 1, "O": 1})
    check("Co/CO case note present", "case_note" in tokenize("element e = Co;").tokens[3].attrs, True)
    check("Ca(OH)2 atoms", tokenize("compound x = Ca(OH)2;").tokens[3].attrs["atoms"], {"Ca": 1, "O": 2, "H": 2})
    check("Mg(NO3)2 atoms", tokenize("compound x = Mg(NO3)2;").tokens[3].attrs["atoms"], {"Mg": 1, "N": 2, "O": 6})

    #units
    check("g unit", _kinds("mass m = 36 g;")[3:5], [("INT_LIT", "36"), ("G_UNIT", "g")])
    check("kg/mg/mL/L/mol units",
          [t for t in _kinds("2 kg 3 mg 4 mL 5 L 6 mol") if t[0].endswith("_UNIT")],
          [("KG_UNIT", "kg"), ("MG_UNIT", "mg"), ("ML_UNIT", "mL"), ("L_UNIT", "L"), ("MOL_UNIT", "mol")])
    check("mol/L longest match", _kinds("0.5 mol/L")[1], ("MOLPERL_UNIT", "mol/L"))
    check("g/mol vs division", [t[0] for t in _kinds("36 g / 18 g/mol")],
          ["INT_LIT", "G_UNIT", "DIV_OP", "INT_LIT", "GPERMOL_UNIT"])
    check("K = Kelvin after number", _kinds("298.15 K")[1], ("K_UNIT", "K"))
    check("K = potassium in compound ctx", _kinds("element p = K;")[3], ("ELEM_LIT", "K"))
    check("unit after 'to'", _kinds("convert 500 mL to L into r;")[2:5],
          [("ML_UNIT", "mL"), ("TO_CONN", "to"), ("L_UNIT", "L")])

    #Cel / Fah
    check("Cel unit", _kinds("25 Cel")[1], ("CEL_UNIT", "Cel"))
    check("Fah unit", _kinds("77 Fah")[1], ("FAH_UNIT", "Fah"))
    check("Cel/Fah after 'to'", _kinds("convert 25 Cel to Fah into r;")[2:5],
          [("CEL_UNIT", "Cel"), ("TO_CONN", "to"), ("FAH_UNIT", "Fah")])
    check("Cel glued to number", "separated by whitespace" in err("temp t = 25Cel;")[0], True)
    check("wrong-case cel", "did you mean 'Cel'" in err("temp t = 25 cel;")[0], True)
    check("spelled-out fahrenheit", "did you mean 'Fah'" in err("temp t = 25 fahrenheit;")[0], True)
    check("degree sign hint", "Cel" in err("temp t = 25 °C;")[0], True)
    check("degree sign glued", "degree sign" in err("temp t = 25°C;")[0], True)
    check("Cel is reserved", len(err("number Cel = 3;")), 1)

    #reaction coefficients
    check("2H2 coefficient", _kinds("react w = 2H2 + O2 yield 2H2O;")[3:],
          [("COEFF_LIT", "2"), ("FORML_LIT", "H2"), ("ADD_OP", "+"), ("FORML_LIT", "O2"),
           ("YIELD_CHEMOP", "yield"), ("COEFF_LIT", "2"), ("FORML_LIT", "H2O"), ("SEMICOL_DL", ";")])
    check("spaced coefficient '2 H2'", _kinds("react w = 2 H2 yield H2O;")[3:5],
          [("COEFF_LIT", "2"), ("FORML_LIT", "H2")])
    check("coefficient with group", _kinds("react w = 2Ca(OH)2 yield CaO;")[3:5],
          [("COEFF_LIT", "2"), ("FORML_LIT", "Ca(OH)2")])

    #context: keywords / builtins / properties / identifiers
    check("mass( ) is builtin", _kinds("show mass(x);")[1], ("MASS_FUNC", "mass"))
    check("mass decl is keyword", _kinds("mass x = 1 g;")[0], ("MASS_DECL", "mass"))
    check("sample property", [t[0] for t in _kinds("sample s1 { formula = H2O; mass = 9 g; }")][3:5],
          ["FORML_PROP", "ASSIGN_OP"])
    check("declared name stays identifier",
          _kinds("element Co2x = Co; show Co2x;")[-2], ("ID", "Co2x"))
    check("declared var inside decl ctx",
          _kinds("element c = Co; compound x = c;")[-2], ("ID", "c"))
    check("undeclared formula in expression", _kinds("show atoms(H2O);")[3], ("FORML_LIT", "H2O"))
    check("Total is an identifier", _kinds("show Total;")[1], ("ID", "Total"))
    check("keywords are case-sensitive", _kinds("Mass")[0], ("ID", "Mass"))
    check("noise word", _kinds("goto 45;")[0], ("GOTO_NOISE", "goto"))

    #state is reset after ';' (statements after the first one must behave like the first)
    check("react ctx on a later statement",
          _kinds("number a = 1; react r = 2H2 yield H2O;")[8], ("COEFF_LIT", "2"))
    check("leading group on a later statement",
          _kinds("number a = 1; compound f = (NH4)2SO4;")[8], ("FORML_LIT", "(NH4)2SO4"))
    check("sample block on a later statement",
          [t[0] for t in _kinds("number a = 1; sample s { mass = 9 g; }")][8:10], ["MASS_PROP", "ASSIGN_OP"])
    check("react after a closed block",
          _kinds("sample s { mass = 9 g; } react r = 2H2 yield H2O;")[-5][0], "COEFF_LIT")

    #shortened keywords with noise suffixes
    check("temperature = temp + noise", _kinds("temperature t = 300 K;")[:3],
          [("TEMP_DECL", "temp"), ("ERATURE_NOISE", "erature"), ("ID", "t")])
    check("calculate = calc + noise", _kinds("calculate x = 1;")[:2],
          [("CALC_STMT", "calc"), ("ULATE_NOISE", "ulate")])
    check("balance = bal + noise", _kinds("balance r into b;")[:2],
          [("BAL_CHEMOP", "bal"), ("ANCE_NOISE", "ance")])
    check("concentration = conc + noise", _kinds("concentration c = 1 mol/L;")[:2],
          [("CONC_DECL", "conc"), ("ENTRATION_NOISE", "entration")])
    check("volume decl splits", _kinds("volume v = 1 L;")[:2], [("VOL_DECL", "vol"), ("UME_NOISE", "ume")])
    check("volume( stays a function", _kinds("show volume(x);")[1], ("VOL_FUNC", "volume"))
    check("volume property stays whole", _kinds("sample s { volume = 9 mL; }")[3], ("VOL_PROP", "volume"))
    check("noise suffix dropped by parser",
          [t.type for t in tokenize("temperature t = 1 K;").parser_stream()][:2], ["TEMP_DECL", "ID"])
    check("tempx is an identifier", _kinds("tempx;")[0], ("ID", "tempx"))

    #comments / operators
    check("line comment", _kinds("# hi\nshow x;")[0], ("LINE_CMT", "# hi"))
    check("block comment", _kinds("#* a\nb *#")[0][0], "BLOCK_CMT")
    check("operators", [t[0] for t in _kinds("<= >= == != && || ! ^ %")],
          ["LE_RELOP", "GE_RELOP", "EQ_RELOP", "NEQ_RELOP", "AND_LOGOP", "OR_LOGOP", "NOT_LOGOP", "POW_OP", "MOD_OP"])

    #errors
    check("36g needs separator", len(err("mass m = 36g;")), 1)
    check("unknown element Xy2", len(err("compound b = Xy2;")), 1)
    check("lowercase h2o -> case hint", "case-sensitive" in err("compound a = h2o;")[0], True)
    check("zero coefficient", len(err("react r = 0H2 yield H2;")), 1)
    check("decimal coefficient", len(err("react r = 2.5H2 yield H2;")), 1)
    check("unit as identifier", len(err("number g = 3;")), 1)
    check("keyword as identifier", len(err("number show = 3;")), 1)
    check("unclosed paren", len(err("compound d = Ca(OH;")), 1)
    check("single &", len(err("show a & b;")), 1)
    check("unterminated block comment", len(err("#* oops")), 1)
    check("unterminated string", len(err('show "abc;')), 1)
    check("identifier too long", len(err("number " + "a" * 31 + " = 1;")), 1)
    check("clean demo has no errors", len(tokenize(DEMO_OK).errors), 0)
    check("formula starting with a group", _kinds("compound f = (NH4)2SO4;")[3], ("FORML_LIT", "(NH4)2SO4"))
    check("(NH4)2SO4 atoms", tokenize("compound f = (NH4)2SO4;").tokens[3].attrs["atoms"],
          {"N": 2, "H": 8, "S": 1, "O": 4})
    check("coefficient + leading group", _kinds("react r = 2(NH4)2SO4 yield H2O;")[3:5],
          [("COEFF_LIT", "2"), ("FORML_LIT", "(NH4)2SO4")])
    check("grouping parens in expressions are untouched", [t[0] for t in _kinds("show (1 g + 2 g);")],
          ["SHOW_IO", "LPAREN_DL", "INT_LIT", "G_UNIT", "ADD_OP", "INT_LIT", "G_UNIT",
           "RPAREN_DL", "SEMICOL_DL"])
    check("wrong-case unit G", "did you mean 'g'" in err("mass m = 36 G;")[0], True)
    check("unit spelled out (gram)", "did you mean 'g'" in err("mass m = 36 gram;")[0], True)
    check("lowercase kelvin k", "did you mean 'K'" in err("temp t = 5 k;")[0], True)
    check("lowercase l after 'to'", "did you mean 'L'" in err("convert 5 mL to l into r;")[0], True)
    check("declared name after number is not a unit error", len(err("number liters = 3; calc y = 3 liters;")), 0)
    check("unicode subscript hint", "plain digits" in err("compound c = H₂O;")[0], True)
    check("unicode subscript is one token", len(err("compound c = H₂O;")), 1)
    check("=> in react", "yield" in err("react r = H2 + O2 => H2O;")[0], True)
    check("-> in react", "yield" in err("react r = H2 + O2 -> H2O;")[0], True)
    check("mol / L hint", "without spaces" in err("conc c = 0.5 mol / L;")[0], True)
    check("missing ';' in react does not leak",
          [t for t in _kinds("react r = H2 yield H2O\nmass m = 5 g;")][-6:],
          [("MASS_DECL", "mass"), ("ID", "m"), ("ASSIGN_OP", "="), ("INT_LIT", "5"), ("G_UNIT", "g"),
           ("SEMICOL_DL", ";")])
    check("missing ';' in decl does not leak", _kinds("compound a = H2O\nshow a;")[-3:],
          [("SHOW_IO", "show"), ("ID", "a"), ("SEMICOL_DL", ";")])
    check("react: Fe2O3 / Al formula and element mix",
          [t[0] for t in _kinds("react r = Fe2O3 + 2Al yield Al2O3 + 2Fe;")][3:],
          ["FORML_LIT", "ADD_OP", "COEFF_LIT", "ELEM_LIT", "YIELD_CHEMOP", "FORML_LIT", "ADD_OP",
           "COEFF_LIT", "ELEM_LIT", "SEMICOL_DL"])

    #identifiers, keywords, token fields
    check("30-char identifier ok", len(err("number " + "a" * 30 + " = 1;")), 0)
    check("identifier with digits and _", _kinds("number a_1b2 = 1;")[1], ("ID", "a_1b2"))
    check("identifiers are case-sensitive",
          [t for t in _kinds("number Abc = 1; show abc; show Abc;") if t[0] == "ID"],
          [("ID", "Abc"), ("ID", "abc"), ("ID", "Abc")])
    check("every keyword is its specific type",
          [k for k in sorted(KEYWORDS)
           if _kinds(k)[0] != (KEYWORD_TOKEN[SHORT_FORMS.get(k, k)], SHORT_FORMS.get(k, k))], [])
    check("every builtin before '(' is its *_FUNC",
          [b for b in sorted(BUILTINS) if _kinds(b + "(")[0] != (BUILTIN_TOKEN[b], b)], [])
    later = "experiment equation eqb pathway reactive inert volatile flask tank isolate expose buffer seal purge partition synth decomp burn swap dswap neutr precip".split()
    check("'under consideration' words are plain identifiers",
          [w for w in later if _kinds(w + ";")[0] != ("ID", w)], [])
    check("true/false", _kinds("true false"), [("BOOL_LIT", "true"), ("BOOL_LIT", "false")])

    #numbers: integer / float / scientific / exponent
    check("integer / float / scientific", [t[0] for t in _kinds("1 2.5 1e3")],
          ["INT_LIT", "FLOAT_LIT", "SCI_LIT"])
    check("integer value", tokenize("36").tokens[0].attrs["value"], 36)
    check("float value", tokenize("2.5").tokens[0].attrs["value"], 2.5)
    check("leading zeros allowed", _kinds("007")[0], ("INT_LIT", "007"))
    check("scientific signed exponent", _kinds("6.02E+23")[0], ("SCI_LIT", "6.02E+23"))
    check("negative exponent value", tokenize("1.5e-3").tokens[0].attrs["value"], 0.0015)
    check("exponent parts", (tokenize("2.5e4").tokens[0].attrs["mantissa"],
                             tokenize("2.5e4").tokens[0].attrs["exponent"]), (2.5, 4))
    check("scientific with unit", [t[0] for t in _kinds("mass m = 1.5e3 g;")][3:5], ["SCI_LIT", "G_UNIT"])
    check("scientific with composite unit", _kinds("6.02e23 mol/L")[1], ("MOLPERL_UNIT", "mol/L"))
    check("scientific has no errors", len(err("mass m = 1.5e-3 g;")), 0)
    check("exponent digits required", len(err("1e")), 1)
    check("sign without digits", len(err("1e+")), 1)
    check("unit glued to scientific", "separated by whitespace" in err("1e3g")[0], True)
    check("out of range", "out of range" in err("x = 1e999")[0], True)
    check(".5 gets a precise error", "digit before" in err(".5")[0], True)
    check(".5e3 still needs a leading digit", "digit before" in err(".5e3")[0], True)
    check("e in react stays a coefficient", _kinds("react r = 2H2 + O2 yield 2H2O;")[3][0], "COEFF_LIT")
    check("caret exponent is POW", [t[0] for t in _kinds("10^3")], ["INT_LIT", "POW_OP", "INT_LIT"])
    check("negative exponent via caret", [t[0] for t in _kinds("2^-1")],
          ["INT_LIT", "POW_OP", "SUB_OP", "INT_LIT"])
    check("1.2.3 is one error", len(err("1.2.3")), 1)
    check("3abc: name cannot start with a digit", "cannot start with a digit" in err("3abc")[0], True)
    check("2H2 outside react", "react statement" in err("calc x = 2H2;")[0], True)
    check("group keeps the coarse category",
          [(t.type, t.group) for t in tokenize("mass m = 5 g;").tokens[:5]],
          [("MASS_DECL", "KEYWORD"), ("ID", "IDENTIFIER"), ("ASSIGN_OP", "ASSIGN"),
           ("INT_LIT", "NUMBER"), ("G_UNIT", "UNIT")])

    #token positions
    tk = tokenize("number x = 3;\nshow x;").tokens
    check("token line/col", (tk[5].lexeme, tk[5].line, tk[5].col, tk[6].line, tk[6].col), ("show", 2, 1, 2, 6))
    check("token end position", (tk[1].lexeme, tk[1].col, tk[1].end_col), ("x", 8, 9))
    check("token value in to_dict", tk[3].to_dict()["value"], 3)
    check("CRLF line numbers", tokenize("number x = 3;\r\nshow x;").tokens[5].line, 2)
    check("BOM is skipped", (len(tokenize("\ufeffnumber x = 1;").errors),
                             tokenize("\ufeffnumber x = 1;").tokens[0].col), (0, 1))

    #operators, delimiters, comments, strings, whitespace
    check("every single-char operator/delimiter",
          [c for c, name in ONE_CHAR.items() if _kinds(c)[0] != (specific_type(name, c), c)], [])
    check("every two-char operator",
          [c for c, name in TWO_CHAR.items() if _kinds(c)[0] != (specific_type(name, c), c)], [])
    check("a - -b is SUB SUB", [t[0] for t in _kinds("a - -b")], ["ID", "SUB_OP", "SUB_OP", "ID"])
    check("line comment stops at newline", [t[0] for t in _kinds("# a\nshow x; # b")],
          ["LINE_CMT", "SHOW_IO", "ID", "SEMICOL_DL", "LINE_CMT"])
    check("#**# is a block comment", _kinds("#**#")[0], ("BLOCK_CMT", "#**#"))
    check("multi-line block comment", tokenize("#* a\nb *#\nshow x;").tokens[1].line, 3)
    check("'#' inside a string is not a comment", [t[0] for t in _kinds('show "a # b";')],
          ["SHOW_IO", "STR_LIT", "SEMICOL_DL"])
    check("empty string", _kinds('show "";')[1], ("STR_LIT", '""'))
    check("string keeps inner spaces", tokenize('show "a  b";').tokens[1].attrs["value"], "a  b")
    check("string cannot span lines", len(err('show "abc\nshow 1;')), 1)
    check("tabs, form feed, CR are blanks", len(_kinds("number\tx\f=\r1;")), 5)
    for bad in ["x += 1", "x -= 1", "x *= 2", "x /= 2", "x ** 2", "a <> b", "a =< b", "a => b",
                "a // b", "a /* b */", "x *# y"]:
        check(f"hint for {bad!r}", len(err(bad)), 1)
    check("single quotes hint", "double quotes" in err("'abc'")[0], True)
    check("curly quotes hint", "curly" in err("\u201chi\u201d")[0], True)
    check("non-breaking space hint", "non-breaking" in err("number\u00a0x = 1;")[0], True)
    check("illegal run is one error", len(err("@@@")), 1)
    check("two separate illegal runs", len(err("a @ b $")), 2)
    check("non-ASCII letter hint", "non-ASCII" in err("h\u00e9llo")[0], True)
    check("noise word dropped by parser_stream",
          [t.type for t in tokenize("goto 45; # c").parser_stream()], ["INT_LIT", "SEMICOL_DL", "EOF"])

    seed = 7

    def rand(limit):
        nonlocal seed
        seed = (seed * 1103515245 + 12345) % 2147483648
        return (seed >> 8) % limit

    alphabet = list("HOCNaKlgmLP()[]{}=+-*/%^<>!&|;,.#\"' \n\t°₂²0123456789_xyzTRUeE") + \
               ["mol/L", "g/mol", "react ", "yield ", "compound ", "element ", "to ", "#*", "*#", "kPa",
                "temperature ", "calculate ", "Cel", "Fah", "1e3", "volume"]
    for _ in range(3000):
        src = "".join(alphabet[rand(len(alphabet))] for _ in range(rand(41)))
        try:
            tokenize(src)
        except Exception as ex:
            raise AssertionError(f"lexer crashed on {src!r}: {ex!r}")
    passed += 1
    print("  ok  fuzz: 3000 random inputs, no crashes")

    print(f"\nAll {passed} self-tests passed.")


#MAIN
def main():
    ap = argparse.ArgumentParser(description="KemiLang lexical analyzer")
    ap.add_argument("file", nargs="?", help="source file ('-' for stdin)")
    ap.add_argument("--demo", action="store_true", help="tokenize a built-in valid program")
    ap.add_argument("--demo-errors", action="store_true", help="tokenize a program with lexical errors")
    ap.add_argument("--selftest", action="store_true", help="run built-in tests")
    ap.add_argument("--json", action="store_true", help="emit tokens as JSON")
    ap.add_argument("--hide-noise", action="store_true", help="drop noise words such as goto")
    args = ap.parse_args()

    if args.selftest:
        run_selftest()
        return
    if args.demo:
        src = DEMO_OK
    elif args.demo_errors:
        src = DEMO_ERRORS
    elif args.file == "-":
        src = sys.stdin.read()
    elif args.file:
        with open(args.file, encoding="utf-8") as f:
            src = f.read()
    else:
        ap.print_help()
        return

    lx = tokenize(src)
    if args.json:
        toks = [t.to_dict() for t in lx.tokens if not (args.hide_noise and t.group == "NOISE_WORD")]
        print(json.dumps(toks, indent=2, ensure_ascii=False))
    else:
        print_table(lx, args.hide_noise)
    sys.exit(1 if lx.errors else 0)


if __name__ == "__main__":
    main()
