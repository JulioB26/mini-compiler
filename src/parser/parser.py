"""Recursive-descent parser for Mini-Lang (originally written for the third
partial exam, adapted here to consume the scanner's Token list).

One method per non-terminal. Expression precedence is encoded by the chain
or_expr -> and_expr -> equality -> relational -> additive -> term -> unary
-> primary, so the grammar stays LL(1) with no backtracking.
"""

from src.errors import CompileError
from src.parser import ast

TYPES = {"int", "bool"}


class Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.i = 0

    # ---- token helpers ---------------------------------------------------

    @property
    def cur(self):
        return self.toks[self.i]

    def check(self, *kinds):
        return self.cur.kind in kinds

    def advance(self):
        tok = self.cur
        if tok.kind != "EOF":
            self.i += 1
        return tok

    def describe(self, tok):
        return "end of file" if tok.kind == "EOF" else f"'{tok.lexeme}'"

    def expect(self, kind, context, hint=None):
        if self.check(kind):
            return self.advance()
        if kind == ";" and self.i > 0:
            # A missing ';' is easier to spot if we point right after the
            # previous token instead of at the start of the next line.
            prev = self.toks[self.i - 1]
            raise CompileError("syntax", f"expected ';' {context}",
                               prev.line, prev.col + len(prev.lexeme),
                               hint or "every statement ends with ';'")
        raise CompileError("syntax",
                           f"expected '{kind}' {context}, found {self.describe(self.cur)}",
                           self.cur.line, self.cur.col, hint)

    # ---- statements ------------------------------------------------------

    def parse_program(self):
        stmts = []
        while not self.check("EOF"):
            stmts.append(self.statement())
        return ast.Program(1, 1, stmts)

    def statement(self):
        tok = self.cur
        if tok.kind in TYPES:
            return self.declaration()
        if tok.kind == "ID":
            return self.assignment()
        if tok.kind == "if":
            return self.if_stmt()
        if tok.kind == "while":
            return self.while_stmt()
        if tok.kind == "print":
            return self.print_stmt()
        if tok.kind == "{":
            return self.block()
        hint = None
        if tok.kind == "}":
            hint = "this '}' has no matching '{'"
        elif tok.kind == "else":
            hint = "'else' must follow the closing '}' of an if block"
        raise CompileError("syntax", f"unexpected {self.describe(tok)} at start of statement",
                           tok.line, tok.col, hint or "a statement starts with a type, a "
                           "variable name, 'if', 'while', 'print' or '{'")

    def declaration(self):
        # `int a, b;` is returned as a Block with is_scope=False, so the
        # names are declared in the enclosing scope, not a new one.
        type_tok = self.advance()
        decls = [self.declarator(type_tok)]
        while self.check(","):
            self.advance()
            decls.append(self.declarator(type_tok))
        self.expect(";", "after declaration")
        if len(decls) == 1:
            return decls[0]
        return ast.Block(type_tok.line, type_tok.col, decls, is_scope=False)

    def declarator(self, type_tok):
        name = self.expect("ID", f"after '{type_tok.lexeme}'",
                           "declarations look like 'int x;' or 'bool ok = true;'")
        init = None
        if self.check("="):
            self.advance()
            init = self.expression()
        return ast.VarDecl(name.line, name.col, var_type=type_tok.kind, name=name.lexeme, init=init)

    def assignment(self):
        name = self.advance()
        if not self.check("="):
            raise CompileError("syntax", f"expected '=' after '{name.lexeme}', found "
                               f"{self.describe(self.cur)}", self.cur.line, self.cur.col,
                               "assignments look like 'x = 1;'")
        self.advance()
        value = self.expression()
        self.expect(";", "after assignment")
        return ast.Assign(name.line, name.col, name=name.lexeme, value=value)

    def if_stmt(self):
        kw = self.advance()
        self.expect("(", "after 'if'", "conditions go in parentheses: if (x < y) { ... }")
        cond = self.expression()
        self.expect(")", "to close the if condition")
        then = self.block()
        orelse = None
        if self.check("else"):
            self.advance()
            orelse = self.if_stmt() if self.check("if") else self.block()
        return ast.If(kw.line, kw.col, cond=cond, then=then, orelse=orelse)

    def while_stmt(self):
        kw = self.advance()
        self.expect("(", "after 'while'", "conditions go in parentheses: while (i < n) { ... }")
        cond = self.expression()
        self.expect(")", "to close the while condition")
        body = self.block()
        return ast.While(kw.line, kw.col, cond=cond, body=body)

    def print_stmt(self):
        kw = self.advance()
        self.expect("(", "after 'print'")
        value = self.expression()
        self.expect(")", "to close print(...)")
        self.expect(";", "after print(...)")
        return ast.Print(kw.line, kw.col, value=value)

    def block(self):
        open_tok = self.expect("{", "to open a block",
                               "if/while bodies must be wrapped in braces { ... }")
        stmts = []
        while not self.check("}"):
            if self.check("EOF"):
                raise CompileError("syntax", "unclosed block: reached end of file",
                                   open_tok.line, open_tok.col,
                                   "add the missing '}' for the '{' shown here")
            stmts.append(self.statement())
        self.advance()
        return ast.Block(open_tok.line, open_tok.col, stmts)

    # ---- expressions (lowest to highest precedence) ----------------------

    def expression(self):
        return self.or_expr()

    def binary_level(self, ops, next_level):
        left = next_level()
        while self.check(*ops):
            op = self.advance()
            right = next_level()
            left = ast.Binary(op.line, op.col, op=op.kind, left=left, right=right)
        return left

    def or_expr(self):
        return self.binary_level(("||",), self.and_expr)

    def and_expr(self):
        return self.binary_level(("&&",), self.equality)

    def equality(self):
        return self.binary_level(("==", "!="), self.relational)

    def relational(self):
        return self.binary_level(("<", "<=", ">", ">="), self.additive)

    def additive(self):
        return self.binary_level(("+", "-"), self.term)

    def term(self):
        return self.binary_level(("*", "/"), self.unary)

    def unary(self):
        if self.check("!", "-"):
            op = self.advance()
            return ast.Unary(op.line, op.col, op=op.kind, operand=self.unary())
        return self.primary()

    def primary(self):
        tok = self.cur
        if tok.kind == "INT":
            self.advance()
            return ast.IntLit(tok.line, tok.col, value=int(tok.lexeme))
        if tok.kind in ("true", "false"):
            self.advance()
            return ast.BoolLit(tok.line, tok.col, value=(tok.kind == "true"))
        if tok.kind == "ID":
            self.advance()
            return ast.Var(tok.line, tok.col, name=tok.lexeme)
        if tok.kind == "(":
            self.advance()
            inner = self.expression()
            self.expect(")", "to close '('")
            return inner
        raise CompileError("syntax", f"expected an expression, found {self.describe(tok)}",
                           tok.line, tok.col,
                           "an expression is a number, true/false, a variable or (...)")


def parse(tokens):
    return Parser(tokens).parse_program()
