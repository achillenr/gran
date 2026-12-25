"""Tests Jalon 3 Gran v3.0 — Runtime 'plus rapide que la libc':
Slab 8-classes, Arenas, Escape Analysis vs Heap Entity, SwissTable SIMD SSE2,
List[T] monomorphise, V3Str SSE2 replace/split/join/concat_n, File I/O & CLI args.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3_BIN = os.path.join(ROOT, "build", "gran_v3_s1.exe")

J3_SRC = r"""
entity Node:
    var id: int = 0
    var val: float = 0.0

fn make_node(id: int, v: float) -> Node:
    let n = Node(id: id, val: v)
    return n

fn test_slab_escaping() -> int:
    let mut s: float = 0.0
    let mut i: int = 0
    while i < 10000:
        let n = make_node(i, float(i) * 0.5)
        s = s + n.val
        slab_free(n)
        i += 1
    return int(s)

fn test_arena() -> int:
    let a: ptr = arena_new(65536)
    let p1: ptr = arena_alloc(a, 24)
    let p2: ptr = arena_alloc(a, 40)
    arena_reset(a)
    let p3: ptr = arena_alloc(a, 24)
    let mut ok: int = 0
    if p1 == p3 and p2 != p1:
        ok = 1
    arena_free(a)
    return ok

fn test_swisstable() -> int:
    let d = {}
    let mut i: int = 0
    while i < 2000:
        d["key_" + str(i)] = i * 3
        i += 1
    // Update existant
    d["key_42"] = 999
    // Remove + re-check
    i = 0
    while i < 500:
        d.remove("key_" + str(i))
        i += 1
    let mut ok: int = 0
    if d.length() == 1500 and d["key_500"] == 1500 and d["key_1999"] == 5997 and d["key_0"] == 0:
        ok = 1
    return ok

fn test_strings_sse2() -> int:
    let s = "one-two-three-two-four"
    let r1 = s.replace("two", "TWO")
    let r2 = s.replace("two", "22222")
    let r3 = s.replace("two", "X")
    let p = r1.split("-")
    let j = p.join("|")
    let c = "a" + ":" + "b" + ":" + "c" + ":" + str(-12345)
    let mut ok: int = 0
    if r1 == "one-TWO-three-TWO-four" and r2 == "one-22222-three-22222-four" and r3 == "one-X-three-X-four":
        if p.length() == 5 and j == "one|TWO|three|TWO|four" and c == "a:b:c:-12345":
            ok = 1
    return ok

fn test_list_f64() -> int:
    let lf = []
    let mut i: int = 0
    while i < 1000:
        lf.add(float(i) * 0.5)
        i += 1
    let mut s: float = 0.0
    i = 0
    while i < lf.length():
        s = s + lf[i]
        i += 1
    return int(s)

fn test_file_io() -> int:
    let b: bytes = bytes(256)
    let mut i: int = 0
    while i < 256:
        b[i] = i & 255
        i += 1
    let path = "build\\_tmp_j3_io.bin"
    let w: int = file_write_bytes(path, b)
    let ex1: bool = file_exists(path)
    let rd: bytes = file_read_bytes(path)
    file_remove(path)
    let ex2: bool = file_exists(path)
    let mut ok: int = 0
    if w == 256 and ex1 and (not ex2) and rd.length() == 256 and rd[0] == 0 and rd[255] == 255:
        ok = 1
    return ok

gran:
    print("SLAB", test_slab_escaping())
    print("ARENA", test_arena())
    print("SWISS", test_swisstable())
    print("STR", test_strings_sse2())
    print("LISTF", test_list_f64())
    print("IO", test_file_io())
    print("ARGC", args.length(), args[1])
    return 0
"""

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)

def main():
    assert os.path.exists(V3_BIN), f"Missing {V3_BIN}"
    src_p = os.path.join(ROOT, "build", "_tmp_v3_j3_test.gran")
    exe_p = os.path.join(ROOT, "build", "_tmp_v3_j3_test.exe")
    with open(src_p, "w", encoding="utf-8") as f:
        f.write(J3_SRC)
    r = run([V3_BIN, src_p, "-o", exe_p])
    assert r.returncode == 0, f"Compile failed: {r.stdout}\n{r.stderr}"

    # PE32+ verification
    ro = run(["objdump", "-h", exe_p])
    assert ro.returncode == 0
    for sec in (".text", ".rdata", ".pdata", ".idata", ".reloc"):
        assert sec in ro.stdout, f"Missing PE section {sec}"

    r = run([exe_p, "hello_arg"])
    assert r.returncode == 0, f"Run failed (rc={r.returncode}): {r.stdout}\n{r.stderr}"
    out = r.stdout.strip()
    assert "SLAB 24997500" in out, f"SLAB failed:\n{out}"
    assert "ARENA 1" in out, f"ARENA failed:\n{out}"
    assert "SWISS 1" in out, f"SWISS failed:\n{out}"
    assert "STR 1" in out, f"STR failed:\n{out}"
    assert "LISTF 249750" in out, f"LISTF failed:\n{out}"
    assert "IO 1" in out, f"IO failed:\n{out}"
    assert "ARGC 2 hello_arg" in out, f"ARGC failed:\n{out}"
    print(f"[PASS] Jalon 3 Gran v3.0 ({os.path.getsize(exe_p)} bytes): Slab, Arena, SwissTable SIMD, SSE2 replace/split/join, List[f64], File I/O, CLI args OK!")

if __name__ == "__main__":
    main()
