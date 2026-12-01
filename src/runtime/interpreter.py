"""TAC interpreter.

Reads the textual TAC produced by the code generator (or written by hand),
resolves labels to instruction indices in a first pass, then executes the
instructions with a program counter and a flat dictionary of variables.
"""

import re
import sys

from src.errors import CompileError
from src.ir.tac import Instr

_OP = r"(<=|>=|==|!=|<|>|\+|-|\*|/)"
_ARG = r"(\S+)"
_PATTERNS = [
    ("label",  re.compile(r"^([A-Za-z_]\w*):$")),
    ("goto",   re.compile(r"^goto ([A-Za-z_]\w*)$")),
    ("ifrel",  re.compile(rf"^(if|ifFalse) {_ARG} {_OP} {_ARG} goto ([A-Za-z_]\w*)$")),
    ("if",     re.compile(rf"^(if|ifFalse) {_ARG} goto ([A-Za-z_]\w*)$")),
    ("print",  re.compile(rf"^print {_ARG}$")),
    ("binary", re.compile(rf"^{_ARG} := {_ARG} {_OP} {_ARG}$")),
    ("unary",  re.compile(rf"^{_ARG} := (-|!) {_ARG}$")),
    ("copy",   re.compile(rf"^{_ARG} := {_ARG}$")),
]

DEFAULT_MAX_STEPS = 1_000_000


def parse_tac(text):
    """Text -> list of Instr. Blank lines and '#' comments are ignored."""
    code = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        for kind, pattern in _PATTERNS:
            m = pattern.match(line)
            if m:
                break
        else:
            raise CompileError("tac", f"cannot parse instruction '{line}'", lineno, 1)
        g = m.groups()
        if kind == "label":
            ins = Instr("label", label=g[0])
        elif kind == "goto":
            ins = Instr("goto", label=g[0])
        elif kind == "ifrel":
            ins = Instr("if", a=g[1], op=g[2], b=g[3], label=g[4], negate=(g[0] == "ifFalse"))
        elif kind == "if":
            ins = Instr("if", a=g[1], label=g[2], negate=(g[0] == "ifFalse"))
        elif kind == "print":
            ins = Instr("print", a=g[0])
        elif kind == "binary":
            ins = Instr("binary", dst=g[0], a=g[1], op=g[2], b=g[3])
        elif kind == "unary":
            ins = Instr("unary", dst=g[0], op=g[1], a=g[2])
        else:
            ins = Instr("copy", dst=g[0], a=g[1])
        ins.lineno = lineno
        code.append(ins)
    return code


def _div(a, b):
    # Integer division truncates toward zero, as in C and Java.
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def _apply(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return _div(a, b)
    if op == "<":
        return a < b
    if op == "<=":
        return a <= b
    if op == ">":
        return a > b
    if op == ">=":
        return a >= b
    if op == "==":
        return a == b
    if op == "!=":
        return a != b
    raise ValueError(op)


def fmt(value):
    if isinstance(value, bool):          # check bool first: bool is an int subclass
        return "true" if value else "false"
    return str(value)


class Interpreter:
    def __init__(self, code, out=None, max_steps=DEFAULT_MAX_STEPS):
        self.code = code
        self.out = out if out is not None else sys.stdout
        self.max_steps = max_steps
        self.env = {}
        self.labels = {}
        for idx, ins in enumerate(code):
            if ins.kind == "label":
                if ins.label in self.labels:
                    self._fail(ins, f"label '{ins.label}' defined twice")
                self.labels[ins.label] = idx

    def _fail(self, ins, message, hint=None):
        raise CompileError("runtime", message, getattr(ins, "lineno", None), 1, hint)

    def value(self, ins, operand):
        if operand == "true":
            return True
        if operand == "false":
            return False
        if re.fullmatch(r"-?\d+", operand):
            return int(operand)
        if operand not in self.env:
            self._fail(ins, f"read of '{operand}' before it was assigned")
        return self.env[operand]

    def jump(self, ins):
        if ins.label not in self.labels:
            self._fail(ins, f"jump to undefined label '{ins.label}'")
        return self.labels[ins.label]

    def run(self):
        pc, steps = 0, 0
        while pc < len(self.code):
            steps += 1
            if steps > self.max_steps:
                self._fail(self.code[pc], f"step limit of {self.max_steps} exceeded",
                           "the program probably has an infinite loop; "
                           "raise the limit with --max-steps if it is intended")
            ins = self.code[pc]
            pc += 1
            k = ins.kind
            if k == "label":
                continue
            if k == "copy":
                self.env[ins.dst] = self.value(ins, ins.a)
            elif k == "binary":
                a, b = self.value(ins, ins.a), self.value(ins, ins.b)
                if ins.op == "/" and b == 0:
                    self._fail(ins, "division by zero",
                               "guard the division, e.g. if (b != 0) { ... }")
                self.env[ins.dst] = _apply(ins.op, a, b)
            elif k == "unary":
                a = self.value(ins, ins.a)
                self.env[ins.dst] = (not a) if ins.op == "!" else -a
            elif k == "goto":
                pc = self.jump(ins)
            elif k == "if":
                a = self.value(ins, ins.a)
                test = a if ins.op is None else _apply(ins.op, a, self.value(ins, ins.b))
                if bool(test) != ins.negate:
                    pc = self.jump(ins)
            elif k == "print":
                print(fmt(self.value(ins, ins.a)), file=self.out)
        return self.env


def run_tac(text, out=None, max_steps=DEFAULT_MAX_STEPS):
    return Interpreter(parse_tac(text), out, max_steps).run()
