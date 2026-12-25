// ===================================================================
// Java 25 LTS (HotSpot C2 JIT) — Unbiased Full-Language Benchmark Suite
// Exact same 12 algorithms, PRNGs, data structures & integer checksums.
// Runs 2 JIT warmup iterations + N measured runs in-process (fair to JIT).
// ===================================================================
import java.util.HashMap;

public class BenchJava {
    // 1. N-Queens (N=12)
    static long nqSolve(int row, int n, long[] col, long[] d1, long[] d2) {
        if (row == n) return 1;
        long cnt = 0;
        for (int c = 0; c < n; c++) {
            int k1 = row + c;
            int k2 = row - c + n;
            if (col[c] == 0 && d1[k1] == 0 && d2[k2] == 0) {
                col[c] = 1; d1[k1] = 1; d2[k2] = 1;
                cnt += nqSolve(row + 1, n, col, d1, d2);
                col[c] = 0; d1[k1] = 0; d2[k2] = 0;
            }
        }
        return cnt;
    }

    static long benchNqueens() {
        int n = 12;
        return nqSolve(0, n, new long[n], new long[2 * n + 2], new long[2 * n + 2]);
    }

    // 2. Heapsort (200k) + 200k Binary Searches
    static void hsSiftDown(long[] a, int start, int endI) {
        int root = start;
        while (true) {
            int child = root * 2 + 1;
            if (child > endI) break;
            int sw = root;
            if (a[sw] < a[child]) sw = child;
            if (child + 1 <= endI && a[sw] < a[child + 1]) sw = child + 1;
            if (sw == root) break;
            long tmp = a[root]; a[root] = a[sw]; a[sw] = tmp;
            root = sw;
        }
    }

    static int bsearchI64(long[] a, int n, long target) {
        int lo = 0, hi = n - 1;
        while (lo <= hi) {
            int mid = lo + ((hi - lo) >> 1);
            long v = a[mid];
            if (v == target) return mid;
            else if (v < target) lo = mid + 1;
            else hi = mid - 1;
        }
        return -1;
    }

    static long benchHeapsortBsearch() {
        int n = 200000;
        long[] a = new long[n];
        long seed = 42;
        for (int i = 0; i < n; i++) {
            seed = (seed * 1664525L + 1013904223L) & 2147483647L;
            a[i] = seed;
        }
        for (int st = (n - 2) >> 1; st >= 0; st--) hsSiftDown(a, st, n - 1);
        for (int en = n - 1; en > 0; en--) {
            long tmp = a[en]; a[en] = a[0]; a[0] = tmp;
            hsSiftDown(a, 0, en - 1);
        }
        long foundSum = 0;
        for (int q = 0; q < n; q++) {
            long tgt = ((q & 1) == 0) ? a[(int)(((long)q * 31L) % n)] : (((long)q * 7919L + 13L) & 2147483647L);
            int pos = bsearchI64(a, n, tgt);
            if (pos >= 0) foundSum += pos;
        }
        return a[0] + a[n >> 1] + a[n - 1] + foundSum;
    }

    // 3. Dijkstra Shortest Path on Weighted 160x160 Grid
    static int pqPush(long[] hv, long[] hd, int hlen, long v, long d) {
        int idx = hlen;
        hv[idx] = v; hd[idx] = d;
        while (idx > 0) {
            int p = (idx - 1) >> 1;
            if (hd[p] <= hd[idx]) break;
            long tv = hv[p], td = hd[p];
            hv[p] = hv[idx]; hd[p] = hd[idx];
            hv[idx] = tv; hd[idx] = td;
            idx = p;
        }
        return hlen + 1;
    }

    static void pqPopFix(long[] hv, long[] hd, int nlen) {
        int idx = 0;
        while (true) {
            int l = idx * 2 + 1;
            if (l >= nlen) break;
            int sm = l, r = l + 1;
            if (r < nlen && hd[r] < hd[l]) sm = r;
            if (hd[idx] <= hd[sm]) break;
            long tv = hv[idx], td = hd[idx];
            hv[idx] = hv[sm]; hd[idx] = hd[sm];
            hv[sm] = tv; hd[sm] = td;
            idx = sm;
        }
    }

