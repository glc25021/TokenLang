import json as _json_module
import math
import os
import re
import urllib.request
from html.parser import HTMLParser

from ast_nodes import (
    VarDecl, Assign, If, While, For, Break, Continue, Print,
    FuncDef, ClassDef, TryStmt, ExprStmt, Import, FromImport, Return,
    IntLit, NumLit, StringLit, BoolLit, Ident, UnaryOp, BinOp, LogicalOp,
    Call, FieldAccess, MethodCall, ArrayLit, Index,
)


class TokenLangRuntimeError(Exception):
    def __init__(self, message, value=None):
        super().__init__(message)
        self.value = value if value is not None else message


class BreakLoop(Exception):
    pass


class ContinueLoop(Exception):
    pass


class ReturnSignal(Exception):
    """Raised by RET. Caught at the function-call boundary."""
    def __init__(self, value):
        self.value = value


class Environment:
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def define(self, name, value):
        self.vars[name] = value

    def get(self, name):
        env = self
        while env is not None:
            if name in env.vars:
                return env.vars[name]
            env = env.parent
        raise TokenLangRuntimeError(f"Undefined variable '{name}'")

    def set(self, name, value):
        # Walk up looking for an existing binding to update in place.
        env = self
        while env is not None:
            if name in env.vars:
                env.vars[name] = value
                return
            env = env.parent
        # Not declared anywhere: implicitly declare in the current scope.
        # (STR/INT/NUM decls exist for typed values; plain `x = expr` is
        # how you declare untyped/object values like class instances.)
        self.vars[name] = value


class Function:
    def __init__(self, node, closure_env, bound_self=None):
        self.node = node
        self.closure_env = closure_env
        self.bound_self = bound_self

    def bind(self, instance):
        return Function(self.node, self.closure_env, bound_self=instance)

    def call(self, interp, args):
        call_env = Environment(self.closure_env)
        if self.bound_self is not None:
            call_env.define("SELF", self.bound_self)
        params = self.node.params
        if len(args) != len(params):
            raise TokenLangRuntimeError(
                f"Function '{self.node.name}' expected {len(params)} arg(s), got {len(args)}"
            )
        for pname, aval in zip(params, args):
            call_env.define(pname, aval)
        try:
            return interp.exec_block(self.node.block, call_env)
        except ReturnSignal as ret:
            return ret.value


class ClassObj:
    def __init__(self, node, closure_env):
        self.name = node.name
        self.methods = {mname: Function(mnode, closure_env) for mname, mnode in node.methods.items()}

    def instantiate(self, interp, args):
        inst = Instance(self)
        if "INIT" in self.methods:
            self.methods["INIT"].bind(inst).call(interp, args)
        elif args:
            raise TokenLangRuntimeError(f"Class '{self.name}' takes no arguments (no init method)")
        return inst


class Instance:
    def __init__(self, klass):
        self.klass = klass
        self.fields = {}

    def get(self, name):
        if name in self.fields:
            return self.fields[name]
        if name in self.klass.methods:
            return self.klass.methods[name].bind(self)
        raise TokenLangRuntimeError(f"'{self.klass.name}' object has no attribute '{name}'")

    def set(self, name, value):
        self.fields[name] = value

    def __repr__(self):
        return f"<{self.klass.name} instance>"


class Module:
    """The result of `LIB name` -- a namespace accessed with dot syntax,
    e.g. `math.sqrt(9)` or `myutils.helper(1, 2)`."""

    def __init__(self, name, fields):
        self.name = name
        self.fields = fields

    def get(self, name):
        if name in self.fields:
            return self.fields[name]
        raise TokenLangRuntimeError(f"Library '{self.name}' has no member '{name}'")

    def __repr__(self):
        return f"<library {self.name}>"


