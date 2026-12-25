/* ===================================================================
 * C Reference (gcc -O3 & clang -O3) — Unbiased Full-Language Suite
 * Exact same algorithms, PRNGs, data structures & integer checksums.
 * =================================================================== */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

/* 1. N-Queens (N=12) */
static int64_t nq_solve(int64_t row, int64_t n, int64_t *col, int64_t *d1, int64_t *d2) {
    if (row == n) return 1;
    int64_t cnt = 0;
    for (int64_t c = 0; c < n; c++) {
        int64_t k1 = row + c;
        int64_t k2 = row - c + n;
        if (col[c] == 0 && d1[k1] == 0 && d2[k2] == 0) {
            col[c] = 1; d1[k1] = 1; d2[k2] = 1;
            cnt += nq_solve(row + 1, n, col, d1, d2);
            col[c] = 0; d1[k1] = 0; d2[k2] = 0;
        }
    }
    return cnt;
}

static int64_t bench_nqueens(void) {
    int64_t n = 12;
    int64_t *col = (int64_t *)calloc((size_t)n, sizeof(int64_t));
    int64_t *d1 = (int64_t *)calloc((size_t)(2 * n + 2), sizeof(int64_t));
    int64_t *d2 = (int64_t *)calloc((size_t)(2 * n + 2), sizeof(int64_t));
    int64_t r = nq_solve(0, n, col, d1, d2);
    free(col); free(d1); free(d2);
    return r;
}

/* 2. Heapsort (200k) + 200k Binary Searches */
static void hs_sift_down(int64_t *a, int64_t start, int64_t end_i) {
    int64_t root = start;
    while (1) {
        int64_t child = root * 2 + 1;
        if (child > end_i) break;
        int64_t sw = root;
        if (a[sw] < a[child]) sw = child;
        if (child + 1 <= end_i && a[sw] < a[child + 1]) sw = child + 1;
        if (sw == root) break;
        int64_t tmp = a[root]; a[root] = a[sw]; a[sw] = tmp;
        root = sw;
    }
}

static int64_t bsearch_i64(const int64_t *a, int64_t n, int64_t target) {
    int64_t lo = 0, hi = n - 1;
    while (lo <= hi) {
        int64_t mid = lo + ((hi - lo) >> 1);
        int64_t v = a[mid];
        if (v == target) return mid;
        else if (v < target) lo = mid + 1;
        else hi = mid - 1;
    }
    return -1;
}

static int64_t bench_heapsort_bsearch(void) {
    int64_t n = 200000;
    int64_t *a = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    int64_t seed = 42;
    for (int64_t i = 0; i < n; i++) {
        seed = (seed * 1664525LL + 1013904223LL) & 2147483647LL;
        a[i] = seed;
    }
    for (int64_t st = (n - 2) >> 1; st >= 0; st--) hs_sift_down(a, st, n - 1);
    for (int64_t en = n - 1; en > 0; en--) {
        int64_t tmp = a[en]; a[en] = a[0]; a[0] = tmp;
        hs_sift_down(a, 0, en - 1);
    }
    int64_t found_sum = 0;
    for (int64_t q = 0; q < n; q++) {
        int64_t tgt = ((q & 1) == 0) ? a[(q * 31) % n] : ((q * 7919LL + 13LL) & 2147483647LL);
        int64_t pos = bsearch_i64(a, n, tgt);
        if (pos >= 0) found_sum += pos;
    }
    int64_t res = a[0] + a[n >> 1] + a[n - 1] + found_sum;
    free(a);
    return res;
}

/* 3. Dijkstra Shortest Path on Weighted 160x160 Grid */
static int64_t pq_push(int64_t *hv, int64_t *hd, int64_t hlen, int64_t v, int64_t d) {
    int64_t idx = hlen;
    hv[idx] = v; hd[idx] = d;
    while (idx > 0) {
        int64_t p = (idx - 1) >> 1;
        if (hd[p] <= hd[idx]) break;
        int64_t tv = hv[p], td = hd[p];
        hv[p] = hv[idx]; hd[p] = hd[idx];
        hv[idx] = tv; hd[idx] = td;
        idx = p;
    }
    return hlen + 1;
}

