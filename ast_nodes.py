"""AST node classes for TokenLang. Plain data holders."""


class Node:
    def __repr__(self):
        fields = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items())
        return f"{self.__class__.__name__}({fields})"


# ---- Statements ----
class Program(Node):
    def __init__(self, statements):
        self.statements = statements


class VarDecl(Node):
    def __init__(self, decl_type, name, expr):
        self.decl_type = decl_type  # 'STR' | 'INT' | 'NUM'
        self.name = name
        self.expr = expr


class Assign(Node):
    def __init__(self, target, expr):
        self.target = target  # Ident, FieldAccess, or Index
        self.expr = expr


class If(Node):
    def __init__(self, cond, then_block, else_branch):
        self.cond = cond
        self.then_block = then_block
        # else_branch is one of: None, a list of statements (plain ELS
        # block), or another If node (ELS IF chain).
        self.else_branch = else_branch


class While(Node):
    def __init__(self, cond, block):
        self.cond = cond
        self.block = block


class For(Node):
    def __init__(self, var_name, iterable, block):
        self.var_name = var_name
        self.iterable = iterable
        self.block = block


class Break(Node):
    pass


class Continue(Node):
    pass


class Print(Node):
    def __init__(self, args):
        self.args = args


class FuncDef(Node):
    def __init__(self, name, params, block):
        self.name = name
        self.params = params
        self.block = block


class ClassDef(Node):
    def __init__(self, name, methods):
        self.name = name
        self.methods = methods  # dict name -> FuncDef


class Import(Node):
    def __init__(self, name):
        self.name = name


class FromImport(Node):
    def __init__(self, lib_name, names):
        self.lib_name = lib_name
        self.names = names  # list of member names imported unqualified


class Return(Node):
    def __init__(self, expr):
        self.expr = expr  # may be None (bare RET)


class TryStmt(Node):
    def __init__(self, try_block, except_block, finally_block):
        self.try_block = try_block
        self.except_block = except_block
        self.finally_block = finally_block


class ExprStmt(Node):
    def __init__(self, expr):
        self.expr = expr


# ---- Expressions ----
class IntLit(Node):
    def __init__(self, value):
        self.value = value


class NumLit(Node):
    def __init__(self, value):
        self.value = value


class StringLit(Node):
    def __init__(self, value):
        self.value = value


class BoolLit(Node):
    def __init__(self, value):
        self.value = value


class Ident(Node):
    def __init__(self, name):
        self.name = name


class UnaryOp(Node):
    def __init__(self, op, operand):
        self.op = op
        self.operand = operand


class BinOp(Node):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right


class LogicalOp(Node):
    """AND / OR -- kept separate from BinOp so the interpreter can
    short-circuit (skip evaluating the right side when possible)."""
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right


class ArrayLit(Node):
    """`[a, b, c]` -- sugar for building a TAB with PUSH(a); PUSH(b); ..."""
    def __init__(self, elements):
        self.elements = elements


class Index(Node):
    """`OBJ[KEY]` -- sugar for `OBJ.GET(KEY)` / `OBJ.SET(KEY, V)` on a TAB,
    or read-only character access on a STR."""
    def __init__(self, obj, index):
        self.obj = obj
        self.index = index


class Call(Node):
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args


class FieldAccess(Node):
    def __init__(self, obj, field):
        self.obj = obj
        self.field = field


class MethodCall(Node):
    def __init__(self, obj, method, args):
        self.obj = obj
        self.method = method
        self.args = args
