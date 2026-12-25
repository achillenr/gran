// ===================================================================
// Rust (rustc -C opt-level=3) — Unbiased Full-Language Benchmark Suite
// Exact same 12 algorithms, PRNGs, data structures & integer checksums.
// ===================================================================
use std::collections::HashMap;
use std::env;
use std::time::Instant;

// 1. N-Queens (N=12)
fn nq_solve(row: usize, n: usize, col: &mut [i64], d1: &mut [i64], d2: &mut [i64]) -> i64 {
    if row == n {
        return 1;
    }
    let mut cnt: i64 = 0;
    for c in 0..n {
        let k1 = row + c;
        let k2 = row + n - c;
        if col[c] == 0 && d1[k1] == 0 && d2[k2] == 0 {
            col[c] = 1; d1[k1] = 1; d2[k2] = 1;
            cnt += nq_solve(row + 1, n, col, d1, d2);
            col[c] = 0; d1[k1] = 0; d2[k2] = 0;
        }
    }
    cnt
}

fn bench_nqueens() -> i64 {
    let n = 12usize;
    let mut col = vec![0i64; n];
    let mut d1 = vec![0i64; 2 * n + 2];
    let mut d2 = vec![0i64; 2 * n + 2];
    nq_solve(0, n, &mut col, &mut d1, &mut d2)
}

// 2. Heapsort (200k) + 200k Binary Searches
fn hs_sift_down(a: &mut [i64], start: usize, end_i: usize) {
    let mut root = start;
    loop {
        let child = root * 2 + 1;
        if child > end_i { break; }
        let mut sw = root;
        if a[sw] < a[child] { sw = child; }
        if child + 1 <= end_i && a[sw] < a[child + 1] { sw = child + 1; }
        if sw == root { break; }
        a.swap(root, sw);
        root = sw;
    }
}

fn bsearch_i64(a: &[i64], target: i64) -> i64 {
    let mut lo: i64 = 0;
    let mut hi: i64 = a.len() as i64 - 1;
    while lo <= hi {
        let mid = lo + ((hi - lo) >> 1);
        let v = a[mid as usize];
        if v == target { return mid; }
        else if v < target { lo = mid + 1; }
        else { hi = mid - 1; }
    }
    -1
}

fn bench_heapsort_bsearch() -> i64 {
    let n = 200_000usize;
    let mut a = vec![0i64; n];
    let mut seed: i64 = 42;
    for i in 0..n {
        seed = (seed.wrapping_mul(1664525).wrapping_add(1013904223)) & 2147483647;
        a[i] = seed;
    }
    let mut st = (n - 2) >> 1;
    loop {
        hs_sift_down(&mut a, st, n - 1);
        if st == 0 { break; }
        st -= 1;
    }
    for en in (1..n).rev() {
        a.swap(0, en);
        hs_sift_down(&mut a, 0, en - 1);
    }
    let mut found_sum: i64 = 0;
    for q in 0..n {
        let tgt = if (q & 1) == 0 {
            a[(q * 31) % n]
        } else {
            ((q as i64).wrapping_mul(7919).wrapping_add(13)) & 2147483647
        };
        let pos = bsearch_i64(&a, tgt);
        if pos >= 0 { found_sum += pos; }
    }
    a[0] + a[n >> 1] + a[n - 1] + found_sum
}

// 3. Dijkstra Shortest Path on Weighted 160x160 Grid
fn pq_push(hv: &mut [i64], hd: &mut [i64], hlen: usize, v: i64, d: i64) -> usize {
    let mut idx = hlen;
    hv[idx] = v; hd[idx] = d;
    while idx > 0 {
        let p = (idx - 1) >> 1;
        if hd[p] <= hd[idx] { break; }
        hv.swap(p, idx);
        hd.swap(p, idx);
        idx = p;
    }
    hlen + 1
}

fn pq_pop_fix(hv: &mut [i64], hd: &mut [i64], nlen: usize) {
    let mut idx = 0usize;
    loop {
        let l = idx * 2 + 1;
        if l >= nlen { break; }
        let mut sm = l;
        let r = l + 1;
        if r < nlen && hd[r] < hd[l] { sm = r; }
        if hd[idx] <= hd[sm] { break; }
        hv.swap(idx, sm);
        hd.swap(idx, sm);
        idx = sm;
    }
}