    static long benchDijkstraGrid() {
        int w = 160, h = 160, nv = w * h;
        long[] dist = new long[nv];
        long[] hv = new long[nv * 6];
        long[] hd = new long[nv * 6];
        for (int i = 0; i < nv; i++) dist[i] = 1000000000L;
        dist[0] = 0;
        int hlen = pqPush(hv, hd, 0, 0, 0);
        while (hlen > 0) {
            int u = (int) hv[0];
            long d = hd[0];
            hlen--;
            hv[0] = hv[hlen]; hd[0] = hd[hlen];
            if (hlen > 0) pqPopFix(hv, hd, hlen);
            if (d > dist[u]) continue;
            int ux = u % w, uy = u / w;
            if (ux + 1 < w) {
                int v = u + 1;
                long nd = d + 1 + (((long)u * 2654435761L + (long)v * 1597334677L) & 63L);
                if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
            }
            if (ux > 0) {
                int v = u - 1;
                long nd = d + 1 + (((long)u * 2654435761L + (long)v * 1597334677L) & 63L);
                if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
            }
            if (uy + 1 < h) {
                int v = u + w;
                long nd = d + 1 + (((long)u * 2654435761L + (long)v * 1597334677L) & 63L);
                if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
            }
            if (uy > 0) {
                int v = u - w;
                long nd = d + 1 + (((long)u * 2654435761L + (long)v * 1597334677L) & 63L);
                if (nd < dist[v]) { dist[v] = nd; hlen = pqPush(hv, hd, hlen, v, nd); }
            }
        }
        long total = 0;
        for (int i = 0; i < nv; i++) total += dist[i];
        return total;
    }

    // 4. Conway's Game of Life (256x256, 120 gens)
    static long benchGameOfLife() {
        int w = 256, h = 256, sz = w * h;
        byte[] cur = new byte[sz];
        byte[] nxt = new byte[sz];
        long seed = 20261225L;
        for (int y = 1; y < h - 1; y++) {
            int row = y * w;
            for (int x = 1; x < w - 1; x++) {
                seed = (seed * 1664525L + 1013904223L) & 2147483647L;
                if (((seed >> 16) & 3L) == 0) cur[row + x] = 1;
            }
        }
        for (int g = 0; g < 120; g++) {
            for (int y = 1; y < h - 1; y++) {
                int rUp = (y - 1) * w, rMd = y * w, rDn = (y + 1) * w;
                for (int x = 1; x < w - 1; x++) {
                    int nb = cur[rUp + x - 1] + cur[rUp + x] + cur[rUp + x + 1]
                           + cur[rMd + x - 1] + cur[rMd + x + 1]
                           + cur[rDn + x - 1] + cur[rDn + x] + cur[rDn + x + 1];
                    int cell = cur[rMd + x];
                    nxt[rMd + x] = (byte) ((nb == 3 || (cell == 1 && nb == 2)) ? 1 : 0);
                }
            }
            byte[] tmp = cur; cur = nxt; nxt = tmp;
        }
        long chk = 0;
        for (int idx = 0; idx < sz; idx++) if (cur[idx] != 0) chk += idx + 1;
        return chk;
    }

    // 5. General Linear Solver (N=200)
    static long benchLuSolve() {
        int n = 200;
        double[] a = new double[n * n];
        double[] b = new double[n];
        double[] x = new double[n];
        for (int i = 0; i < n; i++) {
            int row = i * n;
            for (int j = 0; j < n; j++) {
                a[row + j] = (i == j) ? (20.0 + (i % 7)) : (((i * 31 + j * 17) % 19) - 9) * 0.05;
            }
            b[i] = ((i * 13 + 7) % 23) * 0.25;
        }
        for (int i = 0; i < n; i++) {
            int piv = i;
            double maxV = Math.abs(a[i * n + i]);
            for (int r = i + 1; r < n; r++) {
                double v = Math.abs(a[r * n + i]);
                if (v > maxV) { maxV = v; piv = r; }
            }
            if (piv != i) {
                int ri = i * n, rp = piv * n;
                for (int c = i; c < n; c++) { double t = a[ri + c]; a[ri + c] = a[rp + c]; a[rp + c] = t; }
                double tb = b[i]; b[i] = b[piv]; b[piv] = tb;
            }
            double diag = a[i * n + i];
            int ri2 = i * n;
            for (int r = i + 1; r < n; r++) {
                int rr = r * n;
                double fac = a[rr + i] / diag;
                for (int c = i + 1; c < n; c++) a[rr + c] -= fac * a[ri2 + c];
                b[r] -= fac * b[i];
            }
        }
        for (int i = n - 1; i >= 0; i--) {
            double s = b[i];
            int ri3 = i * n;
            for (int c = i + 1; c < n; c++) s -= a[ri3 + c] * x[c];
            x[i] = s / a[ri3 + i];
        }
        double sumX = 0.0;
        for (int i = 0; i < n; i++) sumX += (i + 1) * x[i];
        return (long) (sumX * 1000.0);
    }

