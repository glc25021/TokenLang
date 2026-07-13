# TokenLang

A tiny programming language built around the token tables in `Tokens.txt`
and `NewTokens.txt`. Instead of mapping those codes to symbols behind the
scenes, **the codes are the language** — you write `ADD` instead of `+`,
`IF` instead of `if`, `OUT` instead of `print`, and so on.

**Assembly-style: every token is ALL CAPS.** Not just keywords — every
identifier, variable name, function name, class name, and method name
must be written in caps too. A stray lowercase letter outside a string
literal or a comment is a syntax error.

## Running it

```bash
python3 main.py path/to/script.tl   # run a file
python3 main.py                     # start a REPL
```

No dependencies beyond the Python standard library.

Or open `ide.html` in a browser for an in-browser IDE — no install, no
server. It has live syntax highlighting (powered by TokenLang's own
tokenizer), a resizable editor/console split, click-to-jump error
locations, and a collapsible language reference. Load a `.tl` file with
**Upload** or by dragging it onto the editor; **Save** downloads
whatever's in the editor. `Ctrl/Cmd+Enter` also runs the program. See
[Libraries](#libraries-lib-and-fro--lib) below for what the browser
engine does and doesn't support.

## The token table -> keywords

| Source | Code | Meaning in TokenLang |
|---|---|---|
| String | `STR` | string type decl / string cast |
| Integer | `INT` | int type decl / int cast |
| Number | `NUM` | float type decl / float cast |
| Addition | `ADD` | `+` |
| Subtract | `SUB` | `-` (binary and unary negate) |
| Multiply | `MUL` | `*` |
| Divide | `DIV` | `/` |
| Sine | `SIN` | `SIN(x)` builtin |
| Cosine | `COS` | `COS(x)` builtin |
| True | `TRU` | boolean literal |
| False | `FAL` | boolean literal |
| For | `FOR` | for-in loop |
| In | `IN` | used in `FOR X IN iterable` |
| Print | `OUT` | `OUT(expr, expr, ...)` |
| While | `WHI` | while loop |
| Break | `BRE` | break out of a loop |
| Continue | `CON` | skip to next iteration |
| Except | `EXC` | the catch/handler block of a `TRY` |
| Finally | `FIN` | finally block, always runs |
| Class | `CLA` | class definition |
| Function | `FUN` | function / method definition |
| If | `IF` | conditional |
| Not | `NOT` | boolean negation |
| Library | `LIB` | import a library: `LIB NAME` |
| Return | `RET` | return early from a function |
| From | `FRO` | pull specific members out of a library: `FRO NAME LIB A, B` |
| Log | `LOG` | `LOG(x)` natural log builtin |
| Else | `ELS` | else / else-if branch |
| Try | `TRY` | start of a try/except/finally statement |
| Radians | `RAD` | `RAD(x)` degrees-to-radians builtin |
| Table | `TAB` | array/dict-hybrid type declaration |
| And | `AND` | logical AND (short-circuit) |
| Or | `OR` | logical OR (short-circuit) |

Comparisons (`==`, `!=`, `<`, `>`, `<=`, `>=`), assignment (`=`), and
array/index brackets (`[` `]`) use plain symbols, since no token file
defined word-codes for them.

## Syntax by example

### Variables and math
```
INT X = 5
NUM PI_ISH = 3.14
STR NAME = "Ada"
OUT("X =", X, "NAME =", NAME)
OUT(X ADD 2 MUL 3)   # ADD/SUB bind looser than MUL/DIV, like + and *
```

### Booleans, NOT, AND, OR
`AND`/`OR` short-circuit and return the deciding value (like Python/JS),
rather than forcing a strict `TRU`/`FAL`. Precedence, loosest to
tightest: `OR` < `AND` < `NOT` < comparisons < `ADD`/`SUB` < `MUL`/`DIV`.
```
IF (NOT (X > 10)) {
    OUT("X is small")
}

IF (X > 0 AND Y == 0) {
    OUT("both conditions hold")
}

IF (X > 100 OR Y == 0) {
    OUT("at least one holds")
}

OUT(X AND Y)   # X if X is falsy, else Y
OUT(X OR Y)    # X if X is truthy, else Y
```

### If / else / else-if (`ELS`)
```
IF (X > 100) {
    OUT("big")
} ELS IF (X > 5) {
    OUT("medium")
} ELS {
    OUT("small")
}
```

### While, break, continue
```
INT I = 0
WHI (I < 10) {
    I = I ADD 1
    IF (I == 5) { CON }
    IF (I == 8) { BRE }
    OUT(I)
}
```

### For loops
```
FOR N IN RANGE(5) {
    OUT(N)
}

FOR CH IN "abc" {
    OUT(CH)
}
```

### Functions and explicit return (`RET`)
A function can `RET` early, or just let the value of its last executed
statement be the return value (Ruby/Rust-style implicit return) if `RET`
is never hit:
```
FUN SUM(A, B) {
    RET A ADD B
}

FUN FACTORIAL(N) {
    IF (N <= 1) {
        RET 1
    }
    RET N MUL FACTORIAL(N SUB 1)
}

# implicit return also still works:
FUN FIB(N) {
    IF (N < 2) { N } ELS { FIB(N SUB 1) ADD FIB(N SUB 2) }
}
```
A bare `RET` with no value returns `NONE`.

### Classes
```
CLA POINT {
    FUN INIT(X, Y) {
        SELF.X = X
        SELF.Y = Y
    }
    FUN DESCRIBE() {
        OUT("Point at (", SELF.X, ",", SELF.Y, ")")
    }
}

P = POINT(3, 4)
P.DESCRIBE()
```
The constructor method is named `INIT`. `SELF` refers to the current
instance inside a method, same idea as `this`/`self` elsewhere.

### Error handling (`TRY` / `EXC` / `FIN`)
`TRY` is the block that might fail; the optional `EXC` block is the
handler (the error message is bound to `ERROR` inside it); the optional
`FIN` block always runs, even if there's no `EXC` and the error re-raises
after `FIN` finishes:
```
TRY {
    INT BAD = 10 DIV 0
} EXC {
    OUT("caught:", ERROR)
} FIN {
    OUT("cleanup")
}
```

### Tables (`TAB`)
`TAB` is TokenLang's one collection type — an array/dict hybrid (Lua-table
style). Build one with the `TABLE()` builtin or an array literal, then
use dot-methods or `[ ]` indexing:
```
TAB NUMS = [10, 20, 30]        # array literal -- sugar for PUSH(10); PUSH(20); ...
OUT(NUMS[0])                    # sugar for NUMS.GET(0)
NUMS[1] = 99                    # sugar for NUMS.SET(1, 99)
FOR N IN NUMS {
    OUT(N)
}

TAB GRID = [[1, 2], [3, 4]]     # nested tables -- indexing chains
OUT(GRID[1][0])                 # 3

TAB PERSON = TABLE()
PERSON.SET("NAME", "Ada")
OUT(PERSON.GET("NAME"), PERSON.HAS("NAME"), PERSON.HAS("EMAIL"))
PERSON.DEL("NAME")
FOR K IN PERSON.KEYS() { OUT(K) }
```
Table methods: `SET(key, value)`, `GET(key)`, `HAS(key)`, `DEL(key)`,
`PUSH(value)` (auto-indexes), `KEYS()`, `VALUES()`, `LEN()`. `T[K]` /
`T[K] = V` are sugar for `GET`/`SET` and chain naturally for nested
tables. `FOR X IN T` iterates over values; the global `LEN(T)` builtin
also works on tables. Strings support read-only indexing too:
`"HELLO"[0]` is `"H"`.