static void pq_pop_fix(int64_t *hv, int64_t *hd, int64_t nlen) {
    int64_t idx = 0;
    while (1) {
        int64_t l = idx * 2 + 1;
        if (l >= nlen) break;
        int64_t sm = l;
        int64_t r = l + 1;
        if (r < nlen && hd[r] < hd[l]) sm = r;
        if (hd[idx] <= hd[sm]) break;
        int64_t tv = hv[idx], td = hd[idx];
        hv[idx] = hv[sm]; hd[idx] = hd[sm];
        hv[sm] = tv; hd[sm] = td;
        idx = sm;
    }
}

static int64_t bench_dijkstra_grid(void) {
    int64_t w = 160, h = 160, nv = w * h, inf = 1000000000LL;
    int64_t *dist = (int64_t *)malloc((size_t)nv * sizeof(int64_t));
    int64_t *hv = (int64_t *)malloc((size_t)(nv * 6) * sizeof(int64_t));
    int64_t *hd = (int64_t *)malloc((size_t)(nv * 6) * sizeof(int64_t));
    for (int64_t i = 0; i < nv; i++) dist[i] = inf;
    dist[0] = 0;
    int64_t hlen = pq_push(hv, hd, 0, 0, 0);
    while (hlen > 0) {
        int64_t u = hv[0], d = hd[0];
        hlen--;
        hv[0] = hv[hlen]; hd[0] = hd[hlen];
        if (hlen > 0) pq_pop_fix(hv, hd, hlen);
        if (d > dist[u]) continue;
        int64_t ux = u % w, uy = u / w;
        if (ux + 1 < w) {
            int64_t v = u + 1;
            int64_t nd = d + 1 + ((u * 2654435761LL + v * 1597334677LL) & 63);
            if (nd < dist[v]) { dist[v] = nd; hlen = pq_push(hv, hd, hlen, v, nd); }
        }
        if (ux > 0) {
            int64_t v = u - 1;
            int64_t nd = d + 1 + ((u * 2654435761LL + v * 1597334677LL) & 63);
            if (nd < dist[v]) { dist[v] = nd; hlen = pq_push(hv, hd, hlen, v, nd); }
        }
        if (uy + 1 < h) {
            int64_t v = u + w;
            int64_t nd = d + 1 + ((u * 2654435761LL + v * 1597334677LL) & 63);
            if (nd < dist[v]) { dist[v] = nd; hlen = pq_push(hv, hd, hlen, v, nd); }
        }
        if (uy > 0) {
            int64_t v = u - w;
            int64_t nd = d + 1 + ((u * 2654435761LL + v * 1597334677LL) & 63);
            if (nd < dist[v]) { dist[v] = nd; hlen = pq_push(hv, hd, hlen, v, nd); }
        }
    }
    int64_t total = 0;
    for (int64_t i = 0; i < nv; i++) total += dist[i];
    free(dist); free(hv); free(hd);
    return total;
}