    // 6. 3D Raytracer (240x180, 6 spheres)
    static int rtIntersect(double ox, double oy, double oz, double dx, double dy, double dz,
                           double[] sx, double[] sy, double[] sz, double[] sr, double[] outT) {
        double bestT = 1e9;
        int bestI = -1;
        for (int k = 0; k < 6; k++) {
            double ex = ox - sx[k], ey = oy - sy[k], ez = oz - sz[k];
            double b = ex * dx + ey * dy + ez * dz;
            double c = ex * ex + ey * ey + ez * ez - sr[k] * sr[k];
            double disc = b * b - c;
            if (disc > 0.0) {
                double t = -b - Math.sqrt(disc);
                if (t > 0.001 && t < bestT) { bestT = t; bestI = k; }
            }
        }
        outT[0] = bestT;
        return bestI;
    }

    static double rtTrace(double ox, double oy, double oz, double dx, double dy, double dz,
                          double[] sx, double[] sy, double[] sz, double[] sr, double[] sa,
                          int depth, double[] outT) {
        int hit = rtIntersect(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, outT);
        if (hit < 0) return 0.05;
        double t = outT[0];
        double px = ox + dx * t, py = oy + dy * t, pz = oz + dz * t;
        double invR = 1.0 / sr[hit];
        double nx = (px - sx[hit]) * invR, ny = (py - sy[hit]) * invR, nz = (pz - sz[hit]) * invR;
        double lx = 0.5773502691896258, ly = 0.5773502691896258, lz = -0.5773502691896258;
        double ndl = nx * lx + ny * ly + nz * lz;
        if (ndl < 0.0) ndl = 0.0;
        double shade = 0.1;
        if (ndl > 0.0) {
            if (rtIntersect(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, lx, ly, lz, sx, sy, sz, sr, outT) < 0) {
                shade += ndl * 0.9;
            }
        }
        double col = shade * sa[hit];
        if (depth > 0) {
            double dn = dx * nx + dy * ny + dz * nz;
            double rx = dx - 2.0 * dn * nx, ry = dy - 2.0 * dn * ny, rz = dz - 2.0 * dn * nz;
            double refl = rtTrace(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, rx, ry, rz, sx, sy, sz, sr, sa, depth - 1, outT);
            col = col * 0.7 + refl * 0.3;
        }
        if (col > 1.0) col = 1.0;
        return col;
    }

    static long benchRaytrace() {
        double[] sx = {0.0, -2.2, 2.0, 0.0, -0.8, 1.1};
        double[] sy = {0.0, 0.5, -0.3, -101.5, 1.7, 1.4};
        double[] sz = {5.0, 6.0, 4.8, 5.0, 4.2, 6.5};
        double[] sr = {1.2, 1.0, 0.9, 100.0, 0.65, 0.8};
        double[] sa = {0.9, 0.75, 0.85, 0.6, 0.95, 0.8};
        double[] outT = new double[1];
        int w = 240, h = 180;
        long acc = 0;
        for (int py = 0; py < h; py++) {
            double vy = (0.5 - (py + 0.5) / h) * 1.5;
            for (int px = 0; px < w; px++) {
                double vx = ((px + 0.5) / w - 0.5) * 2.0;
                double vz = 1.5;
                double invL = 1.0 / Math.sqrt(vx * vx + vy * vy + vz * vz);
                double c = rtTrace(0.0, 0.4, 0.0, vx * invL, vy * invL, vz * invL, sx, sy, sz, sr, sa, 1, outT);
                acc += (long) (c * 255.0);
            }
        }
        return acc;
    }

    // 7. ChaCha20 (2 MiB) + IEEE CRC32
    static void ccQr(int[] x, int a, int b, int c, int d) {
        int va = x[a], vb = x[b], vc = x[c], vd = x[d];
        va += vb; vd ^= va; vd = Integer.rotateLeft(vd, 16);
        vc += vd; vb ^= vc; vb = Integer.rotateLeft(vb, 12);
        va += vb; vd ^= va; vd = Integer.rotateLeft(vd, 8);
        vc += vd; vb ^= vc; vb = Integer.rotateLeft(vb, 7);
        x[a] = va; x[b] = vb; x[c] = vc; x[d] = vd;
    }

