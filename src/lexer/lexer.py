"""Scanner for Mini-Lang.

Turns source text into a list of Token objects. The scanner is a hand-written
DFA: one loop over the characters, longest match for two-character operators,
and maximal munch for identifiers and integers.
"""

from dataclasses import dataclass

from src.errors import CompileError

KEYWORDS = {"int", "bool", "if", "else", "while", "print", "true", "false"}

# Two-character operators are tried before single characters (longest match).
TWO_CHAR_OPS = {"<=", ">=", "==", "!=", "&&", "||"}
ONE_CHAR_OPS = set("+-*/<>=!;,(){}")


@dataclass(frozen=True)
class Token:
    kind: str     # "ID", "INT", "EOF", or the keyword/operator itself
    lexeme: str
    line: int
    col: int

    def __repr__(self):
        return f"{self.kind}({self.lexeme!r}) @{self.line}:{self.col}"


class Lexer:
    def __init__(self, source):
        self.src = source
        self.pos = 0
        self.line = 1
        self.col = 1

    def error(self, message, line, col, hint=None):
        raise CompileError("lexical", message, line, col, hint)

    def peek(self, offset=0):
        i = self.pos + offset
        return self.src[i] if i < len(self.src) else ""

    def advance(self):
        ch = self.src[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def skip_whitespace_and_comments(self):
        while self.pos < len(self.src):
            ch = self.peek()
            if ch in " \t\r\n":
                self.advance()
            elif ch == "/" and self.peek(1) == "/":
                while self.pos < len(self.src) and self.peek() != "\n":
                    self.advance()
            elif ch == "/" and self.peek(1) == "*":
                line, col = self.line, self.col
                self.advance()
                self.advance()
                while not (self.peek() == "*" and self.peek(1) == "/"):
                    if self.pos >= len(self.src):
                        self.error("unterminated block comment", line, col,
                                   "close the comment with '*/'")
                    self.advance()
                self.advance()
                self.advance()
            else:
                return

    def tokens(self):
        result = []
        while True:
            self.skip_whitespace_and_comments()
            if self.pos >= len(self.src):
                result.append(Token("EOF", "", self.line, self.col))
                return result
            line, col = self.line, self.col
            ch = self.peek()

            if ch.isalpha() or ch == "_":
                start = self.pos
                while self.peek().isalnum() or self.peek() == "_":
                    self.advance()
                word = self.src[start:self.pos]
                result.append(Token(word if word in KEYWORDS else "ID", word, line, col))

            elif ch.isdigit():
                start = self.pos
                while self.peek().isdigit():
                    self.advance()
                if self.peek().isalpha() or self.peek() == "_":
                    self.error(f"malformed number '{self.src[start:self.pos]}{self.peek()}...'",
                               line, col, "identifiers cannot start with a digit")
                result.append(Token("INT", self.src[start:self.pos], line, col))

            elif ch + self.peek(1) in TWO_CHAR_OPS:
                op = self.advance() + self.advance()
                result.append(Token(op, op, line, col))

            elif ch in ONE_CHAR_OPS:
                self.advance()
                result.append(Token(ch, ch, line, col))

            else:
                hint = None
                if ch == "&":
                    hint = "logical AND is written '&&'"
                elif ch == "|":
                    hint = "logical OR is written '||'"
                self.error(f"unexpected character '{ch}'", line, col, hint)


def tokenize(source):
    return Lexer(source).tokens()