fn bench_dijkstra_grid() -> i64 {
    let w = 160i64;
    let h = 160i64;
    let nv = (w * h) as usize;
    let mut dist = vec![1_000_000_000i64; nv];
    let mut hv = vec![0i64; nv * 6];
    let mut hd = vec![0i64; nv * 6];
    dist[0] = 0;
    let mut hlen = pq_push(&mut hv, &mut hd, 0, 0, 0);
    while hlen > 0 {
        let u = hv[0];
        let d = hd[0];
        hlen -= 1;
        hv[0] = hv[hlen]; hd[0] = hd[hlen];
        if hlen > 0 { pq_pop_fix(&mut hv, &mut hd, hlen); }
        if d > dist[u as usize] { continue; }
        let ux = u % w;
        let uy = u / w;
        if ux + 1 < w {
            let v = u + 1;
            let nd = d + 1 + ((u.wrapping_mul(2654435761).wrapping_add(v.wrapping_mul(1597334677))) & 63);
            if nd < dist[v as usize] { dist[v as usize] = nd; hlen = pq_push(&mut hv, &mut hd, hlen, v, nd); }
        }
        if ux > 0 {
            let v = u - 1;
            let nd = d + 1 + ((u.wrapping_mul(2654435761).wrapping_add(v.wrapping_mul(1597334677))) & 63);
            if nd < dist[v as usize] { dist[v as usize] = nd; hlen = pq_push(&mut hv, &mut hd, hlen, v, nd); }
        }
        if uy + 1 < h {
            let v = u + w;
            let nd = d + 1 + ((u.wrapping_mul(2654435761).wrapping_add(v.wrapping_mul(1597334677))) & 63);
            if nd < dist[v as usize] { dist[v as usize] = nd; hlen = pq_push(&mut hv, &mut hd, hlen, v, nd); }
        }
        if uy > 0 {
            let v = u - w;
            let nd = d + 1 + ((u.wrapping_mul(2654435761).wrapping_add(v.wrapping_mul(1597334677))) & 63);
            if nd < dist[v as usize] { dist[v as usize] = nd; hlen = pq_push(&mut hv, &mut hd, hlen, v, nd); }
        }
    }
    dist.iter().sum()
}

// 4. Conway's Game of Life (256x256, 120 gens)
fn bench_game_of_life() -> i64 {
    let w = 256usize;
    let h = 256usize;
    let sz = w * h;
    let mut cur = vec![0u8; sz];
    let mut nxt = vec![0u8; sz];
    let mut seed: i64 = 20261225;
    for y in 1..(h - 1) {
        let row = y * w;
        for x in 1..(w - 1) {
            seed = (seed.wrapping_mul(1664525).wrapping_add(1013904223)) & 2147483647;
            if ((seed >> 16) & 3) == 0 { cur[row + x] = 1; }
        }
    }
    for _ in 0..120 {
        for y in 1..(h - 1) {
            let r_up = (y - 1) * w;
            let r_md = y * w;
            let r_dn = (y + 1) * w;
            for x in 1..(w - 1) {
                let nb = cur[r_up + x - 1] + cur[r_up + x] + cur[r_up + x + 1]
                       + cur[r_md + x - 1] + cur[r_md + x + 1]
                       + cur[r_dn + x - 1] + cur[r_dn + x] + cur[r_dn + x + 1];
                let cell = cur[r_md + x];
                nxt[r_md + x] = if nb == 3 || (cell == 1 && nb == 2) { 1 } else { 0 };
            }
        }
        std::mem::swap(&mut cur, &mut nxt);
    }
    let mut chk: i64 = 0;
    for idx in 0..sz {
        if cur[idx] != 0 { chk += (idx + 1) as i64; }
    }
    chk
}

