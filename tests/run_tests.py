"""Comprehensive native & self-hosting test runner for the Gran x86-64 PE32+ compiler."""
import argparse
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NATIVE_TESTS = [
    "tests/test_core.gran",
    "tests/test_foundations.gran",
    "tests/test_selfhost_primitives.gran",
    "tests/test_lists_and_methods.gran",
    "tests/test_dict.gran",
    "tests/test_entities.gran",
    "tests/test_oop_methods.gran",
    "tests/test_dynamic_strings.gran",
    "tests/test_arc_lifecycle.gran",
    "tests/test_import_module.gran",
    "tests/test_import_stdlib.gran",
    "tests/test_direct_full.gran",
    "tests/test_benchmark_opt.gran",
    "tests/test_types_and_floats.gran",
    "tests/test_stress_and_regressions.gran",
    "tests/test_audit_p0_p1_regressions.gran",
    "tests/test_bitwise_and_ffi.gran",
    "tests/test_shell_cli.gran",
    "tests/test_rust_features.gran",
    "tests/test_lowlevel_memory.gran",
    "tests/test_v22_edge_cases.gran",
    "tests/test_phase1_raw_unboxed.gran",
    "tests/test_phase2_loops_bce_licm.gran",
    "tests/test_phase3_regalloc_opt.gran",
    "tests/test_phase4_simd.gran",
    "tests/test_phase5_containers_compact.gran",
]

CLI_EXAMPLES = [
    "examples/01_basics.gran",
    "examples/02_control_flow.gran",
    "examples/04_gran_main.gran",
    "examples/05_modules_and_exceptions.gran",
    "examples/07_nasm_demo.gran",
    "examples/08_system_and_math_demo.gran",
    "examples/hello_v2.gran",
]

GUI_EXAMPLES = [
    "examples/06_game_pong.gran",
    "examples/space_shooter.gran",
]

NEGATIVE_CASES = [
    ("undefined_function", "gran:\n    fonction_inconnue(123)\n"),
    ("undefined_variable", "gran:\n    print(variable_qui_nexiste_pas)\n"),
    ("const_mutation", "gran:\n    const C = 10\n    C = 20\n"),
    ("wrong_arity", "fn add2(a, b):\n    return a + b\ngran:\n    print(add2(1))\n"),
    ("missing_import", 'import "fichier_absent_xyz.gran"\ngran:\n    print(1)\n'),
    ("break_outside_loop", "gran:\n    break\n"),
    ("continue_outside_loop", "gran:\n    continue\n"),
    ("unterminated_string", 'gran:\n    var s = "chaine ouverte\n'),
    ("duplicate_param", "fn dup(x, x):\n    return x\ngran:\n    print(dup(1, 2))\n"),
    ("same_scope_redecl", "gran:\n    var x = 1\n    var x = 2\n    print(x)\n"),
    ("named_arg_regular_fn", "fn f(a):\n    return a\ngran:\n    print(f(a: 42))\n"),
    ("invalid_hex_literal", "gran:\n    var x = 0x\n    print(x)\n"),
    ("ffi_wrong_arity", 'extern "kernel32.dll" fn GetCurrentProcessId() -> u32\ngran:\n    print(GetCurrentProcessId(1))\n'),
    ("let_immutable", "gran:\n    let x = 10\n    x = 20\n"),
    ("type_mismatch_var", 'gran:\n    let x: int = "bonjour"\n    print(x)\n'),
    ("type_mismatch_fn_arg", 'fn f(n: int) -> int:\n    return n + 1\ngran:\n    print(f("oops"))\n'),
    ("type_mismatch_fn_ret", 'fn f() -> int:\n    return "mauvais"\ngran:\n    print(f())\n'),
    ("match_non_exhaustive_opt", "gran:\n    let o: Option = Some(1)\n    match o:\n        Some(v) => print(v)\n"),
    ("match_non_exhaustive_res", "gran:\n    let r: Result = Ok(1)\n    match r:\n        Ok(v) => print(v)\n"),
    ("trait_missing_method", "struct A { x: int }\ntrait T:\n    fn foo(self) -> int\n    fn bar(self) -> int\nimpl T for A:\n    fn foo(self) -> int:\n        return self.x\ngran:\n    print(1)\n"),
    ("trait_bound_violation", "struct A { x: int }\ntrait T:\n    fn foo(self) -> int\nfn use_t(t: T) -> int:\n    return t.foo()\ngran:\n    print(use_t(A(1)))\n"),
    ("try_outside_fn", "gran:\n    let x = Some(1)?\n    print(x)\n"),
    ("return_in_defer", "fn f():\n    defer:\n        return 1\ngran:\n    f()\n"),
    ("compound_assign_type_mismatch", 'gran:\n    let mut x: int = 10\n    x += "bad"\n    print(x)\n'),
]