/* 4. Conway's Game of Life (256x256, 120 gens) */
static int64_t bench_game_of_life(void) {
    int64_t w = 256, h = 256, sz = w * h;
    uint8_t *cur = (uint8_t *)calloc((size_t)sz, 1);
    uint8_t *nxt = (uint8_t *)calloc((size_t)sz, 1);
    int64_t seed = 20261225;
    for (int64_t y = 1; y < h - 1; y++) {
        int64_t row = y * w;
        for (int64_t x = 1; x < w - 1; x++) {
            seed = (seed * 1664525LL + 1013904223LL) & 2147483647LL;
            if (((seed >> 16) & 3) == 0) cur[row + x] = 1;
        }
    }
    for (int64_t g = 0; g < 120; g++) {
        for (int64_t y = 1; y < h - 1; y++) {
            int64_t r_up = (y - 1) * w, r_md = y * w, r_dn = (y + 1) * w;
            for (int64_t x = 1; x < w - 1; x++) {
                int nb = cur[r_up + x - 1] + cur[r_up + x] + cur[r_up + x + 1]
                       + cur[r_md + x - 1] + cur[r_md + x + 1]
                       + cur[r_dn + x - 1] + cur[r_dn + x] + cur[r_dn + x + 1];
                int cell = cur[r_md + x];
                nxt[r_md + x] = (nb == 3 || (cell == 1 && nb == 2)) ? 1 : 0;
            }
        }
        uint8_t *tmp = cur; cur = nxt; nxt = tmp;
    }
    int64_t chk = 0;
    for (int64_t idx = 0; idx < sz; idx++) {
        if (cur[idx] != 0) chk += idx + 1;
    }
    free(cur); free(nxt);
    return chk;
}

/* 5. General Linear Solver: Gaussian Elimination with Partial Pivoting (N=200) */
static int64_t bench_lu_solve(void) {
    int64_t n = 200;
    double *a = (double *)malloc((size_t)(n * n) * sizeof(double));
    double *b = (double *)malloc((size_t)n * sizeof(double));
    double *x = (double *)malloc((size_t)n * sizeof(double));
    for (int64_t i = 0; i < n; i++) {
        int64_t row = i * n;
        for (int64_t j = 0; j < n; j++) {
            a[row + j] = (i == j) ? (20.0 + (double)(i % 7))
                                  : (double)(((i * 31 + j * 17) % 19) - 9) * 0.05;
        }
        b[i] = (double)((i * 13 + 7) % 23) * 0.25;
    }
    for (int64_t i = 0; i < n; i++) {
        int64_t piv = i;
        double max_v = fabs(a[i * n + i]);
        for (int64_t r = i + 1; r < n; r++) {
            double v = fabs(a[r * n + i]);
            if (v > max_v) { max_v = v; piv = r; }
        }
        if (piv != i) {
            int64_t ri = i * n, rp = piv * n;
            for (int64_t c = i; c < n; c++) {
                double t = a[ri + c]; a[ri + c] = a[rp + c]; a[rp + c] = t;
            }
            double tb = b[i]; b[i] = b[piv]; b[piv] = tb;
        }
        double diag = a[i * n + i];
        int64_t ri2 = i * n;
        for (int64_t r = i + 1; r < n; r++) {
            int64_t rr = r * n;
            double fac = a[rr + i] / diag;
            for (int64_t c = i + 1; c < n; c++) a[rr + c] -= fac * a[ri2 + c];
            b[r] -= fac * b[i];
        }
    }
    for (int64_t i = n - 1; i >= 0; i--) {
        double s = b[i];
        int64_t ri3 = i * n;
        for (int64_t c = i + 1; c < n; c++) s -= a[ri3 + c] * x[c];
        x[i] = s / a[ri3 + i];
    }
    double sum_x = 0.0;
    for (int64_t i = 0; i < n; i++) sum_x += (double)(i + 1) * x[i];
    free(a); free(b); free(x);
    return (int64_t)(sum_x * 1000.0);
}

/* 6. 3D Raytracer (240x180, 6 spheres) */
static int64_t rt_intersect(double ox, double oy, double oz, double dx, double dy, double dz,
                            const double *sx, const double *sy, const double *sz, const double *sr, double *out_t) {
    double best_t = 1e9;
    int64_t best_i = -1;
    for (int64_t k = 0; k < 6; k++) {
        double ex = ox - sx[k], ey = oy - sy[k], ez = oz - sz[k];
        double b = ex * dx + ey * dy + ez * dz;
        double c = ex * ex + ey * ey + ez * ez - sr[k] * sr[k];
        double disc = b * b - c;
        if (disc > 0.0) {
            double t = -b - sqrt(disc);
            if (t > 0.001 && t < best_t) { best_t = t; best_i = k; }
        }
    }
    *out_t = best_t;
    return best_i;
}