class TLTable:
    """The runtime value behind `TAB` and the `TABLE()` builtin -- a single
    array/dict hybrid (Lua-table style). Keys are ints or strings."""

    def __init__(self):
        self.data = {}
        self._next_index = 0

    def _normalize_key(self, key):
        if isinstance(key, bool):
            return key
        if isinstance(key, float) and key.is_integer():
            return int(key)
        return key

    def set(self, key, value):
        key = self._normalize_key(key)
        self.data[key] = value
        if isinstance(key, int) and not isinstance(key, bool) and key >= self._next_index:
            self._next_index = key + 1

    def get(self, key):
        key = self._normalize_key(key)
        if key not in self.data:
            raise TokenLangRuntimeError(f"table has no key {key!r}")
        return self.data[key]

    def has(self, key):
        return self._normalize_key(key) in self.data

    def delete(self, key):
        key = self._normalize_key(key)
        if key in self.data:
            del self.data[key]

    def push(self, value):
        idx = self._next_index
        self.data[idx] = value
        self._next_index = idx + 1
        return idx

    def keys(self):
        return list(self.data.keys())

    def values(self):
        return list(self.data.values())

    def __iter__(self):
        return iter(list(self.data.values()))

    def __len__(self):
        return len(self.data)

    def __repr__(self):
        inner = ", ".join(f"{k}: {tl_str(v)}" for k, v in self.data.items())
        return "TABLE{" + inner + "}"


TABLE_METHODS = {
    "SET": lambda t, k, v: t.set(k, v),
    "GET": lambda t, k: t.get(k),
    "HAS": lambda t, k: t.has(k),
    "DEL": lambda t, k: t.delete(k),
    "PUSH": lambda t, v: t.push(v),
    "KEYS": lambda t: t.keys(),
    "VALUES": lambda t: t.values(),
    "LEN": lambda t: len(t),
}


def tl_str(value):
    if value is True:
        return "TRU"
    if value is False:
        return "FAL"
    if value is None:
        return "NONE"
    if isinstance(value, TLTable):
        return repr(value)
    return str(value)


def truthy(value):
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return len(value) > 0
    return True


def builtin_range(*args):
    if len(args) == 1:
        return range(int(args[0]))
    if len(args) == 2:
        return range(int(args[0]), int(args[1]))
    if len(args) == 3:
        return range(int(args[0]), int(args[1]), int(args[2]))
    raise TokenLangRuntimeError("RANGE() takes 1 to 3 arguments")


def builtin_len(*args):
    if len(args) != 1:
        raise TokenLangRuntimeError("LEN() takes exactly 1 argument")
    try:
        return len(args[0])
    except TypeError:
        raise TokenLangRuntimeError(f"object of type {type(args[0]).__name__} has no LEN()")


def builtin_cast_str(*args):
    if len(args) != 1:
        raise TokenLangRuntimeError("STR() takes exactly 1 argument")
    return tl_str(args[0])


def builtin_cast_int(*args):
    if len(args) != 1:
        raise TokenLangRuntimeError("INT() takes exactly 1 argument")
    try:
        return int(args[0])
    except (ValueError, TypeError) as e:
        raise TokenLangRuntimeError(f"cannot cast to INT: {e}")


def builtin_cast_num(*args):
    if len(args) != 1:
        raise TokenLangRuntimeError("NUM() takes exactly 1 argument")
    try:
        return float(args[0])
    except (ValueError, TypeError) as e:
        raise TokenLangRuntimeError(f"cannot cast to NUM: {e}")


def builtin_sin(*args):
    if len(args) != 1:
        raise TokenLangRuntimeError("SIN() takes exactly 1 argument")
    return math.sin(args[0])


def builtin_cos(*args):
    if len(args) != 1:
        raise TokenLangRuntimeError("COS() takes exactly 1 argument")
    return math.cos(args[0])


def builtin_log(*args):
    if len(args) == 1:
        return math.log(args[0])
    if len(args) == 2:
        return math.log(args[0], args[1])
    raise TokenLangRuntimeError("LOG() takes 1 or 2 arguments")


def builtin_rad(*args):
    if len(args) != 1:
        raise TokenLangRuntimeError("RAD() takes exactly 1 argument")
    return math.radians(args[0])


def builtin_table(*args):
    if args:
        raise TokenLangRuntimeError("TABLE() takes no arguments")
    return TLTable()


BUILTINS = {
    "RANGE": builtin_range,
    "LEN": builtin_len,
    "STR": builtin_cast_str,
    "INT": builtin_cast_int,
    "NUM": builtin_cast_num,
    "SIN": builtin_sin,
    "COS": builtin_cos,
    "LOG": builtin_log,
    "RAD": builtin_rad,
    "TABLE": builtin_table,
}


def _lib_join(sep, items):
    return sep.join(tl_str(i) for i in items)


def _lib_split(s, sep=" "):
    return s.split(sep)


# -- JSON library helpers --------------------------------------------
def _tl_to_json(value):
    if isinstance(value, TLTable):
        keys = value.keys()
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(len(keys))):
            return [_tl_to_json(value.get(k)) for k in sorted(keys)]
        return {str(k): _tl_to_json(value.get(k)) for k in keys}
    return value


