"""Execute a TAC file with the interpreter.

    python scripts/run.py out.tac
    python scripts/run.py program.src        # compiles in memory first

Exit code 1 on a compile or runtime error.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.errors import CompileError                              # noqa: E402
from src.pipeline import compile_source                          # noqa: E402
from src.runtime.interpreter import DEFAULT_MAX_STEPS, run_tac   # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mini-Lang TAC interpreter")
    ap.add_argument("file", help=".tac file (or a .src file, compiled first)")
    ap.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS,
                    help=f"abort after this many instructions (default {DEFAULT_MAX_STEPS})")
    ap.add_argument("--dump-vars", action="store_true",
                    help="print the final value of every variable after running")
    args = ap.parse_args(argv)

    try:
        text = Path(args.file).read_text(encoding="utf-8")
    except OSError as e:
        print(f"error: cannot read {args.file}: {e.strerror}", file=sys.stderr)
        return 1

    source = None
    try:
        if args.file.endswith(".src"):
            source = text
            text = compile_source(source)
        env = run_tac(text, max_steps=args.max_steps)
    except CompileError as e:
        sys.stdout.flush()   # keep program output before the error message
        print(e.format(source if e.phase not in ("runtime", "tac") else None), file=sys.stderr)
        return 1

    if args.dump_vars:
        from src.runtime.interpreter import fmt
        for name in sorted(env):
            if not (name[0] == "t" and name[1:].isdigit()):
                print(f"{name} = {fmt(env[name])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