static double rt_trace(double ox, double oy, double oz, double dx, double dy, double dz,
                       const double *sx, const double *sy, const double *sz, const double *sr, const double *sa,
                       int depth, double *out_t) {
    int64_t hit = rt_intersect(ox, oy, oz, dx, dy, dz, sx, sy, sz, sr, out_t);
    if (hit < 0) return 0.05;
    double t = *out_t;
    double px = ox + dx * t, py = oy + dy * t, pz = oz + dz * t;
    double inv_r = 1.0 / sr[hit];
    double nx = (px - sx[hit]) * inv_r, ny = (py - sy[hit]) * inv_r, nz = (pz - sz[hit]) * inv_r;
    double lx = 0.5773502691896258, ly = 0.5773502691896258, lz = -0.5773502691896258;
    double ndl = nx * lx + ny * ly + nz * lz;
    if (ndl < 0.0) ndl = 0.0;
    double shade = 0.1;
    if (ndl > 0.0) {
        if (rt_intersect(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, lx, ly, lz, sx, sy, sz, sr, out_t) < 0) {
            shade += ndl * 0.9;
        }
    }
    double col = shade * sa[hit];
    if (depth > 0) {
        double dn = dx * nx + dy * ny + dz * nz;
        double rx = dx - 2.0 * dn * nx, ry = dy - 2.0 * dn * ny, rz = dz - 2.0 * dn * nz;
        double refl = rt_trace(px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002, rx, ry, rz, sx, sy, sz, sr, sa, depth - 1, out_t);
        col = col * 0.7 + refl * 0.3;
    }
    if (col > 1.0) col = 1.0;
    return col;
}

static int64_t bench_raytrace(void) {
    double sx[6] = {0.0, -2.2, 2.0, 0.0, -0.8, 1.1};
    double sy[6] = {0.0, 0.5, -0.3, -101.5, 1.7, 1.4};
    double sz[6] = {5.0, 6.0, 4.8, 5.0, 4.2, 6.5};
    double sr[6] = {1.2, 1.0, 0.9, 100.0, 0.65, 0.8};
    double sa[6] = {0.9, 0.75, 0.85, 0.6, 0.95, 0.8};
    double out_t = 0.0;
    int64_t w = 240, h = 180, acc = 0;
    for (int64_t py = 0; py < h; py++) {
        double vy = (0.5 - ((double)py + 0.5) / (double)h) * 1.5;
        for (int64_t px = 0; px < w; px++) {
            double vx = (((double)px + 0.5) / (double)w - 0.5) * 2.0;
            double vz = 1.5;
            double inv_l = 1.0 / sqrt(vx * vx + vy * vy + vz * vz);
            double c = rt_trace(0.0, 0.4, 0.0, vx * inv_l, vy * inv_l, vz * inv_l, sx, sy, sz, sr, sa, 1, &out_t);
            acc += (int64_t)(c * 255.0);
        }
    }
    return acc;
}

/* 7. ChaCha20 (2 MiB) + IEEE CRC32 */
static inline void cc_qr(uint32_t *x, int a, int b, int c, int d) {
    uint32_t va = x[a], vb = x[b], vc = x[c], vd = x[d];
    va += vb; vd ^= va; vd = (vd << 16) | (vd >> 16);
    vc += vd; vb ^= vc; vb = (vb << 12) | (vb >> 20);
    va += vb; vd ^= va; vd = (vd << 8) | (vd >> 24);
    vc += vd; vb ^= vc; vb = (vb << 7) | (vb >> 25);
    x[a] = va; x[b] = vb; x[c] = vc; x[d] = vd;
}

