// ===================================================================
// Node.js v24 (V8 TurboFan JIT) — Unbiased Full-Language Benchmark Suite
// Exact same 12 algorithms, PRNGs, data structures & integer checksums.
// Runs 3 JIT warmup iterations + N measured runs in-process (fair to JIT).
// ===================================================================
import { performance } from "node:perf_hooks";

// 1. N-Queens (N=12)
function nqSolve(row, n, col, d1, d2) {
  if (row === n) return 1;
  let cnt = 0;
  for (let c = 0; c < n; c++) {
    const k1 = row + c;
    const k2 = row - c + n;
    if (col[c] === 0 && d1[k1] === 0 && d2[k2] === 0) {
      col[c] = 1; d1[k1] = 1; d2[k2] = 1;
      cnt += nqSolve(row + 1, n, col, d1, d2);
      col[c] = 0; d1[k1] = 0; d2[k2] = 0;
    }
  }
  return cnt;
}

function benchNqueens() {
  const n = 12;
  return nqSolve(0, n, new Int32Array(n), new Int32Array(2 * n + 2), new Int32Array(2 * n + 2));
}

// 2. Heapsort (200k) + 200k Binary Searches
function hsSiftDown(a, start, endI) {
  let root = start;
  while (true) {
    const child = root * 2 + 1;
    if (child > endI) break;
    let sw = root;
    if (a[sw] < a[child]) sw = child;
    if (child + 1 <= endI && a[sw] < a[child + 1]) sw = child + 1;
    if (sw === root) break;
    const tmp = a[root]; a[root] = a[sw]; a[sw] = tmp;
    root = sw;
  }
}

function bsearch(a, n, target) {
  let lo = 0, hi = n - 1;
  while (lo <= hi) {
    const mid = lo + ((hi - lo) >> 1);
    const v = a[mid];
    if (v === target) return mid;
    else if (v < target) lo = mid + 1;
    else hi = mid - 1;
  }
  return -1;
}

function benchHeapsortBsearch() {
  const n = 200000;
  const a = new Float64Array(n);
  let seed = 42;
  for (let i = 0; i < n; i++) {
    seed = (seed * 1664525 + 1013904223) & 2147483647;
    a[i] = seed;
  }
  for (let st = (n - 2) >> 1; st >= 0; st--) hsSiftDown(a, st, n - 1);
  for (let en = n - 1; en > 0; en--) {
    const tmp = a[en]; a[en] = a[0]; a[0] = tmp;
    hsSiftDown(a, 0, en - 1);
  }
  let foundSum = 0;
  for (let q = 0; q < n; q++) {
    const tgt = (q & 1) === 0 ? a[(q * 31) % n] : ((q * 7919 + 13) & 2147483647);
    const pos = bsearch(a, n, tgt);
    if (pos >= 0) foundSum += pos;
  }
  return a[0] + a[n >> 1] + a[n - 1] + foundSum;
}

// 3. Dijkstra Shortest Path on Weighted 160x160 Grid
function pqPush(hv, hd, hlen, v, d) {
  let idx = hlen;
  hv[idx] = v; hd[idx] = d;
  while (idx > 0) {
    const p = (idx - 1) >> 1;
    if (hd[p] <= hd[idx]) break;
    const tv = hv[p], td = hd[p];
    hv[p] = hv[idx]; hd[p] = hd[idx];
    hv[idx] = tv; hd[idx] = td;
    idx = p;
  }
  return hlen + 1;
}

function pqPopFix(hv, hd, nlen) {
  let idx = 0;
  while (true) {
    const l = idx * 2 + 1;
    if (l >= nlen) break;
    let sm = l, r = l + 1;
    if (r < nlen && hd[r] < hd[l]) sm = r;
    if (hd[idx] <= hd[sm]) break;
    const tv = hv[idx], td = hd[idx];
    hv[idx] = hv[sm]; hd[idx] = hd[sm];
    hv[sm] = tv; hd[sm] = td;
    idx = sm;
  }
}

