"""Shared error type used by every phase of the compiler.

Each phase raises CompileError instead of printing, so the driver decides
how to show it. The phase name, position and hint are kept separate so the
message format stays the same across the whole pipeline.
"""


class CompileError(Exception):
    def __init__(self, phase, message, line=None, col=None, hint=None):
        super().__init__(message)
        self.phase = phase      # "lexical", "syntax", "semantic", "runtime", "tac"
        self.message = message
        self.line = line
        self.col = col
        self.hint = hint

    def format(self, source=None):
        if self.line is None:
            where = ""
        elif self.phase in ("runtime", "tac"):
            where = f" at TAC line {self.line}"     # position in the .tac file
        else:
            where = f" at line {self.line}, col {self.col}"
        out = [f"{self.phase} error{where}: {self.message}"]
        # Show the offending source line with a caret when we have the text.
        if source is not None and self.line is not None:
            lines = source.splitlines()
            if 1 <= self.line <= len(lines):
                text = lines[self.line - 1].replace("\t", " ")
                out.append(f"  {self.line:>3} | {text}")
                out.append("      | " + " " * max(self.col - 1, 0) + "^")
        if self.hint:
            out.append(f"  hint: {self.hint}")
        return "\n".join(out)

    def __str__(self):
        return self.format()