    static long benchChacha20Crc32() {
        int nBlocks = 32768, totalBytes = nBlocks * 64;
        byte[] buf = new byte[totalBytes];
        int[] st = new int[16], wk = new int[16];
        st[0] = 1634760805; st[1] = 857760878; st[2] = 2036477234; st[3] = 1797285236;
        for (int k = 4; k < 16; k++) st[k] = (int) ((long) k * 2654435761L + 12345L);
        for (int blk = 0; blk < nBlocks; blk++) {
            st[12] = blk;
            System.arraycopy(st, 0, wk, 0, 16);
            for (int r = 0; r < 10; r++) {
                ccQr(wk, 0, 4, 8, 12); ccQr(wk, 1, 5, 9, 13);
                ccQr(wk, 2, 6, 10, 14); ccQr(wk, 3, 7, 11, 15);
                ccQr(wk, 0, 5, 10, 15); ccQr(wk, 1, 6, 11, 12);
                ccQr(wk, 2, 7, 8, 13); ccQr(wk, 3, 4, 9, 14);
            }
            int base = blk * 64;
            for (int i = 0; i < 16; i++) {
                int wv = wk[i] + st[i];
                int off = base + i * 4;
                buf[off] = (byte) (wv & 255);
                buf[off + 1] = (byte) ((wv >>> 8) & 255);
                buf[off + 2] = (byte) ((wv >>> 16) & 255);
                buf[off + 3] = (byte) ((wv >>> 24) & 255);
            }
        }
        int[] tbl = new int[256];
        for (int ti = 0; ti < 256; ti++) {
            int c = ti;
            for (int b = 0; b < 8; b++) c = ((c & 1) != 0) ? ((c >>> 1) ^ 0xEDB88320) : (c >>> 1);
            tbl[ti] = c;
        }
        int crc = 0xFFFFFFFF;
        for (int bi = 0; bi < totalBytes; bi++) crc = tbl[(crc ^ (buf[bi] & 255)) & 255] ^ (crc >>> 8);
        return (crc ^ 0xFFFFFFFF) & 0xFFFFFFFFL;
    }

    // 8. Real Escaping Heap BST (40k inserts + 80k lookups)
    static final class BstNode {
        long key, val;
        BstNode left, right;
        BstNode(long k, long v) { this.key = k; this.val = v; }
    }

    static BstNode bstInsert(BstNode root, long k, long v) {
        if (root == null) return new BstNode(k, v);
        BstNode cur = root;
        while (true) {
            if (k < cur.key) {
                if (cur.left == null) { cur.left = new BstNode(k, v); return root; }
                cur = cur.left;
            } else if (k > cur.key) {
                if (cur.right == null) { cur.right = new BstNode(k, v); return root; }
                cur = cur.right;
            } else { cur.val = v; return root; }
        }
    }

    static long bstFind(BstNode cur, long k) {
        while (cur != null) {
            if (k == cur.key) return cur.val;
            else if (k < cur.key) cur = cur.left;
            else cur = cur.right;
        }
        return 0;
    }

    static long bstCount(BstNode node) {
        if (node == null) return 0;
        return 1 + bstCount(node.left) + bstCount(node.right);
    }

    static long benchBstHeap() {
        int n = 40000;
        BstNode root = null;
        long[] keys = new long[n];
        long seed = 1337;
        for (int i = 0; i < n; i++) {
            seed = (seed * 1664525L + 1013904223L) & 2147483647L;
            keys[i] = seed;
            root = bstInsert(root, seed, ((long) i * 7L + 3L) & 1023L);
        }
        long foundSum = 0;
        for (int q = 0; q < 80000; q++) {
            long kq = ((q & 1) == 0) ? keys[(q * 13) % n] : (((long) q * 1103515245L + 12345L) & 2147483647L);
            foundSum += bstFind(root, kq);
        }
        return foundSum + bstCount(root);
    }

