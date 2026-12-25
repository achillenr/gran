"""Python 3.11 Reference — Unbiased Full-Language Benchmark Suite (12 workloads)."""
import math
import sys
import time


# 1. N-Queens (N=12)
def nq_solve(row, n, col, d1, d2):
    if row == n:
        return 1
    cnt = 0
    for c in range(n):
        k1 = row + c
        k2 = row - c + n
        if col[c] == 0 and d1[k1] == 0 and d2[k2] == 0:
            col[c] = 1
            d1[k1] = 1
            d2[k2] = 1
            cnt += nq_solve(row + 1, n, col, d1, d2)
            col[c] = 0
            d1[k1] = 0
            d2[k2] = 0
    return cnt


def bench_nqueens():
    n = 12
    return nq_solve(0, n, [0] * n, [0] * (2 * n + 2), [0] * (2 * n + 2))


# 2. Heapsort (200k) + 200k Binary Searches
def hs_sift_down(a, start, end_i):
    root = start
    while True:
        child = root * 2 + 1
        if child > end_i:
            break
        sw = root
        if a[sw] < a[child]:
            sw = child
        if child + 1 <= end_i and a[sw] < a[child + 1]:
            sw = child + 1
        if sw == root:
            break
        a[root], a[sw] = a[sw], a[root]
        root = sw


def bsearch(a, n, target):
    lo, hi = 0, n - 1
    while lo <= hi:
        mid = lo + ((hi - lo) >> 1)
        v = a[mid]
        if v == target:
            return mid
        elif v < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def bench_heapsort_bsearch():
    n = 200000
    a = [0] * n
    seed = 42
    for i in range(n):
        seed = (seed * 1664525 + 1013904223) & 2147483647
        a[i] = seed
    for st in range((n - 2) >> 1, -1, -1):
        hs_sift_down(a, st, n - 1)
    for en in range(n - 1, 0, -1):
        a[0], a[en] = a[en], a[0]
        hs_sift_down(a, 0, en - 1)
    found_sum = 0
    for q in range(n):
        tgt = a[(q * 31) % n] if (q & 1) == 0 else ((q * 7919 + 13) & 2147483647)
        pos = bsearch(a, n, tgt)
        if pos >= 0:
            found_sum += pos
    return a[0] + a[n >> 1] + a[n - 1] + found_sum


# 3. Dijkstra Shortest Path on Weighted 160x160 Grid
def pq_push(hv, hd, hlen, v, d):
    idx = hlen
    hv[idx] = v
    hd[idx] = d
    while idx > 0:
        p = (idx - 1) >> 1
        if hd[p] <= hd[idx]:
            break
        hv[p], hv[idx] = hv[idx], hv[p]
        hd[p], hd[idx] = hd[idx], hd[p]
        idx = p
    return hlen + 1


def pq_pop_fix(hv, hd, nlen):
    idx = 0
    while True:
        l = idx * 2 + 1
        if l >= nlen:
            break
        sm = l
        r = l + 1
        if r < nlen and hd[r] < hd[l]:
            sm = r
        if hd[idx] <= hd[sm]:
            break
        hv[idx], hv[sm] = hv[sm], hv[idx]
        hd[idx], hd[sm] = hd[sm], hd[idx]
        idx = sm


def bench_dijkstra_grid():
    w, h = 160, 160
    nv = w * h
    dist = [1000000000] * nv
    hv = [0] * (nv * 6)
    hd = [0] * (nv * 6)
    dist[0] = 0
    hlen = pq_push(hv, hd, 0, 0, 0)
    while hlen > 0:
        u, d = hv[0], hd[0]
        hlen -= 1
        hv[0], hd[0] = hv[hlen], hd[hlen]
        if hlen > 0:
            pq_pop_fix(hv, hd, hlen)
        if d > dist[u]:
            continue
        ux, uy = u % w, u // w
        if ux + 1 < w:
            v = u + 1
            nd = d + 1 + ((u * 2654435761 + v * 1597334677) & 63)
            if nd < dist[v]:
                dist[v] = nd
                hlen = pq_push(hv, hd, hlen, v, nd)
        if ux > 0:
            v = u - 1
            nd = d + 1 + ((u * 2654435761 + v * 1597334677) & 63)
            if nd < dist[v]:
                dist[v] = nd
                hlen = pq_push(hv, hd, hlen, v, nd)
        if uy + 1 < h:
            v = u + w
            nd = d + 1 + ((u * 2654435761 + v * 1597334677) & 63)
            if nd < dist[v]:
                dist[v] = nd
                hlen = pq_push(hv, hd, hlen, v, nd)
        if uy > 0:
            v = u - w
            nd = d + 1 + ((u * 2654435761 + v * 1597334677) & 63)
            if nd < dist[v]:
                dist[v] = nd
                hlen = pq_push(hv, hd, hlen, v, nd)
    return sum(dist)


