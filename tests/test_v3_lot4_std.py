"""Tests complets Lot 4 : std/utf8, std/json, std/net (TCP+HTTP/1.1 loopback), std/cli & std/time."""
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
GRAN_V3 = ROOT / "build" / "gran_v3.exe"
TMP = ROOT / "build" / "_lot4_tmp"
TMP.mkdir(parents=True, exist_ok=True)


def compile_and_run(name: str, src: str, run_args=None):
    sp = TMP / f"{name}.gran"
    ep = TMP / f"{name}.exe"
    sp.write_text(src, encoding="utf-8")
    c = subprocess.run([str(GRAN_V3), str(sp), "-o", str(ep)], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    if c.returncode != 0:
        return c, None
    r = subprocess.run([str(ep)] + (run_args or []), cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    return c, r


def test_std_utf8():
    src = """
import std.utf8

gran:
    // Encode 4 runes: 'A'(65), 'e-acute'(233), Euro(8364), Rocket(128640) -> 1+2+3+4 = 10 octets !
    let runes: i64[] = i64_buf(4)
    runes[0] = 65
    runes[1] = 233
    runes[2] = 8364
    runes[3] = 128640
    let enc: bytes = utf8.utf8_encode_runes(runes, 4)
    let ok1: bool = utf8.utf8_is_valid(enc)
    let rlen: i64 = utf8.utf8_len(enc)
    let dec: i64[] = utf8.utf8_decode_all(enc)

    // Invalid overlong sequence [0xC0, 0xAF] -> must reject!
    let bad: bytes = bytes(2)
    bad[0] = 192
    bad[1] = 175
    let ok_bad: bool = utf8.utf8_is_valid(bad)

    // Invalid surrogate U+D800 [0xED, 0xA0, 0x80] -> must reject!
    let sur: bytes = bytes(3)
    sur[0] = 237
    sur[1] = 160
    sur[2] = 128
    let ok_sur: bool = utf8.utf8_is_valid(sur)

    print(enc.length(), ok1, rlen, dec[0], dec[1], dec[2], dec[3], ok_bad, ok_sur)
"""
    c, r = compile_and_run("t_utf8", src)
    assert c.returncode == 0, f"utf8 compile failed: {c.stdout} {c.stderr}"
    assert r.returncode == 0 and r.stdout.strip() == "10 1 4 65 233 8364 128640 0 0", f"utf8 output: {r.stdout!r}"
    print("[PASS] Lot 4.1 std/utf8 (RFC 3629 validation, 1-4B rune decode/encode, overlong/surrogate rejection)")


def test_std_json():
    src = """
import std.json

gran:
    let raw: string = "{\\"name\\":\\"gran\\",\\"ver\\":3,\\"fast\\":true,\\"none\\":null,\\"nums\\":[10,-20,30],\\"esc\\":\\"a\\\\nb\\"}"
    let doc: JsonDoc = json.json_parse_str(raw)
    let root: i64 = doc.root
    let nm: string = json.json_as_str(doc, json.json_obj_get(doc, root, "name"))
    let vr: i64 = json.json_as_int(doc, json.json_obj_get(doc, root, "ver"))
    let fs: bool = json.json_as_bool(doc, json.json_obj_get(doc, root, "fast"))
    let arr: i64 = json.json_obj_get(doc, root, "nums")
    let alen: i64 = json.json_arr_len(doc, arr)
    let a1: i64 = json.json_as_int(doc, json.json_arr_get(doc, arr, 1))
    let ser: string = json.json_stringify(doc, root)
    print(doc.err, nm, vr, fs, alen, a1)
    print(ser)
"""
    c, r = compile_and_run("t_json", src)
    assert c.returncode == 0, f"json compile failed: {c.stdout} {c.stderr}"
    lines = r.stdout.strip().splitlines()
    assert r.returncode == 0 and len(lines) == 2, f"json run failed: {r.returncode} {r.stdout!r}"
    assert lines[0] == "0 gran 3 1 3 -20", f"json line0: {lines[0]!r}"
    assert '"name":"gran"' in lines[1] and '"nums":[10,-20,30]' in lines[1] and '"esc":"a\\nb"' in lines[1], f"json ser: {lines[1]!r}"
    print("[PASS] Lot 4.2 std/json (arena parser + escapes + arrays/objects/ints/bools/null + stringify)")


def test_std_net_http():
    src = """
import std.net
import std.time

gran:
    net.net_init()
    let port: i64 = 18947
    let srv: i64 = net.tcp_listen(port)
    let ok_box: i64[] = i64_buf(2)
    ok_box[0] = 0
    ok_box[1] = 0
    par for role in 0..2:
        if role == 0:
            let cl: i64 = net.tcp_accept(srv)
            let req: string = net.tcp_recv_str(cl, 2048)
            if req.length() > 10:
                ok_box[0] = 1
            let resp: string = net.http_build_response(200, "hello_from_gran_http")
            net.tcp_send_str(cl, resp)
            net.tcp_close(cl)
        else:
            time.time_sleep_ms(30)
            let body: string = net.http_get_loopback(port, "/ping")
            if body.length() > 20:
                ok_box[1] = body.length()
    net.tcp_close(srv)
    let us: i64 = net.udp_socket()
    let udp_ok: i64 = 0
    if us >= 0:
        net.tcp_close(us)
        print("NET_OK", ok_box[0], ok_box[1], 1)
    else:
        print("NET_FAIL", ok_box[0], ok_box[1], 0)
    net.net_cleanup()
"""
    c, r = compile_and_run("t_net", src)
    assert c.returncode == 0, f"net compile failed: {c.stdout} {c.stderr}"
    assert r.returncode == 0 and r.stdout.strip().startswith("NET_OK 1 "), f"net run failed: {r.returncode} {r.stdout!r}"
    parts = r.stdout.strip().split()
    assert int(parts[2]) >= 70 and parts[3] == "1", f"unexpected HTTP resp len: {r.stdout!r}"
    print("[PASS] Lot 4.3 std/net (Win32 ws2_32.dll TCP/UDP + live 127.0.0.1 HTTP/1.1 client/server)")


def test_std_cli_and_time():
    src = """
import std.cli
import std.time

gran:
    let val_opts: List[string] = ["o", "mode"]
    let ca: CliArgs = cli.cli_parse(args, val_opts)
    let v_flag: bool = cli.cli_has_flag(ca, "verbose")
    let out_v: string = cli.cli_get_opt(ca, "o", "default.exe")
    let mode_v: string = cli.cli_get_opt(ca, "mode", "dev")
    let miss_v: string = cli.cli_get_opt(ca, "missing", "fallback")
    let pcnt: i64 = cli.cli_pos_count(ca)
    let p0: string = cli.cli_pos_get(ca, 0)

    let ts: i64 = time.time_unix_secs()
    let t0: i64 = time.time_mono_us()
    time.time_sleep_ms(20)
    let t1: i64 = time.time_mono_us()
    let dt_ms: i64 = (t1 - t0) / 1000
    print(v_flag, out_v, mode_v, miss_v, pcnt, p0, ts, dt_ms)
"""
    c, r = compile_and_run("t_cli_time", src, ["--verbose", "-o", "app.exe", "--mode=release", "input.gran"])
    assert c.returncode == 0, f"cli_time compile failed: {c.stdout} {c.stderr}"
    assert r.returncode == 0, f"cli_time run failed: {r.returncode} {r.stdout!r}"
    parts = r.stdout.strip().split()
    assert parts[:6] == ["1", "app.exe", "release", "fallback", "1", "input.gran"], f"cli parts: {parts}"
    ts = int(parts[6])
    dt_ms = int(parts[7])
    now = int(time.time())
    assert abs(ts - now) < 60, f"unix timestamp drift: got {ts}, expected ~{now}"
    assert dt_ms >= 10 and dt_ms < 2000, f"monotonic sleep dt_ms out of range: {dt_ms}"
    print(f"[PASS] Lot 4.4 std/cli & std/time (CLI flags/opts/positionals, Unix epoch={ts}, mono dt={dt_ms}ms)")


def main() -> int:
    test_std_utf8()
    test_std_json()
    test_std_net_http()
    test_std_cli_and_time()
    print("[PASS] ALL Lot 4 stdlib tests succeeded!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
