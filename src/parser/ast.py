"""AST node definitions.

Every node keeps the line/column of the token that starts it so later phases
can report errors at the right place. The semantic analyzer fills in the
`type` field of expressions and the `storage` field of names.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Node:
    line: int
    col: int


# ---- expressions -------------------------------------------------------

@dataclass
class Expr(Node):
    type: Optional[str] = field(default=None, init=False)   # "int" | "bool"


@dataclass
class IntLit(Expr):
    value: int = 0


@dataclass
class BoolLit(Expr):
    value: bool = False


@dataclass
class Var(Expr):
    name: str = ""
    storage: Optional[str] = field(default=None, init=False)


@dataclass
class Unary(Expr):
    op: str = ""            # "-" or "!"
    operand: Expr = None


@dataclass
class Binary(Expr):
    op: str = ""
    left: Expr = None
    right: Expr = None


# ---- statements --------------------------------------------------------

@dataclass
class VarDecl(Node):
    var_type: str = ""      # "int" | "bool"
    name: str = ""
    init: Optional[Expr] = None
    storage: Optional[str] = field(default=None, init=False)


@dataclass
class Assign(Node):
    name: str = ""
    value: Expr = None
    storage: Optional[str] = field(default=None, init=False)


@dataclass
class Block(Node):
    stmts: List[Node] = field(default_factory=list)
    is_scope: bool = True    # False for the group produced by `int a, b;`


@dataclass
class If(Node):
    cond: Expr = None
    then: Block = None
    orelse: Optional[Node] = None    # Block, nested If (else if), or None


@dataclass
class While(Node):
    cond: Expr = None
    body: Block = None


@dataclass
class Print(Node):
    value: Expr = None


@dataclass
class Program(Node):
    stmts: List[Node] = field(default_factory=list)


def dump(node, indent=0):
    """Readable indented AST, used by `compile.py --emit ast`."""
    pad = "  " * indent
    if isinstance(node, list):
        return "\n".join(dump(n, indent) for n in node)
    name = type(node).__name__
    if isinstance(node, IntLit):
        return f"{pad}IntLit {node.value}"
    if isinstance(node, BoolLit):
        return f"{pad}BoolLit {'true' if node.value else 'false'}"
    if isinstance(node, Var):
        return f"{pad}Var {node.name}" + (f" : {node.type}" if node.type else "")
    if isinstance(node, Unary):
        return f"{pad}Unary {node.op}\n" + dump(node.operand, indent + 1)
    if isinstance(node, Binary):
        return (f"{pad}Binary {node.op}" + (f" : {node.type}" if node.type else "") + "\n"
                + dump(node.left, indent + 1) + "\n" + dump(node.right, indent + 1))
    if isinstance(node, VarDecl):
        head = f"{pad}VarDecl {node.var_type} {node.name}"
        return head + ("\n" + dump(node.init, indent + 1) if node.init else "")
    if isinstance(node, Assign):
        return f"{pad}Assign {node.name}\n" + dump(node.value, indent + 1)
    if isinstance(node, Print):
        return f"{pad}Print\n" + dump(node.value, indent + 1)
    if isinstance(node, (Block, Program)):
        body = dump(node.stmts, indent + 1)
        return f"{pad}{name}" + ("\n" + body if node.stmts else "")
    if isinstance(node, While):
        return f"{pad}While\n" + dump(node.cond, indent + 1) + "\n" + dump(node.body, indent + 1)
    if isinstance(node, If):
        out = f"{pad}If\n" + dump(node.cond, indent + 1) + "\n" + dump(node.then, indent + 1)
        if node.orelse is not None:
            out += f"\n{pad}Else\n" + dump(node.orelse, indent + 1)
        return out
    return f"{pad}{name}"
