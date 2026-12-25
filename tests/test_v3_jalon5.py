"""Tests & Benchmarks Multi-Coeur Jalon 5 Gran v3.0:
- par for natif Win32 Work-Stealing (CreateThread + lock xadd) sur mandelbrot & matmul
- --pgo-gen / --pgo-use (hot-first function layout)
- Parite langage : const global, enum, match, defer (LIFO), for x in list/buf,
  import recursif, chr/ord/int(str)/float(str), abs/min/max (cmovcc), 10 params IPRA!
"""
import os
import statistics
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3_BIN = os.path.join(ROOT, "build", "gran_v3_s1.exe")

J5_MOD_SRC = r"""
const MAGIC_OFF = 100

fn helper_10(a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, i: int, j: int) -> int:
    return a + b + c + d + e + f + g + h + i + j + MAGIC_OFF
"""

J5_SRC = r"""
import "_tmp_v3_j5_mod.gran"

enum Color:
    Red = 10
    Green = 20
    Blue = 30

fn test_defer_order(log: i64[]) -> int:
    defer:
        log[0] = log[0] * 10 + 1
    defer:
        log[0] = log[0] * 10 + 2
    log[0] = 9
    return 42

fn test_match_enum(c: int) -> int:
    let mut r: int = 0
    match c:
        Color.Red =>
            r = 101
        Color.Green =>
            r = 202
        _ =>
            r = 999
    return r

fn hot_fn(n: int) -> int:
    let mut s: int = 0
    for i in 0..n:
        s += i
    return s

fn cold_fn(x: int) -> int:
    return x + 1

gran:
    // 1. 10-param IPRA + import + top-level const
    print("P10", helper_10(1, 2, 3, 4, 5, 6, 7, 8, 9, 10))

    // 2. Defer LIFO (9 -> *10+2 = 92 -> *10+1 = 921)
    let log: i64[] = i64_buf(1)
    let dr: int = test_defer_order(log)
    print("DEFER", dr, log[0])

    // 3. Enum + Match
    print("MATCH", test_match_enum(Color.Red), test_match_enum(Color.Green), test_match_enum(Color.Blue))

    // 4. for x in list + for x in buf + dict lit non-vide
    let lst = [10, 20, 30, 40]
    let mut s1: int = 0
    for x in lst:
        s1 += x
    let d = {"a": 7, "b": 35}
    print("FORIN", s1, d["a"] + d["b"])

    // 5. chr / s[i] / int(str) / float(str) / abs / min / max
    let word = "AbC"
    let c0 = word[0]
    let c1 = chr(66)
    let pi: float = float("3.14159")
    let neg: int = int("-12345")
    print("CONV", c0 + c1, int(pi * 1000.0), neg, abs(-77), min(9, 3), max(9, 3))

    // 6. PGO hot/cold
    let mut tot: int = 0
    for k in 0..200:
        tot += hot_fn(100)
    print("PGO", tot, cold_fn(1))
    return 0
"""

PAR_BENCH_SRC = r"""
extern "kernel32.dll" fn qpc "QueryPerformanceCounter" (p: ptr) -> i32
extern "kernel32.dll" fn qpf "QueryPerformanceFrequency" (p: ptr) -> i32

fn mandelbrot_row(py: int, size: int, max_iter: int, inv_s: float) -> int:
    let ci: float = -1.5 + 3.0 * float(py) * inv_s
    let mut row_cnt: int = 0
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
            row_cnt += 1
        px += 1
    return row_cnt

fn bench_mandelbrot_par(size: int, max_iter: int) -> int:
    let counts: i64[] = i64_buf(size)
    let inv_s: float = 1.0 / float(size)
    par for py in 0..size:
        counts[py] = mandelbrot_row(py, size, max_iter, inv_s)
    let mut total: int = 0
    for r in 0..size:
        total += counts[r]
    return total

fn bench_matmul_par(a: f64[], b: f64[], c: f64[], n: int) -> int:
    par for i in 0..n:
        let row_i: int = i * n
        let mut k: int = 0
        while k < n:
            let aik: float = a[row_i + k]
            let row_k: int = k * n
            let mut j: int = 0
            while j < n:
                c[row_i + j] = c[row_i + j] + aik * b[row_k + j]
                j += 1
            k += 1
    let mut total: float = 0.0
    let nn: int = n * n
    for idx in 0..nn:
        total = total + c[idx]
    return int(total)

gran:
    let freq_buf: i64[] = i64_buf(1)
    let t0_buf: i64[] = i64_buf(1)
    let t1_buf: i64[] = i64_buf(1)
    qpf(freq_buf.ptr())
    let freq: float = float(freq_buf[0])

    qpc(t0_buf.ptr())
    let cm: int = bench_mandelbrot_par(800, 50)
    qpc(t1_buf.ptr())
    print("PAR", "mandelbrot_par", cm, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)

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
    let cmm: int = bench_matmul_par(ma, mb, mc, mn)
    qpc(t1_buf.ptr())
    print("PAR", "matmul_par", cmm, float(t1_buf[0] - t0_buf[0]) * 1000.0 / freq)
    return 0
"""

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)

