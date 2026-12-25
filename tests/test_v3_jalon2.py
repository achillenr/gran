"""Tests & Benchmarks Jalon 2 Gran v3.0 (Micro-IR RISC + Linear Scan + IPRA + x86-64)."""
import json
import os
import statistics
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3_BIN = os.path.join(ROOT, "build", "gran_v3_s1.exe")
BASELINE_PATH = os.path.join(ROOT, "benchmarks", "baseline_v24.json")

EDGE_SRC = r"""
fn add_poly(a, b):
    return a + b

fn test_div_mod() -> int:
    let a: int = -7
    let b: int = -100
    let c: int = -17
    let d: int = 100
    let mut err: int = 0
    if a / 2 != -3: err += 1
    if a % 2 != -1: err += 2
    if b / 8 != -12: err += 4
    if b % 8 != -4: err += 8
    if c / 5 != -3: err += 16
    if c % 5 != -2: err += 32
    if d / 8 != 12: err += 64
    if d % 8 != 4: err += 128
    return err

fn test_for_range() -> int:
    let mut s: int = 0
    for i in 0..10 step 2:
        if i == 4:
            continue
        if i == 8:
            break
        s += i
    return s

gran:
    print("DIVMOD", test_div_mod())
    print("RANGE", test_for_range())
    print("POLY_I", add_poly(19, 23))
    print("POLY_F", add_poly(1.25, 2.5))
    return 0
"""

