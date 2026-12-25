import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

from gran import __version__


class CompilerError(Exception):
    """Erreur levée lors de la compilation native directe."""
    pass


def _find_direct_compiler(use_v3: bool = False) -> Path:
    repo_root = Path(__file__).resolve().parent.parent
    if use_v3:
        for candidate in (repo_root / "build" / "gran_v3.exe", repo_root / "gran_v3.exe"):
            if candidate.exists():
                return candidate
        raise CompilerError(
            "Compilateur Gran v3.0 introuvable (build/gran_v3.exe).\n"
            "Exécutez d'abord : python -m gran.cli bootstrap --v3 --verify-selfhost"
        )
    for candidate in (repo_root / "build" / "gran_direct.exe", repo_root / "gran_direct.exe"):
        if candidate.exists():
            return candidate
    raise CompilerError(
        "Compilateur natif introuvable (build/gran_direct.exe).\n"
        "Exécutez d'abord : make bootstrap  (ou python -m gran.cli bootstrap)"
    )


def _strip_strings_for_scan(line: str) -> str:
    """Remplace le contenu des chaînes littérales pour éviter les faux positifs sur '='."""
    out = []
    in_quote = None
    escaped = False
    for ch in line:
        if escaped:
            escaped = False
            continue
        if in_quote:
            if ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def _is_repl_declaration(block: str) -> bool:
    """Détermine si une saisie REPL est une déclaration ou affectation persistante."""
    first_line = block.lstrip().splitlines()[0].strip() if block.strip() else ""
    if not first_line:
        return False
    decl_prefixes = ("var ", "const ", "fn ", "entity ", "struct ", "enum ", "import ")
    if any(first_line.startswith(kw) for kw in decl_prefixes):
        return True
    if first_line.startswith(("if ", "while ", "for ", "print")):
        return False
    cleaned = _strip_strings_for_scan(first_line)
    # Affectation (=, +=, -=, *=, /=, %=) mais PAS ==, !=, <=, >=
    return bool(re.search(r"(?<![=!<>])=(?!=)", cleaned))


def compile_source_to_exe(
    source: Optional[str],
    output_exe_path: str,
    source_path: Optional[str] = None,
    release: bool = False,
    avx2: bool = False,
    debug: bool = False,
    target: Optional[str] = None,
    use_v3: bool = False,
    pgo_gen: bool = False,
    pgo_use: Optional[str] = None,
    dump_types: bool = False,
) -> str:
    """Compile un code source Gran en exécutable natif x86-64 pur machine (PE32+ ou Linux ELF64)."""
    direct_compiler = _find_direct_compiler(use_v3=use_v3)

    temp_src = None
    if not source_path:
        with tempfile.NamedTemporaryFile(suffix=".gran", mode="w", encoding="utf-8", delete=False) as f:
            f.write(source or "")
            temp_src = f.name
        src_file = temp_src
    else:
        src_file = source_path

    try:
        cmd = [str(direct_compiler), src_file, "-o", output_exe_path]
        if release:
            cmd.append("--release")
        if debug:
            cmd.append("--debug")
        if target:
            cmd.extend(["--target", target])
        if avx2:
            cmd.append("--avx2")
        if pgo_gen:
            cmd.append("--pgo-gen")
        if pgo_use:
            cmd.extend(["--pgo-use", pgo_use])
        if dump_types:
            cmd.append("--dump-types")
        res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            err_msg = res.stderr.strip() if res.stderr else res.stdout.strip()
            raise CompilerError(f"Échec de la compilation directe PE32+ :\n{err_msg}")
        if dump_types and res.stdout.strip():
            print(res.stdout.strip())
        return output_exe_path
    finally:
        if temp_src and Path(temp_src).exists():
            try:
                Path(temp_src).unlink()
            except OSError:
                pass


def cmd_compile(args):
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"Erreur : Le fichier '{input_path}' n'existe pas.", file=sys.stderr)
        sys.exit(1)

    target = getattr(args, "target", None)
    default_ext = ".elf" if target == "linux-x64" else ".exe"
    output_exe = Path(args.output) if args.output else input_path.with_suffix(default_ext)

    try:
        use_v3 = getattr(args, "v3", False) or (target == "linux-x64") or getattr(args, "debug", False)
        exe_path = compile_source_to_exe(
            None,
            str(output_exe),
            source_path=str(input_path.resolve()),
            release=getattr(args, "release", False),
            avx2=getattr(args, "avx2", False),
            debug=getattr(args, "debug", False),
            target=target,
            use_v3=use_v3,
            pgo_gen=getattr(args, "pgo_gen", False),
            pgo_use=getattr(args, "pgo_use", None),
            dump_types=getattr(args, "dump_types", False),
        )
        ver_lbl = "Gran v3.0" if use_v3 else "Gran"
        fmt_lbl = "ELF64 Linux" if target == "linux-x64" else "PE32+"
        print(f"[OK] Binaire exécutable {fmt_lbl} généré directement (100% {ver_lbl} pur machine) : {exe_path}")
    except CompilerError as e:
        print(f"Erreur : {e}", file=sys.stderr)
        sys.exit(1)


