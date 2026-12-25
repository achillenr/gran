"""
Stage-0 Python bootstrap interpreter for Gran.

Executes gran_compiler.gran or gran_direct_compiler.gran directly from source
using the Python lexer/parser so that gran.exe and gran_direct.exe can be built
from a clean source checkout with no precompiled binaries.
"""
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from gran import ast_nodes as ast
from gran.lexer import Lexer
from gran.parser import Parser


class _Return(Exception):
    def __init__(self, value: Any):
        self.value = value


class _Break(Exception):
    pass


class _Continue(Exception):
    pass


class _Env:
    def __init__(self, parent=None):
        self.parent = parent
        self.values: Dict[str, Any] = {}
        self.consts: set = set()

    def define(self, name: str, val: Any, is_const: bool = False):
        self.values[name] = val
        if is_const:
            self.consts.add(name)

    def get(self, name: str) -> Any:
        cur = self
        while cur is not None:
            if name in cur.values:
                return cur.values[name]
            cur = cur.parent
        raise NameError(f"Undefined variable: {name}")

    def set(self, name: str, val: Any):
        cur = self
        while cur is not None:
            if name in cur.values:
                if name in cur.consts:
                    raise RuntimeError(f"Cannot reassign constant: {name}")
                cur.values[name] = val
                return
            cur = cur.parent
        raise NameError(f"Undefined variable: {name}")


def _gran_str(v: Any) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _truthy(v: Any) -> bool:
    return bool(v)


