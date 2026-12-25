"""Reproducible Benchmark Suite for Gran vs C (gcc -O2) vs Python 3.11.

Measures 5-run medians, verifies identical checksums, tracks binary sizes &
self-compilation time, and compares against benchmarks/baseline_v23.json.
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "benchmarks"
BUILD_DIR = ROOT / "build"
GRAN_DIRECT = BUILD_DIR / "gran_direct.exe"
BASELINE_PATH = BENCH_DIR / "baseline_v23.json"

BENCHMARKS = [
    # (name, python_scale_div, verify_py_checksum)
    ("fib_typed", 1, True),
    ("fib_dyn", 1, True),
    ("quicksort", 1, True),
    ("sieve", 1, True),
    ("int_bitwise", 10, False),   # 100M in Python ~12s/run -> run 10M x10
    ("fnv1a", 1, True),
    ("mandelbrot", 4, False),     # 800x800 in Python ~6s/run -> run 200x200 x16
    ("matmul", 1, True),
    ("nbody", 10, False),         # 500k in Python ~12s/run -> run 50k x10
    ("stack_struct", 50, False),  # 50M in Python ~15s/run -> run 1M x50
    ("entity_heap", 1, True),
    ("dict_ops", 1, True),
    ("list_ops", 1, True),
    ("string_ops", 1, True),
    ("mini_lexer", 1, True),
    ("io_binary", 1, True),
]


def run_cmd(cmd, cwd=ROOT):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"Command failed ({res.returncode}): {' '.join(map(str, cmd))}\n"
            f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res.stdout


def parse_result(stdout: str):
    for line in stdout.splitlines():
        if line.startswith("RESULT "):
            parts = line.strip().split()
            return int(parts[2]), float(parts[3])
    raise RuntimeError(f"Missing RESULT line in output:\n{stdout}")


def bench_runs(cmd, runs: int):
    times = []
    check = None
    for _ in range(runs):
        out = run_cmd(cmd)
        chk, ms = parse_result(out)
        if check is None:
            check = chk
        elif chk != check:
            raise RuntimeError(f"Non-deterministic checksum for {cmd}: {chk} vs {check}")
        times.append(ms)
    return check, statistics.median(times), min(times)


def compile_targets(extra_gran_flags, compiler_path):
    gran_exe = BENCH_DIR / "_bench_gran.exe"
    hello_exe = BENCH_DIR / "_hello.exe"
    compute_exe = BENCH_DIR / "_bench_compute.exe"
    c_exe = BENCH_DIR / "_bench_c.exe"

    run_cmd([str(compiler_path), str(BENCH_DIR / "bench_suite.gran"), "-o", str(gran_exe)] + extra_gran_flags)
    run_cmd([str(compiler_path), str(BENCH_DIR / "hello.gran"), "-o", str(hello_exe)] + extra_gran_flags)
    run_cmd([str(compiler_path), str(BENCH_DIR / "bench_compute.gran"), "-o", str(compute_exe)] + extra_gran_flags)
    run_cmd(["gcc", "-O2", str(BENCH_DIR / "bench_c.c"), "-lm", "-o", str(c_exe)])
    return gran_exe, hello_exe, compute_exe, c_exe


def measure_self_compile(runs: int, compiler_path: Path = GRAN_DIRECT):
    # Compile true Stage-2 pure-machine self-hosted compiler first, then benchmark Stage-2 -> Stage-3!
    is_v3 = "gran_v3" in compiler_path.name.lower()
    comp_src = "compiler_v3/gran_v3_main.gran" if is_v3 else "compiler/gran_direct_compiler.gran"
    stage2_exe = BENCH_DIR / "_gran_stage2.exe"
    stage3_exe = BENCH_DIR / "_gran_stage3.exe"
    run_cmd([str(compiler_path), comp_src, "-o", str(stage2_exe)])
    stage2_size = stage2_exe.stat().st_size
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        run_cmd([str(stage2_exe), comp_src, "-o", str(stage3_exe)])
        t1 = time.perf_counter()
        times.append((t1 - t0) * 1000.0)
    for p in (stage2_exe, stage3_exe):
        if p.exists():
            p.unlink()
    return statistics.median(times), stage2_size


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5, help="Number of runs per benchmark (median)")
    parser.add_argument("--save-baseline", action="store_true", help="Save results to baseline file")
    parser.add_argument("--baseline", default=str(BASELINE_PATH), help="Path to baseline JSON")
    parser.add_argument("--compiler", default=str(GRAN_DIRECT), help="Path to Gran compiler executable")
    parser.add_argument("--skip-python", action="store_true", help="Skip Python runs (use baseline values)")
    parser.add_argument("--gran-flag", action="append", default=[], help="Extra flag passed to compiler")
    parser.add_argument("--only", nargs="*", help="Run only specific benchmarks")
    args = parser.parse_args()

    base_path = Path(args.baseline)
    baseline = {}
    if base_path.exists():
        baseline = json.loads(base_path.read_text(encoding="utf-8"))

    print(f"[build] Compiling Gran & C (-O2) benchmark binaries (compiler: {args.compiler}, flags: {args.gran_flag})...")
    gran_exe, hello_exe, compute_exe, c_exe = compile_targets(args.gran_flag, Path(args.compiler))

    results = {"benchmarks": {}, "sizes": {}, "self_compile_ms": 0.0}
    selected = set(args.only) if args.only else None

    for name, py_scale, verify_py in BENCHMARKS:
        if selected and name not in selected:
            continue
        g_chk, g_med, _ = bench_runs([str(gran_exe), name], args.runs)
        c_chk, c_med, _ = bench_runs([str(c_exe), name], args.runs)
        if g_chk != c_chk:
            raise RuntimeError(f"CHECKSUM MISMATCH on {name}: Gran={g_chk} vs C={c_chk}")

        if args.skip_python and name in baseline.get("benchmarks", {}):
            py_med = baseline["benchmarks"][name]["python_ms"]
        else:
            py_runs = 3 if py_scale > 1 or name in ("matmul", "fib_typed", "fib_dyn") else args.runs
            py_cmd = [sys.executable, str(BENCH_DIR / "bench_py.py"), name]
            if py_scale > 1:
                py_cmd.append(str(py_scale))
            p_chk, py_med, _ = bench_runs(py_cmd, py_runs)
            if verify_py and p_chk != c_chk:
                raise RuntimeError(f"PYTHON CHECKSUM MISMATCH on {name}: Py={p_chk} vs C={c_chk}")

        results["benchmarks"][name] = {
            "checksum": g_chk,
            "gran_ms": round(g_med, 3),
            "c_o2_ms": round(c_med, 3),
            "python_ms": round(py_med, 3),
            "gran_vs_c": round(g_med / max(c_med, 0.001), 2),
            "py_vs_gran": round(py_med / max(g_med, 0.001), 2),
        }

    if not selected:
        sc_ms, s2_size = measure_self_compile(args.runs, Path(args.compiler))
        results["self_compile_ms"] = round(sc_ms, 1)
        results["sizes"] = {
            "hello_exe": hello_exe.stat().st_size,
            "bench_compute_exe": compute_exe.stat().st_size,
            "gran_direct_exe": s2_size,
        }

    # Print formatted comparison table
    base_b = baseline.get("benchmarks", {})
    print()
    hdr = f"{'Benchmark':<14} | {'Base v2.3':>9} | {'Gran':>9} | {'C -O2':>9} | {'Gran/C':>7} | {'Py 3.11':>10} | {'Py/Gran':>8} | {'Gain':>7}"
    print(hdr)
    print("-" * len(hdr))
    for name, d in results["benchmarks"].items():
        b_ms = base_b.get(name, {}).get("gran_ms")
        b_str = f"{b_ms:7.2f}ms" if b_ms is not None else "      n/a"
        gain_str = f"{b_ms / max(d['gran_ms'], 0.001):6.2f}x" if b_ms is not None else "    n/a"
        print(
            f"{name:<14} | {b_str:>9} | {d['gran_ms']:7.2f}ms | {d['c_o2_ms']:7.2f}ms | "
            f"{d['gran_vs_c']:6.2f}x | {d['python_ms']:8.1f}ms | {d['py_vs_gran']:7.1f}x | {gain_str:>7}"
        )

    if not selected:
        print()
        comp_label = Path(args.compiler).name
        b_sc = baseline.get("self_compile_ms")
        sc_gain = f" ({b_sc / results['self_compile_ms']:.2f}x)" if b_sc else ""
        print(f"Self-compile ({comp_label}): {results['self_compile_ms']:.1f} ms{sc_gain}")
        sz = results["sizes"]
        print(
            f"Binary sizes: hello.exe = {sz['hello_exe']/1024:.1f} KB | "
            f"bench_compute.exe = {sz['bench_compute_exe']/1024:.1f} KB | "
            f"{comp_label} = {sz['gran_direct_exe']/1024:.1f} KB"
        )

    if args.save_baseline:
        base_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(f"\n[saved] Baseline written to {base_path}")

    # Clean temporary binaries
    for p in (gran_exe, hello_exe, compute_exe, c_exe):
        if p.exists():
            p.unlink()


if __name__ == "__main__":
    main()
