"""Unit tests for the TAC interpreter, mostly on hand-written TAC."""

import io
import unittest

from src.errors import CompileError
from src.pipeline import compile_source
from src.runtime.interpreter import run_tac


def run(src):
    out = io.StringIO()
    run_tac(compile_source(src), out=out)
    return out.getvalue().split()


class InterpreterTests(unittest.TestCase):
    def test_hand_written_tac(self):
        out = io.StringIO()
        run_tac("# countdown\n i := 3\nL1:\n ifFalse i > 0 goto L2\n print i\n"
                " i := i - 1\n goto L1\nL2:\n", out=out)
        self.assertEqual(out.getvalue().split(), ["3", "2", "1"])

    def test_division_truncates_toward_zero(self):
        self.assertEqual(run("print(7 / -2); print(-7 / -2);"), ["-3", "3"])

    def test_step_limit(self):
        with self.assertRaises(CompileError) as ctx:
            run_tac(compile_source("while (true) { }"), max_steps=1000)
        self.assertIn("step limit", ctx.exception.message)

    def test_undefined_label(self):
        with self.assertRaises(CompileError) as ctx:
            run_tac("goto L9\n")
        self.assertIn("undefined label", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