static int64_t bench_chacha20_crc32(void) {
    int64_t n_blocks = 32768;
    int64_t total_bytes = n_blocks * 64;
    uint8_t *buf = (uint8_t *)malloc((size_t)total_bytes);
    uint32_t st[16], wk[16];
    st[0] = 1634760805U; st[1] = 857760878U; st[2] = 2036477234U; st[3] = 1797285236U;
    for (uint32_t k = 4; k < 16; k++) st[k] = (uint32_t)((uint64_t)k * 2654435761ULL + 12345ULL);
    for (int64_t blk = 0; blk < n_blocks; blk++) {
        st[12] = (uint32_t)blk;
        memcpy(wk, st, sizeof(st));
        for (int r = 0; r < 10; r++) {
            cc_qr(wk, 0, 4, 8, 12); cc_qr(wk, 1, 5, 9, 13);
            cc_qr(wk, 2, 6, 10, 14); cc_qr(wk, 3, 7, 11, 15);
            cc_qr(wk, 0, 5, 10, 15); cc_qr(wk, 1, 6, 11, 12);
            cc_qr(wk, 2, 7, 8, 13); cc_qr(wk, 3, 4, 9, 14);
        }
        int64_t base = blk * 64;
        for (int i = 0; i < 16; i++) {
            uint32_t wv = wk[i] + st[i];
            int64_t off = base + i * 4;
            buf[off] = (uint8_t)(wv & 255U);
            buf[off + 1] = (uint8_t)((wv >> 8) & 255U);
            buf[off + 2] = (uint8_t)((wv >> 16) & 255U);
            buf[off + 3] = (uint8_t)((wv >> 24) & 255U);
        }
    }
    uint32_t tbl[256];
    for (uint32_t ti = 0; ti < 256; ti++) {
        uint32_t c = ti;
        for (int b = 0; b < 8; b++) c = (c & 1U) ? ((c >> 1) ^ 3988292384U) : (c >> 1);
        tbl[ti] = c;
    }
    uint32_t crc = 0xFFFFFFFFU;
    for (int64_t bi = 0; bi < total_bytes; bi++) crc = tbl[(crc ^ buf[bi]) & 255U] ^ (crc >> 8);
    free(buf);
    return (int64_t)(crc ^ 0xFFFFFFFFU);
}

/* 8. Real Escaping Heap BST (40k inserts + 80k lookups) */
typedef struct BstNode {
    int64_t key, val;
    struct BstNode *left, *right;
} BstNode;

static BstNode *bst_new(int64_t k, int64_t v) {
    BstNode *n = (BstNode *)malloc(sizeof(BstNode));
    n->key = k; n->val = v; n->left = NULL; n->right = NULL;
    return n;
}

static BstNode *bst_insert(BstNode *root, int64_t k, int64_t v) {
    if (!root) return bst_new(k, v);
    BstNode *cur = root;
    while (1) {
        if (k < cur->key) {
            if (!cur->left) { cur->left = bst_new(k, v); return root; }
            cur = cur->left;
        } else if (k > cur->key) {
            if (!cur->right) { cur->right = bst_new(k, v); return root; }
            cur = cur->right;
        } else {
            cur->val = v; return root;
        }
    }
}

static int64_t bst_find(const BstNode *root, int64_t k) {
    const BstNode *cur = root;
    while (cur) {
        if (k == cur->key) return cur->val;
        else if (k < cur->key) cur = cur->left;
        else cur = cur->right;
    }
    return 0;
}

static int64_t bst_count_free(BstNode *node) {
    if (!node) return 0;
    int64_t c = 1 + bst_count_free(node->left) + bst_count_free(node->right);
    free(node);
    return c;
}

static int64_t bench_bst_heap(void) {
    int64_t n = 40000;
    BstNode *root = NULL;
    int64_t *keys = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    int64_t seed = 1337;
    for (int64_t i = 0; i < n; i++) {
        seed = (seed * 1664525LL + 1013904223LL) & 2147483647LL;
        keys[i] = seed;
        root = bst_insert(root, seed, (i * 7 + 3) & 1023);
    }
    int64_t found_sum = 0;
    for (int64_t q = 0; q < 80000; q++) {
        int64_t kq = ((q & 1) == 0) ? keys[(q * 13) % n] : ((q * 1103515245LL + 12345LL) & 2147483647LL);
        found_sum += bst_find(root, kq);
    }
    int64_t cnt = bst_count_free(root);
    free(keys);
    return found_sum + cnt;
}

