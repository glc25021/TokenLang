// TokenLang engine (JavaScript port) -- lexer + parser + tree-walking
// interpreter, mirroring interpreter.py/parser.py/lexer.py in Python.
// Built-in libraries here: MATH, STRING, JSON only (no filesystem or
// network access in the browser, so REQUESTS/WEBSCRAPE and file-based
// `LIB`/`FRO` targets are not available in this port).

(function (global) {
  "use strict";

  // ---------------- Lexer ----------------
  const KEYWORDS = new Set([
    "STR", "INT", "NUM", "ADD", "SUB", "MUL", "DIV", "SIN", "COS",
    "TRU", "FAL", "FOR", "IN", "OUT", "WHI", "BRE", "CON", "EXC", "FIN",
    "CLA", "FUN", "IF", "NOT", "LIB", "RET", "FRO", "LOG", "ELS", "TRY",
    "RAD", "TAB", "AND", "OR",
  ]);

  const SYMBOLS = [
    ["==", "EQEQ"], ["!=", "NEQ"], ["<=", "LTE"], [">=", "GTE"],
    ["(", "LPAREN"], [")", "RPAREN"],
    ["{", "LBRACE"], ["}", "RBRACE"],
    ["[", "LBRACKET"], ["]", "RBRACKET"],
    [",", "COMMA"], [".", "DOT"], ["=", "EQ"],
    ["<", "LT"], [">", "GT"],
  ];

  class LexError extends Error {}
  class ParseError extends Error {}
  class TLRuntimeError extends Error {
    constructor(message, value) {
      super(message);
      this.value = value !== undefined ? value : message;
    }
  }
  class BreakLoop extends Error {}
  class ContinueLoop extends Error {}
  class ReturnSignal extends Error {
    constructor(value) {
      super("return");
      this.value = value;
    }
  }

  function isUpper(ch) {
    return ch >= "A" && ch <= "Z";
  }
  function isDigit(ch) {
    return ch >= "0" && ch <= "9";
  }
  function isLower(ch) {
    return ch >= "a" && ch <= "z";
  }

  function tokenize(source) {
    const tokens = [];
    let i = 0;
    let line = 1;
    const n = source.length;

    while (i < n) {
      const c = source[i];

      if (c === "\n") { line++; i++; continue; }
      if (c === " " || c === "\t" || c === "\r") { i++; continue; }

      if (c === "#") {
        while (i < n && source[i] !== "\n") i++;
        continue;
      }

      if (c === '"') {
        let j = i + 1;
        let buf = "";
        while (j < n && source[j] !== '"') {
          if (source[j] === "\\" && j + 1 < n) {
            const nxt = source[j + 1];
            const esc = { n: "\n", t: "\t", '"': '"', "\\": "\\" }[nxt];
            buf += esc !== undefined ? esc : nxt;
            j += 2;
          } else {
            buf += source[j];
            j++;
          }
        }
        if (j >= n) throw new LexError(`Unterminated string at line ${line}`);
        tokens.push({ type: "STRING_LIT", value: buf, line });
        i = j + 1;
        continue;
      }

      if (isDigit(c)) {
        let j = i;
        let isFloat = false;
        while (j < n && isDigit(source[j])) j++;
        if (j < n && source[j] === "." && j + 1 < n && isDigit(source[j + 1])) {
          isFloat = true;
          j++;
          while (j < n && isDigit(source[j])) j++;
        }
        const text = source.slice(i, j);
        tokens.push({
          type: isFloat ? "NUM_LIT" : "INT_LIT",
          value: isFloat ? parseFloat(text) : parseInt(text, 10),
          line,
        });
        i = j;
        continue;
      }

      if (isLower(c)) {
        throw new LexError(
          `Line ${line}: lowercase letter '${c}' not allowed -- ` +
          `TokenLang identifiers must be ALL CAPS (e.g. X, RESULT, POINT)`
        );
      }

      if (isUpper(c) || c === "_") {
        let j = i;
        while (j < n && (isUpper(source[j]) || isDigit(source[j]) || source[j] === "_")) j++;
        const word = source.slice(i, j);
        tokens.push({ type: KEYWORDS.has(word) ? word : "IDENT", value: word, line });
        i = j;
        continue;
      }

      let matched = false;
      for (const [sym, name] of SYMBOLS) {
        if (source.startsWith(sym, i)) {
          tokens.push({ type: name, value: sym, line });
          i += sym.length;
          matched = true;
          break;
        }
      }
      if (matched) continue;

      throw new LexError(`Unexpected character '${c}' at line ${line}`);
    }

    tokens.push({ type: "EOF", value: null, line });
    return tokens;
  }

  // ---------------- Parser ----------------
  const CAST_OR_MATH_CALLABLE = new Set(["STR", "INT", "NUM", "SIN", "COS", "LOG", "RAD"]);
  const COMPARISONS = new Set(["EQEQ", "NEQ", "LT", "GT", "LTE", "GTE"]);
  const VAR_DECL_TYPES = new Set(["STR", "INT", "NUM", "TAB"]);
  const NON_EXPR_START = new Set([
    "RBRACE", "EOF", "IF", "ELS", "WHI", "FOR", "BRE", "CON", "RET",
    "OUT", "FUN", "CLA", "TRY", "EXC", "FIN", "LIB", "FRO", "RBRACKET",
  ]);

  class Parser {
    constructor(tokens) {
      this.tokens = tokens;
      this.pos = 0;
    }
    peek(offset = 0) {
      const idx = this.pos + offset;
      return idx < this.tokens.length ? this.tokens[idx] : this.tokens[this.tokens.length - 1];
    }
    advance() {
      const tok = this.tokens[this.pos];
      if (this.pos < this.tokens.length - 1) this.pos++;
      return tok;
    }
    check(type) { return this.peek().type === type; }
    expect(type) {
      const tok = this.peek();
      if (tok.type !== type) {
        throw new ParseError(`Line ${tok.line}: expected ${type}, got ${tok.type} (${JSON.stringify(tok.value)})`);
      }
      return this.advance();
    }

    parseProgram() {
      const statements = [];
      while (!this.check("EOF")) statements.push(this.parseStatement());
      return { kind: "Program", statements };
    }

    parseBlock() {
      this.expect("LBRACE");
      const statements = [];
      while (!this.check("RBRACE")) statements.push(this.parseStatement());
      this.expect("RBRACE");
      return statements;
    }

    parseStatement() {
      const tok = this.peek();

      if (VAR_DECL_TYPES.has(tok.type)) {
        if (this.peek(1).type === "IDENT" && this.peek(2).type === "EQ") {
          return this.parseVarDecl();
        }
        return this.parseExprStatement();
      }

      if (tok.type === "IF") return this.parseIf();
      if (tok.type === "WHI") return this.parseWhile();
      if (tok.type === "FOR") return this.parseFor();
      if (tok.type === "BRE") { this.advance(); return { kind: "Break" }; }
      if (tok.type === "CON") { this.advance(); return { kind: "Continue" }; }
      if (tok.type === "RET") return this.parseReturn();
      if (tok.type === "OUT") return this.parsePrint();
      if (tok.type === "FUN") return this.parseFuncDef();
      if (tok.type === "CLA") return this.parseClassDef();
      if (tok.type === "TRY") return this.parseTry();
      if (tok.type === "LIB") return this.parseImport();
      if (tok.type === "FRO") return this.parseFromImport();

      return this.parseExprStatement();
    }

    parseReturn() {
      this.expect("RET");
      const nxt = this.peek();
      if (NON_EXPR_START.has(nxt.type)) return { kind: "Return", expr: null };
      if (VAR_DECL_TYPES.has(nxt.type) && this.peek(1).type !== "LPAREN") {
        return { kind: "Return", expr: null };
      }
      if (nxt.type === "IDENT" && this.peek(1).type === "EQ") {
        return { kind: "Return", expr: null };
      }
      const expr = this.parseExpr();
      return { kind: "Return", expr };
    }

    parseVarDecl() {
      const declTok = this.advance();
      const name = this.expect("IDENT").value;
      this.expect("EQ");
      const expr = this.parseExpr();
      return { kind: "VarDecl", declType: declTok.type, name, expr };
    }

    parseIf() {
      this.expect("IF");
      this.expect("LPAREN");
      const cond = this.parseExpr();
      this.expect("RPAREN");
      const thenBlock = this.parseBlock();
      let elseBranch = null;
      if (this.check("ELS")) {
        this.advance();
        if (this.check("IF")) {
          elseBranch = this.parseIf();
        } else {
          elseBranch = this.parseBlock();
        }
      }
      return { kind: "If", cond, thenBlock, elseBranch };
    }

    parseWhile() {
      this.expect("WHI");
      this.expect("LPAREN");
      const cond = this.parseExpr();
      this.expect("RPAREN");
      const block = this.parseBlock();
      return { kind: "While", cond, block };
    }

    parseFor() {
      this.expect("FOR");
      const varName = this.expect("IDENT").value;
      this.expect("IN");
      const iterable = this.parseExpr();
      const block = this.parseBlock();
      return { kind: "For", varName, iterable, block };
    }

    parsePrint() {
      this.expect("OUT");
      this.expect("LPAREN");
      const args = [];
      if (!this.check("RPAREN")) {
        args.push(this.parseExpr());
        while (this.check("COMMA")) { this.advance(); args.push(this.parseExpr()); }
      }
      this.expect("RPAREN");
      return { kind: "Print", args };
    }

    parseFuncDef() {
      this.expect("FUN");
      const name = this.expect("IDENT").value;
      this.expect("LPAREN");
      const params = [];
      if (!this.check("RPAREN")) {
        params.push(this.expect("IDENT").value);
        while (this.check("COMMA")) { this.advance(); params.push(this.expect("IDENT").value); }
      }
      this.expect("RPAREN");
      const block = this.parseBlock();
      return { kind: "FuncDef", name, params, block };
    }

    parseClassDef() {
      this.expect("CLA");
      const name = this.expect("IDENT").value;
      this.expect("LBRACE");
      const methods = {};
      while (!this.check("RBRACE")) {
        const m = this.parseFuncDef();
        methods[m.name] = m;
      }
      this.expect("RBRACE");
      return { kind: "ClassDef", name, methods };
    }

    parseTry() {
      this.expect("TRY");
      const tryBlock = this.parseBlock();
      let exceptBlock = null;
      let finallyBlock = null;
      if (this.check("EXC")) { this.advance(); exceptBlock = this.parseBlock(); }
      if (this.check("FIN")) { this.advance(); finallyBlock = this.parseBlock(); }
      return { kind: "TryStmt", tryBlock, exceptBlock, finallyBlock };
    }

    parseImport() {
      this.expect("LIB");
      const name = this.parseLibPath();
      return { kind: "Import", name };
    }

    parseFromImport() {
      this.expect("FRO");
      const libName = this.parseLibPath();
      this.expect("LIB");
      const names = [this.expect("IDENT").value];
      while (this.check("COMMA")) { this.advance(); names.push(this.expect("IDENT").value); }
      return { kind: "FromImport", libName, names };
    }

    parseLibPath() {
      const parts = [this.expect("IDENT").value];
      while (this.check("DOT")) { this.advance(); parts.push(this.expect("IDENT").value); }
      return parts.join(".");
    }

    parseExprStatement() {
      const expr = this.parseExpr();
      if (this.check("EQ")) {
        if (expr.kind !== "Ident" && expr.kind !== "FieldAccess" && expr.kind !== "Index") {
          const tok = this.peek();
          throw new ParseError(`Line ${tok.line}: invalid assignment target`);
        }
        this.advance();
        const value = this.parseExpr();
        return { kind: "Assign", target: expr, expr: value };
      }
      return { kind: "ExprStmt", expr };
    }

    // Precedence, loosest to tightest:
    //   OR  <  AND  <  NOT  <  comparisons  <  ADD/SUB  <  MUL/DIV  <  unary SUB  <  postfix
    parseExpr() { return this.parseOr(); }

    parseOr() {
      let left = this.parseAnd();
      while (this.check("OR")) {
        this.advance();
        const right = this.parseAnd();
        left = { kind: "LogicalOp", op: "OR", left, right };
      }
      return left;
    }

    parseAnd() {
      let left = this.parseNot();
      while (this.check("AND")) {
        this.advance();
        const right = this.parseNot();
        left = { kind: "LogicalOp", op: "AND", left, right };
      }
      return left;
    }

    parseNot() {
      if (this.check("NOT")) {
        this.advance();
        return { kind: "UnaryOp", op: "NOT", operand: this.parseNot() };
      }
      return this.parseComparison();
    }

    parseComparison() {
      const left = this.parseAdd();
      if (COMPARISONS.has(this.peek().type)) {
        const op = this.advance().type;
        const right = this.parseAdd();
        return { kind: "BinOp", op, left, right };
      }
      return left;
    }

    parseAdd() {
      let left = this.parseMul();
      while (this.peek().type === "ADD" || this.peek().type === "SUB") {
        const op = this.advance().type;
        const right = this.parseMul();
        left = { kind: "BinOp", op, left, right };
      }
      return left;
    }

    parseMul() {
      let left = this.parseUnary();
      while (this.peek().type === "MUL" || this.peek().type === "DIV") {
        const op = this.advance().type;
        const right = this.parseUnary();
        left = { kind: "BinOp", op, left, right };
      }
      return left;
    }

    parseUnary() {
      if (this.check("SUB")) { this.advance(); return { kind: "UnaryOp", op: "SUB", operand: this.parseUnary() }; }
      return this.parsePostfix();
    }

    parsePostfix() {
      let expr = this.parseAtom();
      while (true) {
        if (this.check("DOT")) {
          this.advance();
          const field = this.expect("IDENT").value;
          if (this.check("LPAREN")) {
            const args = this.parseArgs();
            expr = { kind: "MethodCall", obj: expr, method: field, args };
          } else {
            expr = { kind: "FieldAccess", obj: expr, field };
          }
        } else if (this.check("LBRACKET")) {
          this.advance();
          const index = this.parseExpr();
          this.expect("RBRACKET");
          expr = { kind: "Index", obj: expr, index };
        } else if (this.check("LPAREN") && expr.kind === "Ident") {
          const args = this.parseArgs();
          expr = { kind: "Call", callee: expr, args };
        } else {
          break;
        }
      }
      return expr;
    }

    parseArgs() {
      this.expect("LPAREN");
      const args = [];
      if (!this.check("RPAREN")) {
        args.push(this.parseExpr());
        while (this.check("COMMA")) { this.advance(); args.push(this.parseExpr()); }
      }
      this.expect("RPAREN");
      return args;
    }

    parseAtom() {
      const tok = this.peek();
      if (tok.type === "INT_LIT") { this.advance(); return { kind: "IntLit", value: tok.value }; }
      if (tok.type === "NUM_LIT") { this.advance(); return { kind: "NumLit", value: tok.value }; }
      if (tok.type === "STRING_LIT") { this.advance(); return { kind: "StringLit", value: tok.value }; }
      if (tok.type === "TRU") { this.advance(); return { kind: "BoolLit", value: true }; }
      if (tok.type === "FAL") { this.advance(); return { kind: "BoolLit", value: false }; }
      if (CAST_OR_MATH_CALLABLE.has(tok.type)) {
        const name = this.advance().value;
        const args = this.parseArgs();
        return { kind: "Call", callee: { kind: "Ident", name }, args };
      }
      if (tok.type === "IDENT") { this.advance(); return { kind: "Ident", name: tok.value }; }
      if (tok.type === "LPAREN") {
        this.advance();
        const expr = this.parseExpr();
        this.expect("RPAREN");
        return expr;
      }
      if (tok.type === "LBRACKET") {
        this.advance();
        const elements = [];
        if (!this.check("RBRACKET")) {
          elements.push(this.parseExpr());
          while (this.check("COMMA")) { this.advance(); elements.push(this.parseExpr()); }
        }
        this.expect("RBRACKET");
        return { kind: "ArrayLit", elements };
      }
      throw new ParseError(`Line ${tok.line}: unexpected token ${tok.type} (${JSON.stringify(tok.value)})`);
    }
  }

  function parse(tokens) { return new Parser(tokens).parseProgram(); }

  // ---------------- Runtime values ----------------
  class TLTable {
    constructor() {
      this.data = new Map();
      this.nextIndex = 0;
    }
    normKey(key) {
      if (typeof key === "number" && Number.isInteger(key)) return key;
      return key;
    }
    set(key, value) {
      key = this.normKey(key);
      this.data.set(key, value);
      if (typeof key === "number" && key >= this.nextIndex) this.nextIndex = key + 1;
    }
    get(key) {
      key = this.normKey(key);
      if (!this.data.has(key)) throw new TLRuntimeError(`table has no key ${JSON.stringify(key)}`);
      return this.data.get(key);
    }
    has(key) { return this.data.has(this.normKey(key)); }
    del(key) { this.data.delete(this.normKey(key)); }
    push(value) {
      const idx = this.nextIndex;
      this.data.set(idx, value);
      this.nextIndex = idx + 1;
      return idx;
    }
    keys() { return Array.from(this.data.keys()); }
    values() { return Array.from(this.data.values()); }
    get size() { return this.data.size; }
  }

  const TABLE_METHODS = {
    SET: (t, k, v) => t.set(k, v),
    GET: (t, k) => t.get(k),
    HAS: (t, k) => t.has(k),
    DEL: (t, k) => t.del(k),
    PUSH: (t, v) => t.push(v),
    KEYS: (t) => t.keys(),
    VALUES: (t) => t.values(),
    LEN: (t) => t.size,
  };

  class Func {
    constructor(node, closureEnv, boundSelf) {
      this.node = node;
      this.closureEnv = closureEnv;
      this.boundSelf = boundSelf !== undefined ? boundSelf : null;
    }
    bind(instance) { return new Func(this.node, this.closureEnv, instance); }
    call(interp, args) {
      const callEnv = new Env(this.closureEnv);
      if (this.boundSelf !== null) callEnv.define("SELF", this.boundSelf);
      const params = this.node.params;
      if (args.length !== params.length) {
        throw new TLRuntimeError(`Function '${this.node.name}' expected ${params.length} arg(s), got ${args.length}`);
      }
      params.forEach((p, i) => callEnv.define(p, args[i]));
      try {
        return interp.execBlock(this.node.block, callEnv);
      } catch (e) {
        if (e instanceof ReturnSignal) return e.value;
        throw e;
      }
    }
  }

  class ClassObj {
    constructor(node, closureEnv) {
      this.name = node.name;
      this.methods = {};
      for (const [mname, mnode] of Object.entries(node.methods)) {
        this.methods[mname] = new Func(mnode, closureEnv);
      }
    }
    instantiate(interp, args) {
      const inst = new Instance(this);
      if (this.methods.INIT) {
        this.methods.INIT.bind(inst).call(interp, args);
      } else if (args.length) {
        throw new TLRuntimeError(`Class '${this.name}' takes no arguments (no INIT method)`);
      }
      return inst;
    }
  }

  class Instance {
    constructor(klass) {
      this.klass = klass;
      this.fields = {};
    }
    get(name) {
      if (name in this.fields) return this.fields[name];
      if (this.klass.methods[name]) return this.klass.methods[name].bind(this);
      throw new TLRuntimeError(`'${this.klass.name}' object has no attribute '${name}'`);
    }
    set(name, value) { this.fields[name] = value; }
  }

  class Module {
    constructor(name, fields) { this.name = name; this.fields = fields; }
    get(name) {
      if (name in this.fields) return this.fields[name];
      throw new TLRuntimeError(`Library '${this.name}' has no member '${name}'`);
    }
  }

  class Env {
    constructor(parent) {
      this.vars = Object.create(null);
      this.parent = parent || null;
    }
    define(name, value) { this.vars[name] = value; }
    get(name) {
      let env = this;
      while (env) {
        if (Object.prototype.hasOwnProperty.call(env.vars, name)) return env.vars[name];
        env = env.parent;
      }
      throw new TLRuntimeError(`Undefined variable '${name}'`);
    }
    set(name, value) {
      let env = this;
      while (env) {
        if (Object.prototype.hasOwnProperty.call(env.vars, name)) { env.vars[name] = value; return; }
        env = env.parent;
      }
      this.vars[name] = value;
    }
  }

  function tlStr(value) {
    if (value === true) return "TRU";
    if (value === false) return "FAL";
    if (value === null || value === undefined) return "NONE";
    if (value instanceof TLTable) {
      const parts = [];
      for (const [k, v] of value.data.entries()) parts.push(`${k}: ${tlStr(v)}`);
      return "TABLE{" + parts.join(", ") + "}";
    }
    if (Array.isArray(value)) return "[" + value.map(tlStr).join(", ") + "]";
    return String(value);
  }

  function truthy(value) {
    if (value === null || value === undefined) return false;
    if (typeof value === "boolean") return value;
    if (typeof value === "number") return value !== 0;
    if (typeof value === "string") return value.length > 0;
    return true;
  }

  // ---------------- Builtins & libraries ----------------
  function makeBuiltins() {
    function rangeBuiltin(...args) {
      let start = 0, stop, step = 1;
      if (args.length === 1) stop = Math.trunc(args[0]);
      else if (args.length === 2) { start = Math.trunc(args[0]); stop = Math.trunc(args[1]); }
      else if (args.length === 3) { start = Math.trunc(args[0]); stop = Math.trunc(args[1]); step = Math.trunc(args[2]); }
      else throw new TLRuntimeError("RANGE() takes 1 to 3 arguments");
      const out = [];
      if (step > 0) for (let v = start; v < stop; v += step) out.push(v);
      else if (step < 0) for (let v = start; v > stop; v += step) out.push(v);
      else throw new TLRuntimeError("RANGE() step cannot be zero");
      return out;
    }
    function lenBuiltin(...args) {
      if (args.length !== 1) throw new TLRuntimeError("LEN() takes exactly 1 argument");
      const v = args[0];
      if (typeof v === "string" || Array.isArray(v)) return v.length;
      if (v instanceof TLTable) return v.size;
      throw new TLRuntimeError(`object has no LEN()`);
    }
    function castStr(...args) {
      if (args.length !== 1) throw new TLRuntimeError("STR() takes exactly 1 argument");
      return tlStr(args[0]);
    }
    function castInt(...args) {
      if (args.length !== 1) throw new TLRuntimeError("INT() takes exactly 1 argument");
      const v = args[0];
      const n = typeof v === "string" ? parseInt(v, 10) : Math.trunc(v);
      if (Number.isNaN(n)) throw new TLRuntimeError(`cannot cast to INT: ${JSON.stringify(v)}`);
      return n;
    }
    function castNum(...args) {
      if (args.length !== 1) throw new TLRuntimeError("NUM() takes exactly 1 argument");
      const v = args[0];
      const n = typeof v === "string" ? parseFloat(v) : Number(v);
      if (Number.isNaN(n)) throw new TLRuntimeError(`cannot cast to NUM: ${JSON.stringify(v)}`);
      return n;
    }
    function sinB(...a) { if (a.length !== 1) throw new TLRuntimeError("SIN() takes exactly 1 argument"); return Math.sin(a[0]); }
    function cosB(...a) { if (a.length !== 1) throw new TLRuntimeError("COS() takes exactly 1 argument"); return Math.cos(a[0]); }
    function logB(...a) {
      if (a.length === 1) return Math.log(a[0]);
      if (a.length === 2) return Math.log(a[0]) / Math.log(a[1]);
      throw new TLRuntimeError("LOG() takes 1 or 2 arguments");
    }
    function radB(...a) { if (a.length !== 1) throw new TLRuntimeError("RAD() takes exactly 1 argument"); return (a[0] * Math.PI) / 180; }
    function tableB(...a) { if (a.length) throw new TLRuntimeError("TABLE() takes no arguments"); return new TLTable(); }

    return {
      RANGE: rangeBuiltin, LEN: lenBuiltin, STR: castStr, INT: castInt, NUM: castNum,
      SIN: sinB, COS: cosB, LOG: logB, RAD: radB, TABLE: tableB,
    };
  }

  function makeBuiltinLibs() {
    function join(sep, items) { return items.map(tlStr).join(sep); }
    function split(s, sep) { return s.split(sep === undefined ? " " : sep); }

    function tlToJson(value) {
      if (value instanceof TLTable) {
        const keys = value.keys();
        const isArray = keys.length > 0 && keys.every((k) => typeof k === "number") &&
          keys.slice().sort((a, b) => a - b).every((k, idx) => k === idx);
        if (isArray) return keys.slice().sort((a, b) => a - b).map((k) => tlToJson(value.get(k)));
        const obj = {};
        for (const k of keys) obj[String(k)] = tlToJson(value.get(k));
        return obj;
      }
      return value;
    }
    function jsonToTl(value) {
      if (Array.isArray(value)) {
        const t = new TLTable();
        for (const v of value) t.push(jsonToTl(v));
        return t;
      }
      if (value !== null && typeof value === "object") {
        const t = new TLTable();
        for (const [k, v] of Object.entries(value)) t.set(k, jsonToTl(v));
        return t;
      }
      return value;
    }

    return {
      MATH: {
        PI: Math.PI, E: Math.E,
        SQRT: (x) => Math.sqrt(x), POW: (x, y) => Math.pow(x, y),
        FLOOR: (x) => Math.floor(x), CEIL: (x) => Math.ceil(x), ABS: (x) => Math.abs(x),
        SIN: (x) => Math.sin(x), COS: (x) => Math.cos(x), TAN: (x) => Math.tan(x),
        LOG: (x, base) => (base === undefined ? Math.log(x) : Math.log(x) / Math.log(base)),
        MAX: (a, b) => Math.max(a, b), MIN: (a, b) => Math.min(a, b),
      },
      STRING: {
        UPPER: (s) => s.toUpperCase(), LOWER: (s) => s.toLowerCase(), TRIM: (s) => s.trim(),
        SPLIT: split, JOIN: join,
        REPLACE: (s, o, n) => s.split(o).join(n),
        CONTAINS: (s, sub) => s.includes(sub),
        STARTS_WITH: (s, p) => s.startsWith(p), ENDS_WITH: (s, sfx) => s.endsWith(sfx),
        REPEAT: (s, n) => s.repeat(Math.trunc(n)),
      },
      JSON: {
        STRINGIFY: (value, pretty) => JSON.stringify(tlToJson(value), null, pretty ? 2 : undefined),
        PARSE: (s) => {
          try { return jsonToTl(JSON.parse(s)); }
          catch (e) { throw new TLRuntimeError(`invalid JSON: ${e.message}`); }
        },
      },
    };
  }

  // ---------------- Interpreter ----------------
  class Interpreter {
    constructor() {
      this.globals = new Env(null);
      const builtins = makeBuiltins();
      for (const [k, v] of Object.entries(builtins)) this.globals.define(k, v);
      this.builtinLibs = makeBuiltinLibs();
      this.onOutput = null; // set externally: (line: string) => void
    }

    run(program) { this.execBlock(program.statements, this.globals); }

    execBlock(statements, env) {
      let result = null;
      for (const stmt of statements) result = this.execStmt(stmt, env);
      return result;
    }

    loadLibrary(name) {
      if (!name.includes(".") && this.builtinLibs[name]) {
        return new Module(name, { ...this.builtinLibs[name] });
      }
      if (name.includes(".")) {
        throw new TLRuntimeError(
          `Cannot find library '${name}' -- dotted/nested library paths need a real ` +
          `filesystem, so they only work in the Python interpreter, not this browser IDE`
        );
      }
      throw new TLRuntimeError(
        `Cannot find library '${name}' -- the browser IDE only ships MATH, STRING, and JSON ` +
        `(no filesystem or network access here; REQUESTS/WEBSCRAPE and custom .tl libraries ` +
        `need the real Python interpreter)`
      );
    }

    invoke(callee, args) {
      if (callee instanceof ClassObj) return callee.instantiate(this, args);
      if (callee instanceof Func) return callee.call(this, args);
      if (typeof callee === "function") {
        try { return callee(...args); }
        catch (e) {
          if (e instanceof TLRuntimeError) throw e;
          throw new TLRuntimeError(String(e.message || e));
        }
      }
      throw new TLRuntimeError(`value is not callable: ${tlStr(callee)}`);
    }

    coerce(declType, value) {
      try {
        if (declType === "INT") return Math.trunc(Number(value));
        if (declType === "NUM") return Number(value);
        if (declType === "STR") return typeof value === "string" ? value : tlStr(value);
        if (declType === "TAB") {
          if (!(value instanceof TLTable)) throw new TLRuntimeError("TAB declaration requires a table value (use TABLE())");
          return value;
        }
      } catch (e) {
        if (e instanceof TLRuntimeError) throw e;
        throw new TLRuntimeError(`cannot assign value to ${declType}: ${e.message}`);
      }
      return value;
    }

    execStmt(node, env) {
      switch (node.kind) {
        case "ExprStmt":
          return this.evalExpr(node.expr, env);

        case "VarDecl": {
          const value = this.evalExpr(node.expr, env);
          env.define(node.name, this.coerce(node.declType, value));
          return null;
        }

        case "Assign": {
          const value = this.evalExpr(node.expr, env);
          const target = node.target;
          if (target.kind === "Ident") {
            env.set(target.name, value);
          } else if (target.kind === "Index") {
            const obj = this.evalExpr(target.obj, env);
            if (!(obj instanceof TLTable)) {
              throw new TLRuntimeError(
                `Cannot index-assign into a value of type ${typeof obj} (only TAB tables support [ ] assignment)`
              );
            }
            const idx = this.evalExpr(target.index, env);
            obj.set(idx, value);
          } else {
            const obj = this.evalExpr(target.obj, env);
            if (obj instanceof TLTable) {
              throw new TLRuntimeError(`Cannot set '.${target.field}' on a table -- use T.SET("${target.field}", value) instead`);
            }
            if (!(obj instanceof Instance)) throw new TLRuntimeError("Cannot set field on a non-object");
            obj.set(target.field, value);
          }
          return null;
        }

        case "If": {
          if (truthy(this.evalExpr(node.cond, env))) {
            return this.execBlock(node.thenBlock, new Env(env));
          } else if (node.elseBranch === null) {
            return null;
          } else if (Array.isArray(node.elseBranch)) {
            return this.execBlock(node.elseBranch, new Env(env));
          } else {
            return this.execStmt(node.elseBranch, env);
          }
        }

        case "Return": {
          const value = node.expr !== null ? this.evalExpr(node.expr, env) : null;
          throw new ReturnSignal(value);
        }

        case "While": {
          let result = null;
          while (truthy(this.evalExpr(node.cond, env))) {
            try { result = this.execBlock(node.block, new Env(env)); }
            catch (e) {
              if (e instanceof BreakLoop) break;
              if (e instanceof ContinueLoop) continue;
              throw e;
            }
          }
          return result;
        }

        case "For": {
          const iterableVal = this.evalExpr(node.iterable, env);
          let items;
          if (typeof iterableVal === "string") items = iterableVal.split("");
          else if (Array.isArray(iterableVal)) items = iterableVal;
          else if (iterableVal instanceof TLTable) items = iterableVal.values();
          else throw new TLRuntimeError("value is not iterable");
          let result = null;
          for (const item of items) {
            const loopEnv = new Env(env);
            loopEnv.define(node.varName, item);
            try { result = this.execBlock(node.block, loopEnv); }
            catch (e) {
              if (e instanceof BreakLoop) break;
              if (e instanceof ContinueLoop) continue;
              throw e;
            }
          }
          return result;
        }

        case "Break": throw new BreakLoop();
        case "Continue": throw new ContinueLoop();

        case "Print": {
          const values = node.args.map((a) => this.evalExpr(a, env));
          const line = values.map(tlStr).join(" ");
          if (this.onOutput) this.onOutput(line);
          return null;
        }

        case "FuncDef":
          env.define(node.name, new Func(node, env));
          return null;

        case "ClassDef":
          env.define(node.name, new ClassObj(node, env));
          return null;

        case "Import": {
          const module = this.loadLibrary(node.name);
          const bindName = node.name.split(".").pop();
          env.define(bindName, module);
          return null;
        }

        case "FromImport": {
          const module = this.loadLibrary(node.libName);
          for (const memberName of node.names) env.define(memberName, module.get(memberName));
          return null;
        }

        case "TryStmt": {
          let result = null;
          try {
            try {
              result = this.execBlock(node.tryBlock, new Env(env));
            } catch (e) {
              if (e instanceof TLRuntimeError) {
                if (node.exceptBlock !== null) {
                  const excEnv = new Env(env);
                  excEnv.define("ERROR", e.value);
                  result = this.execBlock(node.exceptBlock, excEnv);
                } else {
                  throw e;
                }
              } else {
                throw e;
              }
            }
          } finally {
            if (node.finallyBlock !== null) this.execBlock(node.finallyBlock, new Env(env));
          }
          return result;
        }

        default:
          throw new TLRuntimeError(`Unknown statement node: ${node.kind}`);
      }
    }

    evalExpr(node, env) {
      switch (node.kind) {
        case "IntLit": case "NumLit": case "StringLit": case "BoolLit":
          return node.value;
        case "Ident":
          return env.get(node.name);
        case "UnaryOp": {
          const val = this.evalExpr(node.operand, env);
          if (node.op === "SUB") {
            if (typeof val !== "number") {
              throw new TLRuntimeError(`cannot negate a value of type ${typeof val}`);
            }
            return -val;
          }
          if (node.op === "NOT") return !truthy(val);
          throw new TLRuntimeError(`Unknown unary op ${node.op}`);
        }
        case "BinOp": {
          const left = this.evalExpr(node.left, env);
          const right = this.evalExpr(node.right, env);
          return this.binop(node.op, left, right);
        }
        case "LogicalOp": {
          const left = this.evalExpr(node.left, env);
          if (node.op === "AND") return !truthy(left) ? left : this.evalExpr(node.right, env);
          if (node.op === "OR") return truthy(left) ? left : this.evalExpr(node.right, env);
          throw new TLRuntimeError(`Unknown logical op ${node.op}`);
        }
        case "ArrayLit": {
          const table = new TLTable();
          for (const el of node.elements) table.push(this.evalExpr(el, env));
          return table;
        }
        case "Index": {
          const obj = this.evalExpr(node.obj, env);
          const key = this.evalExpr(node.index, env);
          if (obj instanceof TLTable) return obj.get(key);
          if (typeof obj === "string") {
            const idx = Math.trunc(Number(key));
            if (Number.isNaN(idx)) throw new TLRuntimeError("string index must be an INT");
            if (idx < 0 || idx >= obj.length) {
              throw new TLRuntimeError(`string index ${idx} out of range (length ${obj.length})`);
            }
            return obj[idx];
          }
          throw new TLRuntimeError(`cannot index a value of type ${typeof obj} (only TAB tables and STR strings support [ ])`);
        }
        case "Call": {
          const calleeName = node.callee.name;
          const callee = env.get(calleeName);
          const args = node.args.map((a) => this.evalExpr(a, env));
          try {
            return this.invoke(callee, args);
          } catch (e) {
            if (e instanceof TLRuntimeError && /not callable/.test(e.message)) {
              throw new TLRuntimeError(`'${calleeName}' is not callable`);
            }
            throw e;
          }
        }
        case "FieldAccess": {
          const obj = this.evalExpr(node.obj, env);
          if (obj instanceof Instance || obj instanceof Module) return obj.get(node.field);
          if (obj instanceof TLTable) {
            throw new TLRuntimeError(`Cannot access '.${node.field}' on a table -- use T.GET("${node.field}") instead`);
          }
          throw new TLRuntimeError(`Cannot access field '${node.field}' on non-object`);
        }
        case "MethodCall": {
          const obj = this.evalExpr(node.obj, env);
          const args = node.args.map((a) => this.evalExpr(a, env));
          if (obj instanceof Instance) {
            const method = obj.get(node.method);
            if (!(method instanceof Func)) throw new TLRuntimeError(`'${node.method}' is not a method`);
            return method.call(this, args);
          }
          if (obj instanceof Module) {
            const value = obj.get(node.method);
            return this.invoke(value, args);
          }
          if (obj instanceof TLTable) {
            if (!TABLE_METHODS[node.method]) throw new TLRuntimeError(`Table has no method '${node.method}'`);
            return TABLE_METHODS[node.method](obj, ...args);
          }
          throw new TLRuntimeError(`Cannot call '${node.method}' on non-object/library/table`);
        }
        default:
          throw new TLRuntimeError(`Unknown expression node: ${node.kind}`);
      }
    }

    binop(op, left, right) {
      try {
        switch (op) {
          case "ADD": {
            if (typeof left === "string" || typeof right === "string") {
              return tlStrOrRaw(left) + tlStrOrRaw(right);
            }
            return left + right;
          }
          case "SUB": return left - right;
          case "MUL": return left * right;
          case "DIV": {
            if (right === 0) throw new TLRuntimeError("division by zero");
            return left / right;
          }
          case "EQEQ": return left === right;
          case "NEQ": return left !== right;
          case "LT": return left < right;
          case "GT": return left > right;
          case "LTE": return left <= right;
          case "GTE": return left >= right;
        }
      } catch (e) {
        if (e instanceof TLRuntimeError) throw e;
        throw new TLRuntimeError(`type error in '${op}': ${e.message}`);
      }
      throw new TLRuntimeError(`Unknown binary op ${op}`);
    }
  }

  // helper used only inside ADD's string-concat branch above
  function tlStrOrRaw(v) { return typeof v === "string" ? v : tlStr(v); }

  // ---------------- Public API ----------------
  function runSource(source, onOutput) {
    const interp = new Interpreter();
    interp.onOutput = onOutput;
    try {
      const tokens = tokenize(source);
      const program = parse(tokens);
      interp.run(program);
      return { ok: true };
    } catch (e) {
      if (e instanceof LexError || e instanceof ParseError) {
        return { ok: false, kind: "syntax", message: e.message };
      }
      if (e instanceof TLRuntimeError) {
        return { ok: false, kind: "runtime", message: e.message };
      }
      return { ok: false, kind: "internal", message: String(e && e.stack ? e.stack : e) };
    }
  }

  global.TokenLang = { tokenize, parse, Interpreter, runSource, TLRuntimeError, LexError, ParseError };
})(typeof window !== "undefined" ? window : globalThis);