def main():
    assert os.path.exists(V3_BIN), f"Missing {V3_BIN}"
    mod_p = os.path.join(ROOT, "build", "_tmp_v3_j5_mod.gran")
    src_p = os.path.join(ROOT, "build", "_tmp_v3_j5_test.gran")
    exe_gen = os.path.join(ROOT, "build", "_tmp_v3_j5_pgo_gen.exe")
    exe_use = os.path.join(ROOT, "build", "_tmp_v3_j5_pgo_use.exe")
    prof_p = os.path.join(ROOT, "gran_pgo.prof")
    if os.path.exists(prof_p):
        os.remove(prof_p)

    with open(mod_p, "w", encoding="utf-8") as f:
        f.write(J5_MOD_SRC)
    with open(src_p, "w", encoding="utf-8") as f:
        f.write(J5_SRC)

    # 1. Test --pgo-gen + langage complet
    r = run([V3_BIN, src_p, "--pgo-gen", "-o", exe_gen])
    assert r.returncode == 0, f"Compile --pgo-gen failed: {r.stdout}\n{r.stderr}"
    r = run([exe_gen])
    assert r.returncode == 0, f"Run --pgo-gen failed (rc={r.returncode}): {r.stdout}\n{r.stderr}"
    out = r.stdout.strip()
    assert "P10 155" in out, f"P10 failed:\n{out}"
    assert "DEFER 42 921" in out, f"DEFER failed:\n{out}"
    assert "MATCH 101 202 999" in out, f"MATCH failed:\n{out}"
    assert "FORIN 100 42" in out, f"FORIN failed:\n{out}"
    assert "CONV AB 3141 -12345 77 3 9" in out, f"CONV failed:\n{out}"
    assert "PGO 990000 2" in out, f"PGO failed:\n{out}"
    assert os.path.exists(prof_p) and os.path.getsize(prof_p) >= 8, "gran_pgo.prof not generated!"

    # 2. Test --pgo-use
    r = run([V3_BIN, src_p, "--pgo-use", prof_p, "-o", exe_use])
    assert r.returncode == 0, f"Compile --pgo-use failed: {r.stdout}\n{r.stderr}"
    r = run([exe_use])
    assert r.returncode == 0 and "P10 155" in r.stdout and "PGO 990000 2" in r.stdout
    os.remove(prof_p)
    print("[PASS] Jalon 5 Language Parity + --pgo-gen/--pgo-use + 10-param IPRA + import/enum/match/defer/for-in OK!")

    # 3. Test par for multi-coeur Work-Stealing (colonne multi-coeur separee!)
    par_src = os.path.join(ROOT, "build", "_tmp_v3_j5_par.gran")
    par_exe = os.path.join(ROOT, "build", "_tmp_v3_j5_par.exe")
    with open(par_src, "w", encoding="utf-8") as f:
        f.write(PAR_BENCH_SRC)
    r = run([V3_BIN, par_src, "-o", par_exe])
    assert r.returncode == 0, f"Compile par_for failed: {r.stdout}\n{r.stderr}"
    timings = {}
    checks = {}
    for _ in range(5):
        r = run([par_exe])
        assert r.returncode == 0, f"Run par_for failed (rc={r.returncode}): {r.stdout}\n{r.stderr}"
        for line in r.stdout.splitlines():
            parts = line.strip().split()
            if len(parts) == 4 and parts[0] == "PAR":
                checks[parts[1]] = int(parts[2])
                timings.setdefault(parts[1], []).append(float(parts[3]))
    assert checks["mandelbrot_par"] == 113323, f"mandelbrot_par checksum mismatch: {checks}"
    assert checks["matmul_par"] == 25164872, f"matmul_par checksum mismatch: {checks}"
    m_ms = statistics.median(timings["mandelbrot_par"])
    mm_ms = statistics.median(timings["matmul_par"])
    print(f"[PASS] Jalon 5 par for (8-thread Win32 Work-Stealing, separate multi-core column):")
    print(f"       mandelbrot_par (800x800): {m_ms:.2f} ms (checksum 113323 EXACT vs C 1-core 14.62 ms -> {m_ms/14.62:.2f}x)")
    print(f"       matmul_par     (256x256): {mm_ms:.2f} ms (checksum 25164872 EXACT vs C 1-core 9.16 ms -> {mm_ms/9.16:.2f}x)")

if __name__ == "__main__":
    main()
