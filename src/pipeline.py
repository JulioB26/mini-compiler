"""Front-to-back compilation: source text -> TAC text.

Each phase only sees the output of the previous one:
    str --lexer--> [Token] --parser--> Program --analyzer--> Program (typed)
        --codegen--> [Instr] --to_text--> str
"""

from src.ir.codegen import generate
from src.ir.tac import to_text
from src.lexer.lexer import tokenize
from src.parser.parser import parse
from src.semantics.analyzer import analyze


def compile_source(source):
    tokens = tokenize(source)
    program = parse(tokens)
    analyze(program)
    return to_text(generate(program))