// 5. General Linear Solver (Gaussian Elimination with Partial Pivoting, N=200)
fn bench_lu_solve() -> i64 {
    let n = 200usize;
    let mut a = vec![0.0f64; n * n];
    let mut b = vec![0.0f64; n];
    let mut x = vec![0.0f64; n];
    for i in 0..n {
        let row = i * n;
        for j in 0..n {
            a[row + j] = if i == j {
                20.0 + (i % 7) as f64
            } else {
                ((((i * 31 + j * 17) % 19) as i64) - 9) as f64 * 0.05
            };
        }
        b[i] = ((i * 13 + 7) % 23) as f64 * 0.25;
    }
    for i in 0..n {
        let mut piv = i;
        let mut max_v = a[i * n + i].abs();
        for r in (i + 1)..n {
            let v = a[r * n + i].abs();
            if v > max_v { max_v = v; piv = r; }
        }
        if piv != i {
            let ri = i * n;
            let rp = piv * n;
            for c in i..n { a.swap(ri + c, rp + c); }
            b.swap(i, piv);
        }
        let diag = a[i * n + i];
        let ri2 = i * n;
        for r in (i + 1)..n {
            let rr = r * n;
            let fac = a[rr + i] / diag;
            for c in (i + 1)..n { a[rr + c] -= fac * a[ri2 + c]; }
            b[r] -= fac * b[i];
        }
    }
    for i in (0..n).rev() {
        let mut s = b[i];
        let ri3 = i * n;
        for c in (i + 1)..n { s -= a[ri3 + c] * x[c]; }
        x[i] = s / a[ri3 + i];
    }
    let mut sum_x = 0.0f64;
    for i in 0..n { sum_x += (i + 1) as f64 * x[i]; }
    (sum_x * 1000.0) as i64
}

// 6. 3D Raytracer (240x180, 6 spheres)
fn rt_intersect(ox: f64, oy: f64, oz: f64, dx: f64, dy: f64, dz: f64,
                sx: &[f64; 6], sy: &[f64; 6], sz: &[f64; 6], sr: &[f64; 6], out_t: &mut f64) -> i64 {
    let mut best_t = 1e9f64;
    let mut best_i = -1i64;
    for k in 0..6 {
        let ex = ox - sx[k]; let ey = oy - sy[k]; let ez = oz - sz[k];
        let b = ex * dx + ey * dy + ez * dz;
        let c = ex * ex + ey * ey + ez * ez - sr[k] * sr[k];
        let disc = b * b - c;
        if disc > 0.0 {
            let t = -b - disc.sqrt();
            if t > 0.001 && t < best_t { best_t = t; best_i = k as i64; }
        }
    }
    *out_t = best_t;
    best_i
}

fn rt_trace(ox: f64, oy: f64, oz: f64, dx: f64, dy: f64, dz: f64,
            sx: &[f64; 6], sy: &[f64; 6], sz: &[f64; 6], sr: &[f64; 6], sa: &[f64; 6],
            depth: i32, out_t: &mut f64) -> f64 {
    let hit = rt_intersect(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, out_t);
    if hit < 0 { return 0.05; }
    let hi = hit as usize;
    let t = *out_t;
    let px = ox + dx * t; let py = oy + dy * t; let pz = oz + dz * t;
    let inv_r = 1.0 / sr[hi];
    let nx = (px - sx[hi]) * inv_r; let ny = (py - sy[hi]) * inv_r; let nz = (pz - sz[hi]) * inv_r;
    let lx = 0.5773502691896258f64; let ly = 0.5773502691896258f64; let lz = -0.5773502691896258f64;
    let mut ndl = nx * lx + ny * ly + nz * lz;
    if ndl < 0.0 { ndl = 0.0; }
    let mut shade = 0.1f64;
    if ndl > 0.0 {
        if rt_intersect(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, lx, ly, lz, sx, sy, sz, sr, out_t) < 0 {
            shade += ndl * 0.9;
        }
    }
    let mut col = shade * sa[hi];
    if depth > 0 {
        let dn = dx * nx + dy * ny + dz * nz;
        let rx = dx - 2.0 * dn * nx; let ry = dy - 2.0 * dn * ny; let rz = dz - 2.0 * dn * nz;
        let refl = rt_trace(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, rx, ry, rz, sx, sy, sz, sr, sa, depth - 1, out_t);
        col = col * 0.7 + refl * 0.3;
    }
    if col > 1.0 { col = 1.0; }
    col
}

