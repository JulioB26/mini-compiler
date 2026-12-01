# Mini-Lang Language Specification

Version 1.0. This document defines the tokens, grammar, typing rules and runtime meaning of
Mini-Lang as implemented by the compiler in this repository.

## 1. Program structure

A program is a sequence of statements in a single `.src` file, encoded as UTF-8 (only
ASCII characters are meaningful). There is no `main` function; statements run from top to
bottom. Example:

```
int n = 5;
int fact = 1;
while (n > 1) {
    fact = fact * n;
    n = n - 1;
}
print(fact);     // 120
```

## 2. Lexical structure

The scanner reads the input left to right and always takes the longest possible token
(maximal munch). Whitespace (space, tab, CR, LF) separates tokens and is otherwise ignored.

| Class | Definition |
|---|---|
| Keywords | `int bool if else while print true false` |
| Identifiers | `[a-zA-Z_][a-zA-Z0-9_]*`, excluding keywords. Case-sensitive. |
| Integer literals | `[0-9]+` (decimal, no sign; `-5` is unary minus applied to `5`) |
| Operators | `+ - * / < <= > >= == != = && \|\| !` |
| Delimiters | `; , ( ) { }` |
| Line comment | `//` up to the end of the line |
| Block comment | `/*` up to the first `*/`; does not nest |

A digit sequence immediately followed by a letter or `_` (for example `9lives`) is a lexical
error, as is any character outside the classes above. A single `&` or `|` gets a hint
suggesting `&&` or `||`. An unterminated block comment is reported at the position of its
opening `/*`.

## 3. Grammar

The grammar below is written in EBNF and is LL(1). `{ X }` means zero or more repetitions,
`[ X ]` means optional. Terminals are in quotes; `ID` and `INT` are token classes.

```
program     = { statement } EOF ;
statement   = declaration | assignment | if_stmt | while_stmt | print_stmt | block ;

declaration = type declarator { "," declarator } ";" ;
declarator  = ID [ "=" expression ] ;
type        = "int" | "bool" ;
assignment  = ID "=" expression ";" ;
if_stmt     = "if" "(" expression ")" block [ "else" ( if_stmt | block ) ] ;
while_stmt  = "while" "(" expression ")" block ;
print_stmt  = "print" "(" expression ")" ";" ;
block       = "{" { statement } "}" ;

expression  = or_expr ;
or_expr     = and_expr   { "||" and_expr } ;
and_expr    = equality   { "&&" equality } ;
equality    = relational { ( "==" | "!=" ) relational } ;
relational  = additive   { ( "<" | "<=" | ">" | ">=" ) additive } ;
additive    = term       { ( "+" | "-" ) term } ;
term        = unary      { ( "*" | "/" ) unary } ;
unary       = ( "!" | "-" ) unary | primary ;
primary     = INT | "true" | "false" | ID | "(" expression ")" ;
```

Precedence, from lowest to highest: `||`, `&&`, `== !=`, `< <= > >=`, `+ -`, `* /`, unary
`! -`. All binary operators are left-associative, so `a - b - c` means `(a - b) - c`.
Comparison chains such as `a < b < c` parse as `(a < b) < c` and are then rejected by the
type checker.

The bodies of `if`, `else` and `while` must be blocks in braces. This removes the dangling
`else` ambiguity: an `else` always belongs to the `if` whose closing brace it follows.
`else if` is allowed and is treated as an `else` whose body is another `if`.

## 4. Scopes and declarations

- Every block `{ ... }` opens a new scope. The top level is the global scope.
- A name must be declared before it is used. Use means any read in an expression or any
  assignment.
- A name may not be declared twice in the same scope. It may be redeclared in an inner
  scope, which hides the outer declaration until the inner block ends. The inner
  declaration may even have a different type.
- In `int x = e;` the expression `e` is checked before `x` is declared, so an `x` inside `e`
  refers to an outer `x`.
- `int a, b = 2;` declares both names in the current scope.
- A declaration without an initializer sets the variable to `0` (`int`) or `false`
  (`bool`). A declaration inside a loop body runs again on every iteration and resets the
  variable each time.

## 5. Type system

There are two types, `int` and `bool`, with no implicit conversion between them. The
analyzer gives every expression exactly one type with these rules:

| Expression | Operand types | Result |
|---|---|---|
| integer literal | — | `int` |
| `true`, `false` | — | `bool` |
| variable `x` | — | declared type of `x` |
| `e1 + e2`, `e1 - e2`, `e1 * e2`, `e1 / e2` | `int`, `int` | `int` |
| `e1 < e2`, `<=`, `>`, `>=` | `int`, `int` | `bool` |
| `e1 == e2`, `e1 != e2` | `T`, `T` where `T` is `int` or `bool` | `bool` |
| `e1 && e2`, `e1 \|\| e2` | `bool`, `bool` | `bool` |
| `-e` | `int` | `int` |
| `!e` | `bool` | `bool` |

Statement rules:

- `T x = e;` and `x = e;` require the type of `e` to be exactly the type of `x`.
- The condition of `if` and `while` must have type `bool`. `while (n)` with `int n` is an
  error; write `while (n != 0)`.
- `print(e)` accepts both types.

Any violation is a semantic error reported at the position of the offending expression
(for a binary expression, the position of its operator).

## 6. Semantics

Mini-Lang is evaluated with the usual imperative meaning. The points that are easy to get
wrong are fixed here.

- Arithmetic is on mathematical integers (no overflow in this implementation).
- Integer division truncates toward zero: `7 / 2 == 3`, `-7 / 2 == -3`. Dividing by zero is
  a runtime error that stops the program.
- `&&` and `||` short-circuit: the right operand is evaluated only if the left operand does
  not already determine the result. `x != 0 && 10 / x > 1` never divides by zero.
- Operands of the other binary operators are evaluated left to right.
- `print(e)` writes the value of `e` followed by a newline: an `int` in decimal, a `bool` as
  `true` or `false`.
- `while (c) { body }` evaluates `c` before every iteration and stops when it is `false`.

## 7. Compilation target

The compiler emits three-address code (TAC) in text form; see the instruction table in the
README. Each source construct maps to TAC as follows:

| Source | TAC pattern |
|---|---|
| `T x;` | `x := 0` or `x := false` |
| `x = e;` | code for `e` into temporaries, then `x := t` |
| `if (c) { A } else { B }` | `cond(c, fall, Lelse)`; A; `goto Lend`; `Lelse:` B; `Lend:` |
| `while (c) { A }` | `Ltop:` `cond(c, fall, Lend)`; A; `goto Ltop`; `Lend:` |
| `c1 && c2` (as condition) | jump to the false exit as soon as `c1` is false |
| `c1 \|\| c2` (as condition) | jump to the true exit as soon as `c1` is true |
| `!c` (as condition) | same code as `c` with the true and false exits swapped |
| `c1 && c2` (as value) | the condition code above, writing `true`/`false` into a temporary |

`cond(c, t, f)` stands for the jumping code that transfers control to `t` when `c` is true
and to `f` when it is false, where "fall" means continuing with the next instruction.

## 8. Errors

Errors are reported as `PHASE error at line L, col C: MESSAGE`, followed by the source line
with a caret under column C and, when there is one, a `hint:` line. The phases are
`lexical`, `syntax`, `semantic` and `runtime` (runtime errors give the line in the `.tac`
file instead of a source position). Compilation stops at the first error.

## 9. Not part of the language

Functions, arrays, strings, floating point, input, the `%` operator, `for` loops,
`break`/`continue`, and compound assignment (`+=`). Section 7 of the technical report
sketches how a `for` loop could be added.