def _json_to_tl(value):
    if isinstance(value, dict):
        t = TLTable()
        for k, v in value.items():
            t.set(k, _json_to_tl(v))
        return t
    if isinstance(value, list):
        t = TLTable()
        for v in value:
            t.push(_json_to_tl(v))
        return t
    return value


def _lib_json_stringify(value, pretty=False):
    return _json_module.dumps(_tl_to_json(value), indent=2 if pretty else None)


def _lib_json_parse(s):
    try:
        return _json_to_tl(_json_module.loads(s))
    except _json_module.JSONDecodeError as e:
        raise TokenLangRuntimeError(f"invalid JSON: {e}")


# -- REQUESTS library helpers -----------------------------------------
def _tltable_to_headers(headers):
    if isinstance(headers, TLTable):
        return {str(k): headers.get(k) for k in headers.keys()}
    return {}


def _lib_http_get(url, headers=None):
    req = urllib.request.Request(url, headers=_tltable_to_headers(headers))
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        raise TokenLangRuntimeError(f"HTTP GET failed: {e}")


def _lib_http_post(url, data="", headers=None):
    body = data.encode("utf-8") if isinstance(data, str) else _json_module.dumps(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=_tltable_to_headers(headers), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        raise TokenLangRuntimeError(f"HTTP POST failed: {e}")


# -- WEBSCRAPE library helpers (real HTML parsing via stdlib html.parser,
# not regex -- handles malformed/nested markup correctly) --
class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth == 0:
            self.parts.append(data)


def _lib_scrape_text(html):
    p = _TextExtractor()
    p.feed(html)
    return re.sub(r"\s+", " ", " ".join(p.parts)).strip()


class _LinkExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for key, value in attrs:
                if key == "href" and value:
                    self.links.append(value)


def _lib_scrape_links(html):
    p = _LinkExtractor()
    p.feed(html)
    t = TLTable()
    for link in p.links:
        t.push(link)
    return t


class _TagExtractor(HTMLParser):
    """Collects the text content of every <tagname> element -- including
    each nested occurrence individually (e.g. <div><div>x</div></div>
    yields one result for the inner div and one for the outer, each with
    its own correct text), using a stack of open matching tags."""

    def __init__(self, tagname):
        super().__init__(convert_charrefs=True)
        self.tagname = tagname.lower()
        self.stack = []
        self.results = []

    def handle_starttag(self, tag, attrs):
        if tag == self.tagname:
            self.stack.append([])

    def handle_endtag(self, tag):
        if tag == self.tagname and self.stack:
            buf = self.stack.pop()
            text = re.sub(r"\s+", " ", "".join(buf)).strip()
            self.results.append(text)
            if self.stack:
                self.stack[-1].append(text + " ")

    def handle_data(self, data):
        if self.stack:
            self.stack[-1].append(data)


def _lib_scrape_tag(html, tagname):
    p = _TagExtractor(tagname)
    p.feed(html)
    t = TLTable()
    for text in p.results:
        t.push(text)
    return t


class _TitleExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.title = ""

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title and not self.title:
            self.title += data


def _lib_scrape_title(html):
    p = _TitleExtractor()
    p.feed(html)
    return p.title.strip()


# Built-in libraries reachable via `LIB MATH`, `LIB STRING`, etc.
# Anything not built in is looked up as a `<NAME>.tl` file instead.
BUILTIN_LIBS = {
    "MATH": {
        "PI": math.pi,
        "E": math.e,
        "SQRT": lambda x: math.sqrt(x),
        "POW": lambda x, y: x ** y,
        "FLOOR": lambda x: math.floor(x),
        "CEIL": lambda x: math.ceil(x),
        "ABS": lambda x: abs(x),
        "SIN": math.sin,
        "COS": math.cos,
        "TAN": math.tan,
        "LOG": lambda x, base=math.e: math.log(x, base),
        "MAX": lambda a, b: max(a, b),
        "MIN": lambda a, b: min(a, b),
    },
    "STRING": {
        "UPPER": lambda s: s.upper(),
        "LOWER": lambda s: s.lower(),
        "TRIM": lambda s: s.strip(),
        "SPLIT": _lib_split,
        "JOIN": _lib_join,
        "REPLACE": lambda s, old, new: s.replace(old, new),
        "CONTAINS": lambda s, sub: sub in s,
        "STARTS_WITH": lambda s, prefix: s.startswith(prefix),
        "ENDS_WITH": lambda s, suffix: s.endswith(suffix),
        "REPEAT": lambda s, n: s * int(n),
    },
    "JSON": {
        "STRINGIFY": _lib_json_stringify,
        "PARSE": _lib_json_parse,
    },
    "REQUESTS": {
        "GET": _lib_http_get,
        "POST": _lib_http_post,
    },
    "WEBSCRAPE": {
        "TEXT": _lib_scrape_text,
        "LINKS": _lib_scrape_links,
        "TAG": _lib_scrape_tag,
        "TITLE": _lib_scrape_title,
    },
}


class Interpreter:
    def __init__(self, script_dir=None):
        self.globals = Environment()
        for name, fn in BUILTINS.items():
            self.globals.define(name, fn)
        # Directory used to resolve `LIB name` -> `name.tl` file imports.
        self.script_dir = script_dir or os.getcwd()
        # Cache of already-loaded file-based libraries, keyed by abs path,
        # so importing the same library twice doesn't re-run its top level.
        self.module_cache = {}

    def run(self, program):
        self.exec_block(program.statements, self.globals)

    # A block returns the value of the last statement executed. This is
    # used as a function's return value when no explicit RET is hit
    # (implicit, Ruby/Rust-style return-of-last-expression).
    def exec_block(self, statements, env):
        result = None
        for stmt in statements:
            result = self.exec_stmt(stmt, env)
        return result

    def exec_stmt(self, node, env):
        if isinstance(node, ExprStmt):
            return self.eval_expr(node.expr, env)

        if isinstance(node, VarDecl):
            value = self.eval_expr(node.expr, env)
            env.define(node.name, self._coerce(node.decl_type, value))
            return None

        if isinstance(node, Assign):
            value = self.eval_expr(node.expr, env)
            target = node.target
            if isinstance(target, Ident):
                env.set(target.name, value)
            elif isinstance(target, Index):
                obj = self.eval_expr(target.obj, env)
                if not isinstance(obj, TLTable):
                    raise TokenLangRuntimeError(
                        f"Cannot index-assign into a value of type "
                        f"{type(obj).__name__} (only TAB tables support [ ] assignment)"
                    )
                idx = self.eval_expr(target.index, env)
                obj.set(idx, value)
            else:  # FieldAccess
                obj = self.eval_expr(target.obj, env)
                if isinstance(obj, TLTable):
                    raise TokenLangRuntimeError(
                        f"Cannot set '.{target.field}' on a table -- use "
                        f"T.SET(\"{target.field}\", value) instead"
                    )
                if not isinstance(obj, Instance):
                    raise TokenLangRuntimeError("Cannot set field on a non-object")
                obj.set(target.field, value)
            return None

        if isinstance(node, If):
            if truthy(self.eval_expr(node.cond, env)):
                return self.exec_block(node.then_block, Environment(env))
            elif node.else_branch is None:
                return None
            elif isinstance(node.else_branch, list):
                return self.exec_block(node.else_branch, Environment(env))
            else:  # ELS IF chain -- another If node
                return self.exec_stmt(node.else_branch, env)

        if isinstance(node, Return):
            value = self.eval_expr(node.expr, env) if node.expr is not None else None
            raise ReturnSignal(value)

        if isinstance(node, While):
            result = None
            while truthy(self.eval_expr(node.cond, env)):
                try:
                    result = self.exec_block(node.block, Environment(env))
                except BreakLoop:
                    break
                except ContinueLoop:
                    continue
            return result

        if isinstance(node, For):
            iterable = self.eval_expr(node.iterable, env)
            if not isinstance(iterable, (str, range, TLTable, list)):
                raise TokenLangRuntimeError(
                    f"value of type {type(iterable).__name__} is not iterable "
                    f"(FOR works over RANGE(), strings, and TAB tables)"
                )
            result = None
            for item in iterable:
                loop_env = Environment(env)
                loop_env.define(node.var_name, item)
                try:
                    result = self.exec_block(node.block, loop_env)
                except BreakLoop:
                    break
                except ContinueLoop:
                    continue
            return result

        if isinstance(node, Break):
            raise BreakLoop()

        if isinstance(node, Continue):
            raise ContinueLoop()

        if isinstance(node, Print):
            values = [self.eval_expr(a, env) for a in node.args]
            print(" ".join(tl_str(v) for v in values))
            return None

        if isinstance(node, FuncDef):
            env.define(node.name, Function(node, env))
            return None

        if isinstance(node, ClassDef):
            env.define(node.name, ClassObj(node, env))
            return None

        if isinstance(node, Import):
            module = self._load_library(node.name)
            bind_name = node.name.split(".")[-1]
            env.define(bind_name, module)
            return None

        if isinstance(node, FromImport):
            module = self._load_library(node.lib_name)
            for member_name in node.names:
                env.define(member_name, module.get(member_name))
            return None

        if isinstance(node, TryStmt):
            result = None
            try:
                result = self.exec_block(node.try_block, Environment(env))
            except TokenLangRuntimeError as e:
                if node.except_block is not None:
                    exc_env = Environment(env)
                    exc_env.define("ERROR", e.value)
                    result = self.exec_block(node.except_block, exc_env)
                else:
                    raise
            finally:
                if node.finally_block is not None:
                    self.exec_block(node.finally_block, Environment(env))
            return result

        raise TokenLangRuntimeError(f"Unknown statement node: {node}")

    def _load_library(self, name):
        parts = name.split(".")
        if len(parts) == 1 and name in BUILTIN_LIBS:
            return Module(name, dict(BUILTIN_LIBS[name]))

        # Identifiers must be ALL CAPS, but files on disk are conventionally
        # lowercase -- try the exact-case nested path first, then an
        # all-lowercase version. `LIB UTILS.MATHY` looks for UTILS/MATHY.tl.
        *dir_parts, file_part = parts
        candidates = [
            os.path.join(self.script_dir, *dir_parts, f"{file_part}.tl"),
            os.path.join(self.script_dir, *(p.lower() for p in dir_parts), f"{file_part.lower()}.tl"),
        ]
        file_path = None
        for candidate in candidates:
            if os.path.isfile(candidate):
                file_path = candidate
                break

        if file_path is None:
            raise TokenLangRuntimeError(
                f"Cannot find library '{name}' (no built-in library and no "
                f"file at {' or '.join(candidates)})"
            )
        abs_path = os.path.abspath(file_path)
        if abs_path in self.module_cache:
            return self.module_cache[abs_path]

        # Import lazily to avoid a circular import at module load time.
        from lexer import tokenize
        from parser import parse

        with open(file_path, "r") as f:
            source = f.read()
        tokens = tokenize(source)
        program = parse(tokens)

        module_env = Environment(self.globals)
        self.exec_block(program.statements, module_env)
        module = Module(name, dict(module_env.vars))
        self.module_cache[abs_path] = module
        return module

    def invoke(self, callee, args):
        if isinstance(callee, ClassObj):
            return callee.instantiate(self, args)
        if isinstance(callee, Function):
            return callee.call(self, args)
        if callable(callee):
            try:
                return callee(*args)
            except TokenLangRuntimeError:
                raise
            except ZeroDivisionError:
                raise TokenLangRuntimeError("division by zero")
            except Exception as e:
                raise TokenLangRuntimeError(str(e))
        raise TokenLangRuntimeError(f"value is not callable: {callee!r}")

    def _coerce(self, decl_type, value):
        try:
            if decl_type == "INT":
                return int(value)
            if decl_type == "NUM":
                return float(value)
            if decl_type == "STR":
                return tl_str(value) if not isinstance(value, str) else value
            if decl_type == "TAB":
                if not isinstance(value, TLTable):
                    raise TokenLangRuntimeError(
                        "TAB declaration requires a table value (use TABLE())"
                    )
                return value
        except TokenLangRuntimeError:
            raise
        except (ValueError, TypeError) as e:
            raise TokenLangRuntimeError(f"cannot assign value to {decl_type}: {e}")
        return value

    def eval_expr(self, node, env):
        if isinstance(node, IntLit):
            return node.value
        if isinstance(node, NumLit):
            return node.value
        if isinstance(node, StringLit):
            return node.value
        if isinstance(node, BoolLit):
            return node.value
        if isinstance(node, Ident):
            return env.get(node.name)

        if isinstance(node, UnaryOp):
            val = self.eval_expr(node.operand, env)
            if node.op == "SUB":
                try:
                    return -val
                except TypeError:
                    raise TokenLangRuntimeError(
                        f"cannot negate a value of type {type(val).__name__}"
                    )
            if node.op == "NOT":
                return not truthy(val)
            raise TokenLangRuntimeError(f"Unknown unary op {node.op}")

        if isinstance(node, BinOp):
            left = self.eval_expr(node.left, env)
            right = self.eval_expr(node.right, env)
            return self._binop(node.op, left, right)

        if isinstance(node, LogicalOp):
            left = self.eval_expr(node.left, env)
            if node.op == "AND":
                if not truthy(left):
                    return left
                return self.eval_expr(node.right, env)
            if node.op == "OR":
                if truthy(left):
                    return left
                return self.eval_expr(node.right, env)
            raise TokenLangRuntimeError(f"Unknown logical op {node.op}")

        if isinstance(node, ArrayLit):
            table = TLTable()
            for element in node.elements:
                table.push(self.eval_expr(element, env))
            return table

        if isinstance(node, Index):
            obj = self.eval_expr(node.obj, env)
            key = self.eval_expr(node.index, env)
            if isinstance(obj, TLTable):
                return obj.get(key)
            if isinstance(obj, str):
                try:
                    idx = int(key)
                except (TypeError, ValueError):
                    raise TokenLangRuntimeError("string index must be an INT")
                try:
                    return obj[idx]
                except IndexError:
                    raise TokenLangRuntimeError(
                        f"string index {idx} out of range (length {len(obj)})"
                    )
            raise TokenLangRuntimeError(
                f"cannot index a value of type {type(obj).__name__} "
                f"(only TAB tables and STR strings support [ ])"
            )

        if isinstance(node, Call):
            callee_name = node.callee.name
            callee = env.get(callee_name)
            args = [self.eval_expr(a, env) for a in node.args]
            try:
                return self.invoke(callee, args)
            except TokenLangRuntimeError as e:
                if "is not callable" in str(e):
                    raise TokenLangRuntimeError(f"'{callee_name}' is not callable")
                raise

        if isinstance(node, FieldAccess):
            obj = self.eval_expr(node.obj, env)
            if isinstance(obj, (Instance, Module)):
                return obj.get(node.field)
            if isinstance(obj, TLTable):
                raise TokenLangRuntimeError(
                    f"Cannot access '.{node.field}' on a table -- use "
                    f"T.GET(\"{node.field}\") instead"
                )
            raise TokenLangRuntimeError(f"Cannot access field '{node.field}' on non-object")

        if isinstance(node, MethodCall):
            obj = self.eval_expr(node.obj, env)
            args = [self.eval_expr(a, env) for a in node.args]
            if isinstance(obj, Instance):
                method = obj.get(node.method)
                if not isinstance(method, Function):
                    raise TokenLangRuntimeError(f"'{node.method}' is not a method")
                return method.call(self, args)
            if isinstance(obj, Module):
                value = obj.get(node.method)
                return self.invoke(value, args)
            if isinstance(obj, TLTable):
                if node.method not in TABLE_METHODS:
                    raise TokenLangRuntimeError(f"Table has no method '{node.method}'")
                try:
                    return TABLE_METHODS[node.method](obj, *args)
                except TokenLangRuntimeError:
                    raise
                except Exception as e:
                    raise TokenLangRuntimeError(str(e))
            raise TokenLangRuntimeError(
                f"Cannot call '{node.method}' on non-object/library/table"
            )

        raise TokenLangRuntimeError(f"Unknown expression node: {node}")

    def _binop(self, op, left, right):
        try:
            if op == "ADD":
                if isinstance(left, str) or isinstance(right, str):
                    return tl_str(left) + tl_str(right)
                return left + right
            if op == "SUB":
                return left - right
            if op == "MUL":
                return left * right
            if op == "DIV":
                if isinstance(left, int) and isinstance(right, int):
                    if right == 0:
                        raise TokenLangRuntimeError("division by zero")
                    if left % right == 0:
                        return left // right
                    return left / right
                return left / right
            if op == "EQEQ":
                return left == right
            if op == "NEQ":
                return left != right
            if op == "LT":
                return left < right
            if op == "GT":
                return left > right
            if op == "LTE":
                return left <= right
            if op == "GTE":
                return left >= right
        except TokenLangRuntimeError:
            raise
        except ZeroDivisionError:
            raise TokenLangRuntimeError("division by zero")
        except TypeError as e:
            raise TokenLangRuntimeError(f"type error in '{op}': {e}")
        raise TokenLangRuntimeError(f"Unknown binary op {op}")
