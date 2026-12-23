import math
import os
import sys
import time


class Vec2:
    __slots__ = ("x", "y")
    def __init__(self, x, y):
        self.x = x
        self.y = y


class Vec3:
    __slots__ = ("x", "y", "z")
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z


class Particle:
    def __init__(self, x, y):
        self.x = x
        self.y = y


def fib_py(n):
    if n <= 1:
        return n
    return fib_py(n - 1) + fib_py(n - 2)


def qs_sort(arr, lo, hi):
    if lo >= hi:
        return
    pivot = arr[lo + ((hi - lo) >> 1)]
    i, j = lo, hi
    while i <= j:
        while arr[i] < pivot:
            i += 1
        while arr[j] > pivot:
            j -= 1
        if i <= j:
            arr[i], arr[j] = arr[j], arr[i]
            i += 1
            j -= 1
    if lo < j:
        qs_sort(arr, lo, j)
    if i < hi:
        qs_sort(arr, i, hi)


def bench_quicksort():
    n = 200000
    arr = [0] * n
    seed = 1234567
    for i in range(n):
        seed = (seed * 1664525 + 1013904223) & 0xFFFFFF
        arr[i] = seed
    qs_sort(arr, 0, n - 1)
    ok = 1
    for i in range(1, n):
        if arr[i - 1] > arr[i]:
            ok = 0
            break
    return ok * (arr[0] + arr[50000] + arr[100000] + arr[150000] + arr[199999])


def bench_sieve(limit):
    flags = bytearray(limit + 1)
    p = 2
    while p * p <= limit:
        if flags[p] == 0:
            m = p * p
            while m <= limit:
                flags[m] = 1
                m += p
        p += 1
    count = 0
    for i in range(2, limit + 1):
        if flags[i] == 0:
            count += 1
    return count


def bench_int_bitwise(n):
    acc = 12345
    for i in range(n):
        acc = ((acc + i) ^ (i >> 3)) & 0x3FFFFFFF
    return acc


def bench_fnv1a_run(buf, n):
    h = 216613626
    for i in range(n):
        h = ((h ^ buf[i]) * 65521) & 0x3FFFFFFF
    return h


def bench_mandelbrot(size, max_iter):
    count = 0
    inv_s = 1.0 / size
    for py in range(size):
        ci = -1.5 + 3.0 * py * inv_s
        for px in range(size):
            cr = -2.0 + 3.0 * px * inv_s
            zr = 0.0
            zi = 0.0
            it = 0
            while it < max_iter:
                zr2 = zr * zr
                zi2 = zi * zi
                if zr2 + zi2 > 4.0:
                    break
                zi = 2.0 * zr * zi + ci
                zr = zr2 - zi2 + cr
                it += 1
            if it == max_iter:
                count += 1
    return count


def bench_matmul_run(a, b, c, n):
    for i in range(n):
        row_i = i * n
        for j in range(n):
            s = 0.0
            for k in range(n):
                s += a[row_i + k] * b[k * n + j]
            c[row_i + j] = s
    return int(sum(c))


def bench_nbody(steps):
    px = [0.0, 4.841431442464721, 8.34336671824458, 12.894369562139131, 15.379697114850917]
    py = [0.0, -1.1603200440274284, 4.124798564124305, -15.111151401698631, -25.919314609987964]
    pz = [0.0, -0.10362204447112311, -0.4035234171143214, -0.22330757889265573, 0.17925877295037118]
    vx = [0.0, 0.606326392995832, -1.0107743461787924, 1.0827910064415354, 0.979090732243898]
    vy = [0.0, 2.81198684491626, 1.825662371230412, 0.8687130181696082, 0.5946989986476762]
    vz = [0.0, -0.02521836165988763, 0.008415761376584154, -0.010832637401363636, -0.034755955504078104]
    mass = [39.47841760435743, 0.03769367487038949, 0.011286326131968767, 0.0017237240570597112, 0.0020336868699246304]
    dt = 0.01
    sqrt = math.sqrt
    for _ in range(steps):
        for i in range(5):
            for j in range(i + 1, 5):
                d = Vec3(px[i] - px[j], py[i] - py[j], pz[i] - pz[j])
                dsq = d.x * d.x + d.y * d.y + d.z * d.z
                dist = sqrt(dsq)
                mag = dt / (dsq * dist)
                mj = mass[j] * mag
                mi = mass[i] * mag
                vx[i] -= d.x * mj
                vy[i] -= d.y * mj
                vz[i] -= d.z * mj
                vx[j] += d.x * mi
                vy[j] += d.y * mi
                vz[j] += d.z * mi
        for k in range(5):
            px[k] += dt * vx[k]
            py[k] += dt * vy[k]
            pz[k] += dt * vz[k]
    energy = 0.0
    for i in range(5):
        energy += 0.5 * mass[i] * (vx[i] * vx[i] + vy[i] * vy[i] + vz[i] * vz[i])
        for j in range(i + 1, 5):
            d = Vec3(px[i] - px[j], py[i] - py[j], pz[i] - pz[j])
            dist = sqrt(d.x * d.x + d.y * d.y + d.z * d.z)
            energy -= (mass[i] * mass[j]) / dist
    return int(energy * 100000.0)


def bench_stack_struct(n):
    s = 0.0
    for _ in range(n):
        p = Vec2(1.5, 2.5)
        p.x += 0.5
        p.y = p.y * 2.0
        s += p.x * p.y
    return int(s)


def bench_entity_heap(n):
    s = 0.0
    for _ in range(n):
        p = Particle(1.5, 2.5)
        p.x += 0.5
        p.y = p.y * 2.0
        s += p.x * p.y
    return int(s)