/* 9. Stack Bytecode VM (~2.4M instructions) */
enum {
    OP_PUSH = 0, OP_ADD, OP_SUB, OP_MUL, OP_DUP, OP_SWAP, OP_LT,
    OP_JZ, OP_JMP, OP_LOAD, OP_STORE, OP_MOD, OP_HALT
};

static int64_t bench_bytecode_vm(void) {
    int64_t code[64] = {0}, arg[64] = {0};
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
    code[15] = OP_PUSH; arg[15] = 1000000007LL;
    code[16] = OP_MOD;
    code[17] = OP_STORE; arg[17] = 0;
    code[18] = OP_LOAD; arg[18] = 1;
    code[19] = OP_PUSH; arg[19] = 1;
    code[20] = OP_ADD;
    code[21] = OP_STORE; arg[21] = 1;
    code[22] = OP_JMP; arg[22] = 4;
    code[23] = OP_LOAD; arg[23] = 0;
    code[24] = OP_HALT;

    int64_t stk[64] = {0}, locals[16] = {0};
    int64_t sp = 0, pc = 0;
    while (1) {
        int64_t op = code[pc], im = arg[pc];
        pc++;
        switch (op) {
            case OP_PUSH: stk[sp++] = im; break;
            case OP_ADD: sp--; stk[sp - 1] += stk[sp]; break;
            case OP_SUB: sp--; stk[sp - 1] -= stk[sp]; break;
            case OP_MUL: sp--; stk[sp - 1] *= stk[sp]; break;
            case OP_MOD: sp--; stk[sp - 1] %= stk[sp]; break;
            case OP_DUP: stk[sp] = stk[sp - 1]; sp++; break;
            case OP_SWAP: { int64_t t = stk[sp - 1]; stk[sp - 1] = stk[sp - 2]; stk[sp - 2] = t; break; }
            case OP_LT: sp--; stk[sp - 1] = (stk[sp - 1] < stk[sp]) ? 1 : 0; break;
            case OP_JZ: sp--; if (stk[sp] == 0) pc = im; break;
            case OP_JMP: pc = im; break;
            case OP_LOAD: stk[sp++] = locals[im]; break;
            case OP_STORE: sp--; locals[im] = stk[sp]; break;
            case OP_HALT: return stk[sp - 1];
            default: return 0;
        }
    }
}

/* 10. CSV String Parsing + String-Key HashMap Aggregation (30,000 rows) */
typedef struct { char *key; int64_t val; } StrEntry;
static uint32_t fnv1a_str(const char *s) {
    uint32_t h = 2166136261U;
    while (*s) { h ^= (uint8_t)*s++; h *= 16777619U; }
    return h;
}
static void smap_add(StrEntry *tbl, int cap, const char *key, int64_t delta) {
    int mask = cap - 1;
    int idx = (int)(fnv1a_str(key) & (uint32_t)mask);
    while (tbl[idx].key) {
        if (strcmp(tbl[idx].key, key) == 0) { tbl[idx].val += delta; return; }
        idx = (idx + 1) & mask;
    }
    tbl[idx].key = (char *)key;
    tbl[idx].val = delta;
}
static int64_t smap_get(StrEntry *tbl, int cap, const char *key) {
    int mask = cap - 1;
    int idx = (int)(fnv1a_str(key) & (uint32_t)mask);
    while (tbl[idx].key) {
        if (strcmp(tbl[idx].key, key) == 0) return tbl[idx].val;
        idx = (idx + 1) & mask;
    }
    return 0;
}