BENCH_J2_SRC = r"""
extern "kernel32.dll" fn qpc "QueryPerformanceCounter" (p: ptr) -> i32
extern "kernel32.dll" fn qpf "QueryPerformanceFrequency" (p: ptr) -> i32

struct Vec2 { x: float, y: float }
struct Vec3 { x: float, y: float, z: float }

fn fib_typed(n: int) -> int:
    if n <= 1:
        return n
    return fib_typed(n - 1) + fib_typed(n - 2)

fn fib_dyn(n):
    if n <= 1:
        return n
    return fib_dyn(n - 1) + fib_dyn(n - 2)

fn qs_sort(arr: i64[], lo: int, hi: int) -> int:
    if lo >= hi:
        return 0
    let mid: int = lo + ((hi - lo) >> 1)
    let pivot: int = arr[mid]
    let mut i: int = lo
    let mut j: int = hi
    while i <= j:
        while arr[i] < pivot:
            i += 1
        while arr[j] > pivot:
            j -= 1
        if i <= j:
            let tmp: int = arr[i]
            arr[i] = arr[j]
            arr[j] = tmp
            i += 1
            j -= 1
    if lo < j:
        qs_sort(arr, lo, j)
    if i < hi:
        qs_sort(arr, i, hi)
    return 0

fn bench_quicksort() -> int:
    let n: int = 200000
    let arr: i64[] = i64_buf(n)
    let mut seed: int = 1234567
    let mut i: int = 0
    while i < n:
        seed = (seed * 1664525 + 1013904223) & 0xFFFFFF
        arr[i] = seed
        i += 1
    qs_sort(arr, 0, n - 1)
    let mut ok: int = 1
    i = 1
    while i < n:
        if arr[i - 1] > arr[i]:
            ok = 0
            break
        i += 1
    return ok * (arr[0] + arr[50000] + arr[100000] + arr[150000] + arr[199999])

fn bench_sieve(limit: int) -> int:
    let flags: bytes = bytes(limit + 1)
    let mut p: int = 2
    while p * p <= limit:
        if flags[p] == 0:
            let mut m: int = p * p
            while m <= limit:
                flags[m] = 1
                m += p
        p += 1
    let mut count: int = 0
    let mut i: int = 2
    while i <= limit:
        if flags[i] == 0:
            count += 1
        i += 1
    return count

fn bench_int_bitwise(n: int) -> int:
    let mut acc: int = 12345
    let mut i: int = 0
    while i < n:
        acc = ((acc + i) ^ (i >> 3)) & 0x3FFFFFFF
        i += 1
    return acc

fn bench_fnv1a_run(buf: bytes, n: int) -> int:
    let mut h: int = 216613626
    let mut i: int = 0
    while i < n:
        h = ((h ^ buf[i]) * 65521) & 0x3FFFFFFF
        i += 1
    return h

fn bench_mandelbrot(size: int, max_iter: int) -> int:
    let mut count: int = 0
    let mut py: int = 0
    let inv_s: float = 1.0 / float(size)
    while py < size:
        let ci: float = -1.5 + 3.0 * float(py) * inv_s
        let mut px: int = 0
        while px < size:
            let cr: float = -2.0 + 3.0 * float(px) * inv_s
            let mut zr: float = 0.0
            let mut zi: float = 0.0
            let mut it: int = 0
            while it < max_iter:
                let zr2: float = zr * zr
                let zi2: float = zi * zi
                if zr2 + zi2 > 4.0:
                    break
                zi = 2.0 * zr * zi + ci
                zr = zr2 - zi2 + cr
                it += 1
            if it == max_iter:
                count += 1
            px += 1
        py += 1
    return count

fn bench_matmul_run(a: f64[], b: f64[], c: f64[], n: int) -> int:
    let mut i: int = 0
    while i < n:
        let row_i: int = i * n
        let mut j: int = 0
        while j < n:
            let mut sum: float = 0.0
            let mut k: int = 0
            while k < n:
                sum = sum + a[row_i + k] * b[k * n + j]
                k += 1
            c[row_i + j] = sum
            j += 1
        i += 1
    let mut total: float = 0.0
    let mut idx: int = 0
    let nn: int = n * n
    while idx < nn:
        total = total + c[idx]
        idx += 1
    return int(total)

fn bench_nbody(steps: int) -> int:
    let px: f64[] = f64_buf(5)
    let py: f64[] = f64_buf(5)
    let pz: f64[] = f64_buf(5)
    let vx: f64[] = f64_buf(5)
    let vy: f64[] = f64_buf(5)
    let vz: f64[] = f64_buf(5)
    let mass: f64[] = f64_buf(5)

    px[0] = 0.0
    py[0] = 0.0
    pz[0] = 0.0
    vx[0] = 0.0
    vy[0] = 0.0
    vz[0] = 0.0
    mass[0] = 39.47841760435743

    px[1] = 4.841431442464721
    py[1] = -1.1603200440274284
    pz[1] = -0.10362204447112311
    vx[1] = 0.606326392995832
    vy[1] = 2.81198684491626
    vz[1] = -0.02521836165988763
    mass[1] = 0.03769367487038949

    px[2] = 8.34336671824458
    py[2] = 4.124798564124305
    pz[2] = -0.4035234171143214
    vx[2] = -1.0107743461787924
    vy[2] = 1.825662371230412
    vz[2] = 0.008415761376584154
    mass[2] = 0.011286326131968767

    px[3] = 12.894369562139131
    py[3] = -15.111151401698631
    pz[3] = -0.22330757889265573
    vx[3] = 1.0827910064415354
    vy[3] = 0.8687130181696082
    vz[3] = -0.010832637401363636
    mass[3] = 0.0017237240570597112

    px[4] = 15.379697114850917
    py[4] = -25.919314609987964
    pz[4] = 0.17925877295037118
    vx[4] = 0.979090732243898
    vy[4] = 0.5946989986476762
    vz[4] = -0.034755955504078104
    mass[4] = 0.0020336868699246304

    let dt: float = 0.01
    let mut s: int = 0
    while s < steps:
        let mut i: int = 0
        while i < 5:
            let mut j: int = i + 1
            while j < 5:
                let mut d: Vec3 = Vec3(px[i] - px[j], py[i] - py[j], pz[i] - pz[j])
                let dsq: float = d.x * d.x + d.y * d.y + d.z * d.z
                let dist: float = sqrt(dsq)
                let mag: float = dt / (dsq * dist)
                let mj: float = mass[j] * mag
                let mi: float = mass[i] * mag
                vx[i] = vx[i] - d.x * mj
                vy[i] = vy[i] - d.y * mj
                vz[i] = vz[i] - d.z * mj
                vx[j] = vx[j] + d.x * mi
                vy[j] = vy[j] + d.y * mi
                vz[j] = vz[j] + d.z * mi
                j += 1
            i += 1
        let mut k: int = 0
        while k < 5:
            px[k] = px[k] + dt * vx[k]
            py[k] = py[k] + dt * vy[k]
            pz[k] = pz[k] + dt * vz[k]
            k += 1
        s += 1

    let mut energy: float = 0.0
    let mut i2: int = 0
    while i2 < 5:
        energy = energy + 0.5 * mass[i2] * (vx[i2] * vx[i2] + vy[i2] * vy[i2] + vz[i2] * vz[i2])
        let mut j2: int = i2 + 1
        while j2 < 5:
            let mut d2: Vec3 = Vec3(px[i2] - px[j2], py[i2] - py[j2], pz[i2] - pz[j2])
            let dist2: float = sqrt(d2.x * d2.x + d2.y * d2.y + d2.z * d2.z)
            energy = energy - (mass[i2] * mass[j2]) / dist2
            j2 += 1
        i2 += 1
    return int(energy * 100000.0)

fn bench_stack_struct(n: int) -> int:
    let mut sum: float = 0.0
    let mut i: int = 0
    while i < n:
        let mut p: Vec2 = Vec2(1.5, 2.5)
        p.x += 0.5
        p.y = p.y * 2.0
        sum = sum + (p.x * p.y)
        i += 1
    return int(sum)

fn bench_mini_lexer_run(src: bytes, n: int) -> int:
    let mut i: int = 0
    let mut tokens: int = 0
    while i < n:
        let c: int = src[i]
        if c == 32 or c == 10 or c == 13 or c == 9:
            i += 1
        elif (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95:
            tokens += 1
            i += 1
            while i < n:
                let c2: int = src[i]
                if (c2 >= 65 and c2 <= 90) or (c2 >= 97 and c2 <= 122) or (c2 >= 48 and c2 <= 57) or c2 == 95:
                    i += 1
                else:
                    break
        elif c >= 48 and c <= 57:
            tokens += 1
            i += 1
            while i < n:
                let c3: int = src[i]
                if c3 >= 48 and c3 <= 57:
                    i += 1
                else:
                    break
        elif c == 34:
            tokens += 1
            i += 1
            while i < n and src[i] != 34:
                i += 1
            if i < n:
                i += 1
        else:
            tokens += 1
            i += 1
    return tokens

gran:
    let freq_buf: i64[] = i64_buf(1)
    let t0_buf: i64[] = i64_buf(1)
    let t1_buf: i64[] = i64_buf(1)
    qpf(freq_buf.ptr())
    let freq: float = float(freq_buf[0])

    qpc(t0_buf.ptr())
    let c1: int = fib_typed(35)
    qpc(t1_buf.ptr())
    print("RESULT", "fib_typed", c1, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    qpc(t0_buf.ptr())
    let c2: int = fib_dyn(35)
    qpc(t1_buf.ptr())
    print("RESULT", "fib_dyn", c2, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    qpc(t0_buf.ptr())
    let c3: int = bench_quicksort()
    qpc(t1_buf.ptr())
    print("RESULT", "quicksort", c3, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    qpc(t0_buf.ptr())
    let c4: int = bench_sieve(1000000)
    qpc(t1_buf.ptr())
    print("RESULT", "sieve", c4, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    qpc(t0_buf.ptr())
    let c5: int = bench_int_bitwise(100000000)
    qpc(t1_buf.ptr())
    print("RESULT", "int_bitwise", c5, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    let n_fnv: int = 5000000
    let b_fnv: bytes = bytes(n_fnv)
    let mut bi: int = 0
    while bi < n_fnv:
        b_fnv[bi] = (bi * 31 + 17) & 255
        bi += 1
    qpc(t0_buf.ptr())
    let c6: int = bench_fnv1a_run(b_fnv, n_fnv)
    qpc(t1_buf.ptr())
    print("RESULT", "fnv1a", c6, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    qpc(t0_buf.ptr())
    let c7: int = bench_mandelbrot(800, 50)
    qpc(t1_buf.ptr())
    print("RESULT", "mandelbrot", c7, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    let mn: int = 256
    let nn: int = mn * mn
    let ma: f64[] = f64_buf(nn)
    let mb: f64[] = f64_buf(nn)
    let mc: f64[] = f64_buf(nn)
    let mut mi: int = 0
    while mi < mn:
        let mut mj: int = 0
        while mj < mn:
            ma[mi * mn + mj] = float((mi + mj) % 17) * 0.125
            mb[mi * mn + mj] = float((mi * 3 + mj) % 13) * 0.25
            mj += 1
        mi += 1
    qpc(t0_buf.ptr())
    let c8: int = bench_matmul_run(ma, mb, mc, mn)
    qpc(t1_buf.ptr())
    print("RESULT", "matmul", c8, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    qpc(t0_buf.ptr())
    let c9: int = bench_nbody(500000)
    qpc(t1_buf.ptr())
    print("RESULT", "nbody", c9, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    qpc(t0_buf.ptr())
    let c10: int = bench_stack_struct(50000000)
    qpc(t1_buf.ptr())
    print("RESULT", "stack_struct", c10, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

    let sample = "fn compute_sum(x: int, y: int) -> int:\n    let mut total = x + y * 42\n    let msg = \"hello_gran\"\n    if total >= 100:\n        return total - 1\n    return total\n"
    let slen: int = sample.length()
    let reps: int = 1250
    let total_len: int = slen * reps
    let src_buf: bytes = bytes(total_len)
    let mut ri: int = 0
    while ri < slen:
        let ch: int = ord(sample[ri])
        let mut rj: int = 0
        while rj < reps:
            src_buf[rj * slen + ri] = ch
            rj += 1
        ri += 1
    qpc(t0_buf.ptr())
    let c11: int = bench_mini_lexer_run(src_buf, total_len)
    qpc(t1_buf.ptr())
    print("RESULT", "mini_lexer", c11, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)
    return 0
"""

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)