fn bench_raytrace() -> i64 {
    let sx = [0.0, -2.2, 2.0, 0.0, -0.8, 1.1];
    let sy = [0.0, 0.5, -0.3, -101.5, 1.7, 1.4];
    let sz = [5.0, 6.0, 4.8, 5.0, 4.2, 6.5];
    let sr = [1.2, 1.0, 0.9, 100.0, 0.65, 0.8];
    let sa = [0.9, 0.75, 0.85, 0.6, 0.95, 0.8];
    let mut out_t = 0.0f64;
    let w = 240i64; let h = 180i64;
    let mut acc: i64 = 0;
    for py in 0..h {
        let vy = (0.5 - (py as f64 + 0.5) / h as f64) * 1.5;
        for px in 0..w {
            let vx = ((px as f64 + 0.5) / w as f64 - 0.5) * 2.0;
            let vz = 1.5f64;
            let inv_l = 1.0 / (vx * vx + vy * vy + vz * vz).sqrt();
            let c = rt_trace(0.0, 0.4, 0.0, vx * inv_l, vy * inv_l, vz * inv_l, &sx, &sy, &sz, &sr, &sa, 1, &mut out_t);
            acc += (c * 255.0) as i64;
        }
    }
    acc
}

// 7. ChaCha20 (2 MiB) + IEEE CRC32
#[inline(always)]
fn cc_qr(x: &mut [u32; 16], a: usize, b: usize, c: usize, d: usize) {
    let (mut va, mut vb, mut vc, mut vd) = (x[a], x[b], x[c], x[d]);
    va = va.wrapping_add(vb); vd ^= va; vd = vd.rotate_left(16);
    vc = vc.wrapping_add(vd); vb ^= vc; vb = vb.rotate_left(12);
    va = va.wrapping_add(vb); vd ^= va; vd = vd.rotate_left(8);
    vc = vc.wrapping_add(vd); vb ^= vc; vb = vb.rotate_left(7);
    x[a] = va; x[b] = vb; x[c] = vc; x[d] = vd;
}

fn bench_chacha20_crc32() -> i64 {
    let n_blocks = 32768usize;
    let total_bytes = n_blocks * 64;
    let mut buf = vec![0u8; total_bytes];
    let mut st = [0u32; 16];
    st[0] = 1634760805; st[1] = 857760878; st[2] = 2036477234; st[3] = 1797285236;
    for k in 4..16 {
        st[k] = ((k as u64).wrapping_mul(2654435761).wrapping_add(12345)) as u32;
    }
    for blk in 0..n_blocks {
        st[12] = blk as u32;
        let mut wk = st;
        for _ in 0..10 {
            cc_qr(&mut wk, 0, 4, 8, 12); cc_qr(&mut wk, 1, 5, 9, 13);
            cc_qr(&mut wk, 2, 6, 10, 14); cc_qr(&mut wk, 3, 7, 11, 15);
            cc_qr(&mut wk, 0, 5, 10, 15); cc_qr(&mut wk, 1, 6, 11, 12);
            cc_qr(&mut wk, 2, 7, 8, 13); cc_qr(&mut wk, 3, 4, 9, 14);
        }
        let base = blk * 64;
        for i in 0..16 {
            let wv = wk[i].wrapping_add(st[i]);
            let off = base + i * 4;
            buf[off] = (wv & 255) as u8;
            buf[off + 1] = ((wv >> 8) & 255) as u8;
            buf[off + 2] = ((wv >> 16) & 255) as u8;
            buf[off + 3] = ((wv >> 24) & 255) as u8;
        }
    }
    let mut tbl = [0u32; 256];
    for ti in 0..256u32 {
        let mut c = ti;
        for _ in 0..8 { c = if (c & 1) != 0 { (c >> 1) ^ 3988292384 } else { c >> 1 }; }
        tbl[ti as usize] = c;
    }
    let mut crc = 0xFFFF_FFFFu32;
    for &b in &buf { crc = tbl[((crc ^ b as u32) & 255) as usize] ^ (crc >> 8); }
    (crc ^ 0xFFFF_FFFFu32) as i64
}

