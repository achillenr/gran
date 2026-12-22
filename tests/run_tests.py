"""Native test suite runner for the Gran x86-64 PE32+ direct compiler."""
import subprocess
import sys
from pathlib import Path

TESTS = [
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
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    root = Path(__file__).resolve().parent.parent
    compiler = root / "build" / "gran_direct.exe"
    if not compiler.exists():
        print("Compilateur introuvable (build/gran_direct.exe). Lancez d'abord : make bootstrap", file=sys.stderr)
        return 1

    failed = 0
    generated = []
    try:
        for rel in TESTS:
            src = root / rel
            exe = src.with_suffix(".exe")
            generated.append(exe)
            comp = subprocess.run([str(compiler), str(src), "-o", str(exe)], cwd=root, capture_output=True, text=True)
            if comp.returncode != 0:
                print(f"[FAIL] compile {rel}\n{comp.stdout}\n{comp.stderr}", file=sys.stderr)
                failed += 1
                continue
            run = subprocess.run([str(exe)], cwd=root, capture_output=True, text=True)
            if run.returncode != 0:
                print(f"[FAIL] run {rel} (exit {run.returncode})\n{run.stdout}\n{run.stderr}", file=sys.stderr)
                failed += 1
            else:
                print(f"[PASS] {rel}")
    finally:
        for exe in generated:
            if exe.exists():
                exe.unlink(missing_ok=True)
        for tmp in (root / "tests").glob("_tmp_*"):
            tmp.unlink(missing_ok=True)

    passed = len(TESTS) - failed
    print(f"\nRésultat : {passed}/{len(TESTS)} tests réussis.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