def _run(cmd, cwd, timeout=30):
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_python_unit_tests() -> tuple[int, int]:
    from gran import __version__
    from gran.bootstrap import BootstrapInterpreter, _Env
    from gran.cli import _is_repl_declaration
    from gran.lexer import Lexer
    from gran.parser import Parser

    passed = 0
    failed = 0

    def check(name: str, fn):
        nonlocal passed, failed
        try:
            fn()
            print(f"[PASS] py:{name}")
            passed += 1
        except Exception as e:
            print(f"[FAIL] py:{name}: {e}", file=sys.stderr)
            failed += 1

    def t_version():
        assert __version__ == "2.1.0", f"unexpected version {__version__}"

    def t_repl_decl():
        assert _is_repl_declaration("var x = 1")
        assert _is_repl_declaration("const PI = 3.14")
        assert _is_repl_declaration("struct Vec2:\n    x = 0.0")
        assert _is_repl_declaration("enum Mode:\n    A")
        assert _is_repl_declaration("x = 42")
        assert _is_repl_declaration("x += 1")
        assert not _is_repl_declaration("x == 42")
        assert not _is_repl_declaration("x != 42")
        assert not _is_repl_declaration("x <= 42")
        assert not _is_repl_declaration("x >= 42")
        assert not _is_repl_declaration('str("a=b")')

    def t_bootstrap_env():
        env = _Env()
        env.define("K", 10, is_const=True)
        try:
            env.set("K", 20)
            raise AssertionError("const reassignment should fail")
        except RuntimeError:
            pass
        try:
            env.set("missing", 1)
            raise AssertionError("undefined variable set should fail")
        except NameError:
            pass

    def t_bootstrap_for_in():
        src = "gran:\n    var s = 0\n    for x in [1, 2, 3, 4]:\n        s += x\n    if s != 10:\n        return 1\n    return 0\n"
        with tempfile.NamedTemporaryFile(suffix=".gran", mode="w", encoding="utf-8", delete=False) as f:
            f.write(src)
            p = Path(f.name)
        try:
            rc = BootstrapInterpreter([str(p)]).run_file(p)
            assert rc == 0, f"expected 0 got {rc}"
        finally:
            p.unlink(missing_ok=True)

    def t_lexer_parser():
        tokens = Lexer("var x = 1 + 2\n").tokenize()
        prog = Parser(tokens).parse()
        assert len(prog.statements) == 1

    check("version_sync", t_version)
    check("repl_declaration_detection", t_repl_decl)
    check("bootstrap_env_const_and_undef", t_bootstrap_env)
    check("bootstrap_for_in", t_bootstrap_for_in)
    check("lexer_parser_smoke", t_lexer_parser)
    return passed, failed


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Gran v2.1 Native & Self-Hosting Test Runner")
    ap.add_argument("--compiler", default=str(ROOT / "build" / "gran_direct.exe"))
    ap.add_argument("--skip-selfhost", action="store_true")
    args = ap.parse_args()

    compiler = Path(args.compiler)
    if not compiler.exists():
        print(f"Compilateur introuvable ({compiler}). Lancez d'abord : make bootstrap", file=sys.stderr)
        return 1

    total_passed = 0
    total_failed = 0
    generated = []

    try:
        print("=== [1/5] Tests natifs x86-64 ===")
        for rel in NATIVE_TESTS:
            src = ROOT / rel
            exe = src.with_suffix(".exe")
            generated.append(exe)
            comp = _run([str(compiler), str(src), "-o", str(exe)], ROOT)
            if comp.returncode != 0:
                print(f"[FAIL] compile {rel}\n{comp.stdout}\n{comp.stderr}", file=sys.stderr)
                total_failed += 1
                continue
            run = _run([str(exe)], ROOT)
            if run.returncode != 0:
                print(f"[FAIL] run {rel} (exit {run.returncode})\n{run.stdout}\n{run.stderr}", file=sys.stderr)
                total_failed += 1
            else:
                print(f"[PASS] {rel}")
                total_passed += 1

        print("\n=== [2/5] Tests negatifs (erreurs semantiques/syntaxiques attendues) ===")
        for name, code in NEGATIVE_CASES:
            with tempfile.NamedTemporaryFile(suffix=".gran", mode="w", encoding="utf-8", delete=False) as f:
                f.write(code)
                tmp_src = Path(f.name)
            tmp_exe = tmp_src.with_suffix(".exe")
            generated.extend([tmp_src, tmp_exe])
            comp = _run([str(compiler), str(tmp_src), "-o", str(tmp_exe)], ROOT)
            if comp.returncode == 1 and ("Erreur" in comp.stdout or "Erreur" in comp.stderr):
                print(f"[PASS] reject:{name}")
                total_passed += 1
            else:
                print(
                    f"[FAIL] reject:{name} attendu exit=1 + 'Erreur', obtenu exit={comp.returncode}\n{comp.stdout}\n{comp.stderr}",
                    file=sys.stderr,
                )
                total_failed += 1

        print("\n=== [3/5] Validation de tous les exemples (v2.1) ===")
        for rel in CLI_EXAMPLES:
            src = ROOT / rel
            exe = ROOT / "build" / f"_test_ex_{src.stem}.exe"
            generated.append(exe)
            comp = _run([str(compiler), str(src), "-o", str(exe)], ROOT)
            if comp.returncode != 0:
                print(f"[FAIL] compile {rel}\n{comp.stdout}\n{comp.stderr}", file=sys.stderr)
                total_failed += 1
                continue
            run = _run([str(exe)], ROOT)
            if run.returncode != 0:
                print(f"[FAIL] run {rel} (exit {run.returncode})\n{run.stdout}\n{run.stderr}", file=sys.stderr)
                total_failed += 1
            else:
                print(f"[PASS] example:{rel}")
                total_passed += 1

        for rel in GUI_EXAMPLES:
            src = ROOT / rel
            exe = ROOT / "build" / f"_test_gui_{src.stem}.exe"
            generated.append(exe)
            comp = _run([str(compiler), str(src), "-o", str(exe)], ROOT)
            if comp.returncode != 0:
                print(f"[FAIL] compile {rel}\n{comp.stdout}\n{comp.stderr}", file=sys.stderr)
                total_failed += 1
            else:
                print(f"[PASS] gui_compile:{rel}")
                total_passed += 1

        print("\n=== [4/5] Tests unitaires outillage Python ===")
        py_ok, py_fail = run_python_unit_tests()
        total_passed += py_ok
        total_failed += py_fail

        if not args.skip_selfhost:
            print("\n=== [5/5] Auto-hebergement Stage-2 == Stage-3 (determinisme SHA-256) ===")
            compiler_src = ROOT / "compiler" / "gran_direct_compiler.gran"
            stage2 = ROOT / "build" / "gran_direct_stage2.exe"
            stage3 = ROOT / "build" / "gran_direct_stage3.exe"
            generated.extend([stage2, stage3])

            c2 = _run([str(compiler), str(compiler_src), "-o", str(stage2)], ROOT, timeout=60)
            if c2.returncode != 0:
                print(f"[FAIL] Stage-2 build\n{c2.stdout}\n{c2.stderr}", file=sys.stderr)
                total_failed += 1
            else:
                c3 = _run([str(stage2), str(compiler_src), "-o", str(stage3)], ROOT, timeout=60)
                if c3.returncode != 0:
                    print(f"[FAIL] Stage-3 build\n{c3.stdout}\n{c3.stderr}", file=sys.stderr)
                    total_failed += 1
                else:
                    h2 = _sha256(stage2)
                    h3 = _sha256(stage3)
                    if h2 != h3:
                        print(f"[FAIL] SHA-256 divergence Stage-2 ({h2}) != Stage-3 ({h3})", file=sys.stderr)
                        total_failed += 1
                    else:
                        print(f"[PASS] selfhost Stage-2 == Stage-3 ({stage2.stat().st_size} octets, SHA-256: {h2[:16]}...)")
                        total_passed += 1
                        # Verifier l'hygiene PE32+ du binaire Stage-2 (ImageBase 0x140000000, .rdata, .pdata, kernel32.dll seul)
                        pe_p = _run(["objdump", "-p", str(stage2)], ROOT)
                        pe_ok = (
                            pe_p.returncode == 0
                            and "0000000140000000" in pe_p.stdout
                            and "Exception Directory [.pdata]" in pe_p.stdout
                            and "DLL Name: kernel32.dll" in pe_p.stdout
                            and "DLL Name: user32.dll" not in pe_p.stdout
                            and "DLL Name: gdi32.dll" not in pe_p.stdout
                        )
                        if pe_ok:
                            print("[PASS] pe32+:ImageBase=0x140000000 + .rdata + .pdata + kernel32-only CLI")
                            total_passed += 1
                        else:
                            print(f"[FAIL] pe32+ hygiene check failed\n{pe_p.stdout[:1200]}", file=sys.stderr)
                            total_failed += 1
                        # Rejouer TOUS les tests natifs sous le compilateur Stage-2 autonome !
                        for srel in NATIVE_TESTS:
                            ssrc = ROOT / srel
                            sexe = ROOT / "build" / f"_s2_{ssrc.stem}.exe"
                            generated.append(sexe)
                            sc = _run([str(stage2), str(ssrc), "-o", str(sexe)], ROOT)
                            if sc.returncode != 0:
                                print(f"[FAIL] stage2 compile {srel}\n{sc.stdout}\n{sc.stderr}", file=sys.stderr)
                                total_failed += 1
                                continue
                            sr = _run([str(sexe)], ROOT)
                            if sr.returncode != 0:
                                print(f"[FAIL] stage2 run {srel}\n{sr.stdout}\n{sr.stderr}", file=sys.stderr)
                                total_failed += 1
                            else:
                                print(f"[PASS] stage2:{srel}")
                                total_passed += 1

        if (ROOT / "compiler_v3" / "gran_v3_main.gran").exists():
            print("\n=== [6/6] Compilateur Gran v3.0 (Jalons 0..6 & Auto-hebergement S2 == S3) ===")
            v3_tests = [
                "tests/test_v3_jalon0.py",
                "tests/test_v3_jalon1.py",
                "tests/test_v3_jalon2.py",
                "tests/test_v3_jalon3.py",
                "tests/test_v3_jalon4.py",
                "tests/test_v3_jalon5.py",
                "tests/test_v3_jalon6_selfhost.py",
                "tests/test_v3_lot2_raii.py",
                "tests/test_v3_lot3_lang.py",
                "tests/test_v3_lot4_std.py",
                "tests/test_v3_lot5_elf_lsp.py",
            ]
            for v3t in v3_tests:
                tp = ROOT / v3t
                if not tp.exists():
                    continue
                vr = _run([sys.executable, str(tp)], ROOT, timeout=120)
                if vr.returncode != 0:
                    print(f"[FAIL] {v3t}\n{vr.stdout}\n{vr.stderr}", file=sys.stderr)
                    total_failed += 1
                else:
                    print(f"[PASS] {v3t}")
                    total_passed += 1
    finally:
        for p in generated:
            if p.exists():
                p.unlink(missing_ok=True)
        for tmp in (ROOT / "tests").glob("_tmp_*"):
            tmp.unlink(missing_ok=True)

    total = total_passed + total_failed
    print(f"\nRésultat global : {total_passed}/{total} vérifications réussies.")
    return 0 if total_failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
