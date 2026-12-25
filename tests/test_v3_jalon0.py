"""Jalon 0 verification for Gran v3.0 native compiler (compiler_v3/)."""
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


def main() -> int:
    if not V24.exists():
        run([str(ROOT / "build" / "gran_direct.exe"), "compiler/gran_direct_compiler.gran", "-o", str(V24)])
    run([str(V24), "compiler_v3/gran_v3_main.gran", "-o", str(V3_S1)])

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        # 1. hello.gran (< 12 KB + PE32+ invariants)
        hello_exe = td_p / "hello_v3.exe"
        run([str(V3_S1), "benchmarks/hello.gran", "-o", str(hello_exe)])
        sz = hello_exe.stat().st_size
        assert sz < 12288, f"hello_v3.exe too large: {sz} bytes"
        out = run([str(hello_exe)])
        assert out.strip() == "Hello, Gran!", f"Unexpected hello output: {out!r}"

        hdrs = run(["objdump", "-h", str(hello_exe)])
        for sec in (".text", ".rdata", ".pdata", ".idata", ".reloc"):
            assert sec in hdrs, f"Missing section {sec}"
        pe_p = run(["objdump", "-p", str(hello_exe)])
        assert "0000000140000000" in pe_p, "Missing ImageBase 0x140000000"
        assert "kernel32.dll" in pe_p, "Missing kernel32.dll import"

        # 2. Arithmetic + multi-arg print
        arith_src = td_p / "arith.gran"
        arith_src.write_text('gran:\n    print("ans =", 6 * 7, -12345)\n    return 0\n', encoding="utf-8")
        arith_exe = td_p / "arith.exe"
        run([str(V3_S1), str(arith_src), "-o", str(arith_exe)])
        out2 = run([str(arith_exe)])
        assert out2.strip() == "ans = 42 -12345", f"Unexpected arith output: {out2!r}"

    print(f"[PASS] Jalon 0 Gran v3.0: hello_v3.exe = {sz} bytes (< 12 KB), PE32+ SEH/ASLR OK, arith OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