### Libraries (`LIB` and `FRO ... LIB`)
`LIB NAME` binds `NAME` to a module namespace, accessed with dot syntax
just like an object's fields/methods. `FRO NAME LIB A, B` instead pulls
specific members out of a library directly into scope, unqualified —
handy when you only need a couple of functions:
```
LIB MATH
OUT(MATH.SQRT(16))

FRO MATH LIB SQRT, POW
OUT(SQRT(81), POW(2, 10))
```

Built-in libraries that ship with TokenLang:

**`MATH`** — `PI`, `E`, `SQRT`, `POW`, `FLOOR`, `CEIL`, `ABS`, `SIN`,
`COS`, `TAN`, `LOG(x, base=E)`, `MAX`, `MIN`

**`STRING`** — `UPPER`, `LOWER`, `TRIM`, `SPLIT(s, sep)`,
`JOIN(sep, items)`, `REPLACE`, `CONTAINS`, `STARTS_WITH`, `ENDS_WITH`,
`REPEAT`

**`JSON`** — `STRINGIFY(value, pretty=FAL)` and `PARSE(str)`. Tables
round-trip: a table whose keys are `0..N-1` becomes a JSON array,
anything else becomes a JSON object.
```
TAB DATA = TABLE()
DATA.SET("NAME", "Ada")
STR TEXT = JSON.STRINGIFY(DATA)
TAB BACK = JSON.PARSE(TEXT)
```

**`REQUESTS`** — `GET(url, headers=NONE)` and `POST(url, data="", headers=NONE)`,
both returning the response body as a string. Pass headers as a `TAB`.
Needs real network access from wherever the script runs.
```
LIB REQUESTS
STR BODY = REQUESTS.GET("https://example.com")
```

**`WEBSCRAPE`** — HTML helpers built on Python's stdlib `html.parser`
(not regex), so nesting and malformed markup are handled correctly:
`TEXT(html)` strips tags to plain text, `LINKS(html)` returns a `TAB` of
every `href`, `TAG(html, tagname)` returns a `TAB` with one entry per
matching element (including nested occurrences of the same tag, each
with its own correct text), `TITLE(html)` grabs the `<title>`.
```
LIB REQUESTS
LIB WEBSCRAPE
STR HTML = REQUESTS.GET("https://example.com")
OUT(WEBSCRAPE.TITLE(HTML))
```