// 8. Real Escaping Heap BST (40k inserts + 80k lookups)
struct BstNode {
    key: i64,
    val: i64,
    left: Option<Box<BstNode>>,
    right: Option<Box<BstNode>>,
}

fn bst_insert(root: &mut Option<Box<BstNode>>, k: i64, v: i64) {
    let mut cur = root;
    while let Some(node) = cur {
        if k < node.key { cur = &mut node.left; }
        else if k > node.key { cur = &mut node.right; }
        else { node.val = v; return; }
    }
    *cur = Some(Box::new(BstNode { key: k, val: v, left: None, right: None }));
}

fn bst_find(mut cur: &Option<Box<BstNode>>, k: i64) -> i64 {
    while let Some(node) = cur {
        if k == node.key { return node.val; }
        else if k < node.key { cur = &node.left; }
        else { cur = &node.right; }
    }
    0
}

fn bst_count(node: &Option<Box<BstNode>>) -> i64 {
    match node {
        None => 0,
        Some(n) => 1 + bst_count(&n.left) + bst_count(&n.right),
    }
}

fn bench_bst_heap() -> i64 {
    let n = 40_000usize;
    let mut root: Option<Box<BstNode>> = None;
    let mut keys = vec![0i64; n];
    let mut seed: i64 = 1337;
    for i in 0..n {
        seed = (seed.wrapping_mul(1664525).wrapping_add(1013904223)) & 2147483647;
        keys[i] = seed;
        bst_insert(&mut root, seed, ((i as i64) * 7 + 3) & 1023);
    }
    let mut found_sum: i64 = 0;
    for q in 0..80_000usize {
        let kq = if (q & 1) == 0 {
            keys[(q * 13) % n]
        } else {
            ((q as i64).wrapping_mul(1103515245).wrapping_add(12345)) & 2147483647
        };
        found_sum += bst_find(&root, kq);
    }
    found_sum + bst_count(&root)
}

// 9. Stack Bytecode VM (~2.4M instructions)
#[derive(Clone, Copy)]
enum VmOp { Push, Add, Sub, Mul, Dup, Swap, Lt, Jz, Jmp, Load, Store, Mod, Halt }

fn bench_bytecode_vm() -> i64 {
    let mut code = [VmOp::Halt; 64];
    let mut arg = [0i64; 64];
    code[0] = VmOp::Push; arg[0] = 1;
    code[1] = VmOp::Store; arg[1] = 0;
    code[2] = VmOp::Push; arg[2] = 0;
    code[3] = VmOp::Store; arg[3] = 1;
    code[4] = VmOp::Load; arg[4] = 1;
    code[5] = VmOp::Push; arg[5] = 150000;
    code[6] = VmOp::Lt;
    code[7] = VmOp::Jz; arg[7] = 23;
    code[8] = VmOp::Load; arg[8] = 0;
    code[9] = VmOp::Push; arg[9] = 3;
    code[10] = VmOp::Mul;
    code[11] = VmOp::Load; arg[11] = 1;
    code[12] = VmOp::Add;
    code[13] = VmOp::Push; arg[13] = 7;
    code[14] = VmOp::Add;
    code[15] = VmOp::Push; arg[15] = 1_000_000_007;
    code[16] = VmOp::Mod;
    code[17] = VmOp::Store; arg[17] = 0;
    code[18] = VmOp::Load; arg[18] = 1;
    code[19] = VmOp::Push; arg[19] = 1;
    code[20] = VmOp::Add;
    code[21] = VmOp::Store; arg[21] = 1;
    code[22] = VmOp::Jmp; arg[22] = 4;
    code[23] = VmOp::Load; arg[23] = 0;
    code[24] = VmOp::Halt;

    let mut stk = [0i64; 64];
    let mut locals = [0i64; 16];
    let mut sp = 0usize;
    let mut pc = 0usize;
    loop {
        let op = code[pc];
        let im = arg[pc];
        pc += 1;
        match op {
            VmOp::Push => { stk[sp] = im; sp += 1; }
            VmOp::Add => { sp -= 1; stk[sp - 1] += stk[sp]; }
            VmOp::Sub => { sp -= 1; stk[sp - 1] -= stk[sp]; }
            VmOp::Mul => { sp -= 1; stk[sp - 1] *= stk[sp]; }
            VmOp::Mod => { sp -= 1; stk[sp - 1] %= stk[sp]; }
            VmOp::Dup => { stk[sp] = stk[sp - 1]; sp += 1; }
            VmOp::Swap => { stk.swap(sp - 1, sp - 2); }
            VmOp::Lt => { sp -= 1; stk[sp - 1] = if stk[sp - 1] < stk[sp] { 1 } else { 0 }; }
            VmOp::Jz => { sp -= 1; if stk[sp] == 0 { pc = im as usize; } }
            VmOp::Jmp => { pc = im as usize; }
            VmOp::Load => { stk[sp] = locals[im as usize]; sp += 1; }
            VmOp::Store => { sp -= 1; locals[im as usize] = stk[sp]; }
            VmOp::Halt => return stk[sp - 1],
        }
    }
}

