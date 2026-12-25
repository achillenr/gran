"""Tests complets Lot 3 : Closures, Generiques+Traits, Modules+pub, Concurrence Win32, Diagnostics & --debug."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
GRAN_V3 = ROOT / "build" / "gran_v3.exe"
TMP = ROOT / "build" / "_lot3_tmp"
TMP.mkdir(parents=True, exist_ok=True)


def compile_and_run(name: str, src: str, extra_flags=None):
    sp = TMP / f"{name}.gran"
    ep = TMP / f"{name}.exe"
    sp.write_text(src, encoding="utf-8")
    cmd = [str(GRAN_V3), str(sp), "-o", str(ep)] + (extra_flags or [])
    c = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if c.returncode != 0:
        return c, None
    r = subprocess.run([str(ep)], capture_output=True, text=True, timeout=60)
    return c, r


def test_closures_and_hof():
    src = """
fn apply_twice(f, x: i64) -> i64:
    return f(f(x))

gran:
    let k: i64 = 10
    let add_k = |x| x * 2 + k
    let r1: i64 = add_k(5)

    let block_lam = |x|:
        if x < 0:
            return -x
        return x * 3
    let r2: i64 = block_lam(-7) + block_lam(4)

    let scale: i64 = 3
    let r3: i64 = apply_twice(|v| v + scale, 10)

    let nums: List[int] = [1, 2, 3, 4, 5, 6]
    let mapped: List[int] = nums.map(|x| x * scale + 1)
    let big: List[int] = mapped.filter(|x| x >= 10)
    let total: i64 = big.reduce(0, |acc, x| acc + x)
    print(r1, r2, r3, big.length(), total)
"""
    c, r = compile_and_run("closures", src)
    assert c.returncode == 0, f"closures compile failed: {c.stdout} {c.stderr}"
    assert r.returncode == 0, f"closures run failed: {r.returncode} {r.stdout}"
    # r1=20, r2=7+12=19, r3=16, mapped=[4,7,10,13,16,19], big=[10,13,16,19] (len=4, sum=58)
    assert r.stdout.strip() == "20 19 16 4 58", f"unexpected closures output: {r.stdout!r}"
    print("[PASS] Lot 3.1 Closures / Lambdas + capture + map/filter/reduce + HOF inline")


def test_generics_and_traits():
    src = """
struct Box[T] { val: T }
struct Pair[A, B] { first: A, second: B }

trait Scorable:
    fn score(self) -> i64

struct Player { pts: i64, bonus: i64 }

impl Scorable for Player:
    fn score(self) -> i64:
        return self.pts * 2 + self.bonus

fn identity[T](x: T) -> T:
    return x

fn boost[T: Scorable](x: T) -> i64:
    return x.score() + 100

gran:
    let bi: Box[i64] = Box[i64](42)
    let bf: Box[f64] = Box[f64](3.5)
    let pr: Pair[i64, f64] = Pair[i64, f64](7, 2.25)
    let pl: Player = Player(30, 5)
    let sc: i64 = boost(pl)
    let id_i: i64 = identity[i64](123)
    print(bi.val, bf.val, pr.first, sc, id_i)
"""
    c, r = compile_and_run("generics_traits", src)
    assert c.returncode == 0, f"generics compile failed: {c.stdout} {c.stderr}"
    assert r.returncode == 0, f"generics run failed: {r.returncode} {r.stdout}"
    assert r.stdout.strip() == "42 3.500 7 165 123", f"unexpected generics output: {r.stdout!r}"

    # Negative: trait bound violation
    bad_bound = """
trait Scorable:
    fn score(self) -> i64

struct Rock { weight: i64 }

fn boost[T: Scorable](x: T) -> i64:
    return 1

gran:
    let r: Rock = Rock(10)
    print(boost(r))
"""
    c2, _ = compile_and_run("bad_trait_bound", bad_bound)
    assert c2.returncode != 0 and "trait bound 'Scorable' is not satisfied" in c2.stdout, f"expected trait bound error: {c2.stdout!r}"

    # Negative: missing trait method in impl
    bad_impl = """
trait Printable:
    fn show(self) -> i64

struct Item { id: i64 }

impl Printable for Item:
    fn other(self) -> i64:
        return self.id

gran:
    print(1)
"""
    c3, _ = compile_and_run("bad_trait_impl", bad_impl)
    assert c3.returncode != 0 and "missing trait method 'show'" in c3.stdout, f"expected missing method error: {c3.stdout!r}"
    print("[PASS] Lot 3.2 Generics (Box[T], Pair[A,B], fn[T: Trait]) + compile-time trait checks")


def test_modules_and_pub():
    mod_src = """
fn secret_mul(a: i64, b: i64) -> i64:
    return a * b

pub fn lerp_i(a: i64, b: i64, num: i64, den: i64) -> i64:
    return a + secret_mul(b - a, num) / den

pub fn clamp_i(x: i64, lo: i64, hi: i64) -> i64:
    if x < lo: return lo
    if x > hi: return hi
    return x
"""
    (TMP / "mymath.gran").write_text(mod_src, encoding="utf-8")

    ok_src = """
import mymath
from mymath import clamp_i

gran:
    let v1: i64 = mymath.lerp_i(10, 50, 1, 4)
    let v2: i64 = clamp_i(99, 0, 42)
    print(v1, v2)
