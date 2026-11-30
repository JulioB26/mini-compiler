"""TAC generator.

Expressions in value position are flattened into temporaries. Conditions in
if/while use jumping code (Aho et al., sec. 6.6): `cond(e, t, f)` emits
jumps to label t when e is true and to f when it is false, where None means
"fall through to the next instruction". Short-circuit evaluation of && and
|| falls out of this scheme for free: the right operand is only reached when
the left one did not decide the result.
"""

from src.ir.tac import Instr, RELOPS
from src.parser import ast


class CodeGen:
    def __init__(self):
        self.code = []
        self.ntemp = 0
        self.nlabel = 0

    # ---- helpers ---------------------------------------------------------

    def temp(self):
        self.ntemp += 1
        return f"t{self.ntemp}"

    def new_label(self):
        self.nlabel += 1
        return f"L{self.nlabel}"

    def emit(self, **kw):
        self.code.append(Instr(**kw))

    def place(self, label):
        self.emit(kind="label", label=label)

    # ---- statements ------------------------------------------------------

    def stmt(self, node):
        if isinstance(node, ast.VarDecl):
            if node.init is None:
                # Variables start at 0 / false so a read is always defined.
                value = "0" if node.var_type == "int" else "false"
            else:
                value = self.expr(node.init)
            self.emit(kind="copy", dst=node.storage, a=value)

        elif isinstance(node, ast.Assign):
            self.emit(kind="copy", dst=node.storage, a=self.expr(node.value))

        elif isinstance(node, (ast.Block, ast.Program)):
            for s in node.stmts:
                self.stmt(s)

        elif isinstance(node, ast.Print):
            self.emit(kind="print", a=self.expr(node.value))

        elif isinstance(node, ast.If):
            if node.orelse is None:
                end = self.new_label()
                self.cond(node.cond, None, end)
                self.stmt(node.then)
                self.place(end)
            else:
                else_label, end = self.new_label(), self.new_label()
                self.cond(node.cond, None, else_label)
                self.stmt(node.then)
                self.emit(kind="goto", label=end)
                self.place(else_label)
                self.stmt(node.orelse)
                self.place(end)

        elif isinstance(node, ast.While):
            top, end = self.new_label(), self.new_label()
            self.place(top)
            self.cond(node.cond, None, end)
            self.stmt(node.body)
            self.emit(kind="goto", label=top)
            self.place(end)

        else:
            raise TypeError(f"unknown statement {node!r}")

    # ---- expressions in value position ----------------------------------

    def expr(self, node):
        """Emit code for `node` and return the operand holding its value."""
        if isinstance(node, ast.IntLit):
            return str(node.value)
        if isinstance(node, ast.BoolLit):
            return "true" if node.value else "false"
        if isinstance(node, ast.Var):
            return node.storage
        if isinstance(node, ast.Unary):
            a = self.expr(node.operand)
            t = self.temp()
            self.emit(kind="unary", dst=t, op=node.op, a=a)
            return t
        if isinstance(node, ast.Binary):
            if node.op in ("&&", "||"):
                # Materialize a short-circuit condition as true/false.
                t, false_label, end = self.temp(), self.new_label(), self.new_label()
                self.cond(node, None, false_label)
                self.emit(kind="copy", dst=t, a="true")
                self.emit(kind="goto", label=end)
                self.place(false_label)
                self.emit(kind="copy", dst=t, a="false")
                self.place(end)
                return t
            a = self.expr(node.left)
            b = self.expr(node.right)
            t = self.temp()
            self.emit(kind="binary", dst=t, a=a, op=node.op, b=b)
            return t
        raise TypeError(f"unknown expression {node!r}")

    # ---- expressions in condition position (jumping code) ---------------

    def cond(self, node, t, f):
        """Jump to t if node is true, to f if false; None = fall through.
        At least one of t, f is always a real label."""
        if isinstance(node, ast.BoolLit):
            target = t if node.value else f
            if target is not None:
                self.emit(kind="goto", label=target)
            return

        if isinstance(node, ast.Unary) and node.op == "!":
            self.cond(node.operand, f, t)        # swap the exits
            return

        if isinstance(node, ast.Binary) and node.op == "&&":
            # If the left side is false the whole thing is false: skip right.
            left_false = f if f is not None else self.new_label()
            self.cond(node.left, None, left_false)
            self.cond(node.right, t, f)
            if f is None:                        # false exit was "fall through"
                self.place(left_false)
            return

        if isinstance(node, ast.Binary) and node.op == "||":
            # If the left side is true the whole thing is true: skip right.
            left_true = t if t is not None else self.new_label()
            self.cond(node.left, left_true, None)
            self.cond(node.right, t, f)
            if t is None:
                self.place(left_true)
            return

        if isinstance(node, ast.Binary) and node.op in RELOPS:
            a, b = self.expr(node.left), self.expr(node.right)
            self._branch(a, node.op, b, t, f)    # if / ifFalse / if + goto
            return

        # Any other bool expression (a variable, a parenthesized value...).
        self._branch(self.expr(node), None, None, t, f)

    def _branch(self, a, op, b, t, f):
        if t is not None and f is not None:
            self.emit(kind="if", a=a, op=op, b=b, label=t)
            self.emit(kind="goto", label=f)
        elif t is not None:
            self.emit(kind="if", a=a, op=op, b=b, label=t)
        else:
            self.emit(kind="if", a=a, op=op, b=b, label=f, negate=True)


def generate(program):
    gen = CodeGen()
    gen.stmt(program)
    return gen.code