def bench_dict_run(keys):
    n = len(keys)
    d = {}
    for i in range(n):
        d[keys[i]] = i
    s = 0
    for k in range(500000):
        s += d[keys[k % n]]
    for r in range(50000):
        del d[keys[r]]
    return s + len(d)


def bench_list_ops(n):
    lst = []
    for i in range(n):
        lst.append(i)
    s = 0
    for j in range(n):
        s += lst[j]
    return s


def bench_string_ops_run(text):
    rep = text.replace("gamma", "GAMMA")
    parts = rep.split("\n")
    joined = ";".join(parts)
    total = len(joined)
    for _ in range(5000):
        s = "alpha" + ":" + "beta" + ":" + "GAMMA" + ":" + "delta"
        total += len(s)
    return total


def bench_mini_lexer_run(src, n):
    i = 0
    tokens = 0
    while i < n:
        c = src[i]
        if c == 32 or c == 10 or c == 13 or c == 9:
            i += 1
        elif (65 <= c <= 90) or (97 <= c <= 122) or c == 95:
            tokens += 1
            i += 1
            while i < n:
                c2 = src[i]
                if (65 <= c2 <= 90) or (97 <= c2 <= 122) or (48 <= c2 <= 57) or c2 == 95:
                    i += 1
                else:
                    break
        elif 48 <= c <= 57:
            tokens += 1
            i += 1
            while i < n and 48 <= src[i] <= 57:
                i += 1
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


def bench_io_binary_run(buf, path):
    with open(path, "wb") as f:
        f.write(buf)
    with open(path, "rb") as f:
        rd = f.read()
    res = len(rd) + rd[0] + rd[-1]
    os.remove(path)
    return res


def main():
    if len(sys.argv) < 2:
        print("Usage: bench_py.py <name> [scale_div]")
        sys.exit(1)
    name = sys.argv[1]
    # Optional scaling for ultra-slow Python loops (time scaled proportionally)
    scale = int(sys.argv[2]) if len(sys.argv) > 2 else 1

    check = 0
    if name in ("fib_typed", "fib_dyn"):
        t0 = time.perf_counter()
        check = fib_py(35)
        t1 = time.perf_counter()
    elif name == "quicksort":
        t0 = time.perf_counter()
        check = bench_quicksort()
        t1 = time.perf_counter()
    elif name == "sieve":
        t0 = time.perf_counter()
        check = bench_sieve(1000000)
        t1 = time.perf_counter()
    elif name == "int_bitwise":
        t0 = time.perf_counter()
        check = bench_int_bitwise(100000000 // scale)
        t1 = time.perf_counter()
    elif name == "fnv1a":
        n = 5000000 // scale
        buf = bytearray(((i * 31 + 17) & 255) for i in range(n))
        t0 = time.perf_counter()
        check = bench_fnv1a_run(buf, n)
        t1 = time.perf_counter()
    elif name == "mandelbrot":
        t0 = time.perf_counter()
        check = bench_mandelbrot(800 // scale, 50)
        t1 = time.perf_counter()
    elif name == "matmul":
        n = 256
        a = [((i + j) % 17) * 0.125 for i in range(n) for j in range(n)]
        b = [((i * 3 + j) % 13) * 0.25 for i in range(n) for j in range(n)]
        c = [0.0] * (n * n)
        t0 = time.perf_counter()
        check = bench_matmul_run(a, b, c, n)
        t1 = time.perf_counter()
    elif name == "nbody":
        t0 = time.perf_counter()
        check = bench_nbody(500000 // scale)
        t1 = time.perf_counter()
    elif name == "stack_struct":
        t0 = time.perf_counter()
        check = bench_stack_struct(50000000 // scale)
        t1 = time.perf_counter()
    elif name == "entity_heap":
        t0 = time.perf_counter()
        check = bench_entity_heap(1000000)
        t1 = time.perf_counter()
    elif name == "dict_ops":
        keys = [f"k_{i}" for i in range(100000)]
        t0 = time.perf_counter()
        check = bench_dict_run(keys)
        t1 = time.perf_counter()
    elif name == "list_ops":
        t0 = time.perf_counter()
        check = bench_list_ops(500000)
        t1 = time.perf_counter()
    elif name == "string_ops":
        text = "\n".join(["alpha,beta,gamma,delta,epsilon,zeta,eta,theta"] * 4500)
        t0 = time.perf_counter()
        check = bench_string_ops_run(text)
        t1 = time.perf_counter()
    elif name == "mini_lexer":
        sample = b'fn compute_sum(x: int, y: int) -> int:\n    let mut total = x + y * 42\n    let msg = "hello_gran"\n    if total >= 100:\n        return total - 1\n    return total\n'
        src = sample * 1250
        t0 = time.perf_counter()
        check = bench_mini_lexer_run(src, len(src))
        t1 = time.perf_counter()
    elif name == "io_binary":
        sz = 10485760
        buf = bytearray([0x5A]) * sz
        buf[0] = 0x11
        buf[-1] = 0x22
        t0 = time.perf_counter()
        check = bench_io_binary_run(buf, "benchmarks\\_tmp_io_py.bin")
        t1 = time.perf_counter()
    else:
        print("Unknown benchmark:", name)
        sys.exit(1)

    elapsed_ms = (t1 - t0) * 1000.0 * (scale * scale if name == "mandelbrot" else scale)
    print(f"RESULT {name} {check} {elapsed_ms:.4f}")


if __name__ == "__main__":
    main()
