#!/usr/bin/env python3
import os
import sys

from lexer import tokenize, LexError
from parser import parse, ParseError
from interpreter import Interpreter, TokenLangRuntimeError


def run_source(source, interp):
    try:
        tokens = tokenize(source)
        program = parse(tokens)
        interp.run(program)
    except (LexError, ParseError) as e:
        print(f"Syntax error: {e}", file=sys.stderr)
    except TokenLangRuntimeError as e:
        print(f"Runtime error: {e}", file=sys.stderr)


def run_file(path):
    with open(path, "r") as f:
        source = f.read()
    script_dir = os.path.dirname(os.path.abspath(path))
    interp = Interpreter(script_dir=script_dir)
    run_source(source, interp)


def repl():
    print("TokenLang REPL. Type EOF-blank line / Ctrl-D to exit.")
    interp = Interpreter()
    while True:
        try:
            line = input(">>> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line.strip():
            continue
        run_source(line, interp)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_file(sys.argv[1])
    else:
        repl()