function benchDijkstraGrid() {
  const w = 160, h = 160, nv = w * h;
  const dist = new Int32Array(nv);
  dist.fill(1000000000);
  const hv = new Int32Array(nv * 6);
  const hd = new Int32Array(nv * 6);
  dist[0] = 0;
  let hlen = pqPush(hv, hd, 0, 0, 0);
  while (hlen > 0) {
    const u = hv[0], d = hd[0];
    hlen--;
    hv[0] = hv[hlen]; hd[0] = hd[hlen];
    if (hlen > 0) pqPopFix(hv, hd, hlen);
    if (d > dist[u]) continue;
    const ux = u % w, uy = (u / w) | 0;
    if (ux + 1 < w) {
      const v = u + 1;
      const nd = d + 1 + ((Math.imul(u, 2654435761) + Math.imul(v, 1597334677)) & 63);
      if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
    }
    if (ux > 0) {
      const v = u - 1;
      const nd = d + 1 + ((Math.imul(u, 2654435761) + Math.imul(v, 1597334677)) & 63);
      if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
    }
    if (uy + 1 < h) {
      const v = u + w;
      const nd = d + 1 + ((Math.imul(u, 2654435761) + Math.imul(v, 1597334677)) & 63);
      if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
    }
    if (uy > 0) {
      const v = u - w;
      const nd = d + 1 + ((Math.imul(u, 2654435761) + Math.imul(v, 1597334677)) & 63);
      if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
    }
  }
  let total = 0;
  for (let i = 0; i < nv; i++) total += dist[i];
  return total;
}

// 4. Conway's Game of Life (256x256, 120 gens)
function benchGameOfLife() {
  const w = 256, h = 256, sz = w * h;
  let cur = new Uint8Array(sz);
  let nxt = new Uint8Array(sz);
  let seed = 20261225;
  for (let y = 1; y < h - 1; y++) {
    const row = y * w;
    for (let x = 1; x < w - 1; x++) {
      seed = (seed * 1664525 + 1013904223) & 2147483647;
      if (((seed >> 16) & 3) === 0) cur[row + x] = 1;
    }
  }
  for (let g = 0; g < 120; g++) {
    for (let y = 1; y < h - 1; y++) {
      const rUp = (y - 1) * w, rMd = y * w, rDn = (y + 1) * w;
      for (let x = 1; x < w - 1; x++) {
        const nb = cur[rUp + x - 1] + cur[rUp + x] + cur[rUp + x + 1]
                 + cur[rMd + x - 1] + cur[rMd + x + 1]
                 + cur[rDn + x - 1] + cur[rDn + x] + cur[rDn + x + 1];
        const cell = cur[rMd + x];
        nxt[rMd + x] = (nb === 3 || (cell === 1 && nb === 2)) ? 1 : 0;
      }
    }
    const tmp = cur; cur = nxt; nxt = tmp;
  }
  let chk = 0;
  for (let idx = 0; idx < sz; idx++) if (cur[idx] !== 0) chk += idx + 1;
  return chk;
}

// 5. General Linear Solver (N=200)
function benchLuSolve() {
  const n = 200;
  const a = new Float64Array(n * n);
  const b = new Float64Array(n);
  const x = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const row = i * n;
    for (let j = 0; j < n; j++) {
      a[row + j] = (i === j) ? (20.0 + (i % 7)) : (((i * 31 + j * 17) % 19) - 9) * 0.05;
    }
    b[i] = ((i * 13 + 7) % 23) * 0.25;
  }
  for (let i = 0; i < n; i++) {
    let piv = i, maxV = Math.abs(a[i * n + i]);
    for (let r = i + 1; r < n; r++) {
      const v = Math.abs(a[r * n + i]);
      if (v > maxV) { maxV = v; piv = r; }
    }
    if (piv !== i) {
      const ri = i * n, rp = piv * n;
      for (let c = i; c < n; c++) { const t = a[ri + c]; a[ri + c] = a[rp + c]; a[rp + c] = t; }
      const tb = b[i]; b[i] = b[piv]; b[piv] = tb;
    }
    const diag = a[i * n + i], ri2 = i * n;
    for (let r = i + 1; r < n; r++) {
      const rr = r * n, fac = a[rr + i] / diag;
      for (let c = i + 1; c < n; c++) a[rr + c] -= fac * a[ri2 + c];
      b[r] -= fac * b[i];
    }
  }
  for (let i = n - 1; i >= 0; i--) {
    let s = b[i], ri3 = i * n;
    for (let c = i + 1; c < n; c++) s -= a[ri3 + c] * x[c];
    x[i] = s / a[ri3 + i];
  }
  let sumX = 0.0;
  for (let i = 0; i < n; i++) sumX += (i + 1) * x[i];
  return Math.trunc(sumX * 1000.0);
}