# 4. Conway's Game of Life (256x256, 120 gens -> scaleable gens for Python if needed)
def bench_game_of_life(gens=120):
    w, h = 256, 256
    sz = w * h
    cur = bytearray(sz)
    nxt = bytearray(sz)
    seed = 20261225
    for y in range(1, h - 1):
        row = y * w
        for x in range(1, w - 1):
            seed = (seed * 1664525 + 1013904223) & 2147483647
            if ((seed >> 16) & 3) == 0:
                cur[row + x] = 1
    for _ in range(gens):
        for y in range(1, h - 1):
            r_up, r_md, r_dn = (y - 1) * w, y * w, (y + 1) * w
            for x in range(1, w - 1):
                nb = (cur[r_up + x - 1] + cur[r_up + x] + cur[r_up + x + 1]
                      + cur[r_md + x - 1] + cur[r_md + x + 1]
                      + cur[r_dn + x - 1] + cur[r_dn + x] + cur[r_dn + x + 1])
                nxt[r_md + x] = 1 if (nb == 3 or (cur[r_md + x] == 1 and nb == 2)) else 0
        cur, nxt = nxt, cur
    return sum(idx + 1 for idx, v in enumerate(cur) if v)


# 5. General Linear Solver (N=200)
def bench_lu_solve():
    n = 200
    a = [0.0] * (n * n)
    b = [0.0] * n
    x = [0.0] * n
    for i in range(n):
        row = i * n
        for j in range(n):
            a[row + j] = (20.0 + (i % 7)) if i == j else (((i * 31 + j * 17) % 19) - 9) * 0.05
        b[i] = ((i * 13 + 7) % 23) * 0.25
    for i in range(n):
        piv = i
        max_v = abs(a[i * n + i])
        for r in range(i + 1, n):
            v = abs(a[r * n + i])
            if v > max_v:
                max_v = v
                piv = r
        if piv != i:
            ri, rp = i * n, piv * n
            for c in range(i, n):
                a[ri + c], a[rp + c] = a[rp + c], a[ri + c]
            b[i], b[piv] = b[piv], b[i]
        diag = a[i * n + i]
        ri2 = i * n
        for r in range(i + 1, n):
            rr = r * n
            fac = a[rr + i] / diag
            for c in range(i + 1, n):
                a[rr + c] -= fac * a[ri2 + c]
            b[r] -= fac * b[i]
    for i in range(n - 1, -1, -1):
        s = b[i]
        ri3 = i * n
        for c in range(i + 1, n):
            s -= a[ri3 + c] * x[c]
        x[i] = s / a[ri3 + i]
    return int(sum((i + 1) * x[i] for i in range(n)) * 1000.0)


# 6. 3D Raytracer (240x180, 6 spheres)
def rt_intersect(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, out_t):
    best_t, best_i = 1e9, -1
    for k in range(6):
        ex, ey, ez = ox - sx[k], oy - sy[k], oz - sz[k]
        b = ex * dx + ey * dy + ez * dz
        c = ex * ex + ey * ey + ez * ez - sr[k] * sr[k]
        disc = b * b - c
        if disc > 0.0:
            t = -b - math.sqrt(disc)
            if 0.001 < t < best_t:
                best_t, best_i = t, k
    out_t[0] = best_t
    return best_i