static int64_t bench_csv_parse_agg(void) {
    char keys[64][16];
    for (int k = 0; k < 64; k++) snprintf(keys[k], sizeof(keys[k]), "cat_%d", k);
    char **rows = (char **)malloc(30000 * sizeof(char *));
    for (int i = 0; i < 30000; i++) {
        int ki = (i * 17 + 5) & 63;
        int val = (i * 97 + 13) % 10000;
        int wt = (i % 9) + 1;
        rows[i] = (char *)malloc(32);
        snprintf(rows[i], 32, "%s,%d,%d", keys[ki], val, wt);
    }
    StrEntry tbl[256];
    memset(tbl, 0, sizeof(tbl));
    for (int k = 0; k < 64; k++) smap_add(tbl, 256, keys[k], 0);
    for (int i = 0; i < 30000; i++) {
        const char *row = rows[i];
        int rlen = (int)strlen(row), c1 = -1, c2 = -1;
        for (int p = 0; p < rlen; p++) {
            if (row[p] == ',') {
                if (c1 < 0) c1 = p;
                else { c2 = p; break; }
            }
        }
        int kid = 0;
        for (int j = 4; j < c1; j++) kid = kid * 10 + (row[j] - '0');
        int64_t v1 = 0;
        for (int j = c1 + 1; j < c2; j++) v1 = v1 * 10 + (row[j] - '0');
        int64_t v2 = 0;
        for (int j = c2 + 1; j < rlen; j++) v2 = v2 * 10 + (row[j] - '0');
        smap_add(tbl, 256, keys[kid], v1 * v2);
    }
    int64_t grand = 0;
    for (int k = 0; k < 64; k++) grand += (int64_t)(k + 1) * smap_get(tbl, 256, keys[k]);
    for (int i = 0; i < 30000; i++) free(rows[i]);
    free(rows);
    return grand;
}

/* 11. Dynamic List Pipeline (200k push, filter, map, reduce) */
static int64_t bench_list_pipeline(void) {
    int64_t n = 200000;
    int64_t cap1 = 16, len1 = 0;
    int64_t *src = (int64_t *)malloc((size_t)cap1 * sizeof(int64_t));
    int64_t seed = 99991;
    for (int64_t i = 0; i < n; i++) {
        seed = (seed * 1664525LL + 1013904223LL) & 65535LL;
        if (len1 == cap1) { cap1 *= 2; src = (int64_t *)realloc(src, (size_t)cap1 * sizeof(int64_t)); }
        src[len1++] = seed;
    }
    int64_t cap2 = 16, len2 = 0;
    int64_t *flt = (int64_t *)malloc((size_t)cap2 * sizeof(int64_t));
    for (int64_t i = 0; i < len1; i++) {
        int64_t v = src[i];
        if ((v & 3) != 0 && v > 10000) {
            if (len2 == cap2) { cap2 *= 2; flt = (int64_t *)realloc(flt, (size_t)cap2 * sizeof(int64_t)); }
            flt[len2++] = v;
        }
    }
    for (int64_t i = 0; i < len2; i++) {
        int64_t x = flt[i];
        flt[i] = ((x * 3) ^ (x >> 2)) & 131071LL;
    }
    int64_t acc = 0;
    for (int64_t i = 0; i < len2; i++) acc += flt[i];
    free(src); free(flt);
    return len2 * 1000000LL + (acc % 1000000LL);
}

/* 12. Binary Protocol FSM (500 KB stream) */
enum { ST_SYNC = 0, ST_TYPE, ST_LEN, ST_PAYLOAD, ST_CHECK };
typedef struct {
    int64_t st, pkt_type, pkt_len, pos, xor_acc, pkt_sum;
    int64_t valid_pkts, total_payload, type1, type2, type3, type4;
} FsmState;

static void fsm_commit_packet(FsmState *fs) {
    fs->valid_pkts++;
    fs->total_payload += fs->pkt_sum;
    switch (fs->pkt_type) {
        case 1: fs->type1++; break;
        case 2: fs->type2++; break;
        case 3: fs->type3++; break;
        default: fs->type4++; break;
    }
    fs->st = ST_SYNC;
    fs->pkt_sum = 0;
    fs->xor_acc = 0;
}

