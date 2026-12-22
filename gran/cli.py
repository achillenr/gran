import argparse
import sys
import subprocess
import tempfile
from pathlib import Path

class CompilerError(Exception):
    """Erreur levée lors de la compilation native directe."""
    pass

def _find_direct_compiler() -> Path:
    repo_root = Path(__file__).resolve().parent.parent
    for candidate in (repo_root / "build" / "gran_direct.exe", repo_root / "gran_direct.exe"):
        if candidate.exists():
            return candidate
    raise CompilerError(
        "Compilateur natif introuvable (build/gran_direct.exe).\n"
        "Exécutez d'abord : make bootstrap  (ou python -m gran.cli bootstrap)"
    )


def compile_source_to_exe(source: str, output_exe_path: str, source_path: str = None, backend: str = "direct", keep_c: bool = False) -> str:
    """Compile un code source Gran en exécutable PE32+ x86-64 pur machine via gran_direct.exe."""
    direct_compiler = _find_direct_compiler()

    temp_src = None
    if not source_path:
        with tempfile.NamedTemporaryFile(suffix=".gran", mode="w", encoding="utf-8", delete=False) as f:
            f.write(source)
            temp_src = f.name
        src_file = temp_src
    else:
        src_file = source_path

    try:
        cmd = [str(direct_compiler), src_file, "-o", output_exe_path]
        res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            err_msg = res.stderr.strip() if res.stderr else res.stdout.strip()
            raise CompilerError(f"Échec de la compilation directe PE32+ :\n{err_msg}")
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

    source = input_path.read_text(encoding="utf-8")
    output_exe = Path(args.output) if args.output else input_path.with_suffix(".exe")

    try:
        exe_path = compile_source_to_exe(
            source, str(output_exe),
            source_path=str(input_path.resolve())
        )
        print(f"[OK] Binaire exécutable PE32+ généré directement (100% Gran pur machine) : {exe_path}")
    except CompilerError as e:
        print(f"Erreur : {e}", file=sys.stderr)
        sys.exit(1)

def cmd_run(args):
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"Erreur : Le fichier '{input_path}' n'existe pas.", file=sys.stderr)
        sys.exit(1)

    source = input_path.read_text(encoding="utf-8")
    with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tmp:
        temp_exe = tmp.name

    try:
        compile_source_to_exe(
            source, temp_exe,
            source_path=str(input_path.resolve())
        )
        # Exécuter l'exécutable natif directement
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

def cmd_repl(args):
    print("╔════════════════════════════════════════════════════════╗")
    print("║             Gran Interactive REPL v2.0                 ║")
    print("║          100% Machine Natif - Zero GCC/NASM            ║")
    print("║  Tapez votre code Gran ou 'exit'/'quit' pour quitter.  ║")
    print("╚════════════════════════════════════════════════════════╝")
    session_lines = []

    while True:
        try:
            line = input("gran> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAu revoir!")
            break

        if not line:
            continue
        if line.lower() in ("exit", "quit", "exit()", "quit()"):
            print("Au revoir!")
            break
        if line.lower() == "clear":
            session_lines.clear()
            print("Session réinitialisée.")
            continue

        is_decl = any(line.startswith(kw) for kw in ["var ", "const ", "fn ", "entity "]) or ("=" in line and not line.startswith("print"))

        test_line = line
        if not is_decl and not line.startswith("print"):
            test_line = f"print({line})"

        candidate_source = "\n".join(session_lines + [test_line])

        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tmp:
            temp_exe = tmp.name

        try:
            compile_source_to_exe(candidate_source, temp_exe)
            proc = subprocess.run([temp_exe], capture_output=True, text=True)
            if proc.stdout:
                print(proc.stdout, end="")
            if proc.stderr:
                print(proc.stderr, end="", file=sys.stderr)
            if proc.returncode == 0 and is_decl:
                session_lines.append(line)
        except Exception as e:
            if test_line != line:
                try:
                    candidate_source = "\n".join(session_lines + [line])
                    compile_source_to_exe(candidate_source, temp_exe)
                    proc = subprocess.run([temp_exe], capture_output=True, text=True)
                    if proc.stdout:
                        print(proc.stdout, end="")
                    if proc.stderr:
                        print(proc.stderr, end="", file=sys.stderr)
                    if proc.returncode == 0 and is_decl:
                        session_lines.append(line)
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

def cmd_bootstrap(args):
    from gran.bootstrap import bootstrap_compilers
    repo_root = Path(__file__).resolve().parent.parent
    try:
        bootstrap_compilers(repo_root)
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
        description="Gran CLI - Compilateur Pur Machine x86-64 Natif (PE32+ sans GCC ni NASM)"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Sous-commande bootstrap
    boot_parser = subparsers.add_parser("bootstrap", help="Construire gran.exe et gran_direct.exe depuis les sources")
    boot_parser.set_defaults(func=cmd_bootstrap)

    # Sous-commande run
    run_parser = subparsers.add_parser("run", help="Compiler et exécuter immédiatement un fichier .gran")
    run_parser.add_argument("input_file", help="Chemin du fichier source .gran")
    run_parser.add_argument("extra_args", nargs="*", help="Arguments à passer au programme")
    run_parser.set_defaults(func=cmd_run)

    # Sous-commande compile
    compile_parser = subparsers.add_parser("compile", help="Compiler un fichier .gran en exécutable Windows (.exe)")
    compile_parser.add_argument("input_file", help="Chemin du fichier source .gran")
    compile_parser.add_argument("-o", "--output", help="Chemin du fichier .exe de sortie")
    compile_parser.set_defaults(func=cmd_compile)

    # Sous-commande repl
    repl_parser = subparsers.add_parser("repl", help="Lancer la boucle interactive REPL Gran")
    repl_parser.set_defaults(func=cmd_repl)

    parsed_args = parser.parse_args()
    parsed_args.func(parsed_args)

if __name__ == "__main__":
    main()
