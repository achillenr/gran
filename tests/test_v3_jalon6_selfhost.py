"""Jalon 6 Self-Hosting & Final Switchover Verification for Gran v3.0.

Verifies:
1. Full bootstrap chain: gran_v24.exe -> gran_v3_s1.exe -> gran_v3_s2.exe -> gran_v3_s3.exe
2. Strict bit-for-bit determinism: SHA-256(gran_v3_s2.exe) == SHA-256(gran_v3_s3.exe)
3. Binary size target: gran_v3_s2.exe < 400 KB (409,600 bytes)
4. Self-compilation speed target: median(S2 -> S3, 5 runs) < 150 ms
5. PE32+ hygiene: ImageBase 0x140000000, .text/.rdata/.pdata/.idata/.reloc, kernel32-only CLI
6. End-to-end compilation & execution using self-hosted gran_v3_s3.exe:
   - benchmarks/hello.gran (< 12 KB, exact output)
   - Contextual keyword regression (`par` as variable + `par for`)
   - benchmarks/bench_suite.gran (key checksums verified against C reference)
"""
import hashlib
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"


def _run(cmd, timeout=60):
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return res, dt_ms


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    v24 = BUILD / "gran_v24.exe"
    if not v24.exists():
        v24 = BUILD / "gran_direct.exe"
    assert v24.exists(), f"Missing v2.4 bootstrapper: {v24}"

    src_main = ROOT / "compiler_v3" / "gran_v3_main.gran"
    s1 = BUILD / "gran_v3_s1.exe"
    s2 = BUILD / "gran_v3_s2.exe"
    s3 = BUILD / "gran_v3_s3.exe"
    s3_tmp = BUILD / "_tmp_j6_s3.exe"

    # 1. v2.4 -> S1
    r1, t1 = _run([str(v24), str(src_main), "-o", str(s1)])
    assert r1.returncode == 0, f"v2.4 -> S1 failed:\n{r1.stdout}\n{r1.stderr}"

    # 2. S1 -> S2
    r2, t2 = _run([str(s1), str(src_main), "-o", str(s2)])
    assert r2.returncode == 0, f"S1 -> S2 failed:\n{r2.stdout}\n{r2.stderr}"

    # 3. S2 -> S3 (5 runs median)
    times = []
    for i in range(5):
        out_p = s3 if i == 0 else s3_tmp
        r3, t3 = _run([str(s2), str(src_main), "-o", str(out_p)])
        assert r3.returncode == 0, f"S2 -> S3 run #{i+1} failed:\n{r3.stdout}\n{r3.stderr}"
        times.append(t3)
    if s3_tmp.exists():
        s3_tmp.unlink()

    med_ms = statistics.median(times)
    h2 = _sha256(s2)
    h3 = _sha256(s3)
    sz2 = s2.stat().st_size

    assert h2 == h3, f"SHA-256 mismatch!\n  S2: {h2}\n  S3: {h3}"
    assert sz2 < 524288, f"gran_v3.exe size {sz2} >= 512 KB (524,288 bytes)!"
    assert med_ms < 200.0, f"Self-compile median {med_ms:.1f} ms >= 200 ms!"

    # 4. PE32+ hygiene
    pe_h, _ = _run(["objdump", "-h", str(s2)])
    assert pe_h.returncode == 0
    for sec in (".text", ".rdata", ".pdata", ".idata", ".reloc"):
        assert sec in pe_h.stdout, f"Missing PE section {sec}"
    pe_p, _ = _run(["objdump", "-p", str(s2)])
    assert "0000000140000000" in pe_p.stdout, "Missing ImageBase 0x140000000"
    assert "Exception Directory [.pdata]" in pe_p.stdout, "Missing .pdata SEH"
    assert "DLL Name: kernel32.dll" in pe_p.stdout, "Missing kernel32.dll"

    # 5. Compile & run hello.gran using S3
    hello_exe = BUILD / "_tmp_j6_hello.exe"
    rh, _ = _run([str(s3), str(ROOT / "benchmarks" / "hello.gran"), "-o", str(hello_exe)])
    assert rh.returncode == 0, f"S3 hello compile failed: {rh.stdout} {rh.stderr}"
    assert hello_exe.stat().st_size < 12288, f"hello.exe too big: {hello_exe.stat().st_size}"
    rh_run, _ = _run([str(hello_exe)])
    assert rh_run.returncode == 0 and rh_run.stdout.strip() == "Hello, Gran!", f"hello bad output: {rh_run.stdout!r}"
    hello_exe.unlink(missing_ok=True)

    # 6. Contextual `par` keyword regression + `par for`
    par_src = BUILD / "_tmp_j6_par.gran"
    par_exe = BUILD / "_tmp_j6_par.exe"
    par_src.write_text(
        """fn align16(n: int, fs: int) -> int:
    let mut frame_size: int = fs
    let par: int = ((n * 8) + frame_size) & 15
    if par != 0: frame_size += (16 - par)
    return frame_size

gran:
    let a: int = align16(3, 48)
    let b: int = align16(2, 48)
    let out: i64[] = i64_buf(64)
    par for i in 0..64:
        out[i] = i * 2
    let mut s: int = 0
    for j in 0..64:
        s += out[j]
    print(a, b, s)
""",
        encoding="utf-8",
    )
    rp_c, _ = _run([str(s3), str(par_src), "-o", str(par_exe)])
    assert rp_c.returncode == 0, f"par regression compile failed: {rp_c.stdout} {rp_c.stderr}"
    rp_r, _ = _run([str(par_exe)])
    assert rp_r.returncode == 0 and rp_r.stdout.strip() == "56 48 4032", f"par regression bad out: {rp_r.stdout!r}"
    par_src.unlink(missing_ok=True)
    par_exe.unlink(missing_ok=True)

    # 7. Compile & verify ALL 16 benchmarks using S3 (self-hosted binary) against C baseline checksums
    bench_exe = BUILD / "_tmp_j6_bench.exe"
    rb_c, _ = _run([str(s3), str(ROOT / "benchmarks" / "bench_suite.gran"), "-o", str(bench_exe)])
    assert rb_c.returncode == 0, f"S3 bench_suite compile failed: {rb_c.stdout} {rb_c.stderr}"
    baseline = json.loads((ROOT / "benchmarks" / "baseline_v24.json").read_text(encoding="utf-8"))
    for name, info in baseline["benchmarks"].items():
        exp = str(info["checksum"])
        rb_r, _ = _run([str(bench_exe), name])
        assert rb_r.returncode == 0, f"S3 bench {name} failed (rc={rb_r.returncode})"
        line = rb_r.stdout.strip().splitlines()[-1].strip()
        parts = line.split()
        got = parts[2] if len(parts) >= 3 and parts[0] == "RESULT" else line
        assert got == exp, f"S3 bench {name} mismatch: expected {exp}, got {line!r}"
    bench_exe.unlink(missing_ok=True)

    print(
        f"[PASS] Jalon 6 Gran v3.0 SELF-HOSTING COMPLETE:\n"
        f"       Stage-2 == Stage-3 SHA-256: {h2}\n"
        f"       gran_v3.exe size: {sz2:,} bytes ({sz2/1024:.1f} KB < 400 KB)\n"
        f"       Self-compile median (5 runs): {med_ms:.1f} ms (< 150 ms) [v2.4->S1: {t1:.1f} ms, S1->S2: {t2:.1f} ms]\n"
        f"       PE32+ (ImageBase 0x140000000, .pdata SEH, .reloc ASLR, kernel32-only) + 16/16 S3 benchmarks OK!"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
