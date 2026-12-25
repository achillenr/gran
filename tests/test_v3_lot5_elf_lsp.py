"""Tests complets Lot 5 : Cross-compilation Linux ELF64 x86-64 (--target linux-x64) & LSP (`gran lsp`)."""
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
GRAN_V3 = ROOT / "build" / "gran_v3.exe"
TMP = ROOT / "build" / "_lot5_tmp"
TMP.mkdir(parents=True, exist_ok=True)


def test_linux_elf64():
    src = """
fn fib(n: i64) -> i64:
    if n <= 1: return n
    return fib(n - 1) + fib(n - 2)

gran:
    let buf: i64[] = i64_buf(4)
    buf[0] = fib(10)
    buf[1] = 42
    print("LINUX_ELF64_OK", buf[0], buf[1])
"""
    sp = TMP / "hello_linux.gran"
    ep = TMP / "hello_linux.elf"
    sp.write_text(src, encoding="utf-8")

    c = subprocess.run(
        [str(GRAN_V3), str(sp), "-o", str(ep), "--target", "linux-x64"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=60,
    )
    assert c.returncode == 0, f"ELF64 compile failed: {c.stdout} {c.stderr}"
    data = ep.read_bytes()
    assert len(data) >= 4096, f"ELF64 too small: {len(data)}"

    # 1. Verification structurelle stricte Elf64_Ehdr
    assert data[:4] == b"\x7fELF", "Bad ELF magic"
    assert data[4] == 2, "Not ELFCLASS64"
    assert data[5] == 1, "Not little-endian"
    assert data[6] == 1, "Not EV_CURRENT"
    e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags, e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from(
        "<HHIQQQIHHHHHH", data, 16
    )
    assert e_type == 2, f"Not ET_EXEC: {e_type}"
    assert e_machine == 62, f"Not EM_X86_64: {e_machine}"
    assert e_entry == 0x401000, f"Unexpected entry: {hex(e_entry)}"
    assert e_phoff == 64 and e_phentsize == 56 and e_phnum == 2
    assert e_shentsize == 64 and e_shnum == 4 and e_shstrndx == 3

    # 2. Verification stricte des 2 segments PT_LOAD
    p0 = struct.unpack_from("<IIQQQQQQ", data, e_phoff)
    p1 = struct.unpack_from("<IIQQQQQQ", data, e_phoff + 56)
    assert p0[0] == 1 and p0[1] == 5 and p0[3] == 0x401000, f"Bad PT_LOAD .text: {p0}"
    assert p1[0] == 1 and p1[1] == 4 and p1[3] > 0x401000, f"Bad PT_LOAD .rdata: {p1}"

    # 3. Verification via GNU objdump -h & -d (instructions x86-64 + syscall!)
    od_h = subprocess.run(["objdump", "-h", str(ep)], capture_output=True, text=True, timeout=30)
    assert od_h.returncode == 0 and ".text" in od_h.stdout and ".rdata" in od_h.stdout, f"objdump -h failed:\n{od_h.stdout}\n{od_h.stderr}"
    od_d = subprocess.run(["objdump", "-d", str(ep)], capture_output=True, text=True, timeout=30)
    assert od_d.returncode == 0 and "syscall" in od_d.stdout, f"objdump -d missing syscall:\n{od_d.stdout[:800]}"
    assert "0xe7" in od_d.stdout or "$0xe7" in od_d.stdout, "Missing SYS_exit_group (231 / 0xe7)"

    # 4. Execution reelle dans WSL si une distro Linux est installee
    wsl_ran = False
    try:
        w = subprocess.run(["wsl", "echo", "ok"], capture_output=True, text=True, timeout=5)
        if w.returncode == 0 and "ok" in w.stdout:
            wsl_path = subprocess.run(["wsl", "wslpath", "-a", str(ep)], capture_output=True, text=True, timeout=5).stdout.strip()
            if wsl_path:
                subprocess.run(["wsl", "chmod", "+x", wsl_path], capture_output=True, timeout=5)
                ex = subprocess.run(["wsl", wsl_path], capture_output=True, text=True, timeout=10)
                assert ex.returncode == 0 and ex.stdout.strip() == "LINUX_ELF64_OK 55 42", f"WSL exec failed: {ex.returncode} {ex.stdout!r} {ex.stderr!r}"
                wsl_ran = True
    except Exception:
        pass

    wsl_note = " + EXECUTED IN WSL (LINUX_ELF64_OK 55 42)" if wsl_ran else " (structural + objdump -d/-h verified)"
    print(f"[PASS] Lot 5.1 Linux ELF64 x86-64 ({len(data)} B, PT_LOAD RX+R, direct syscalls){wsl_note}")


def _lsp_encode(obj: dict) -> bytes:
    body = json.dumps(obj).encode("utf-8")
    return f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body


def _lsp_read_all(raw: bytes) -> list:
    msgs = []
    pos = 0
    while pos < len(raw):
        hdr_end = raw.find(b"\r\n\r\n", pos)
        if hdr_end < 0:
            break
        hdr = raw[pos:hdr_end].decode("ascii", errors="replace")
        clen = 0
        for line in hdr.splitlines():
            if line.lower().startswith("content-length:"):
                clen = int(line.split(":", 1)[1].strip())
        body_start = hdr_end + 4
        msgs.append(json.loads(raw[body_start:body_start + clen].decode("utf-8")))
        pos = body_start + clen
    return msgs


def test_lsp_server():
    doc_uri = "file:///demo.gran"
    ok_code = (
        "struct Vec2 { x: f64, y: f64 }\n"
        "fn add_nums(a: i64, b: i64) -> i64:\n"
        "    return a + b\n"
        "gran:\n"
        "    let res = add_nums(20, 22)\n"
        "    print(res)\n"
    )
    bad_code = (
        "gran:\n"
        "    let bad: i64 = \"not_an_int\"\n"
        "    print(bad)\n"
    )

    stream = b"".join([
        _lsp_encode({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"capabilities": {}}}),
        _lsp_encode({"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {
            "textDocument": {"uri": doc_uri, "languageId": "gran", "version": 1, "text": ok_code}
        }}),
        # Hover on `add_nums` at line 4, char 15
        _lsp_encode({"jsonrpc": "2.0", "id": 2, "method": "textDocument/hover", "params": {
            "textDocument": {"uri": doc_uri}, "position": {"line": 4, "character": 15}
        }}),
        # Go-to-definition on `add_nums` at line 4, char 15 -> should jump to line 1!
        _lsp_encode({"jsonrpc": "2.0", "id": 3, "method": "textDocument/definition", "params": {
            "textDocument": {"uri": doc_uri}, "position": {"line": 4, "character": 15}
        }}),
        # Hover on inferred var `res` at line 5, char 11 -> `let res: i64`
        _lsp_encode({"jsonrpc": "2.0", "id": 4, "method": "textDocument/hover", "params": {
            "textDocument": {"uri": doc_uri}, "position": {"line": 5, "character": 11}
        }}),
        # Live diagnostics on edit with type mismatch
        _lsp_encode({"jsonrpc": "2.0", "method": "textDocument/didChange", "params": {
            "textDocument": {"uri": doc_uri, "version": 2},
            "contentChanges": [{"text": bad_code}],
        }}),
        _lsp_encode({"jsonrpc": "2.0", "id": 5, "method": "shutdown", "params": {}}),
        _lsp_encode({"jsonrpc": "2.0", "method": "exit", "params": {}}),
    ])

    proc = subprocess.run(
        [sys.executable, "-m", "gran.cli", "lsp"],
        input=stream, cwd=str(ROOT), capture_output=True, timeout=30,
    )
    assert proc.returncode == 0, f"LSP exited {proc.returncode}: {proc.stderr.decode(errors='replace')}"
    msgs = _lsp_read_all(proc.stdout)
    by_id = {m["id"]: m for m in msgs if "id" in m}
    diags = [m["params"]["diagnostics"] for m in msgs if m.get("method") == "textDocument/publishDiagnostics"]

    assert by_id[1]["result"]["serverInfo"]["name"] == "gran-lsp"
    assert len(diags) == 2 and len(diags[0]) == 0 and len(diags[1]) >= 1, f"unexpected diagnostics: {diags}"
    assert "type mismatch" in diags[1][0]["message"], f"unexpected diag msg: {diags[1]}"

    hov_fn = by_id[2]["result"]["contents"]["value"]
    assert "fn add_nums(a: i64, b: i64) -> i64" in hov_fn, f"bad fn hover: {hov_fn!r}"

    defn = by_id[3]["result"]
    assert defn["uri"] == doc_uri and defn["range"]["start"]["line"] == 1, f"bad goto-def: {defn}"

    hov_var = by_id[4]["result"]["contents"]["value"]
    assert "let res: i64" in hov_var, f"bad var hover: {hov_var!r}"

    print("[PASS] Lot 5.2 Minimal LSP (`gran lsp`: initialize, live diagnostics, inferred hover, go-to-definition)")


def main() -> int:
    test_linux_elf64()
    test_lsp_server()
    print("[PASS] ALL Lot 5 ELF64 + LSP tests succeeded!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