static int64_t bench_protocol_fsm(void) {
    int64_t cap = 520000;
    uint8_t *stream = (uint8_t *)malloc((size_t)cap);
    int64_t pos = 0, seed = 777;
    while (pos + 24 < cap) {
        seed = (seed * 1664525LL + 1013904223LL) & 2147483647LL;
        int64_t ptype = (seed & 3) + 1;
        int64_t plen = ((seed >> 4) & 15) + 1;
        stream[pos] = 170;
        stream[pos + 1] = (uint8_t)ptype;
        stream[pos + 2] = (uint8_t)plen;
        int64_t x = ptype ^ plen;
        for (int64_t j = 0; j < plen; j++) {
            int64_t b = (seed + j * 31) & 255;
            stream[pos + 3 + j] = (uint8_t)b;
            x ^= b;
        }
        if (((seed >> 12) & 15) == 0) x ^= 1;
        stream[pos + 3 + plen] = (uint8_t)(x & 255);
        pos += 4 + plen;
    }
    FsmState fs;
    memset(&fs, 0, sizeof(fs));
    for (int64_t i = 0; i < pos; i++) {
        int64_t b = stream[i];
        switch (fs.st) {
            case ST_SYNC: if (b == 170) fs.st = ST_TYPE; break;
            case ST_TYPE:
                if (b >= 1 && b <= 4) { fs.pkt_type = b; fs.xor_acc = b; fs.st = ST_LEN; }
                else fs.st = ST_SYNC;
                break;
            case ST_LEN:
                if (b >= 1 && b <= 16) { fs.pkt_len = b; fs.pos = 0; fs.pkt_sum = 0; fs.xor_acc ^= b; fs.st = ST_PAYLOAD; }
                else fs.st = ST_SYNC;
                break;
            case ST_PAYLOAD:
                fs.pkt_sum += b; fs.xor_acc ^= b; fs.pos++;
                if (fs.pos >= fs.pkt_len) fs.st = ST_CHECK;
                break;
            case ST_CHECK:
                if (b == (fs.xor_acc & 255)) fsm_commit_packet(&fs);
                else fs.st = ST_SYNC;
                break;
            default: fs.st = ST_SYNC; break;
        }
    }
    free(stream);
    return fs.valid_pkts * 1000000LL + (fs.total_payload % 1000000LL)
         + fs.type1 * 3 + fs.type2 * 5 + fs.type3 * 7 + fs.type4 * 11;
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "Usage: bench_c <name>\n"); return 1; }
    const char *name = argv[1];
    LARGE_INTEGER freq, t0, t1;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t0);
    int64_t res = 0;
    if (strcmp(name, "nqueens") == 0) res = bench_nqueens();
    else if (strcmp(name, "heapsort_bsearch") == 0) res = bench_heapsort_bsearch();
    else if (strcmp(name, "dijkstra_grid") == 0) res = bench_dijkstra_grid();
    else if (strcmp(name, "game_of_life") == 0) res = bench_game_of_life();
    else if (strcmp(name, "lu_solve") == 0) res = bench_lu_solve();
    else if (strcmp(name, "raytrace") == 0) res = bench_raytrace();
    else if (strcmp(name, "chacha20_crc32") == 0) res = bench_chacha20_crc32();
    else if (strcmp(name, "bst_heap") == 0) res = bench_bst_heap();
    else if (strcmp(name, "bytecode_vm") == 0) res = bench_bytecode_vm();
    else if (strcmp(name, "csv_parse_agg") == 0) res = bench_csv_parse_agg();
    else if (strcmp(name, "list_pipeline") == 0) res = bench_list_pipeline();
    else if (strcmp(name, "protocol_fsm") == 0) res = bench_protocol_fsm();
    else { fprintf(stderr, "UNKNOWN %s\n", name); return 1; }
    QueryPerformanceCounter(&t1);
    double ms = (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)freq.QuadPart;
    printf("RESULT %s %lld %.3f\n", name, (long long)res, ms);
    return 0;
}