// 6. 3D Raytracer (240x180, 6 spheres)
function rtIntersect(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, outT) {
  let bestT = 1e9, bestI = -1;
  for (let k = 0; k < 6; k++) {
    const ex = ox - sx[k], ey = oy - sy[k], ez = oz - sz[k];
    const b = ex * dx + ey * dy + ez * dz;
    const c = ex * ex + ey * ey + ez * ez - sr[k] * sr[k];
    const disc = b * b - c;
    if (disc > 0.0) {
      const t = -b - Math.sqrt(disc);
      if (t > 0.001 && t < bestT) { bestT = t; bestI = k; }
    }
  }
  outT[0] = bestT;
  return bestI;
}

function rtTrace(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, sa, depth, outT) {
  const hit = rtIntersect(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, outT);
  if (hit < 0) return 0.05;
  const t = outT[0];
  const px = ox + dx * t, py = oy + dy * t, pz = oz + dz * t;
  const invR = 1.0 / sr[hit];
  const nx = (px - sx[hit]) * invR, ny = (py - sy[hit]) * invR, nz = (pz - sz[hit]) * invR;
  const lx = 0.5773502691896258, ly = 0.5773502691896258, lz = -0.5773502691896258;
  let ndl = nx * lx + ny * ly + nz * lz;
  if (ndl < 0.0) ndl = 0.0;
  let shade = 0.1;
  if (ndl > 0.0) {
    if (rtIntersect(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, lx, ly, lz, sx, sy, sz, sr, outT) < 0) {
      shade += ndl * 0.9;
    }
  }
  let col = shade * sa[hit];
  if (depth > 0) {
    const dn = dx * nx + dy * ny + dz * nz;
    const rx = dx - 2.0 * dn * nx, ry = dy - 2.0 * dn * ny, rz = dz - 2.0 * dn * nz;
    const refl = rtTrace(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, rx, ry, rz, sx, sy, sz, sr, sa, depth - 1, outT);
    col = col * 0.7 + refl * 0.3;
  }
  if (col > 1.0) col = 1.0;
  return col;
}

function benchRaytrace() {
  const sx = new Float64Array([0.0, -2.2, 2.0, 0.0, -0.8, 1.1]);
  const sy = new Float64Array([0.0, 0.5, -0.3, -101.5, 1.7, 1.4]);
  const sz = new Float64Array([5.0, 6.0, 4.8, 5.0, 4.2, 6.5]);
  const sr = new Float64Array([1.2, 1.0, 0.9, 100.0, 0.65, 0.8]);
  const sa = new Float64Array([0.9, 0.75, 0.85, 0.6, 0.95, 0.8]);
  const outT = new Float64Array(1);
  const w = 240, h = 180;
  let acc = 0;
  for (let py = 0; py < h; py++) {
    const vy = (0.5 - (py + 0.5) / h) * 1.5;
    for (let px = 0; px < w; px++) {
      const vx = ((px + 0.5) / w - 0.5) * 2.0;
      const vz = 1.5;
      const invL = 1.0 / Math.sqrt(vx * vx + vy * vy + vz * vz);
      const c = rtTrace(0.0, 0.4, 0.0, vx * invL, vy * invL, vz * invL, sx, sy, sz, sr, sa, 1, outT);
      acc += Math.trunc(c * 255.0);
    }
  }
  return acc;
}

// 7. ChaCha20 (2 MiB) + IEEE CRC32
function ccQr(x, a, b, c, d) {
  let va = x[a], vb = x[b], vc = x[c], vd = x[d];
  va = (va + vb) >>> 0; vd = (vd ^ va) >>> 0; vd = ((vd << 16) | (vd >>> 16)) >>> 0;
  vc = (vc + vd) >>> 0; vb = (vb ^ vc) >>> 0; vb = ((vb << 12) | (vb >>> 20)) >>> 0;
  va = (va + vb) >>> 0; vd = (vd ^ va) >>> 0; vd = ((vd << 8) | (vd >>> 24)) >>> 0;
  vc = (vc + vd) >>> 0; vb = (vb ^ vc) >>> 0; vb = ((vb << 7) | (vb >>> 25)) >>> 0;
  x[a] = va; x[b] = vb; x[c] = vc; x[d] = vd;
}