def rt_trace(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, sa, depth, out_t):
    hit = rt_intersect(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, out_t)
    if hit < 0:
        return 0.05
    t = out_t[0]
    px, py, pz = ox + dx * t, oy + dy * t, oz + dz * t
    inv_r = 1.0 / sr[hit]
    nx, ny, nz = (px - sx[hit]) * inv_r, (py - sy[hit]) * inv_r, (pz - sz[hit]) * inv_r
    lx, ly, lz = 0.5773502691896258, 0.5773502691896258, -0.5773502691896258
    ndl = nx * lx + ny * ly + nz * lz
    if ndl < 0.0:
        ndl = 0.0
    shade = 0.1
    if ndl > 0.0:
        if rt_intersect(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, lx, ly, lz, sx, sy, sz, sr, out_t) < 0:
            shade += ndl * 0.9
    col = shade * sa[hit]
    if depth > 0:
        dn = dx * nx + dy * ny + dz * nz
        rx, ry, rz = dx - 2.0 * dn * nx, dy - 2.0 * dn * ny, dz - 2.0 * dn * nz
        refl = rt_trace(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, rx, ry, rz, sx, sy, sz, sr, sa, depth - 1, out_t)
        col = col * 0.7 + refl * 0.3
    return 1.0 if col > 1.0 else col


def bench_raytrace():
    sx = [0.0, -2.2, 2.0, 0.0, -0.8, 1.1]
    sy = [0.0, 0.5, -0.3, -101.5, 1.7, 1.4]
    sz = [5.0, 6.0, 4.8, 5.0, 4.2, 6.5]
    sr = [1.2, 1.0, 0.9, 100.0, 0.65, 0.8]
    sa = [0.9, 0.75, 0.85, 0.6, 0.95, 0.8]
    out_t = [0.0]
    w, h, acc = 240, 180, 0
    for py in range(h):
        vy = (0.5 - (py + 0.5) / h) * 1.5
        for px in range(w):
            vx = ((px + 0.5) / w - 0.5) * 2.0
            vz = 1.5
            inv_l = 1.0 / math.sqrt(vx * vx + vy * vy + vz * vz)
            c = rt_trace(0.0, 0.4, 0.0, vx * inv_l, vy * inv_l, vz * inv_l, sx, sy, sz, sr, sa, 1, out_t)
            acc += int(c * 255.0)
    return acc


# 7. ChaCha20 (2 MiB -> scaleable blocks for Python) + IEEE CRC32
def cc_qr(x, a, b, c, d):
    m = 0xFFFFFFFF
    va, vb, vc, vd = x[a], x[b], x[c], x[d]
    va = (va + vb) & m; vd ^= va; vd = ((vd << 16) | (vd >> 16)) & m
    vc = (vc + vd) & m; vb ^= vc; vb = ((vb << 12) | (vb >> 20)) & m
    va = (va + vb) & m; vd ^= va; vd = ((vd << 8) | (vd >> 24)) & m
    vc = (vc + vd) & m; vb ^= vc; vb = ((vb << 7) | (vb >> 25)) & m
    x[a], x[b], x[c], x[d] = va, vb, vc, vd


def bench_chacha20_crc32(scale=1):
    n_blocks = 32768 // scale
    total_bytes = n_blocks * 64
    buf = bytearray(total_bytes)
    m = 0xFFFFFFFF
    st = [1634760805, 857760878, 2036477234, 1797285236] + [((k * 2654435761 + 12345) & m) for k in range(4, 16)]
    for blk in range(n_blocks):
        st[12] = blk
        wk = st[:]
        for _ in range(10):
            cc_qr(wk, 0, 4, 8, 12); cc_qr(wk, 1, 5, 9, 13)
            cc_qr(wk, 2, 6, 10, 14); cc_qr(wk, 3, 7, 11, 15)
            cc_qr(wk, 0, 5, 10, 15); cc_qr(wk, 1, 6, 11, 12)
            cc_qr(wk, 2, 7, 8, 13); cc_qr(wk, 3, 4, 9, 14)
        base = blk * 64
        for i in range(16):
            wv = (wk[i] + st[i]) & m
            off = base + i * 4
            buf[off] = wv & 255
            buf[off + 1] = (wv >> 8) & 255
            buf[off + 2] = (wv >> 16) & 255
            buf[off + 3] = (wv >> 24) & 255
    tbl = [0] * 256
    for ti in range(256):
        c = ti
        for _ in range(8):
            c = ((c >> 1) ^ 3988292384) if (c & 1) else (c >> 1)
        tbl[ti] = c
    crc = m
    for b in buf:
        crc = tbl[(crc ^ b) & 255] ^ (crc >> 8)
    return (crc ^ m) & m


# 8. Real Escaping Heap BST (40k inserts + 80k lookups)
class BstNode:
    __slots__ = ("key", "val", "left", "right")
    def __init__(self, k, v):
        self.key = k
        self.val = v
        self.left = None
        self.right = None