class BootstrapInterpreter:
    def __init__(self, argv: List[str]):
        self.globals = _Env()
        self.functions: Dict[str, ast.FnDecl] = {}
        self.globals.define("args", list(argv))
        self.builtins = {
            "str": lambda x: _gran_str(x),
            "ord": lambda s: ord(s[0]) if s else 0,
            "floor": lambda x: math.floor(x),
            "file_exists": lambda p: Path(str(p)).exists(),
            "file_read": lambda p: Path(str(p)).read_text(encoding="utf-8", errors="replace"),
            "file_write": self._file_write,
            "file_write_bytes": self._file_write_bytes,
            "file_remove": self._file_remove,
            "system": lambda cmd: subprocess.run(str(cmd), shell=True).returncode,
        }

    @staticmethod
    def _file_write(path: str, text: str) -> bool:
        try:
            Path(str(path)).write_text(str(text), encoding="utf-8")
            return True
        except OSError:
            return False

    @staticmethod
    def _file_write_bytes(path: str, data: List[int]) -> bool:
        try:
            Path(str(path)).write_bytes(bytes(int(b) & 0xFF for b in data))
            return True
        except OSError:
            return False

    @staticmethod
    def _file_remove(path: str) -> bool:
        try:
            os.remove(str(path))
            return True
        except OSError:
            return False

    def run_file(self, source_path: Path) -> int:
        source = source_path.read_text(encoding="utf-8")
        tokens = Lexer(source).tokenize()
        program = Parser(tokens, source).parse()
        for stmt in program.statements:
            if isinstance(stmt, ast.FnDecl):
                self.functions[stmt.name] = stmt
        for stmt in program.statements:
            if isinstance(stmt, ast.FnDecl):
                continue
            if isinstance(stmt, ast.GranMainStmt):
                try:
                    self._exec(stmt.body, _Env(self.globals))
                except _Return as r:
                    return int(r.value) if isinstance(r.value, (int, float)) else 0
            else:
                self._exec(stmt, self.globals)
        return 0

    def _exec(self, node: Any, env: _Env):
        if isinstance(node, ast.Block):
            for s in node.statements:
                self._exec(s, env)
        elif isinstance(node, ast.VarDecl):
            val = self._eval(node.initializer, env) if node.initializer is not None else None
            env.define(node.name, val)
        elif isinstance(node, ast.ConstDecl):
            env.define(node.name, self._eval(node.value, env), is_const=True)
        elif isinstance(node, ast.AssignStmt):
            val = self._eval(node.value, env)
            if isinstance(node.target, ast.Identifier):
                env.set(node.target.name, val)
            elif isinstance(node.target, ast.IndexAccess):
                obj = self._eval(node.target.object, env)
                idx = self._eval(node.target.index, env)
                obj[int(idx) if isinstance(obj, list) else idx] = val
            else:
                raise RuntimeError(f"Unsupported assignment target: {type(node.target).__name__}")
        elif isinstance(node, ast.PrintStmt):
            text = " ".join(_gran_str(self._eval(e, env)) for e in node.expressions)
            try:
                print(text)
            except UnicodeEncodeError:
                print(text.encode("ascii", errors="replace").decode("ascii"))
        elif isinstance(node, ast.ExprStmt):
            self._eval(node.expr, env)
        elif isinstance(node, ast.IfStmt):
            if _truthy(self._eval(node.condition, env)):
                self._exec(node.then_branch, _Env(env))
            elif node.else_branch is not None:
                self._exec(node.else_branch, _Env(env))
        elif isinstance(node, ast.WhileStmt):
            while _truthy(self._eval(node.condition, env)):
                try:
                    self._exec(node.body, _Env(env))
                except _Break:
                    break
                except _Continue:
                    continue
        elif isinstance(node, ast.ForInStmt):
            coll = self._eval(node.collection, env)
            for item in coll:
                loop_env = _Env(env)
                loop_env.define(node.var_name, item)
                try:
                    self._exec(node.body, loop_env)
                except _Break:
                    break
                except _Continue:
                    continue
        elif isinstance(node, ast.ReturnStmt):
            val = self._eval(node.value, env) if node.value is not None else None
            raise _Return(val)
        elif isinstance(node, ast.BreakStmt):
            raise _Break()
        elif isinstance(node, ast.ContinueStmt):
            raise _Continue()
        else:
            raise RuntimeError(f"Unsupported statement: {type(node).__name__}")

    def _eval(self, node: Any, env: _Env) -> Any:
        if isinstance(node, ast.Literal):
            return node.value
        if isinstance(node, ast.Identifier):
            return env.get(node.name)
        if isinstance(node, ast.ListLiteral):
            return [self._eval(e, env) for e in node.elements]
        if isinstance(node, ast.MapLiteral):
            return {self._eval(k, env): self._eval(v, env) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.UnaryOp):
            v = self._eval(node.operand, env)
            return (-v) if node.op == "-" else (not _truthy(v))
        if isinstance(node, ast.BinaryOp):
            if node.op == "and":
                return _truthy(self._eval(node.left, env)) and _truthy(self._eval(node.right, env))
            if node.op == "or":
                return _truthy(self._eval(node.left, env)) or _truthy(self._eval(node.right, env))
            l, r = self._eval(node.left, env), self._eval(node.right, env)
            if node.op == "+":
                return (_gran_str(l) + _gran_str(r)) if (isinstance(l, str) or isinstance(r, str)) else (l + r)
            if node.op == "-": return l - r
            if node.op == "*": return l * r
            if node.op == "/": return l / r
            if node.op == "%": return l % r
            if node.op == "==": return l == r
            if node.op == "!=": return l != r
            if node.op == "<": return l < r
            if node.op == "<=": return l <= r
            if node.op == ">": return l > r
            if node.op == ">=": return l >= r
            raise RuntimeError(f"Unsupported operator: {node.op}")
        if isinstance(node, ast.IndexAccess):
            obj = self._eval(node.object, env)
            idx = self._eval(node.index, env)
            if isinstance(obj, dict):
                return obj.get(idx, None)
            return obj[int(idx)]
        if isinstance(node, ast.SliceExpr):
            obj = self._eval(node.object, env)
            s = int(self._eval(node.start, env)) if node.start is not None else None
            e = int(self._eval(node.end, env)) if node.end is not None else None
            return obj[s:e]
        if isinstance(node, ast.CallExpr):
            args = [self._eval(a, env) for a in node.args]
            if isinstance(node.callee, ast.Identifier):
                name = node.callee.name
                if name in self.builtins:
                    return self.builtins[name](*args)
                if name in self.functions:
                    fn = self.functions[name]
                    fenv = _Env(self.globals)
                    for p, v in zip(fn.params, args):
                        fenv.define(p, v)
                    try:
                        self._exec(fn.body, fenv)
                    except _Return as ret:
                        return ret.value
                    return None
                raise NameError(f"Unknown function: {name}")
            if isinstance(node.callee, ast.MemberAccess):
                obj = self._eval(node.callee.object, env)
                m = node.callee.member
                if m == "length": return len(obj)
                if m == "add": obj.append(args[0]); return None
                if m == "last": return obj[-1]
                if m == "first": return obj[0]
                if m == "remove": return obj.pop(int(args[0])) if isinstance(obj, list) else obj.pop(args[0], None)
                if m == "contains": return (args[0] in obj)
                if m == "replace": return obj.replace(str(args[0]), str(args[1]))
                if m == "join": return str(args[0]).join(_gran_str(x) for x in obj)
                if m == "to_upper": return obj.upper()
                raise AttributeError(f"Unsupported method: {m}")
        raise RuntimeError(f"Unsupported expression: {type(node).__name__}")


def run_gran_script(script_path: Path, script_args: List[str]) -> int:
    interp = BootstrapInterpreter([str(script_path)] + script_args)
    return interp.run_file(script_path)