function benchChacha20Crc32() {
  const nBlocks = 32768, totalBytes = nBlocks * 64;
  const buf = new Uint8Array(totalBytes);
  const st = new Uint32Array(16), wk = new Uint32Array(16);
  st[0] = 1634760805; st[1] = 857760878; st[2] = 2036477234; st[3] = 1797285236;
  for (let k = 4; k < 16; k++) st[k] = (Math.imul(k, 2654435761) + 12345) >>> 0;
  for (let blk = 0; blk < nBlocks; blk++) {
    st[12] = blk;
    wk.set(st);
    for (let r = 0; r < 10; r++) {
      ccQr(wk, 0, 4, 8, 12); ccQr(wk, 1, 5, 9, 13);
      ccQr(wk, 2, 6, 10, 14); ccQr(wk, 3, 7, 11, 15);
      ccQr(wk, 0, 5, 10, 15); ccQr(wk, 1, 6, 11, 12);
      ccQr(wk, 2, 7, 8, 13); ccQr(wk, 3, 4, 9, 14);
    }
    const base = blk * 64;
    for (let i = 0; i < 16; i++) {
      const wv = (wk[i] + st[i]) >>> 0;
      const off = base + i * 4;
      buf[off] = wv & 255;
      buf[off + 1] = (wv >>> 8) & 255;
      buf[off + 2] = (wv >>> 16) & 255;
      buf[off + 3] = (wv >>> 24) & 255;
    }
  }
  const tbl = new Uint32Array(256);
  for (let ti = 0; ti < 256; ti++) {
    let c = ti;
    for (let b = 0; b < 8; b++) c = (c & 1) ? ((c >>> 1) ^ 0xedb88320) >>> 0 : (c >>> 1);
    tbl[ti] = c;
  }
  let crc = 0xffffffff;
  for (let bi = 0; bi < totalBytes; bi++) crc = (tbl[(crc ^ buf[bi]) & 255] ^ (crc >>> 8)) >>> 0;
  return (crc ^ 0xffffffff) >>> 0;
}

// 8. Real Escaping Heap BST (40k inserts + 80k lookups)
class BstNode {
  constructor(k, v) { this.key = k; this.val = v; this.left = null; this.right = null; }
}
function bstInsert(root, k, v) {
  if (root === null) return new BstNode(k, v);
  let cur = root;
  while (true) {
    if (k < cur.key) {
      if (cur.left === null) { cur.left = new BstNode(k, v); return root; }
      cur = cur.left;
    } else if (k > cur.key) {
      if (cur.right === null) { cur.right = new BstNode(k, v); return root; }
      cur = cur.right;
    } else { cur.val = v; return root; }
  }
}
function bstFind(cur, k) {
  while (cur !== null) {
    if (k === cur.key) return cur.val;
    else if (k < cur.key) cur = cur.left;
    else cur = cur.right;
  }
  return 0;
}
function bstCount(node) {
  if (node === null) return 0;
  return 1 + bstCount(node.left) + bstCount(node.right);
}
function benchBstHeap() {
  const n = 40000;
  let root = null;
  const keys = new Int32Array(n);
  let seed = 1337;
  for (let i = 0; i < n; i++) {
    seed = (seed * 1664525 + 1013904223) & 2147483647;
    keys[i] = seed;
    root = bstInsert(root, seed, (i * 7 + 3) & 1023);
  }
  let foundSum = 0;
  for (let q = 0; q < 80000; q++) {
    const kq = (q & 1) === 0 ? keys[(q * 13) % n] : ((q * 1103515245 + 12345) & 2147483647);
    foundSum += bstFind(root, kq);
  }
  return foundSum + bstCount(root);
}

// 9. Stack Bytecode VM (~2.4M instructions)
const OP_PUSH = 0, OP_ADD = 1, OP_SUB = 2, OP_MUL = 3, OP_DUP = 4, OP_SWAP = 5,
      OP_LT = 6, OP_JZ = 7, OP_JMP = 8, OP_LOAD = 9, OP_STORE = 10, OP_MOD = 11, OP_HALT = 12;

