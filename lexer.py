"""
Lexer for TokenLang.

TokenLang's keywords ARE the 3-letter codes from Tokens.txt.
Instead of writing `+`, you write `ADD`. Instead of `if`, you write `IF`.

Assembly-style: every token is ALL CAPS. Keywords, identifiers, variable
names, function names, class names, method names -- all of it. A stray
lowercase letter outside a string literal or comment is a syntax error.
"""

KEYWORDS = {
    "STR": "STR", "INT": "INT", "NUM": "NUM",
    "ADD": "ADD", "SUB": "SUB", "MUL": "MUL", "DIV": "DIV",
    "SIN": "SIN", "COS": "COS",
    "TRU": "TRU", "FAL": "FAL",
    "FOR": "FOR", "IN": "IN", "OUT": "OUT",
    "WHI": "WHI", "BRE": "BRE", "CON": "CON",
    "EXC": "EXC", "FIN": "FIN",
    "CLA": "CLA", "FUN": "FUN",
    "IF": "IF", "NOT": "NOT",
    "LIB": "LIB",
    "RET": "RET", "FRO": "FRO", "LOG": "LOG", "ELS": "ELS",
    "TRY": "TRY", "RAD": "RAD", "TAB": "TAB",
    "AND": "AND", "OR": "OR",
}

SYMBOLS = [
    ("==", "EQEQ"), ("!=", "NEQ"), ("<=", "LTE"), (">=", "GTE"),
    ("(", "LPAREN"), (")", "RPAREN"),
    ("{", "LBRACE"), ("}", "RBRACE"),
    ("[", "LBRACKET"), ("]", "RBRACKET"),
    (",", "COMMA"), (".", "DOT"), ("=", "EQ"),
    ("<", "LT"), (">", "GT"),
]


class Token:
    __slots__ = ("type", "value", "line")

    def __init__(self, type_, value, line):
        self.type = type_
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Token({self.type}, {self.value!r})"


class LexError(Exception):
    pass


def tokenize(source: str):
    tokens = []
    i = 0
    line = 1
    n = len(source)

    while i < n:
        c = source[i]

        if c == "\n":
            line += 1
            i += 1
            continue

        if c in " \t\r":
            i += 1
            continue

        # comments: # to end of line
        if c == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue

        # string literal
        if c == '"':
            j = i + 1
            buf = []
            while j < n and source[j] != '"':
                if source[j] == "\\" and j + 1 < n:
                    nxt = source[j + 1]
                    esc = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt)
                    buf.append(esc)
                    j += 2
                else:
                    buf.append(source[j])
                    j += 1
            if j >= n:
                raise LexError(f"Unterminated string at line {line}")
            tokens.append(Token("STRING_LIT", "".join(buf), line))
            i = j + 1
            continue

        # number literal (int or float)
        if c.isdigit():
            j = i
            is_float = False
            while j < n and source[j].isdigit():
                j += 1
            if j < n and source[j] == "." and j + 1 < n and source[j + 1].isdigit():
                is_float = True
                j += 1
                while j < n and source[j].isdigit():
                    j += 1
            text = source[i:j]
            if is_float:
                tokens.append(Token("NUM_LIT", float(text), line))
            else:
                tokens.append(Token("INT_LIT", int(text), line))
            i = j
            continue

        # lowercase letters are never valid outside strings/comments --
        # TokenLang is assembly-style: every token must be ALL CAPS
        if c.isalpha() and c.islower():
            raise LexError(
                f"Line {line}: lowercase letter {c!r} not allowed -- "
                f"TokenLang identifiers must be ALL CAPS (e.g. X, RESULT, POINT)"
            )

        # identifier or keyword (uppercase letters, digits, underscore;
        # must start with an uppercase letter or underscore)
        if c.isupper() or c == "_":
            j = i
            while j < n and (source[j].isupper() or source[j].isdigit() or source[j] == "_"):
                j += 1
            word = source[i:j]
            if word in KEYWORDS:
                tokens.append(Token(KEYWORDS[word], word, line))
            else:
                tokens.append(Token("IDENT", word, line))
            i = j
            continue

        # symbols (check two-char first)
        matched = False
        for sym, name in SYMBOLS:
            if source.startswith(sym, i):
                tokens.append(Token(name, sym, line))
                i += len(sym)
                matched = True
                break
        if matched:
            continue

        raise LexError(f"Unexpected character {c!r} at line {line}")

    tokens.append(Token("EOF", None, line))
    return tokens