def _sha256_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bootstrap_compilers(repo_root: Path, verify_selfhost: bool = False) -> None:
    """Build build/gran.exe (Stage-0 C backend) and build/gran_direct.exe (native PE32+ x86-64).

    When verify_selfhost is True, also builds Stage-2 and Stage-3 using gran_direct.exe
    itself and verifies bit-for-bit SHA-256 identity (Stage-2 == Stage-3).
    """
    orig_cwd = os.getcwd()
    try:
        os.chdir(repo_root)
        build_dir = repo_root / "build"
        build_dir.mkdir(exist_ok=True)
        stage0_src = repo_root / "compiler" / "gran_compiler.gran"
        direct_src = repo_root / "compiler" / "gran_direct_compiler.gran"
        gran_exe = build_dir / "gran.exe"
        direct_exe = build_dir / "gran_direct.exe"

        rc = run_gran_script(stage0_src, [str(stage0_src), "-o", str(gran_exe)])
        if rc != 0:
            raise RuntimeError(f"Stage-0 bootstrap of gran.exe failed (exit {rc})")
        res = subprocess.run([str(gran_exe), str(direct_src), "-o", str(direct_exe)])
        if res.returncode != 0:
            raise RuntimeError(f"Compilation of gran_direct.exe failed (exit {res.returncode})")

        if verify_selfhost:
            stage2_exe = build_dir / "gran_direct_stage2.exe"
            stage3_exe = build_dir / "gran_direct_stage3.exe"
            res2 = subprocess.run([str(direct_exe), str(direct_src), "-o", str(stage2_exe)])
            if res2.returncode != 0:
                raise RuntimeError(f"Stage-2 self-hosting failed (exit {res2.returncode})")
            res3 = subprocess.run([str(stage2_exe), str(direct_src), "-o", str(stage3_exe)])
            if res3.returncode != 0:
                raise RuntimeError(f"Stage-3 self-hosting failed (exit {res3.returncode})")
            h2 = _sha256_file(stage2_exe)
            h3 = _sha256_file(stage3_exe)
            if h2 != h3:
                raise RuntimeError(f"Self-hosting non-deterministe : Stage-2 ({h2}) != Stage-3 ({h3})")
            print(f"[OK] Auto-hebergement Stage-2 == Stage-3 verifie (SHA-256: {h2})")
    finally:
        os.chdir(orig_cwd)


def bootstrap_v3(repo_root: Path, verify_selfhost: bool = True) -> Path:
    """Build self-hosted Gran v3.0 native compiler (build/gran_v3.exe).

    Uses build/gran_v24.exe (or build/gran_direct.exe) to compile Stage-1, then
    Stage-1 -> Stage-2 -> Stage-3 and verifies strict bit-for-bit SHA-256 identity.
    """
    import shutil
    orig_cwd = os.getcwd()
    try:
        os.chdir(repo_root)
        build_dir = repo_root / "build"
        build_dir.mkdir(exist_ok=True)
        v3_src = repo_root / "compiler_v3" / "gran_v3_main.gran"
        bootstrapper = build_dir / "gran_v24.exe"
        if not bootstrapper.exists():
            bootstrapper = build_dir / "gran_direct.exe"
        if not bootstrapper.exists():
            bootstrap_compilers(repo_root, verify_selfhost=False)
            bootstrapper = build_dir / "gran_direct.exe"

        s1 = build_dir / "gran_v3_s1.exe"
        s2 = build_dir / "gran_v3_s2.exe"
        s3 = build_dir / "gran_v3_s3.exe"
        out_v3 = build_dir / "gran_v3.exe"

        r1 = subprocess.run([str(bootstrapper), str(v3_src), "-o", str(s1)])
        if r1.returncode != 0:
            raise RuntimeError(f"Gran v3 Stage-1 build failed (exit {r1.returncode})")
        r2 = subprocess.run([str(s1), str(v3_src), "-o", str(s2)])
        if r2.returncode != 0:
            raise RuntimeError(f"Gran v3 Stage-2 build failed (exit {r2.returncode})")

        if verify_selfhost:
            r3 = subprocess.run([str(s2), str(v3_src), "-o", str(s3)])
            if r3.returncode != 0:
                raise RuntimeError(f"Gran v3 Stage-3 build failed (exit {r3.returncode})")
            h2 = _sha256_file(s2)
            h3 = _sha256_file(s3)
            if h2 != h3:
                raise RuntimeError(f"Gran v3 self-hosting non-deterministe : S2 ({h2}) != S3 ({h3})")
            print(f"[OK] Gran v3.0 auto-hebergement Stage-2 == Stage-3 verifie ({s2.stat().st_size} octets, SHA-256: {h2})")

        shutil.copy2(s2, out_v3)
        return out_v3
    finally:
        os.chdir(orig_cwd)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        bootstrap_compilers(Path(__file__).resolve().parent.parent)
    else:
        sys.exit(run_gran_script(Path(sys.argv[1]), sys.argv[2:]))