def bst_insert(root, k, v):
    if root is None:
        return BstNode(k, v)
    cur = root
    while True:
        if k < cur.key:
            if cur.left is None:
                cur.left = BstNode(k, v)
                return root
            cur = cur.left
        elif k > cur.key:
            if cur.right is None:
                cur.right = BstNode(k, v)
                return root
            cur = cur.right
        else:
            cur.val = v
            return root


def bst_find(cur, k):
    while cur is not None:
        if k == cur.key:
            return cur.val
        elif k < cur.key:
            cur = cur.left
        else:
            cur = cur.right
    return 0


def bst_count(node):
    if node is None:
        return 0
    return 1 + bst_count(node.left) + bst_count(node.right)


def bench_bst_heap():
    n = 40000
    root = None
    keys = [0] * n
    seed = 1337
    for i in range(n):
        seed = (seed * 1664525 + 1013904223) & 2147483647
        keys[i] = seed
        root = bst_insert(root, seed, (i * 7 + 3) & 1023)
    found_sum = 0
    for q in range(80000):
        kq = keys[(q * 13) % n] if (q & 1) == 0 else ((q * 1103515245 + 12345) & 2147483647)
        found_sum += bst_find(root, kq)
    return found_sum + bst_count(root)


# 9. Stack Bytecode VM
def bench_bytecode_vm():
    OP_PUSH, OP_ADD, OP_SUB, OP_MUL, OP_DUP, OP_SWAP, OP_LT, OP_JZ, OP_JMP, OP_LOAD, OP_STORE, OP_MOD, OP_HALT = range(13)
    code = [0] * 64
    arg = [0] * 64
    code[0], arg[0] = OP_PUSH, 1
    code[1], arg[1] = OP_STORE, 0
    code[2], arg[2] = OP_PUSH, 0
    code[3], arg[3] = OP_STORE, 1
    code[4], arg[4] = OP_LOAD, 1
    code[5], arg[5] = OP_PUSH, 150000
    code[6] = OP_LT
    code[7], arg[7] = OP_JZ, 23
    code[8], arg[8] = OP_LOAD, 0
    code[9], arg[9] = OP_PUSH, 3
    code[10] = OP_MUL
    code[11], arg[11] = OP_LOAD, 1
    code[12] = OP_ADD
    code[13], arg[13] = OP_PUSH, 7
    code[14] = OP_ADD
    code[15], arg[15] = OP_PUSH, 1000000007
    code[16] = OP_MOD
    code[17], arg[17] = OP_STORE, 0
    code[18], arg[18] = OP_LOAD, 1
    code[19], arg[19] = OP_PUSH, 1
    code[20] = OP_ADD
    code[21], arg[21] = OP_STORE, 1
    code[22], arg[22] = OP_JMP, 4
    code[23], arg[23] = OP_LOAD, 0
    code[24] = OP_HALT

    stk = [0] * 64
    loc = [0] * 16
    sp = 0
    pc = 0
    while True:
        op, im = code[pc], arg[pc]
        pc += 1
        if op == OP_PUSH:
            stk[sp] = im; sp += 1
        elif op == OP_ADD:
            sp -= 1; stk[sp - 1] += stk[sp]
        elif op == OP_SUB:
            sp -= 1; stk[sp - 1] -= stk[sp]
        elif op == OP_MUL:
            sp -= 1; stk[sp - 1] *= stk[sp]
        elif op == OP_MOD:
            sp -= 1; stk[sp - 1] %= stk[sp]
        elif op == OP_DUP:
            stk[sp] = stk[sp - 1]; sp += 1
        elif op == OP_SWAP:
            stk[sp - 1], stk[sp - 2] = stk[sp - 2], stk[sp - 1]
        elif op == OP_LT:
            sp -= 1; stk[sp - 1] = 1 if stk[sp - 1] < stk[sp] else 0
        elif op == OP_JZ:
            sp -= 1
            if stk[sp] == 0:
                pc = im
        elif op == OP_JMP:
            pc = im
        elif op == OP_LOAD:
            stk[sp] = loc[im]; sp += 1
        elif op == OP_STORE:
            sp -= 1; loc[im] = stk[sp]
        elif op == OP_HALT:
            return stk[sp - 1]
        else:
            return 0


