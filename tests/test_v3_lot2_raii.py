"""Test empirique Lot 2 : RAII / Drop deterministe, Move/Borrow, FBIP & 0 fuite memoire."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
GRAN_V3 = ROOT / "build" / "gran_v3.exe"
SRC = ROOT / "tests" / "test_v3_memory_leaks.gran"
OUT = ROOT / "build" / "test_v3_memory_leaks.exe"


def main() -> int:
    c = subprocess.run(
        [str(GRAN_V3), str(SRC), "-o", str(OUT)],
        capture_output=True, text=True, timeout=60,
    )
    if c.returncode != 0:
        print("FAIL compile:", c.stdout, c.stderr)
        return 1
    r = subprocess.run([str(OUT)], capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    if r.returncode != 0 or "ZERO_LEAK_OK" not in r.stdout:
        print("FAIL run:", r.returncode, r.stderr)
        return 1
    print("[PASS] Lot 2 RAII / Drop / FBIP : 0 fuite memoire confirmee empiriquement !")
    return 0


if __name__ == "__main__":
    sys.exit(main())
