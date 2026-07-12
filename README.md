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
server. Write or paste code, or load a `.tl` file with the **UPLOAD .TL**
button or by dragging a file onto the editor; **SAVE .TL** downloads
whatever's in the editor. `Ctrl/Cmd+Enter` also runs the deck. See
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

Comparisons (`==`, `!=`, `<`, `>`, `<=`, `>=`) and assignment (`=`) use plain
symbols, since neither token file defined word-codes for them.

## Syntax by example

### Variables and math
```
INT X = 5
NUM PI_ISH = 3.14
STR NAME = "Ada"
OUT("X =", X, "NAME =", NAME)
OUT(X ADD 2 MUL 3)   # ADD/SUB bind looser than MUL/DIV, like + and *
```

### Booleans and NOT
```
IF (NOT (X > 10)) {
    OUT("X is small")
}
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
style). Build one with the `TABLE()` builtin, then use dot-methods:
```
TAB NUMS = TABLE()
NUMS.PUSH(10)
NUMS.PUSH(20)
FOR N IN NUMS {
    OUT(N)
}

TAB PERSON = TABLE()
PERSON.SET("NAME", "Ada")
OUT(PERSON.GET("NAME"), PERSON.HAS("NAME"), PERSON.HAS("EMAIL"))
PERSON.DEL("NAME")
FOR K IN PERSON.KEYS() { OUT(K) }
```
Table methods: `SET(key, value)`, `GET(key)`, `HAS(key)`, `DEL(key)`,
`PUSH(value)` (auto-indexes), `KEYS()`, `VALUES()`, `LEN()`. `FOR X IN t`
iterates over values; the global `LEN(t)` builtin also works on tables.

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

**`WEBSCRAPE`** — best-effort, regex-based HTML helpers (stdlib only, no
real HTML parser): `TEXT(html)` strips tags to plain text, `LINKS(html)`
returns a `TAB` of every `href`, `TAG(html, tagname)` returns a `TAB` of
each matching element's inner text, `TITLE(html)` grabs the `<title>`.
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
ide.html        browser-based IDE (editor, upload/save .tl files, run button)
```

## Language fixes
A few real bugs were found and fixed in both engines (Python and the
browser IDE's JS port):
- **`NOT` precedence.** `NOT X == Y` now means `NOT (X == Y)`, matching
  `not` in most languages. It used to bind tighter than comparisons and
  silently parse as `(NOT X) == Y`.
- **`RET` followed by a type-decl statement.** `RET` on its own line
  right before a `STR`/`INT`/`NUM`/`TAB` declaration no longer crashes
  the parser — it's correctly read as a bare `RET` followed by a new
  statement.
- **`ADD` with a string.** `"count: " ADD 5` now auto-stringifies instead
  of throwing a type error — matches how `OUT` already displays values.
- **Unary negation on a non-number** (e.g. `SUB "hi"`) now raises a clean
  error instead of crashing (Python) or silently returning `NaN` (JS).
- **`FOR X IN <non-iterable>`** now raises a clean error instead of an
  unhandled crash.
- **Dot access/assignment on a `TAB`** (`T.X` instead of `T.GET("X")`)
  now gives a helpful error pointing at the right method, instead of a
  generic "not an object" message.

One known sharp edge remains, inherent to a language with no statement
terminators: a bare `RET` immediately followed on the next line by
something that *could* be a value (like a variable name) is read as
`RET <that thing>`, not as two separate statements. Give `RET` an
explicit value, or make it the last statement in its block, to avoid
this ambiguity.

## Known limitations
- `TAB` is the only collection type — no separate list/array literal
  syntax or `[]` indexing; everything goes through `SET`/`GET`/`PUSH`.
- No `&&` / `||` (only `NOT` for boolean logic).
- No nested field/table indexing shorthand — dot-methods only.
- `LIB NAME` / `FRO NAME LIB ...` only take a bare identifier, resolved
  to a built-in library or a `NAME.tl` (or `name.tl`) file next to the
  importing script — no nested paths.
- `REQUESTS`/`WEBSCRAPE` need real outbound network access from wherever
  the script is run; `WEBSCRAPE` is regex-based and best-effort, not a
  real HTML parser.
