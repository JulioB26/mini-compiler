# Mini-Lang Compiler

Final project for **Theory of Computation**: a complete compiler for Mini-Lang, a small
imperative language with `int` and `bool` variables, `if`/`else`, `while` and `print`.
Source files (`.src`) are translated to three-address code (`.tac`), which is then executed
by a TAC interpreter.

```
source.src -> lexer -> parser -> semantic analyzer -> TAC generator -> out.tac -> interpreter
```

The language itself is described in [docs/language-spec.md](docs/language-spec.md) and the
pipeline diagram is in [docs/design-diagram.svg](docs/design-diagram.svg).

## Requirements

- Python 3.10 or newer (developed and tested with Python 3.13.2 on Windows 11)
- No third-party packages. Everything uses the standard library.

There is nothing to build. All commands below are run from the repository root.

## Quick start

```
python scripts/compile.py tests/control/06_while_loops.src -o out.tac
python scripts/run.py out.tac
```

`run.py` also accepts a `.src` file directly and compiles it in memory first:

```
python scripts/run.py tests/integration/12_collatz_scopes.src
```

Run the whole test suite (18 golden tests + 13 unit tests):

```
python scripts/run_tests.py
```

### Command-line options

| Command | Option | Meaning |
|---|---|---|
| `compile.py FILE.src` | `-o OUT` | write the result to `OUT` instead of stdout |
| | `--emit tokens` | stop after the scanner and print the token stream |
| | `--emit ast` | stop after the parser and print the syntax tree |
| | `--emit symbols` | stop after semantic analysis and print the symbol table |
| | `--emit tac` | full compilation (default) |
| `run.py FILE` | `--max-steps N` | abort after N executed instructions (default 1,000,000) |
| | `--dump-vars` | print the final value of every variable (to stderr) |
| `run_tests.py` | `-v` | show a diff for every failing test |
| | `--write-tac` | create missing `.tac` expectations from the current compiler |

Both `compile.py` and `run.py` exit with status 0 on success and 1 on any error.

## Repository layout

```
src/
  errors.py            CompileError: phase, message, line/col, hint
  pipeline.py          compile_source(): runs all phases in order
  lexer/lexer.py       scanner (hand-written DFA) -> list of Token
  parser/ast.py        AST node classes + dump() for --emit ast
  parser/parser.py     recursive-descent parser -> Program
  semantics/symtab.py  scoped symbol table, storage names
  semantics/analyzer.py  declare-before-use and type checking
  ir/tac.py            TAC instruction class and its text format
  ir/codegen.py        AST -> TAC, jumping code for conditions
  runtime/interpreter.py TAC parser + interpreter
scripts/
  compile.py  run.py  run_tests.py
tests/
  basic/ control/ integration/ errors/   golden tests (.src + .tac/.out/.err)
  unit/test_lexer.py, test_codegen.py, test_interpreter.py   unit tests per phase
docs/
  language-spec.md  design-diagram.svg
report/
  LaTeX source of the technical report
```

## Module overview

| Module | Input | Output | Notes |
|---|---|---|---|
| Lexer | source text | `list[Token]` (kind, lexeme, line, col), ends with `EOF` | skips whitespace, `// ...` and `/* ... */` comments |
| Parser | token list | `Program` AST | LL(1) recursive descent, one method per non-terminal |
| Semantic analyzer | AST | same AST with `type` on expressions and `storage` on names | scoped symbol table, fails on the first error |
| TAC generator | checked AST | `list[Instr]`, written as text | temporaries `t1, t2, ...`, labels `L1, L2, ...` |
| Interpreter | TAC text | program output on stdout | labels resolved in a first pass, step limit against infinite loops |

The parser and semantic analyzer come from our third partial exam. For this project they
were connected to the new scanner's token format, and the analyzer now records a storage
name for each variable so the code generator can handle shadowed names.

## Instruction set