function benchBytecodeVm() {
  const code = new Int32Array(64), arg = new Float64Array(64);
  code[0] = OP_PUSH; arg[0] = 1;
  code[1] = OP_STORE; arg[1] = 0;
  code[2] = OP_PUSH; arg[2] = 0;
  code[3] = OP_STORE; arg[3] = 1;
  code[4] = OP_LOAD; arg[4] = 1;
  code[5] = OP_PUSH; arg[5] = 150000;
  code[6] = OP_LT;
  code[7] = OP_JZ; arg[7] = 23;
  code[8] = OP_LOAD; arg[8] = 0;
  code[9] = OP_PUSH; arg[9] = 3;
  code[10] = OP_MUL;
  code[11] = OP_LOAD; arg[11] = 1;
  code[12] = OP_ADD;
  code[13] = OP_PUSH; arg[13] = 7;
  code[14] = OP_ADD;
  code[15] = OP_PUSH; arg[15] = 1000000007;
  code[16] = OP_MOD;
  code[17] = OP_STORE; arg[17] = 0;
  code[18] = OP_LOAD; arg[18] = 1;
  code[19] = OP_PUSH; arg[19] = 1;
  code[20] = OP_ADD;
  code[21] = OP_STORE; arg[21] = 1;
  code[22] = OP_JMP; arg[22] = 4;
  code[23] = OP_LOAD; arg[23] = 0;
  code[24] = OP_HALT;

  const stk = new Float64Array(64), locals = new Float64Array(16);
  let sp = 0, pc = 0;
  while (true) {
    const op = code[pc], im = arg[pc];
    pc++;
    switch (op) {
      case OP_PUSH: stk[sp++] = im; break;
      case OP_ADD: sp--; stk[sp - 1] += stk[sp]; break;
      case OP_SUB: sp--; stk[sp - 1] -= stk[sp]; break;
      case OP_MUL: sp--; stk[sp - 1] *= stk[sp]; break;
      case OP_MOD: sp--; stk[sp - 1] %= stk[sp]; break;
      case OP_DUP: stk[sp] = stk[sp - 1]; sp++; break;
      case OP_SWAP: { const t = stk[sp - 1]; stk[sp - 1] = stk[sp - 2]; stk[sp - 2] = t; break; }
      case OP_LT: sp--; stk[sp - 1] = stk[sp - 1] < stk[sp] ? 1 : 0; break;
      case OP_JZ: sp--; if (stk[sp] === 0) pc = im; break;
      case OP_JMP: pc = im; break;
      case OP_LOAD: stk[sp++] = locals[im]; break;
      case OP_STORE: sp--; locals[im] = stk[sp]; break;
      case OP_HALT: return stk[sp - 1];
      default: return 0;
    }
  }
}

// 10. CSV String Parsing + Map Aggregation (30,000 rows)
function benchCsvParseAgg() {
  const keys = new Array(64);
  for (let k = 0; k < 64; k++) keys[k] = "cat_" + k;
  const rows = new Array(30000);
  for (let i = 0; i < 30000; i++) {
    const ki = (i * 17 + 5) & 63;
    const val = (i * 97 + 13) % 10000;
    const wt = (i % 9) + 1;
    rows[i] = keys[ki] + "," + val + "," + wt;
  }
  const totals = new Map();
  for (let k = 0; k < 64; k++) totals.set(keys[k], 0);
  for (let i = 0; i < 30000; i++) {
    const row = rows[i];
    const rlen = row.length;
    let c1 = -1, c2 = -1;
    for (let p = 0; p < rlen; p++) {
      if (row.charCodeAt(p) === 44) {
        if (c1 < 0) c1 = p; else { c2 = p; break; }
      }
    }
    let kid = 0;
    for (let j = 4; j < c1; j++) kid = kid * 10 + (row.charCodeAt(j) - 48);
    let v1 = 0;
    for (let j = c1 + 1; j < c2; j++) v1 = v1 * 10 + (row.charCodeAt(j) - 48);
    let v2 = 0;
    for (let j = c2 + 1; j < rlen; j++) v2 = v2 * 10 + (row.charCodeAt(j) - 48);
    const ks = keys[kid];
    totals.set(ks, totals.get(ks) + v1 * v2);
  }
  let grand = 0;
  for (let k = 0; k < 64; k++) grand += (k + 1) * totals.get(keys[k]);
  return grand;
}

// 11. Dynamic List Pipeline (200k push, filter, map, reduce)
function benchListPipeline() {
  const n = 200000;
  const src = [];
  let seed = 99991;
  for (let i = 0; i < n; i++) {
    seed = (seed * 1664525 + 1013904223) & 65535;
    src.push(seed);
  }
  const flt = [];
  for (let i = 0; i < n; i++) {
    const v = src[i];
    if ((v & 3) !== 0 && v > 10000) flt.push(v);
  }
  const m = flt.length;
  for (let i = 0; i < m; i++) {
    const x = flt[i];
    flt[i] = ((x * 3) ^ (x >> 2)) & 131071;
  }
  let acc = 0;
  for (let i = 0; i < m; i++) acc += flt[i];
  return m * 1000000 + (acc % 1000000);
}