def main():
    assert os.path.exists(V3_BIN), f"Missing {V3_BIN}"
    with open(BASELINE_PATH, "r", encoding="utf-8") as f:
        base = json.load(f)["benchmarks"]

    # 1. Edge cases
    edge_src = os.path.join(ROOT, "build", "_tmp_v3_j2_edge.gran")
    edge_exe = os.path.join(ROOT, "build", "_tmp_v3_j2_edge.exe")
    with open(edge_src, "w", encoding="utf-8") as f:
        f.write(EDGE_SRC)
    r = run([V3_BIN, edge_src, "-o", edge_exe])
    assert r.returncode == 0, f"Compile edge failed: {r.stdout}\n{r.stderr}"
    r = run([edge_exe])
    assert r.returncode == 0, f"Run edge failed (rc={r.returncode}): {r.stdout}\n{r.stderr}"
    out = r.stdout.strip()
    assert "DIVMOD 0" in out, f"div/mod failed:\n{out}"
    assert "RANGE 8" in out, f"for range failed (0+2+6=8):\n{out}"
    assert "POLY_I 42" in out, f"poly i64 failed:\n{out}"
    assert "POLY_F 3.750" in out, f"poly f64 failed:\n{out}"
    print("[PASS] Edge cases: signed div/mod, for..step+break/continue, poly i64/f64 OK")

    # 2. Numeric benchmarks (11/16)
    b_src = os.path.join(ROOT, "build", "_tmp_v3_j2_bench.gran")
    b_exe = os.path.join(ROOT, "build", "_tmp_v3_j2_bench.exe")
    with open(b_src, "w", encoding="utf-8") as f:
        f.write(BENCH_J2_SRC)
    r = run([V3_BIN, b_src, "-o", b_exe])
    assert r.returncode == 0, f"Compile bench failed: {r.stdout}\n{r.stderr}"
    b_sz = os.path.getsize(b_exe)

    # PE32+ check
    ro = run(["objdump", "-h", b_exe])
    assert ro.returncode == 0, f"objdump failed: {ro.stderr}"
    for sec in (".text", ".rdata", ".pdata", ".idata", ".reloc"):
        assert sec in ro.stdout, f"Missing PE section {sec} in {b_exe}"

    # 5 runs median
    timings = {}
    checks = {}
    for run_i in range(5):
        r = run([b_exe])
        assert r.returncode == 0, f"Run bench #{run_i} failed (rc={r.returncode}): {r.stdout}\n{r.stderr}"
        for line in r.stdout.splitlines():
            parts = line.strip().split()
            if len(parts) == 4 and parts[0] == "RESULT":
                name, chk, ms = parts[1], int(parts[2]), float(parts[3])
                checks[name] = chk
                timings.setdefault(name, []).append(ms)

    order = [
        "fib_typed", "fib_dyn", "quicksort", "sieve", "int_bitwise",
        "fnv1a", "mandelbrot", "matmul", "nbody", "stack_struct", "mini_lexer"
    ]
    print(f"\nJalon 2 Numeric Benchmarks (bench_j2.exe = {b_sz} bytes, median of 5 runs):")
    print(f"{'Benchmark':<14} | {'v2.4 (ms)':>10} | {'v3 J2 (ms)':>10} | {'C -O2 (ms)':>10} | {'v3/C':>7} | {'Checksum':>12}")
    print("-" * 78)
    for name in order:
        assert name in checks, f"Missing benchmark output: {name}"
        expected = base[name]["checksum"]
        actual = checks[name]
        assert actual == expected, f"CHECKSUM MISMATCH on {name}: got {actual}, expected {expected}"
        v3_ms = statistics.median(timings[name])
        v24_ms = base[name]["gran_ms"]
        c_ms = base[name]["c_o2_ms"]
        ratio = v3_ms / c_ms if c_ms > 0 else 0.0
        print(f"{name:<14} | {v24_ms:>10.2f} | {v3_ms:>10.2f} | {c_ms:>10.2f} | {ratio:>6.2f}x | {actual:>12} OK")

    print("\n[PASS] Jalon 2 Gran v3.0: 11/11 numeric benchmarks 100% EXACT CHECKSUMS + PE32+ OK!")

if __name__ == "__main__":
    main()