// 10. CSV String Parsing + HashMap Aggregation (30,000 rows)
fn bench_csv_parse_agg() -> i64 {
    let keys: Vec<String> = (0..64).map(|k| format!("cat_{}", k)).collect();
    let mut rows: Vec<String> = Vec::with_capacity(30000);
    for i in 0..30000usize {
        let ki = (i * 17 + 5) & 63;
        let val = (i * 97 + 13) % 10000;
        let wt = (i % 9) + 1;
        rows.push(format!("{},{},{}", keys[ki], val, wt));
    }
    let mut totals: HashMap<&str, i64> = HashMap::with_capacity(128);
    for k in &keys { totals.insert(k.as_str(), 0); }
    for row in &rows {
        let bs = row.as_bytes();
        let mut c1 = 0usize;
        let mut c2 = 0usize;
        for (p, &ch) in bs.iter().enumerate() {
            if ch == b',' {
                if c1 == 0 { c1 = p; } else { c2 = p; break; }
            }
        }
        let mut kid = 0usize;
        for j in 4..c1 { kid = kid * 10 + (bs[j] - b'0') as usize; }
        let mut v1 = 0i64;
        for j in (c1 + 1)..c2 { v1 = v1 * 10 + (bs[j] - b'0') as i64; }
        let mut v2 = 0i64;
        for j in (c2 + 1)..bs.len() { v2 = v2 * 10 + (bs[j] - b'0') as i64; }
        *totals.get_mut(keys[kid].as_str()).unwrap() += v1 * v2;
    }
    let mut grand: i64 = 0;
    for (k, ks) in keys.iter().enumerate() {
        grand += (k as i64 + 1) * totals[ks.as_str()];
    }
    grand
}

// 11. Dynamic List Pipeline (200k push, filter, map, reduce)
fn bench_list_pipeline() -> i64 {
    let n = 200_000usize;
    let mut src: Vec<i64> = Vec::new();
    let mut seed: i64 = 99991;
    for _ in 0..n {
        seed = (seed.wrapping_mul(1664525).wrapping_add(1013904223)) & 65535;
        src.push(seed);
    }
    let mut flt: Vec<i64> = Vec::new();
    for &v in &src {
        if (v & 3) != 0 && v > 10000 { flt.push(v); }
    }
    for x in &mut flt {
        *x = ((*x * 3) ^ (*x >> 2)) & 131071;
    }
    let acc: i64 = flt.iter().sum();
    (flt.len() as i64) * 1_000_000 + (acc % 1_000_000)
}

// 12. Binary Protocol FSM (500 KB stream)
#[derive(Clone, Copy)]
enum ProtoSt { Sync, Type, Len, Payload, Check }

struct FsmState {
    st: ProtoSt,
    pkt_type: i64,
    pkt_len: i64,
    pos: i64,
    xor_acc: i64,
    pkt_sum: i64,
    valid_pkts: i64,
    total_payload: i64,
    type1: i64,
    type2: i64,
    type3: i64,
    type4: i64,
}

