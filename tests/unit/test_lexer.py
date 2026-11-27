"""Unit tests for the scanner."""

import unittest

from src.errors import CompileError
from src.lexer.lexer import tokenize


def kinds(src):
    return [t.kind for t in tokenize(src)]


class LexerTests(unittest.TestCase):
    def test_keywords_vs_identifiers(self):
        self.assertEqual(kinds("int intx while_ true"), ["int", "ID", "ID", "true", "EOF"])

    def test_longest_match_operators(self):
        self.assertEqual(kinds("<= < == = != ! && ||"),
                         ["<=", "<", "==", "=", "!=", "!", "&&", "||", "EOF"])

    def test_positions_and_comments(self):
        toks = tokenize("// note\n  x /* a\nb */ = 1;")
        self.assertEqual((toks[0].lexeme, toks[0].line, toks[0].col), ("x", 2, 3))
        self.assertEqual((toks[1].lexeme, toks[1].line, toks[1].col), ("=", 3, 6))

    def test_unterminated_comment(self):
        with self.assertRaises(CompileError) as ctx:
            tokenize("int x; /* never closed")
        self.assertEqual((ctx.exception.phase, ctx.exception.line, ctx.exception.col),
                         ("lexical", 1, 8))

    def test_number_followed_by_letter(self):
        with self.assertRaises(CompileError) as ctx:
            tokenize("int 9lives;")
        self.assertIn("malformed number", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
