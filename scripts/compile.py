"""Compile a Mini-Lang source file to three-address code.

    python scripts/compile.py input.src -o out.tac
    python scripts/compile.py input.src --emit tokens|ast|symbols|tac

Without -o the result is written to stdout. Exit code 1 on any error.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.errors import CompileError                      # noqa: E402
from src.ir.codegen import generate                      # noqa: E402
from src.ir.tac import to_text                           # noqa: E402
from src.lexer.lexer import tokenize                     # noqa: E402
from src.parser import ast                               # noqa: E402
from src.parser.parser import parse                      # noqa: E402
from src.semantics.analyzer import analyze               # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mini-Lang compiler (source -> TAC)")
    ap.add_argument("source", help=".src file to compile")
    ap.add_argument("-o", "--output", help="write the result here instead of stdout")
    ap.add_argument("--emit", choices=["tokens", "ast", "symbols", "tac"], default="tac",
                    help="stop after a phase and print its output (default: tac)")
    args = ap.parse_args(argv)

    try:
        source = Path(args.source).read_text(encoding="utf-8")
    except OSError as e:
        print(f"error: cannot read {args.source}: {e.strerror}", file=sys.stderr)
        return 1

    try:
        tokens = tokenize(source)
        if args.emit == "tokens":
            result = "\n".join(f"{t.line}:{t.col}\t{t.kind}\t{t.lexeme}" for t in tokens) + "\n"
        else:
            program = parse(tokens)
            if args.emit == "ast":
                result = ast.dump(program) + "\n"
            else:
                table = analyze(program)
                if args.emit == "symbols":
                    result = "".join(f"{s.name}\t{s.type}\t{s.storage}\tline {s.line}\n"
                                     for s in table.all_symbols)
                else:
                    result = to_text(generate(program))
    except CompileError as e:
        print(e.format(source), file=sys.stderr)
        return 1

    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
