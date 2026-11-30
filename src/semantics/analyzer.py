"""Semantic analyzer (third partial exam version, extended to record storage
names for the code generator).

Walks the AST once, top to bottom. It checks declare-before-use, duplicate
declarations in the same scope, and the typing rules below, and annotates
every expression with its type. It stops at the first error (fail fast).

Typing rules
    +  -  *  /          int x int   -> int
    <  <= >  >=         int x int   -> bool
    == !=               T x T       -> bool   (T is int or bool)
    && ||               bool x bool -> bool
    unary -             int         -> int
    !                   bool        -> bool
    if / while          condition must be bool
    x = e, T x = e      type(e) must equal the declared type of x
"""

from src.errors import CompileError
from src.parser import ast
from src.semantics.symtab import SymbolTable

ARITH = {"+", "-", "*", "/"}
RELATIONAL = {"<", "<=", ">", ">="}
EQUALITY = {"==", "!="}
LOGICAL = {"&&", "||"}


def _error(node, message, hint=None):
    raise CompileError("semantic", message, node.line, node.col, hint)


class Analyzer:
    def __init__(self):
        self.table = SymbolTable()

    # ---- statements ------------------------------------------------------

    def program(self, prog):
        for stmt in prog.stmts:
            self.stmt(stmt)
        return self.table

    def stmt(self, node):
        if isinstance(node, ast.VarDecl):
            if node.init is not None:
                # The initializer is checked before the name is declared, so
                # `int x = x;` refers to an outer x (or fails as undeclared).
                t = self.expr(node.init)
                if t != node.var_type:
                    _error(node.init, f"cannot initialize {node.var_type} variable "
                           f"'{node.name}' with {_a(t)} value", _conversion_hint(node.var_type, t))
            prev = self.table.lookup_current(node.name)
            if prev is not None:
                _error(node, f"'{node.name}' is already declared in this scope "
                       f"(first declared at line {prev.line})",
                       "rename one of them or drop the second declaration")
            node.storage = self.table.declare(node.name, node.var_type, node.line, node.col).storage

        elif isinstance(node, ast.Assign):
            sym = self._resolve(node, node.name)
            t = self.expr(node.value)
            if t != sym.type:
                _error(node.value, f"cannot assign {_a(t)} value to {sym.type} variable "
                       f"'{node.name}'", _conversion_hint(sym.type, t))
            node.storage = sym.storage

        elif isinstance(node, ast.Block):
            if node.is_scope:
                self.table.push()
            for s in node.stmts:
                self.stmt(s)
            if node.is_scope:
                self.table.pop()

        elif isinstance(node, ast.If):
            self._condition(node.cond, "if")
            self.stmt(node.then)
            if node.orelse is not None:
                self.stmt(node.orelse)

        elif isinstance(node, ast.While):
            self._condition(node.cond, "while")
            self.stmt(node.body)

        elif isinstance(node, ast.Print):
            self.expr(node.value)

        else:
            raise TypeError(f"unknown statement {node!r}")

    def _condition(self, cond, keyword):
        t = self.expr(cond)
        if t != "bool":
            _error(cond, f"{keyword} condition must be bool, got {t}",
                   "compare explicitly, e.g. 'x != 0'")

    def _resolve(self, node, name):
        sym = self.table.lookup(name)
        if sym is None:
            _error(node, f"undeclared variable '{name}'",
                   f"declare it before use, e.g. 'int {name};'")
        return sym

    # ---- expressions -----------------------------------------------------

    def expr(self, node):
        node.type = self._expr_type(node)
        return node.type

    def _expr_type(self, node):
        if isinstance(node, ast.IntLit):
            return "int"
        if isinstance(node, ast.BoolLit):
            return "bool"
        if isinstance(node, ast.Var):
            sym = self._resolve(node, node.name)
            node.storage = sym.storage
            return sym.type
        if isinstance(node, ast.Unary):
            t = self.expr(node.operand)
            want = "int" if node.op == "-" else "bool"
            if t != want:
                _error(node, f"operator '{node.op}' expects {_a(want)} operand, got {t}")
            return want
        if isinstance(node, ast.Binary):
            lt = self.expr(node.left)
            rt = self.expr(node.right)
            op = node.op
            if op in ARITH or op in RELATIONAL:
                if lt != "int" or rt != "int":
                    _error(node, f"operator '{op}' expects int operands, got {lt} and {rt}",
                           "arithmetic and ordering only work on int values")
                return "int" if op in ARITH else "bool"
            if op in EQUALITY:
                if lt != rt:
                    _error(node, f"operator '{op}' compares values of the same type, "
                           f"got {lt} and {rt}")
                return "bool"
            if op in LOGICAL:
                if lt != "bool" or rt != "bool":
                    _error(node, f"operator '{op}' expects bool operands, got {lt} and {rt}",
                           "turn an int into a condition with a comparison, e.g. 'x > 0'")
                return "bool"
        raise TypeError(f"unknown expression {node!r}")


def _a(type_name):
    return "an int" if type_name == "int" else "a bool"


def _conversion_hint(expected, got):
    if expected == "bool" and got == "int":
        return "there are no implicit conversions; use a comparison such as 'x != 0'"
    if expected == "int" and got == "bool":
        return "there are no implicit conversions; bool values cannot be stored in int variables"
    return None


def analyze(program):
    """Check `program` in place. Returns the SymbolTable on success."""
    return Analyzer().program(program)
