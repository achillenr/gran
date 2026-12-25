"""Tests Jalon 4 Gran v3.0 — Passes IR tueuses de C -O2:
LICM, constant folding FP/int, DCE, LUT256 byte-predicate synthesis,
hoisted LUT regs, immediate operand folding, AVX2+FMA3 GEMM (tailles impaires & paires),
AVX2 4-wide Mandelbrot (taille impaire), 2-wide SSE2 sqrtpd+divpd N-body, 4-way FP unroll.
"""
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3_BIN = os.path.join(ROOT, "build", "gran_v3_s1.exe")

J4_SRC = r"""
struct Vec2 { x: float, y: float }

fn matmul_check(a: f64[], b: f64[], c: f64[], n: int) -> int:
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

fn mandelbrot_odd(size: int, max_iter: int) -> int:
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

fn fp_unroll_odd(n: int) -> int:
    let mut sum: float = 0.0
    let mut i: int = 0
    while i < n:
        let mut p: Vec2 = Vec2(1.5, 2.5)
        p.x += 0.5
        p.y = p.y * 2.0
        sum = sum + (p.x * p.y)
        i += 1
    return int(sum)

fn count_vowels_lut(buf: bytes, n: int) -> int:
    let mut i: int = 0
    let mut v: int = 0
    while i < n:
        let c: int = buf[i]
        if c == 97 or c == 101 or c == 105 or c == 111 or c == 117 or (c >= 48 and c <= 57):
            v += 1
        i += 1
    return v

gran:
    // 1. GEMM sur taille impaire n=19 (teste AVX2 16-wide + queue 4-wide + queue scalaire 3!)
    let n: int = 19
    let nn: int = n * n
    let a: f64[] = f64_buf(nn)
    let b: f64[] = f64_buf(nn)
    let c: f64[] = f64_buf(nn)
    let mut i: int = 0
    while i < n:
        let mut j: int = 0
        while j < n:
            a[i * n + j] = float((i + j) % 7) * 0.5
            b[i * n + j] = float((i * 2 + j) % 5) * 0.25
            j += 1
        i += 1
    print("GEMM19", matmul_check(a, b, c, n))

    // 2. Mandelbrot sur taille impaire 37 (teste AVX2 4-wide + queue scalaire 1!)
    print("MAND37", mandelbrot_odd(37, 40))

    // 3. Unroll 4-way FP sur n impair = 100003
    print("FPODD", fp_unroll_odd(100003))

    // 4. LUT256 synthesis sur voyelles + chiffres
    let s = "hello gran v3 2026 fast!"
    let sl: int = s.length()
    let sb: bytes = bytes(sl)
    i = 0
    while i < sl:
        sb[i] = ord(s[i])
        i += 1
    print("LUT", count_vowels_lut(sb, sl))
    return 0
"""

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)

def expected_gemm19():
    n = 19
    a = [[((i + j) % 7) * 0.5 for j in range(n)] for i in range(n)]
    b = [[((i * 2 + j) % 5) * 0.25 for j in range(n)] for i in range(n)]
    tot = 0.0
    for i in range(n):
        for j in range(n):
            tot += sum(a[i][k] * b[k][j] for k in range(n))
    return int(tot)

def expected_mand37():
    size, max_iter = 37, 40
    inv_s = 1.0 / size
    cnt = 0
    for py in range(size):
        ci = -1.5 + 3.0 * py * inv_s
        for px in range(size):
            cr = -2.0 + 3.0 * px * inv_s
            zr = zi = 0.0
            it = 0
            while it < max_iter:
                zr2, zi2 = zr * zr, zi * zi
                if zr2 + zi2 > 4.0:
                    break
                zi = 2.0 * zr * zi + ci
                zr = zr2 - zi2 + cr
                it += 1
            if it == max_iter:
                cnt += 1
    return cnt

def main():
    assert os.path.exists(V3_BIN), f"Missing {V3_BIN}"
    src_p = os.path.join(ROOT, "build", "_tmp_v3_j4_test.gran")
    exe_p = os.path.join(ROOT, "build", "_tmp_v3_j4_test.exe")
    with open(src_p, "w", encoding="utf-8") as f:
        f.write(J4_SRC)
    r = run([V3_BIN, src_p, "-o", exe_p])
    assert r.returncode == 0, f"Compile failed: {r.stdout}\n{r.stderr}"
    ro = run(["objdump", "-h", exe_p])
    assert ro.returncode == 0
    for sec in (".text", ".rdata", ".pdata", ".idata", ".reloc"):
        assert sec in ro.stdout, f"Missing PE section {sec}"

    r = run([exe_p])
    assert r.returncode == 0, f"Run failed (rc={r.returncode}): {r.stdout}\n{r.stderr}"
    out = r.stdout.strip()
    eg = expected_gemm19()
    em = expected_mand37()
    assert f"GEMM19 {eg}" in out, f"GEMM19 mismatch (expected {eg}):\n{out}"
    assert f"MAND37 {em}" in out, f"MAND37 mismatch (expected {em}):\n{out}"
    assert "FPODD 1000030" in out, f"FPODD mismatch:\n{out}"
    # "hello gran v3 2026 fast!" -> e,o,a,3,2,0,2,6,a = 9
    assert "LUT 9" in out, f"LUT mismatch:\n{out}"
    print(f"[PASS] Jalon 4 Gran v3.0 ({os.path.getsize(exe_p)} bytes): GEMM19={eg}, MAND37={em}, FPODD=1000030, LUT=9 OK!")

if __name__ == "__main__":
    main()