fn fsm_commit_packet(fs: &mut FsmState) {
    fs.valid_pkts += 1;
    fs.total_payload += fs.pkt_sum;
    match fs.pkt_type {
        1 => fs.type1 += 1,
        2 => fs.type2 += 1,
        3 => fs.type3 += 1,
        _ => fs.type4 += 1,
    }
    fs.st = ProtoSt::Sync;
    fs.pkt_sum = 0;
    fs.xor_acc = 0;
}

fn bench_protocol_fsm() -> i64 {
    let cap = 520_000usize;
    let mut stream = vec![0u8; cap];
    let mut pos = 0usize;
    let mut seed: i64 = 777;
    while pos + 24 < cap {
        seed = (seed.wrapping_mul(1664525).wrapping_add(1013904223)) & 2147483647;
        let ptype = (seed & 3) + 1;
        let plen = (((seed >> 4) & 15) + 1) as usize;
        stream[pos] = 170;
        stream[pos + 1] = ptype as u8;
        stream[pos + 2] = plen as u8;
        let mut x = ptype ^ (plen as i64);
        for j in 0..plen {
            let b = (seed + (j as i64) * 31) & 255;
            stream[pos + 3 + j] = b as u8;
            x ^= b;
        }
        if ((seed >> 12) & 15) == 0 { x ^= 1; }
        stream[pos + 3 + plen] = (x & 255) as u8;
        pos += 4 + plen;
    }
    let mut fs = FsmState {
        st: ProtoSt::Sync, pkt_type: 0, pkt_len: 0, pos: 0, xor_acc: 0, pkt_sum: 0,
        valid_pkts: 0, total_payload: 0, type1: 0, type2: 0, type3: 0, type4: 0,
    };
    for &raw_b in &stream[..pos] {
        let b = raw_b as i64;
        match fs.st {
            ProtoSt::Sync => if b == 170 { fs.st = ProtoSt::Type; },
            ProtoSt::Type => {
                if b >= 1 && b <= 4 { fs.pkt_type = b; fs.xor_acc = b; fs.st = ProtoSt::Len; }
                else { fs.st = ProtoSt::Sync; }
            }
            ProtoSt::Len => {
                if b >= 1 && b <= 16 { fs.pkt_len = b; fs.pos = 0; fs.pkt_sum = 0; fs.xor_acc ^= b; fs.st = ProtoSt::Payload; }
                else { fs.st = ProtoSt::Sync; }
            }
            ProtoSt::Payload => {
                fs.pkt_sum += b; fs.xor_acc ^= b; fs.pos += 1;
                if fs.pos >= fs.pkt_len { fs.st = ProtoSt::Check; }
            }
            ProtoSt::Check => {
                if b == (fs.xor_acc & 255) { fsm_commit_packet(&mut fs); }
                else { fs.st = ProtoSt::Sync; }
            }
        }
    }
    fs.valid_pkts * 1_000_000 + (fs.total_payload % 1_000_000)
        + fs.type1 * 3 + fs.type2 * 5 + fs.type3 * 7 + fs.type4 * 11
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        eprintln!("Usage: bench_rs <name>");
        std::process::exit(1);
    }
    let name = args[1].as_str();
    let t0 = Instant::now();
    let res = match name {
        "nqueens" => bench_nqueens(),
        "heapsort_bsearch" => bench_heapsort_bsearch(),
        "dijkstra_grid" => bench_dijkstra_grid(),
        "game_of_life" => bench_game_of_life(),
        "lu_solve" => bench_lu_solve(),
        "raytrace" => bench_raytrace(),
        "chacha20_crc32" => bench_chacha20_crc32(),
        "bst_heap" => bench_bst_heap(),
        "bytecode_vm" => bench_bytecode_vm(),
        "csv_parse_agg" => bench_csv_parse_agg(),
        "list_pipeline" => bench_list_pipeline(),
        "protocol_fsm" => bench_protocol_fsm(),
        _ => { eprintln!("UNKNOWN {}", name); std::process::exit(1); }
    };
    let ms = t0.elapsed().as_secs_f64() * 1000.0;
    println!("RESULT {} {} {:.3}", name, res, ms);
}