    // 9. Stack Bytecode VM (~2.4M instructions)
    static final int OP_PUSH = 0, OP_ADD = 1, OP_SUB = 2, OP_MUL = 3, OP_DUP = 4, OP_SWAP = 5,
                     OP_LT = 6, OP_JZ = 7, OP_JMP = 8, OP_LOAD = 9, OP_STORE = 10, OP_MOD = 11, OP_HALT = 12;

    static long benchBytecodeVm() {
        int[] code = new int[64];
        long[] arg = new long[64];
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
        code[15] = OP_PUSH; arg[15] = 1000000007L;
        code[16] = OP_MOD;
        code[17] = OP_STORE; arg[17] = 0;
        code[18] = OP_LOAD; arg[18] = 1;
        code[19] = OP_PUSH; arg[19] = 1;
        code[20] = OP_ADD;
        code[21] = OP_STORE; arg[21] = 1;
        code[22] = OP_JMP; arg[22] = 4;
        code[23] = OP_LOAD; arg[23] = 0;
        code[24] = OP_HALT;

        long[] stk = new long[64], locals = new long[16];
        int sp = 0, pc = 0;
        while (true) {
            int op = code[pc];
            long im = arg[pc];
            pc++;
            switch (op) {
                case OP_PUSH: stk[sp++] = im; break;
                case OP_ADD: sp--; stk[sp - 1] += stk[sp]; break;
                case OP_SUB: sp--; stk[sp - 1] -= stk[sp]; break;
                case OP_MUL: sp--; stk[sp - 1] *= stk[sp]; break;
                case OP_MOD: sp--; stk[sp - 1] %= stk[sp]; break;
                case OP_DUP: stk[sp] = stk[sp - 1]; sp++; break;
                case OP_SWAP: { long t = stk[sp - 1]; stk[sp - 1] = stk[sp - 2]; stk[sp - 2] = t; break; }
                case OP_LT: sp--; stk[sp - 1] = (stk[sp - 1] < stk[sp]) ? 1 : 0; break;
                case OP_JZ: sp--; if (stk[sp] == 0) pc = (int) im; break;
                case OP_JMP: pc = (int) im; break;
                case OP_LOAD: stk[sp++] = locals[(int) im]; break;
                case OP_STORE: sp--; locals[(int) im] = stk[sp]; break;
                case OP_HALT: return stk[sp - 1];
                default: return 0;
            }
        }
    }

    // 10. CSV String Parsing + HashMap Aggregation (30,000 rows)
    static long benchCsvParseAgg() {
        String[] keys = new String[64];
        for (int k = 0; k < 64; k++) keys[k] = "cat_" + k;
        String[] rows = new String[30000];
        for (int i = 0; i < 30000; i++) {
            int ki = (i * 17 + 5) & 63;
            int val = (i * 97 + 13) % 10000;
            int wt = (i % 9) + 1;
            rows[i] = keys[ki] + "," + val + "," + wt;
        }
        HashMap<String, Long> totals = new HashMap<>(128);
        for (int k = 0; k < 64; k++) totals.put(keys[k], 0L);
        for (int i = 0; i < 30000; i++) {
            String row = rows[i];
            int rlen = row.length(), c1 = -1, c2 = -1;
            for (int p = 0; p < rlen; p++) {
                if (row.charAt(p) == ',') {
                    if (c1 < 0) c1 = p; else { c2 = p; break; }
                }
            }
            int kid = 0;
            for (int j = 4; j < c1; j++) kid = kid * 10 + (row.charAt(j) - '0');
            long v1 = 0;
            for (int j = c1 + 1; j < c2; j++) v1 = v1 * 10 + (row.charAt(j) - '0');
            long v2 = 0;
            for (int j = c2 + 1; j < rlen; j++) v2 = v2 * 10 + (row.charAt(j) - '0');
            String ks = keys[kid];
            totals.put(ks, totals.get(ks) + v1 * v2);
        }
        long grand = 0;
        for (int k = 0; k < 64; k++) grand += (long)(k + 1) * totals.get(keys[k]);
        return grand;
    }