# 10. CSV String Parsing + Dict Aggregation (30,000 rows)
def bench_csv_parse_agg():
    keys = [f"cat_{k}" for k in range(64)]
    rows = [f"{keys[(i * 17 + 5) & 63]},{(i * 97 + 13) % 10000},{(i % 9) + 1}" for i in range(30000)]
    totals = {k: 0 for k in keys}
    for row in rows:
        c1 = row.find(",")
        c2 = row.find(",", c1 + 1)
        kid = int(row[4:c1])
        v1 = int(row[c1 + 1:c2])
        v2 = int(row[c2 + 1:])
        ks = keys[kid]
        totals[ks] += v1 * v2
    return sum((k + 1) * totals[keys[k]] for k in range(64))


# 11. Dynamic List Pipeline (200k push, filter, map, reduce)
def bench_list_pipeline():
    n = 200000
    src = []
    seed = 99991
    for _ in range(n):
        seed = (seed * 1664525 + 1013904223) & 65535
        src.append(seed)
    flt = [v for v in src if (v & 3) != 0 and v > 10000]
    for i, x in enumerate(flt):
        flt[i] = ((x * 3) ^ (x >> 2)) & 131071
    acc = sum(flt)
    return len(flt) * 1000000 + (acc % 1000000)


# 12. Binary Protocol FSM (500 KB stream)
def bench_protocol_fsm():
    cap = 520000
    stream = bytearray(cap)
    pos = 0
    seed = 777
    while pos + 24 < cap:
        seed = (seed * 1664525 + 1013904223) & 2147483647
        ptype = (seed & 3) + 1
        plen = ((seed >> 4) & 15) + 1
        stream[pos] = 170
        stream[pos + 1] = ptype
        stream[pos + 2] = plen
        x = ptype ^ plen
        for j in range(plen):
            b = (seed + j * 31) & 255
            stream[pos + 3 + j] = b
            x ^= b
        if ((seed >> 12) & 15) == 0:
            x ^= 1
        stream[pos + 3 + plen] = x & 255
        pos += 4 + plen
    st = pkt_type = pkt_len = ppos = xor_acc = pkt_sum = valid_pkts = total_payload = t1 = t2 = t3 = t4 = 0
    for i in range(pos):
        b = stream[i]
        if st == 0:
            if b == 170:
                st = 1
        elif st == 1:
            if 1 <= b <= 4:
                pkt_type = b; xor_acc = b; st = 2
            else:
                st = 0
        elif st == 2:
            if 1 <= b <= 16:
                pkt_len = b; ppos = 0; pkt_sum = 0; xor_acc ^= b; st = 3
            else:
                st = 0
        elif st == 3:
            pkt_sum += b; xor_acc ^= b; ppos += 1
            if ppos >= pkt_len:
                st = 4
        elif st == 4:
            if b == (xor_acc & 255):
                valid_pkts += 1
                total_payload += pkt_sum
                if pkt_type == 1: t1 += 1
                elif pkt_type == 2: t2 += 1
                elif pkt_type == 3: t3 += 1
                else: t4 += 1
                st = 0; pkt_sum = 0; xor_acc = 0
            else:
                st = 0
    return valid_pkts * 1000000 + (total_payload % 1000000) + t1 * 3 + t2 * 5 + t3 * 7 + t4 * 11


if __name__ == "__main__":
    name = sys.argv[1]
    scale = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    t0 = time.perf_counter()
    if name == "nqueens": res = bench_nqueens()
    elif name == "heapsort_bsearch": res = bench_heapsort_bsearch()
    elif name == "dijkstra_grid": res = bench_dijkstra_grid()
    elif name == "game_of_life": res = bench_game_of_life(120 // scale)
    elif name == "lu_solve": res = bench_lu_solve()
    elif name == "raytrace": res = bench_raytrace()
    elif name == "chacha20_crc32": res = bench_chacha20_crc32(scale)
    elif name == "bst_heap": res = bench_bst_heap()
    elif name == "bytecode_vm": res = bench_bytecode_vm()
    elif name == "csv_parse_agg": res = bench_csv_parse_agg()
    elif name == "list_pipeline": res = bench_list_pipeline()
    elif name == "protocol_fsm": res = bench_protocol_fsm()
    else:
        print("UNKNOWN", name, file=sys.stderr)
        sys.exit(1)
    ms = (time.perf_counter() - t0) * 1000.0 * scale
    print(f"RESULT {name} {res} {ms:.3f}")