If `NAME` isn't a built-in library, TokenLang looks for `NAME.tl` (or,
failing that, the lowercase `name.tl`) next to the script that's
importing it. Every top-level `FUN`, `CLA`, and variable in that file
becomes a member of the module:
```
# shapes_lib.tl
FUN CIRCLE_AREA(R) { RET 3.14159 MUL R MUL R }
CLA CIRCLE {
    FUN INIT(R) { SELF.R = R }
    FUN AREA() { RET CIRCLE_AREA(SELF.R) }
}
```
```
# main.tl
LIB SHAPES_LIB
OUT(SHAPES_LIB.CIRCLE_AREA(2))
C = SHAPES_LIB.CIRCLE(5)
OUT(C.AREA())
```
A library file is only executed once even if you `LIB` it from multiple
places — later imports reuse the cached module.

Library names can be dotted to reach nested folders: `LIB UTILS.MATHY`
looks for `utils/mathy.tl` next to the importing script and binds the
result to `MATHY` (the last segment). `FRO UTILS.MATHY LIB DOUBLE` works
the same way. The browser IDE has no filesystem, so this only works with
the real Python interpreter, same as custom file-based libraries.

### Casts and other builtins
`STR(x)`, `INT(x)`, `NUM(x)` cast; `SIN(x)`/`COS(x)` do trig (radians);
`LOG(x, base=E)` and `RAD(degrees)` are also always available (no `LIB`
needed); `RANGE(n)` / `RANGE(a, b)` / `RANGE(a, b, step)`, `LEN(x)`, and
`TABLE()` round out the global builtins.

## Project layout
```
lexer.py        tokenizer
ast_nodes.py    AST node classes
parser.py       recursive-descent parser
interpreter.py  tree-walking evaluator
main.py         CLI: run a file or start a REPL
examples/       sample .tl programs
ide.html        browser-based IDE (syntax highlighting, resizable panes,
                error-line jump, upload/save .tl files, run button)
```

## Language fixes
Real bugs and gaps were found and fixed in both engines (Python and the
browser IDE's JS port stay in sync):
- **`NOT` precedence.** `NOT X == Y` now means `NOT (X == Y)`, matching
  `not` in most languages, instead of silently parsing as `(NOT X) == Y`.
- **No `AND`/`OR`.** Added, with short-circuit evaluation and Python/JS-style
  value-returning semantics (`X AND Y` returns `X` if falsy, else `Y`).
- **No arrays or indexing.** Added array literals (`[1, 2, 3]`) and `[ ]`
  indexing/assignment on `TAB`, which chains naturally for nested tables
  (`GRID[1][0]`) — this also covers the old "no nested indexing shorthand"
  gap. Strings support read-only `[ ]` indexing too.
- **`LIB`/`FRO` couldn't reach nested folders.** Dotted paths now work:
  `LIB UTILS.MATHY` resolves to `utils/mathy.tl` and binds `MATHY`.
- **`WEBSCRAPE` was regex-based.** Rewritten on Python's stdlib
  `html.parser`, so nested/malformed tags are handled correctly instead
  of via best-effort pattern matching.
- **`RET` ambiguity.** Several concrete crash/misparse cases are fixed:
  `RET` right before a `STR`/`INT`/`NUM`/`TAB` declaration, and `RET`
  right before an assignment (`X = ...`), are both now correctly read as
  a bare `RET` followed by a new statement rather than crashing or
  swallowing the next line.
- **`ADD` with a string.** `"count: " ADD 5` now auto-stringifies instead
  of throwing a type error — matches how `OUT` already displays values.
- **Unary negation on a non-number** (e.g. `SUB "hi"`) now raises a clean
  error instead of crashing (Python) or silently returning `NaN` (JS).
- **`FOR X IN <non-iterable>`** now raises a clean error instead of an
  unhandled crash.
- **Dot access/assignment on a `TAB`** (`T.X` instead of `T.GET("X")`)
  now gives a helpful error pointing at the right method.

One known sharp edge remains, inherent to a language with no statement
terminators: a bare `RET` followed on the next line by something that
could *still* ambiguously continue as a return value (most commonly a
lone variable reference used as a standalone statement) is read as
`RET <that thing>`. Give `RET` an explicit value, or make it the last
statement in its block, to sidestep this.

## Known limitations
- `TAB` is TokenLang's only collection type — no separate dictionary
  literal syntax (use `TABLE()` + `SET`, or an array literal for
  list-style tables).
- `LIB`/`FRO` dotted paths and custom file-based libraries need a real
  filesystem, so they only work with the Python interpreter, not the
  browser IDE.
- `REQUESTS`/`WEBSCRAPE` need real outbound network access from wherever
  the script runs, and are Python-only (no CORS-free way to do this from
  a browser tab).
