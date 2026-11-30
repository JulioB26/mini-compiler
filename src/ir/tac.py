"""Three-address code instructions and their text form.

The .tac file is the contract between the code generator and the runtime,
so the text format is defined here in one place:

    x := a                    copy
    x := a op b               binary, op in + - * / < <= > >= == !=
    x := op a                 unary, op in - !
    goto L
    if a goto L               jump when a is true
    ifFalse a goto L          jump when a is false
    if a relop b goto L       conditional jump on a comparison
    ifFalse a relop b goto L
    L:                        label (on its own line)
    print a

Operands are variable names, temporaries (t1, t2, ...), integer literals,
or the literals true / false.
"""

from dataclasses import dataclass
from typing import Optional

BINARY_OPS = ("+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!=")
RELOPS = ("<", "<=", ">", ">=", "==", "!=")


@dataclass
class Instr:
    kind: str                  # copy | binary | unary | goto | if | label | print
    dst: Optional[str] = None
    a: Optional[str] = None
    op: Optional[str] = None
    b: Optional[str] = None
    label: Optional[str] = None
    negate: bool = False       # for `if`: True means ifFalse

    def __str__(self):
        k = self.kind
        if k == "copy":
            return f"{self.dst} := {self.a}"
        if k == "binary":
            return f"{self.dst} := {self.a} {self.op} {self.b}"
        if k == "unary":
            return f"{self.dst} := {self.op} {self.a}"
        if k == "goto":
            return f"goto {self.label}"
        if k == "if":
            word = "ifFalse" if self.negate else "if"
            test = self.a if self.op is None else f"{self.a} {self.op} {self.b}"
            return f"{word} {test} goto {self.label}"
        if k == "label":
            return f"{self.label}:"
        if k == "print":
            return f"print {self.a}"
        raise ValueError(f"unknown instruction kind {k}")


def to_text(instrs):
    """Labels are flush left, everything else is indented for readability."""
    lines = [str(i) if i.kind == "label" else "    " + str(i) for i in instrs]
    return "\n".join(lines) + "\n"