// 12. Binary Protocol FSM (500 KB stream)
const ST_SYNC = 0, ST_TYPE = 1, ST_LEN = 2, ST_PAYLOAD = 3, ST_CHECK = 4;
function fsmCommitPacket(fs) {
  fs.validPkts++;
  fs.totalPayload += fs.pktSum;
  switch (fs.pktType) {
    case 1: fs.type1++; break;
    case 2: fs.type2++; break;
    case 3: fs.type3++; break;
    default: fs.type4++; break;
  }
  fs.st = ST_SYNC;
  fs.pktSum = 0;
  fs.xorAcc = 0;
}
function benchProtocolFsm() {
  const cap = 520000;
  const stream = new Uint8Array(cap);
  let pos = 0, seed = 777;
  while (pos + 24 < cap) {
    seed = (seed * 1664525 + 1013904223) & 2147483647;
    const ptype = (seed & 3) + 1;
    const plen = ((seed >> 4) & 15) + 1;
    stream[pos] = 170;
    stream[pos + 1] = ptype;
    stream[pos + 2] = plen;
    let x = ptype ^ plen;
    for (let j = 0; j < plen; j++) {
      const b = (seed + j * 31) & 255;
      stream[pos + 3 + j] = b;
      x ^= b;
    }
    if (((seed >> 12) & 15) === 0) x ^= 1;
    stream[pos + 3 + plen] = x & 255;
    pos += 4 + plen;
  }
  const fs = { st: ST_SYNC, pktType: 0, pktLen: 0, pos: 0, xorAcc: 0, pktSum: 0,
               validPkts: 0, totalPayload: 0, type1: 0, type2: 0, type3: 0, type4: 0 };
  for (let i = 0; i < pos; i++) {
    const b = stream[i];
    switch (fs.st) {
      case ST_SYNC: if (b === 170) fs.st = ST_TYPE; break;
      case ST_TYPE:
        if (b >= 1 && b <= 4) { fs.pktType = b; fs.xorAcc = b; fs.st = ST_LEN; }
        else fs.st = ST_SYNC;
        break;
      case ST_LEN:
        if (b >= 1 && b <= 16) { fs.pktLen = b; fs.pos = 0; fs.pktSum = 0; fs.xorAcc ^= b; fs.st = ST_PAYLOAD; }
        else fs.st = ST_SYNC;
        break;
      case ST_PAYLOAD:
        fs.pktSum += b; fs.xorAcc ^= b; fs.pos++;
        if (fs.pos >= fs.pktLen) fs.st = ST_CHECK;
        break;
      case ST_CHECK:
        if (b === (fs.xorAcc & 255)) fsmCommitPacket(fs);
        else fs.st = ST_SYNC;
        break;
      default: fs.st = ST_SYNC; break;
    }
  }
  return fs.validPkts * 1000000 + (fs.totalPayload % 1000000)
       + fs.type1 * 3 + fs.type2 * 5 + fs.type3 * 7 + fs.type4 * 11;
}

const FUNCS = {
  nqueens: benchNqueens,
  heapsort_bsearch: benchHeapsortBsearch,
  dijkstra_grid: benchDijkstraGrid,
  game_of_life: benchGameOfLife,
  lu_solve: benchLuSolve,
  raytrace: benchRaytrace,
  chacha20_crc32: benchChacha20Crc32,
  bst_heap: benchBstHeap,
  bytecode_vm: benchBytecodeVm,
  csv_parse_agg: benchCsvParseAgg,
  list_pipeline: benchListPipeline,
  protocol_fsm: benchProtocolFsm,
};

const name = process.argv[2];
const runs = parseInt(process.argv[3] || "5", 10);
const fn = FUNCS[name];
if (!fn) { console.error("UNKNOWN", name); process.exit(1); }
// 3 JIT warmup iterations so V8 TurboFan compiles hot functions fairly!
for (let w = 0; w < 3; w++) fn();
const times = [];
let res = 0;
for (let r = 0; r < runs; r++) {
  const t0 = performance.now();
  res = fn();
  const t1 = performance.now();
  times.push(t1 - t0);
}
times.sort((a, b) => a - b);
console.log(`RESULT ${name} ${res} ${times[runs >> 1].toFixed(3)}`);
