from ast_nodes import (
    Program, VarDecl, Assign, If, While, For, Break, Continue, Print,
    FuncDef, ClassDef, TryStmt, ExprStmt, Import, FromImport, Return,
    IntLit, NumLit, StringLit, BoolLit, Ident, UnaryOp, BinOp, LogicalOp,
    Call, FieldAccess, MethodCall, ArrayLit, Index,
)


class ParseError(Exception):
    pass


CAST_OR_MATH_CALLABLE = {"STR", "INT", "NUM", "SIN", "COS", "LOG", "RAD"}
COMPARISONS = {"EQEQ", "NEQ", "LT", "GT", "LTE", "GTE"}
VAR_DECL_TYPES = ("STR", "INT", "NUM", "TAB")
# Tokens that can never start an expression -- used to tell a bare `RET`
# (no value) apart from `RET <expr>`.
NON_EXPR_START = {
    "RBRACE", "EOF", "IF", "ELS", "WHI", "FOR", "BRE", "CON", "RET",
    "OUT", "FUN", "CLA", "TRY", "EXC", "FIN", "LIB", "FRO", "RBRACKET",
}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # -- helpers --
    def peek(self, offset=0):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self):
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def check(self, type_):
        return self.peek().type == type_

    def expect(self, type_):
        tok = self.peek()
        if tok.type != type_:
            raise ParseError(
                f"Line {tok.line}: expected {type_}, got {tok.type} ({tok.value!r})"
            )
        return self.advance()

    # -- entry point --
    def parse_program(self):
        statements = []
        while not self.check("EOF"):
            statements.append(self.parse_statement())
        return Program(statements)

    def parse_block(self):
        self.expect("LBRACE")
        statements = []
        while not self.check("RBRACE"):
            statements.append(self.parse_statement())
        self.expect("RBRACE")
        return statements

    # -- statements --
    def parse_statement(self):
        tok = self.peek()

        if tok.type in VAR_DECL_TYPES:
            # var decl: STR name = expr   -- vs cast call STR(expr) used as expression
            if self.peek(1).type == "IDENT" and self.peek(2).type == "EQ":
                return self.parse_var_decl()
            return self.parse_expr_statement()

        if tok.type == "IF":
            return self.parse_if()
        if tok.type == "WHI":
            return self.parse_while()
        if tok.type == "FOR":
            return self.parse_for()
        if tok.type == "BRE":
            self.advance()
            return Break()
        if tok.type == "CON":
            self.advance()
            return Continue()
        if tok.type == "RET":
            return self.parse_return()
        if tok.type == "OUT":
            return self.parse_print()
        if tok.type == "FUN":
            return self.parse_funcdef()
        if tok.type == "CLA":
            return self.parse_classdef()
        if tok.type == "TRY":
            return self.parse_try()
        if tok.type == "LIB":
            return self.parse_import()
        if tok.type == "FRO":
            return self.parse_from_import()

        return self.parse_expr_statement()

    def parse_return(self):
        self.expect("RET")
        nxt = self.peek()
        if nxt.type in NON_EXPR_START:
            return Return(None)
        # STR/INT/NUM/TAB only start an *expression* when used as a cast
        # call, e.g. `RET STR(5)`. If one shows up here NOT followed by
        # `(`, it's actually the start of the next statement (a var decl
        # like `STR X = ...`), so this RET has no value.
        if nxt.type in VAR_DECL_TYPES and self.peek(1).type != "LPAREN":
            return Return(None)
        # A bare identifier immediately followed by `=` can only be the
        # start of an assignment statement (`X = ...`), never a return
        # value on its own -- so this RET has no value either.
        if nxt.type == "IDENT" and self.peek(1).type == "EQ":
            return Return(None)
        expr = self.parse_expr()
        return Return(expr)

    def parse_var_decl(self):
        decl_tok = self.advance()  # STR/INT/NUM
        name = self.expect("IDENT").value
        self.expect("EQ")
        expr = self.parse_expr()
        return VarDecl(decl_tok.type, name, expr)

    def parse_if(self):
        self.expect("IF")
        self.expect("LPAREN")
        cond = self.parse_expr()
        self.expect("RPAREN")
        then_block = self.parse_block()
        else_branch = None
        if self.check("ELS"):
            self.advance()
            if self.check("IF"):
                else_branch = self.parse_if()  # ELS IF chain
            else:
                else_branch = self.parse_block()  # plain ELS block
        return If(cond, then_block, else_branch)

    def parse_while(self):
        self.expect("WHI")
        self.expect("LPAREN")
        cond = self.parse_expr()
        self.expect("RPAREN")
        block = self.parse_block()
        return While(cond, block)

    def parse_for(self):
        self.expect("FOR")
        var_name = self.expect("IDENT").value
        self.expect("IN")
        iterable = self.parse_expr()
        block = self.parse_block()
        return For(var_name, iterable, block)

    def parse_print(self):
        self.expect("OUT")
        self.expect("LPAREN")
        args = []
        if not self.check("RPAREN"):
            args.append(self.parse_expr())
            while self.check("COMMA"):
                self.advance()
                args.append(self.parse_expr())
        self.expect("RPAREN")
        return Print(args)

    def parse_funcdef(self):
        self.expect("FUN")
        name = self.expect("IDENT").value
        self.expect("LPAREN")
        params = []
        if not self.check("RPAREN"):
            params.append(self.expect("IDENT").value)
            while self.check("COMMA"):
                self.advance()
                params.append(self.expect("IDENT").value)
        self.expect("RPAREN")
        block = self.parse_block()
        return FuncDef(name, params, block)

    def parse_classdef(self):
        self.expect("CLA")
        name = self.expect("IDENT").value
        self.expect("LBRACE")
        methods = {}
        while not self.check("RBRACE"):
            m = self.parse_funcdef()
            methods[m.name] = m
        self.expect("RBRACE")
        return ClassDef(name, methods)

    def parse_try(self):
        self.expect("TRY")
        try_block = self.parse_block()
        except_block = None
        finally_block = None
        if self.check("EXC"):
            self.advance()
            except_block = self.parse_block()
        if self.check("FIN"):
            self.advance()
            finally_block = self.parse_block()
        return TryStmt(try_block, except_block, finally_block)

    def parse_import(self):
        self.expect("LIB")
        name = self._parse_lib_path()
        return Import(name)

    def parse_from_import(self):
        self.expect("FRO")
        lib_name = self._parse_lib_path()
        self.expect("LIB")
        names = [self.expect("IDENT").value]
        while self.check("COMMA"):
            self.advance()
            names.append(self.expect("IDENT").value)
        return FromImport(lib_name, names)

    def _parse_lib_path(self):
        # `LIB UTILS` -> "UTILS"; `LIB UTILS.MATHY` -> "UTILS.MATHY"
        # (dotted paths resolve to nested files, e.g. UTILS/MATHY.tl)
        parts = [self.expect("IDENT").value]
        while self.check("DOT"):
            self.advance()
            parts.append(self.expect("IDENT").value)
        return ".".join(parts)

    def parse_expr_statement(self):
        expr = self.parse_expr()
        if self.check("EQ"):
            if not isinstance(expr, (Ident, FieldAccess, Index)):
                tok = self.peek()
                raise ParseError(f"Line {tok.line}: invalid assignment target")
            self.advance()
            value = self.parse_expr()
            return Assign(expr, value)
        return ExprStmt(expr)

    # -- expressions (precedence climbing) --
    # Precedence, loosest to tightest:
    #   OR  <  AND  <  NOT  <  comparisons  <  ADD/SUB  <  MUL/DIV  <  unary SUB  <  postfix
    # NOT binds looser than comparisons (so `NOT X == Y` means `NOT (X == Y)`,
    # matching Python's `not`) but SUB as unary negation stays tight,
    # binding to a single atom (`SUB 2 MUL 3` == -6).
    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.check("OR"):
            self.advance()
            right = self.parse_and()
            left = LogicalOp("OR", left, right)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.check("AND"):
            self.advance()
            right = self.parse_not()
            left = LogicalOp("AND", left, right)
        return left

    def parse_not(self):
        if self.check("NOT"):
            self.advance()
            return UnaryOp("NOT", self.parse_not())
        return self.parse_comparison()

    def parse_comparison(self):
        left = self.parse_add()
        if self.peek().type in COMPARISONS:
            op = self.advance().type
            right = self.parse_add()
            return BinOp(op, left, right)
        return left

    def parse_add(self):
        left = self.parse_mul()
        while self.peek().type in ("ADD", "SUB"):
            op = self.advance().type
            right = self.parse_mul()
            left = BinOp(op, left, right)
        return left

    def parse_mul(self):
        left = self.parse_unary()
        while self.peek().type in ("MUL", "DIV"):
            op = self.advance().type
            right = self.parse_unary()
            left = BinOp(op, left, right)
        return left

    def parse_unary(self):
        if self.check("SUB"):
            self.advance()
            return UnaryOp("SUB", self.parse_unary())
        return self.parse_postfix()

    def parse_postfix(self):
        expr = self.parse_atom()
        while True:
            if self.check("DOT"):
                self.advance()
                field = self.expect("IDENT").value
                if self.check("LPAREN"):
                    args = self.parse_args()
                    expr = MethodCall(expr, field, args)
                else:
                    expr = FieldAccess(expr, field)
            elif self.check("LBRACKET"):
                self.advance()
                index_expr = self.parse_expr()
                self.expect("RBRACKET")
                expr = Index(expr, index_expr)
            elif self.check("LPAREN") and isinstance(expr, Ident):
                args = self.parse_args()
                expr = Call(expr, args)
            else:
                break
        return expr

    def parse_args(self):
        self.expect("LPAREN")
        args = []
        if not self.check("RPAREN"):
            args.append(self.parse_expr())
            while self.check("COMMA"):
                self.advance()
                args.append(self.parse_expr())
        self.expect("RPAREN")
        return args

    def parse_atom(self):
        tok = self.peek()

        if tok.type == "INT_LIT":
            self.advance()
            return IntLit(tok.value)
        if tok.type == "NUM_LIT":
            self.advance()
            return NumLit(tok.value)
        if tok.type == "STRING_LIT":
            self.advance()
            return StringLit(tok.value)
        if tok.type == "TRU":
            self.advance()
            return BoolLit(True)
        if tok.type == "FAL":
            self.advance()
            return BoolLit(False)
        if tok.type in CAST_OR_MATH_CALLABLE:
            # used as a callable: STR(x), INT(x), NUM(x), SIN(x), COS(x)
            name = self.advance().value
            args = self.parse_args()
            return Call(Ident(name), args)
        if tok.type == "IDENT":
            self.advance()
            return Ident(tok.value)
        if tok.type == "LPAREN":
            self.advance()
            expr = self.parse_expr()
            self.expect("RPAREN")
            return expr
        if tok.type == "LBRACKET":
            self.advance()
            elements = []
            if not self.check("RBRACKET"):
                elements.append(self.parse_expr())
                while self.check("COMMA"):
                    self.advance()
                    elements.append(self.parse_expr())
            self.expect("RBRACKET")
            return ArrayLit(elements)

        raise ParseError(f"Line {tok.line}: unexpected token {tok.type} ({tok.value!r})")


def parse(tokens):
    return Parser(tokens).parse_program()
