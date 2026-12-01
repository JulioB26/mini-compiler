"""Golden-file test runner.

For every tests/**/NAME.src:
  * NAME.tac  -> the generated TAC must match it exactly
  * NAME.out  -> the program's printed output must match it exactly
  * NAME.err  -> compiling or running must fail, and the first line of the
                 error message must match it exactly

Then the unit tests in tests/unit are run with unittest.

    python scripts/run_tests.py            # run everything
    python scripts/run_tests.py -v         # show diffs for failures
    python scripts/run_tests.py --write-tac  # create missing .tac files
"""

import argparse
import difflib
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.errors import CompileError          # noqa: E402
from src.pipeline import compile_source      # noqa: E402
from src.runtime.interpreter import run_tac  # noqa: E402


def read(path):
    return path.read_text(encoding="utf-8") if path.exists() else None


def check(src_path, write_tac=False):
    """Returns a list of problems (empty list = pass)."""
    problems = []
    tac_path, out_path, err_path = (src_path.with_suffix(s) for s in (".tac", ".out", ".err"))
    expected_tac, expected_out, expected_err = read(tac_path), read(out_path), read(err_path)

    out = io.StringIO()
    error = None
    tac = None
    try:
        tac = compile_source(src_path.read_text(encoding="utf-8"))
        if expected_tac is None and write_tac:
            tac_path.write_text(tac, encoding="utf-8")
            expected_tac = tac
        run_tac(tac, out=out)
    except CompileError as e:
        error = e.format().splitlines()[0]

    if expected_err is not None:
        if error is None:
            problems.append(("expected an error but the program ran", expected_err.strip(), ""))
        elif error != expected_err.strip():
            problems.append(("wrong error message", expected_err.strip(), error))
    elif error is not None:
        problems.append(("unexpected error", "", error))

    if expected_tac is not None and tac is not None and tac != expected_tac:
        problems.append(("TAC differs", expected_tac, tac))
    if expected_out is not None and out.getvalue() != expected_out:
        problems.append(("output differs", expected_out, out.getvalue()))
    if expected_tac is None and expected_out is None and expected_err is None:
        problems.append(("no expected files (.tac/.out/.err)", "", ""))
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--write-tac", action="store_true",
                    help="write NAME.tac for valid programs that do not have one yet")
    args = ap.parse_args(argv)

    sources = sorted((ROOT / "tests").rglob("*.src"), key=lambda p: p.name)
    failed = 0
    print(f"{'test':<34}{'kind':<10}result")
    for src in sources:
        problems = check(src, args.write_tac)
        kind = "error" if src.with_suffix(".err").exists() else "run"
        status = "PASS" if not problems else "FAIL"
        print(f"{src.parent.name + '/' + src.stem:<34}{kind:<10}{status}")
        for what, expected, got in problems:
            print(f"    {what}")
            if args.verbose and (expected or got):
                diff = difflib.unified_diff(expected.splitlines(), got.splitlines(),
                                            "expected", "got", lineterm="")
                for line in diff:
                    print("      " + line)
        failed += bool(problems)

    print(f"\ngolden tests: {len(sources) - failed}/{len(sources)} passed")

    print("\nunit tests:")
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests" / "unit"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=1, stream=sys.stdout).run(suite)

    ok = failed == 0 and result.wasSuccessful()
    print("\nALL TESTS PASSED" if ok else "\nSOME TESTS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
