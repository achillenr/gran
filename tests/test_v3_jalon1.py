"""Jalon 1 verification for Gran v3.0: full frontend, type inference, mono, layouts & escape."""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V24 = ROOT / "build" / "gran_v24.exe"
V3_S1 = ROOT / "build" / "gran_v3_s1.exe"


def run(cmd):
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FAIL {cmd}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    return res.stdout


TEST_SRC = """
struct Padded { a: u8, b: i64, c: u8, d: i32 }
soa struct Particles { x: f64, y: f64, z: f64 }
enum Color { Red, Green, Blue }

trait Printable:
    fn show(self) -> i64

fn fib_dyn(n):
    if n <= 1:
        return n
    return fib_dyn(n - 1) + fib_dyn(n - 2)

fn twice(x):
    return x + x

fn make_escaping() -> Padded:
    let q = Padded(1, 2, 3, 4)
    return q

gran:
    comptime const N = 10
    let r1 = fib_dyn(35)
    let r2 = twice(21)
    let r3 = twice(2.5)
    let mut local_p = Padded(1, 100, 2, 50)
    let s = local_p.b + local_p.d
    let op_ptr: Option[ptr] = null
    let op_bool: Option[bool] = true
    let op_i64: Option[i64] = Some(42)
    let mut acc = 0
    for i in 0..N step 2:
        acc += i
    par for j in 0..N:
        acc += j
    print(r1, r2, r3, s, acc)
"""


def main() -> int:
    run([str(V24), "compiler_v3/gran_v3_main.gran", "-o", str(V3_S1)])

    # 1. Parse + analyze full benchmarks/bench_suite.gran (492 lines!)
    out_bench = run([str(V3_S1), "benchmarks/bench_suite.gran", "--dump-types"])
    assert "ERRS 0" in out_bench, f"Errors parsing bench_suite.gran:\n{out_bench}"
    assert "MONO fib_dyn(i64)->i64" in out_bench, f"fib_dyn not monomorphized to i64!\n{out_bench}"
    assert "MONO fib_typed(i64)->i64" in out_bench, f"fib_typed missing!\n{out_bench}"
    assert "STRUCT Vec3 size 24 align 8" in out_bench, f"Vec3 layout mismatch!\n{out_bench}"

    # 2. Test struct reordering (0 padding), Niche Optimization, poly mono, SOA, Escape Analysis
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "jalon1_test.gran"
        src.write_text(TEST_SRC, encoding="utf-8")
        out = run([str(V3_S1), str(src), "--dump-types"])

    assert "ERRS 0" in out, f"Errors in jalon1_test:\n{out}"
    # Padded: u8(1)+i64(8)+u8(1)+i32(4) reordered -> b@0, d@8, a@12, c@13 => size 16 align 8 (vs 24 unoptimized!)
    assert "STRUCT Padded size 16 align 8" in out, f"Struct reordering failed!\n{out}"
    assert "FIELD b i64 off 0" in out, f"Field b offset wrong!\n{out}"
    assert "FIELD d i32 off 8" in out, f"Field d offset wrong!\n{out}"
    assert "STRUCT Particles size 24 align 8 soa 1" in out, f"SOA struct failed!\n{out}"
    # Monomorphization: fib_dyn(i64)->i64 + polymorphic twice(i64)->i64 AND twice(f64)->f64!
    assert "MONO fib_dyn(i64)->i64" in out, f"fib_dyn mono failed!\n{out}"
    assert "MONO twice(i64)->i64" in out, f"twice(i64) mono failed!\n{out}"
    assert "MONO twice(f64)->f64" in out, f"twice(f64) mono failed!\n{out}"
    # Niche Optimization: Option[ptr] size 8 niche 1, Option[bool] size 1 niche 2, Option[i64] size 16 niche 0
    assert "OPTION Option[ptr] size 8 niche 1" in out, f"Option[ptr] niche failed!\n{out}"
    assert "OPTION Option[bool] size 1 niche 2" in out, f"Option[bool] niche failed!\n{out}"
    assert "OPTION Option[i64] size 16 niche 0" in out, f"Option[i64] niche failed!\n{out}"
    # Escape Analysis: local_p=0 (stack/SROA), q=1 (escapes via return)
    assert "ESCAPE local_p 0" in out, f"Escape analysis local_p failed!\n{out}"
    assert "ESCAPE q 1" in out, f"Escape analysis q failed!\n{out}"

    print("[PASS] Jalon 1 Gran v3.0: bench_suite.gran 0 errs, fib_dyn->i64 mono, poly twice(i64/f64), struct 0-padding (16B), Option Niche (8B/1B/16B), SOA, Escape Analysis OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