"""
    c, r = compile_and_run("mod_ok", ok_src)
    assert c.returncode == 0, f"mod_ok compile failed: {c.stdout} {c.stderr}"
    assert r.returncode == 0 and r.stdout.strip() == "20 42", f"unexpected mod_ok: {r.stdout!r}"

    bad_priv = """
import mymath

gran:
    print(mymath.secret_mul(3, 4))
"""
    c2, _ = compile_and_run("mod_priv_err", bad_priv)
    assert c2.returncode != 0 and "cannot access private symbol 'secret_mul'" in c2.stdout, f"expected priv err: {c2.stdout!r}"
    print("[PASS] Lot 3.3 Modules (import mod, from mod import ..., qualified calls, pub enforcement)")


def test_concurrency():
    src = """
gran:
    // 1. AtomicI64 : 4 threads x 25 000 increments = 100 000 exact + CAS !
    let atm: ptr = atomic_new(0)
    par for t in 0..4:
        let mut i: i64 = 0
        while i < 25000:
            atomic_add(atm, 1)
            i += 1
    let sum_a: i64 = atomic_load(atm)
    let cas1: bool = atomic_cas(atm, 100000, 123456)
    let cas2: bool = atomic_cas(atm, 999, 777)
    let after_cas: i64 = atomic_load(atm)

    // 2. Mutex (Win32 SRWLOCK) : 4 threads x 5 000 increments = 20 000 exact !
    let mtx: ptr = mutex_new()
    let shared: i64[] = i64_buf(1)
    shared[0] = 0
    par for t2 in 0..4:
        let mut j: i64 = 0
        while j < 5000:
            mutex_lock(mtx)
            shared[0] = shared[0] + 1
            mutex_unlock(mtx)
            j += 1

    // 3. Channel[i64] borne (cap=4, SRWLOCK + CONDITION_VARIABLE) producteur/consommateur multi-thread !
    let ch: ptr = chan_new(4)
    let res_box: i64[] = i64_buf(1)
    res_box[0] = 0
    par for role in 0..2:
        if role == 0:
            let mut k: i64 = 1
            while k <= 50:
                chan_send(ch, k)
                k += 1
        else:
            let mut s: i64 = 0
            let mut k2: i64 = 0
            while k2 < 50:
                s += chan_recv(ch)
                k2 += 1
            res_box[0] = s

    print(sum_a, cas1, cas2, after_cas, shared[0], res_box[0])
"""
    c, r = compile_and_run("concurrency", src)
    assert c.returncode == 0, f"concurrency compile failed: {c.stdout} {c.stderr}"
    assert r.returncode == 0, f"concurrency run failed: {r.returncode} {r.stdout}"
    assert r.stdout.strip() == "100000 1 0 123456 20000 1275", f"unexpected concurrency output: {r.stdout!r}"
    print("[PASS] Lot 3.4 Concurrency (AtomicI64 lock xadd/cmpxchg, SRWLOCK Mutex, bounded Channel[T])")


def test_diagnostics_and_debug():
    # 1. Multi-error rich diagnostics with file:line:col & ^^^
    bad_types = """
gran:
    let a: i64 = "oops"
    let b: string = 12345
    print(a)
"""
    c, _ = compile_and_run("multi_err", bad_types)
    assert c.returncode != 0
    assert "multi_err.gran:" in c.stdout and "^^^" in c.stdout and c.stdout.count("error: type mismatch") == 2, f"bad diag:\n{c.stdout}"

    # 2. --debug OOB bounds-check + readable stack trace !
    oob_src = """
fn inner_oob(buf: i64[], idx: i64) -> i64:
    return buf[idx]

fn outer_fn(buf: i64[]) -> i64:
    return inner_oob(buf, 10)

gran:
    let arr: i64[] = i64_buf(4)
    arr[0] = 7
    print(outer_fn(arr))
"""
    c2, r2 = compile_and_run("dbg_oob", oob_src, ["--debug"])
    assert c2.returncode == 0, f"dbg_oob compile failed: {c2.stdout}"
    assert r2.returncode != 0, f"dbg_oob should trap OOB, got exit 0: {r2.stdout}"
    out = r2.stdout
    assert "PANIC: index out of bounds (index=10, len=4)" in out, f"missing OOB msg:\n{out}"
    assert "at inner_oob" in out and "at outer_fn" in out and "at gran:main" in out, f"missing stack trace:\n{out}"

    # 3. --debug negative index trap + explicit panic("boom")
    neg_src = """
fn boom_fn() -> i64:
    panic("explicit boom")
    return 0

gran:
    boom_fn()
"""
    c3, r3 = compile_and_run("dbg_panic", neg_src, ["--debug"])
    assert c3.returncode == 0 and r3.returncode != 0
    assert "PANIC: explicit boom" in r3.stdout and "at boom_fn" in r3.stdout, f"bad panic:\n{r3.stdout}"
    print("[PASS] Lot 3.5 Rich multi-error diagnostics (file:line:col + ^^^) & --debug OOB + stack trace")


def main() -> int:
    test_closures_and_hof()
    test_generics_and_traits()
    test_modules_and_pub()
    test_concurrency()
    test_diagnostics_and_debug()
    print("[PASS] ALL Lot 3 tests succeeded!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