def cmd_run(args):
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"Erreur : Le fichier '{input_path}' n'existe pas.", file=sys.stderr)
        sys.exit(1)

    with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tmp:
        temp_exe = tmp.name

    try:
        compile_source_to_exe(
            None,
            temp_exe,
            source_path=str(input_path.resolve()),
            use_v3=getattr(args, "v3", False),
        )
        proc = subprocess.run([temp_exe] + args.extra_args)
        sys.exit(proc.returncode)
    except CompilerError as e:
        print(f"Erreur : {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        if Path(temp_exe).exists():
            try:
                Path(temp_exe).unlink()
            except OSError:
                pass


def _build_repl_program(session_decls: list, session_stmts: list, extra_stmt: str, is_top_decl: bool) -> str:
    decls = list(session_decls)
    stmts = list(session_stmts)
    if is_top_decl:
        decls.append(extra_stmt)
    else:
        stmts.append(extra_stmt)

    parts = []
    if decls:
        parts.append("\n".join(decls))
    if stmts:
        indented = []
        for s in stmts:
            for ln in s.splitlines():
                indented.append("    " + ln)
        parts.append("gran:\n" + "\n".join(indented))
    else:
        parts.append("gran:\n    var _repl_noop = 0")
    return "\n\n".join(parts) + "\n"


def cmd_repl(args):
    print("╔════════════════════════════════════════════════════════╗")
    print(f"║             Gran Interactive REPL v{__version__}               ║")
    print("║          100% Machine Natif - Zero GCC/NASM            ║")
    print("║  Tapez votre code Gran ou 'exit'/'quit' pour quitter.  ║")
    print("╚════════════════════════════════════════════════════════╝")
    session_decls = []
    session_stmts = []

    while True:
        try:
            raw_line = input("gran> ")
        except (EOFError, KeyboardInterrupt):
            print("\nAu revoir!")
            break

        line = raw_line.strip()
        if not line:
            continue
        if line.lower() in ("exit", "quit", "exit()", "quit()"):
            print("Au revoir!")
            break
        if line.lower() == "clear":
            session_decls.clear()
            session_stmts.clear()
            print("Session réinitialisée.")
            continue

        # Support des blocs multi-lignes (fn, struct, entity, enum, if, while, for)
        block_lines = [raw_line.rstrip()]
        if line.endswith(":"):
            while True:
                try:
                    cont = input("...   ")
                except (EOFError, KeyboardInterrupt):
                    break
                if not cont.strip():
                    break
                block_lines.append(cont.rstrip())
        block = "\n".join(block_lines)

        is_top_decl = any(line.startswith(kw) for kw in ("fn ", "entity ", "struct ", "enum ", "import ", "const "))
        is_decl = _is_repl_declaration(block)
        is_control = any(line.startswith(kw) for kw in ("if ", "while ", "for ", "print"))
        is_mutating_stmt = is_decl or bool(re.search(r"(\+\+|--)\s*$", line)) or ".add(" in line or ".remove(" in line

        test_block = block
        if not is_mutating_stmt and not is_control and len(block_lines) == 1:
            test_block = f"print({line})"

        candidate_source = _build_repl_program(session_decls, session_stmts, test_block, is_top_decl)

        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tmp:
            temp_exe = tmp.name

        try:
            compile_source_to_exe(candidate_source, temp_exe)
            proc = subprocess.run([temp_exe], capture_output=True, encoding="utf-8", errors="replace")
            if proc.stdout:
                print(proc.stdout, end="")
            if proc.stderr:
                print(proc.stderr, end="", file=sys.stderr)
            if proc.returncode == 0 and (is_mutating_stmt or (is_control and not line.startswith("print"))):
                if is_top_decl:
                    session_decls.append(block)
                else:
                    session_stmts.append(block)
        except Exception as e:
            if test_block != block:
                try:
                    candidate_source = _build_repl_program(session_decls, session_stmts, block, is_top_decl)
                    compile_source_to_exe(candidate_source, temp_exe)
                    proc = subprocess.run([temp_exe], capture_output=True, encoding="utf-8", errors="replace")
                    if proc.stdout:
                        print(proc.stdout, end="")
                    if proc.stderr:
                        print(proc.stderr, end="", file=sys.stderr)
                    continue
                except Exception:
                    pass
            print(f"Erreur : {e}", file=sys.stderr)
        finally:
            if Path(temp_exe).exists():
                try:
                    Path(temp_exe).unlink()
                except OSError:
                    pass


def cmd_lsp(args):
    from gran.lsp_server import run_lsp_stdio
    try:
        compiler = _find_direct_compiler(use_v3=True)
    except CompilerError as e:
        print(f"Erreur : {e}", file=sys.stderr)
        sys.exit(1)
    sys.exit(run_lsp_stdio(compiler))


def cmd_bootstrap(args):
    from gran.bootstrap import bootstrap_compilers, bootstrap_v3
    repo_root = Path(__file__).resolve().parent.parent
    try:
        if getattr(args, "v3", False):
            out = bootstrap_v3(repo_root, verify_selfhost=args.verify_selfhost)
            print(f"[OK] Compilateur auto-hébergé Gran v3.0 construit avec succès : {out}")
        else:
            bootstrap_compilers(repo_root, verify_selfhost=args.verify_selfhost)
            print("[OK] Compilateurs gran.exe et gran_direct.exe construits avec succès.")
    except Exception as e:
        print(f"Erreur lors du bootstrap : {e}", file=sys.stderr)
        sys.exit(1)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        prog="gran",
        description="Gran CLI - Compilateur Pur Machine x86-64 Natif (PE32+ sans GCC ni NASM)",
    )
    parser.add_argument("--version", action="version", version=f"gran {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    boot_parser = subparsers.add_parser("bootstrap", help="Construire les compilateurs natifs depuis les sources")
    boot_parser.add_argument(
        "--verify-selfhost",
        action="store_true",
        help="Vérifier aussi l'auto-hébergement Stage-2 == Stage-3 (SHA-256 identique)",
    )
    boot_parser.add_argument(
        "--v3",
        action="store_true",
        help="Construire et auto-héberger le compilateur natif Gran v3.0 (build/gran_v3.exe)",
    )
    boot_parser.set_defaults(func=cmd_bootstrap)

    run_parser = subparsers.add_parser("run", help="Compiler et exécuter immédiatement un fichier .gran")
    run_parser.add_argument("--v3", action="store_true", help="Utiliser le compilateur natif Gran v3.0")
    run_parser.add_argument("input_file", help="Chemin du fichier source .gran")
    run_parser.add_argument("extra_args", nargs=argparse.REMAINDER, help="Arguments à passer au programme")
    run_parser.set_defaults(func=cmd_run)

    compile_parser = subparsers.add_parser("compile", help="Compiler un fichier .gran en exécutable natif (Windows PE32+ ou Linux ELF64)")
    compile_parser.add_argument("input_file", help="Chemin du fichier source .gran")
    compile_parser.add_argument("-o", "--output", help="Chemin du fichier binaire de sortie")
    compile_parser.add_argument("--v3", action="store_true", help="Utiliser le compilateur natif Gran v3.0 (Micro-IR/AVX2)")
    compile_parser.add_argument("--target", choices=["win64", "linux-x64"], default=None, help="Cible binaire (win64 PE32+ ou linux-x64 ELF64)")
    compile_parser.add_argument("--debug", action="store_true", help="Activer bounds-checks stricts + stack trace lisible (v3)")
    compile_parser.add_argument("--release", action="store_true", help="Activer les optimisations agressives (--release)")
    compile_parser.add_argument("--avx2", action="store_true", help="Activer la vectorisation AVX2/FMA3")
    compile_parser.add_argument("--pgo-gen", action="store_true", help="Générer un binaire instrumenté PGO (v3)")
    compile_parser.add_argument("--pgo-use", help="Utiliser un profil PGO pour le layout hot-first (v3)")
    compile_parser.add_argument("--dump-types", action="store_true", help="Afficher les types/monomorphisations inférés (v3)")
    compile_parser.set_defaults(func=cmd_compile)

    repl_parser = subparsers.add_parser("repl", help="Lancer la boucle interactive REPL Gran")
    repl_parser.set_defaults(func=cmd_repl)

    lsp_parser = subparsers.add_parser("lsp", help="Lancer le serveur Language Server Protocol (JSON-RPC stdin/stdout)")
    lsp_parser.set_defaults(func=cmd_lsp)

    parsed_args = parser.parse_args()
    parsed_args.func(parsed_args)


if __name__ == "__main__":
    main()