| Instruction | Effect |
|---|---|
| `x := a` | copy |
| `x := a op b` | `op` is one of `+ - * / < <= > >= == !=` |
| `x := op a` | `op` is `-` (negation) or `!` (logical not) |
| `goto L` | unconditional jump |
| `if a goto L` / `ifFalse a goto L` | jump if the bool `a` is true / false |
| `if a relop b goto L` / `ifFalse a relop b goto L` | jump on a comparison |
| `L:` | label (on its own line) |
| `print a` | print an int, or `true`/`false` for a bool |

Operands are variable names, temporaries, non-negative integer literals, or `true`/`false`.
A shadowing variable gets a storage name with a suffix (`x.1`), and a user variable named
like a temporary (`t1`) is stored as `t1.0`, so neither can collide. Lines starting with `#`
are comments, so TAC files can also be written by hand.

## Worked examples

### 1. Assignment

```
int a;
int x;
x = a + 3;
```

```
    a := 0
    x := 0
    t1 := a + 3
    x := t1
```

Declarations without an initializer emit an explicit `:= 0` (or `:= false`), so every
variable has a value before it is read.

### 2. Conditional

```
if (x < y) { z = 1; } else { z = 0; }
```

```
    ifFalse x < y goto L1
    z := 1
    goto L2
L1:
    z := 0
L2:
```

This is the same control flow as the example in the project handout, except that we jump
to the *else* part when the condition is false and let the *then* part fall through. That
way the blocks appear in the same order as in the source.

### 3. Short-circuit evaluation

```
int x = 0;
if (x != 0 && 10 / x > 1) { print(1); } else { print(0); }
```

```
    x := 0
    ifFalse x != 0 goto L1
    t1 := 10 / x
    ifFalse t1 > 1 goto L1
    print 1
    goto L2
L1:
    print 0
L2:
```

When `x != 0` is false the jump to `L1` skips the division, so the program prints `0`
instead of failing with a division by zero (test `control/08_short_circuit`).

## Error handling

Every phase raises the same `CompileError`, and the scripts print it as

```
semantic error at line 4, col 1: undeclared variable 'total'
    4 | total = count * 2;
      | ^
  hint: declare it before use, e.g. 'int total;'
```

| Phase | Examples of detected errors |
|---|---|
| lexical | unexpected character (`&`, `|`, `@`), malformed number (`9lives`), unterminated `/*` comment |
| syntax | missing `;`, `(`, `)` or `}`, unexpected token at the start of a statement, missing expression |
| semantic | undeclared variable, duplicate declaration in one scope, operand type mismatch, non-bool condition, assigning a value of the wrong type |
| runtime | division by zero, step limit exceeded, undefined label (hand-written TAC) |

Runtime errors give the line number in the `.tac` file. The compiler stops at the first
error in each run.

## Limitations

- One error per run. There is no error recovery in the parser or the analyzer.
- No `%` operator, no functions, no arrays, no strings, no input statement.
- Integers are unbounded (Python `int`), so there is no overflow behaviour to match C.
- No optimization: the TAC keeps redundant copies such as `t1 := a + 3` / `x := t1`, and an
  `else if` chain can leave several labels in a row.
- Runtime errors point to the TAC line, not to the original source line.

## Tests

| Folder | Programs | What they check |
|---|---|---|
| `tests/basic` | 4 | declarations, assignment, arithmetic, bool expressions |
| `tests/control` | 4 | if/else, while, nested loops, short-circuit |
| `tests/errors` | 8 | undeclared variable, type errors, duplicate declaration, non-bool condition, lexical, syntax and runtime errors |
| `tests/integration` | 2 | GCD + Fibonacci; Collatz + integer square root + nested scopes |
| `tests/unit` | 13 cases | scanner, code generator and interpreter in isolation |

Each valid program has an expected `.tac` and `.out`; each error program has an `.err` with
the exact first line of the expected message. See the technical report for the result
table.

## Team

| Member | Role |
|---|---|
| Julio Alberto Bonilla Romero | Front end and build: scanner, parser integration, scripts, Git |
| Emilio Mattar Rodríguez | Semantics and code generation: analyzer changes, TAC generator |
| Diego Becerra Regalado | Runtime, tests and documentation |

Repository: <https://github.com/JulioB26/mini-compiler> (release tag `v1.0`).
