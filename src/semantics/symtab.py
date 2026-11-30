"""Scoped symbol table.

A stack of dictionaries, one per block. Each entry maps a source name to a
Symbol holding its type and a unique storage name. Storage names are what the
TAC uses, so a shadowing variable in an inner block (`x` declared twice)
gets a different slot (`x.1`) and never clobbers the outer one.
"""

import re
from dataclasses import dataclass


@dataclass
class Symbol:
    name: str
    type: str        # "int" | "bool"
    storage: str     # name used in the generated TAC
    line: int
    col: int


class SymbolTable:
    def __init__(self):
        self.scopes = [{}]
        self.uses = {}          # source name -> how many times it was declared
        self.all_symbols = []   # every symbol ever declared, for --emit symbols

    def push(self):
        self.scopes.append({})

    def pop(self):
        self.scopes.pop()

    def lookup_current(self, name):
        return self.scopes[-1].get(name)

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def declare(self, name, type_, line, col):
        n = self.uses.get(name, 0)
        self.uses[name] = n + 1
        # '.' cannot appear in a Mini-Lang identifier, so `x.1` never collides
        # with a user variable. Names shaped like temporaries (t1, t2, ...)
        # always get a suffix so they cannot clash with codegen temps.
        if n == 0 and not re.fullmatch(r"t\d+", name):
            storage = name
        else:
            storage = f"{name}.{n}"
        sym = Symbol(name, type_, storage, line, col)
        self.scopes[-1][name] = sym
        self.all_symbols.append(sym)
        return sym