    // 11. Dynamic List Pipeline (200k push, filter, map, reduce)
    static long benchListPipeline() {
        int n = 200000;
        int cap1 = 16, len1 = 0;
        long[] src = new long[cap1];
        long seed = 99991;
        for (int i = 0; i < n; i++) {
            seed = (seed * 1664525L + 1013904223L) & 65535L;
            if (len1 == cap1) { cap1 *= 2; src = java.util.Arrays.copyOf(src, cap1); }
            src[len1++] = seed;
        }
        int cap2 = 16, len2 = 0;
        long[] flt = new long[cap2];
        for (int i = 0; i < len1; i++) {
            long v = src[i];
            if ((v & 3) != 0 && v > 10000) {
                if (len2 == cap2) { cap2 *= 2; flt = java.util.Arrays.copyOf(flt, cap2); }
                flt[len2++] = v;
            }
        }
        for (int i = 0; i < len2; i++) {
            long x = flt[i];
            flt[i] = ((x * 3) ^ (x >> 2)) & 131071L;
        }
        long acc = 0;
        for (int i = 0; i < len2; i++) acc += flt[i];
        return (long) len2 * 1000000L + (acc % 1000000L);
    }

    // 12. Binary Protocol FSM (500 KB stream)
    static final int ST_SYNC = 0, ST_TYPE = 1, ST_LEN = 2, ST_PAYLOAD = 3, ST_CHECK = 4;
    static final class FsmState {
        int st, pktType, pktLen, pos, xorAcc;
        long pktSum, validPkts, totalPayload, type1, type2, type3, type4;
    }

    static void fsmCommitPacket(FsmState fs) {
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

    static long benchProtocolFsm() {
        int cap = 520000;
        byte[] stream = new byte[cap];
        int pos = 0;
        long seed = 777;
        while (pos + 24 < cap) {
            seed = (seed * 1664525L + 1013904223L) & 2147483647L;
            int ptype = (int) (seed & 3L) + 1;
            int plen = (int) ((seed >> 4) & 15L) + 1;
            stream[pos] = (byte) 170;
            stream[pos + 1] = (byte) ptype;
            stream[pos + 2] = (byte) plen;
            int x = ptype ^ plen;
            for (int j = 0; j < plen; j++) {
                int b = (int) ((seed + (long) j * 31L) & 255L);
                stream[pos + 3 + j] = (byte) b;
                x ^= b;
            }
            if (((seed >> 12) & 15L) == 0) x ^= 1;
            stream[pos + 3 + plen] = (byte) (x & 255);
            pos += 4 + plen;
        }
        FsmState fs = new FsmState();
        for (int i = 0; i < pos; i++) {
            int b = stream[i] & 255;
            switch (fs.st) {
                case ST_SYNC: if (b == 170) fs.st = ST_TYPE; break;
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
                    if (b == (fs.xorAcc & 255)) fsmCommitPacket(fs);
                    else fs.st = ST_SYNC;
                    break;
                default: fs.st = ST_SYNC; break;
            }
        }
        return fs.validPkts * 1000000L + (fs.totalPayload % 1000000L)
             + fs.type1 * 3 + fs.type2 * 5 + fs.type3 * 7 + fs.type4 * 11;
    }

    static long runOne(String name) {
        switch (name) {
            case "nqueens": return benchNqueens();
            case "heapsort_bsearch": return benchHeapsortBsearch();
            case "dijkstra_grid": return benchDijkstraGrid();
            case "game_of_life": return benchGameOfLife();
            case "lu_solve": return benchLuSolve();
            case "raytrace": return benchRaytrace();
            case "chacha20_crc32": return benchChacha20Crc32();
            case "bst_heap": return benchBstHeap();
            case "bytecode_vm": return benchBytecodeVm();
            case "csv_parse_agg": return benchCsvParseAgg();
            case "list_pipeline": return benchListPipeline();
            case "protocol_fsm": return benchProtocolFsm();
            default: throw new IllegalArgumentException("UNKNOWN " + name);
        }
    }

    public static void main(String[] args) {
        if (args.length < 1) {
            System.err.println("Usage: java BenchJava <name> [runs]");
            System.exit(1);
        }
        String name = args[0];
        int runs = (args.length >= 2) ? Integer.parseInt(args[1]) : 5;
        // 3 JIT warmup iterations so HotSpot C2 compiles the hot methods fairly!
        for (int w = 0; w < 3; w++) runOne(name);
        double[] times = new double[runs];
        long res = 0;
        for (int r = 0; r < runs; r++) {
            long t0 = System.nanoTime();
            res = runOne(name);
            long t1 = System.nanoTime();
            times[r] = (t1 - t0) / 1e6;
        }
        java.util.Arrays.sort(times);
        System.out.printf(java.util.Locale.US, "RESULT %s %d %.3f%n", name, res, times[runs / 2]);
    }
}
