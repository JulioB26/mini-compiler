"""Unit tests for the TAC generator (compiled through the whole front end)."""

import unittest

from src.pipeline import compile_source


class CodegenTests(unittest.TestCase):
    def test_handout_assignment_example(self):
        tac = compile_source("int a; int x; x = a + 3;")
        self.assertEqual(tac.split("\n")[2:4], ["    t1 := a + 3", "    x := t1"])

    def test_and_skips_right_operand(self):
        # The jump for the left operand must come before any code for the right.
        tac = compile_source("int x; if (x != 0 && 10 / x > 1) { print(1); }").splitlines()
        jump = next(i for i, l in enumerate(tac) if "x != 0" in l)
        div = next(i for i, l in enumerate(tac) if "10 / x" in l)
        self.assertLess(jump, div)
        self.assertTrue(tac[jump].strip().startswith("ifFalse"))

    def test_temp_named_variable_does_not_clash(self):
        tac = compile_source("int t1 = 5; int y = t1 + 1;")
        self.assertIn("t1.0 := 5", tac)
        self.assertIn("t1 := t1.0 + 1", tac)

    def test_constant_conditions(self):
        self.assertEqual(compile_source("while (false) { print(1); }").split(),
                         ["L1:", "goto", "L2", "print", "1", "goto", "L1", "L2:"])


if __name__ == "__main__":
    unittest.main()
