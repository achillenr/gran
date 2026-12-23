#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <windows.h>

typedef struct { double x; double y; } Vec2;
typedef struct { double x; double y; double z; } Vec3;
typedef struct { double x; double y; } Particle;

static int64_t fib_c(int64_t n) {
    if (n <= 1) return n;
    return fib_c(n - 1) + fib_c(n - 2);
}

static void qs_sort(int64_t *arr, int64_t lo, int64_t hi) {
    if (lo >= hi) return;
    int64_t mid = lo + ((hi - lo) >> 1);
    int64_t pivot = arr[mid];
    int64_t i = lo, j = hi;
    while (i <= j) {
        while (arr[i] < pivot) i++;
        while (arr[j] > pivot) j--;
        if (i <= j) {
            int64_t tmp = arr[i];
            arr[i] = arr[j];
            arr[j] = tmp;
            i++;
            j--;
        }
    }
    if (lo < j) qs_sort(arr, lo, j);
    if (i < hi) qs_sort(arr, i, hi);
}

static int64_t bench_quicksort(void) {
    int64_t n = 200000;
    int64_t *arr = (int64_t *)calloc((size_t)n, sizeof(int64_t));
    int64_t seed = 1234567;
    for (int64_t i = 0; i < n; i++) {
        seed = (seed * 1664525 + 1013904223) & 0xFFFFFF;
        arr[i] = seed;
    }
    qs_sort(arr, 0, n - 1);
    int64_t ok = 1;
    for (int64_t i = 1; i < n; i++) {
        if (arr[i - 1] > arr[i]) { ok = 0; break; }
    }
    int64_t res = ok * (arr[0] + arr[50000] + arr[100000] + arr[150000] + arr[199999]);
    free(arr);
    return res;
}

static int64_t bench_sieve(int64_t limit) {
    uint8_t *flags = (uint8_t *)calloc((size_t)(limit + 1), 1);
    for (int64_t p = 2; p * p <= limit; p++) {
        if (flags[p] == 0) {
            for (int64_t m = p * p; m <= limit; m += p) {
                flags[m] = 1;
            }
        }
    }
    int64_t count = 0;
    for (int64_t i = 2; i <= limit; i++) {
        if (flags[i] == 0) count++;
    }
    free(flags);
    return count;
}

static int64_t bench_int_bitwise(int64_t n) {
    int64_t acc = 12345;
    for (int64_t i = 0; i < n; i++) {
        acc = ((acc + i) ^ (i >> 3)) & 0x3FFFFFFF;
    }
    return acc;
}

static int64_t bench_fnv1a_run(const uint8_t *buf, int64_t n) {
    int64_t h = 216613626;
    for (int64_t i = 0; i < n; i++) {
        h = ((h ^ (int64_t)buf[i]) * 65521) & 0x3FFFFFFF;
    }
    return h;
}

static int64_t bench_mandelbrot(int64_t size, int64_t max_iter) {
    int64_t count = 0;
    double inv_s = 1.0 / (double)size;
    for (int64_t py = 0; py < size; py++) {
        double ci = -1.5 + 3.0 * (double)py * inv_s;
        for (int64_t px = 0; px < size; px++) {
            double cr = -2.0 + 3.0 * (double)px * inv_s;
            double zr = 0.0, zi = 0.0;
            int64_t it = 0;
            while (it < max_iter) {
                double zr2 = zr * zr;
                double zi2 = zi * zi;
                if (zr2 + zi2 > 4.0) break;
                zi = 2.0 * zr * zi + ci;
                zr = zr2 - zi2 + cr;
                it++;
            }
            if (it == max_iter) count++;
        }
    }
    return count;
}

static int64_t bench_matmul_run(const double *a, const double *b, double *c, int64_t n) {
    for (int64_t i = 0; i < n; i++) {
        int64_t row_i = i * n;
        for (int64_t j = 0; j < n; j++) {
            double sum = 0.0;
            for (int64_t k = 0; k < n; k++) {
                sum += a[row_i + k] * b[k * n + j];
            }
            c[row_i + j] = sum;
        }
    }
    double total = 0.0;
    for (int64_t idx = 0; idx < n * n; idx++) total += c[idx];
    return (int64_t)total;
}

static int64_t bench_nbody(int64_t steps) {
    double px[5] = {0.0, 4.841431442464721, 8.34336671824458, 12.894369562139131, 15.379697114850917};
    double py[5] = {0.0, -1.1603200440274284, 4.124798564124305, -15.111151401698631, -25.919314609987964};
    double pz[5] = {0.0, -0.10362204447112311, -0.4035234171143214, -0.22330757889265573, 0.17925877295037118};
    double vx[5] = {0.0, 0.606326392995832, -1.0107743461787924, 1.0827910064415354, 0.979090732243898};
    double vy[5] = {0.0, 2.81198684491626, 1.825662371230412, 0.8687130181696082, 0.5946989986476762};
    double vz[5] = {0.0, -0.02521836165988763, 0.008415761376584154, -0.010832637401363636, -0.034755955504078104};
    double mass[5] = {39.47841760435743, 0.03769367487038949, 0.011286326131968767, 0.0017237240570597112, 0.0020336868699246304};
    double dt = 0.01;

    for (int64_t s = 0; s < steps; s++) {
        for (int i = 0; i < 5; i++) {
            for (int j = i + 1; j < 5; j++) {
                Vec3 d = { px[i] - px[j], py[i] - py[j], pz[i] - pz[j] };
                double dsq = d.x * d.x + d.y * d.y + d.z * d.z;
                double dist = sqrt(dsq);
                double mag = dt / (dsq * dist);
                double mj = mass[j] * mag;
                double mi = mass[i] * mag;
                vx[i] -= d.x * mj;
                vy[i] -= d.y * mj;
                vz[i] -= d.z * mj;
                vx[j] += d.x * mi;
                vy[j] += d.y * mi;
                vz[j] += d.z * mi;
            }
        }
        for (int k = 0; k < 5; k++) {
            px[k] += dt * vx[k];
            py[k] += dt * vy[k];
            pz[k] += dt * vz[k];
        }
    }

    double energy = 0.0;
    for (int i = 0; i < 5; i++) {
        energy += 0.5 * mass[i] * (vx[i] * vx[i] + vy[i] * vy[i] + vz[i] * vz[i]);
        for (int j = i + 1; j < 5; j++) {
            Vec3 d = { px[i] - px[j], py[i] - py[j], pz[i] - pz[j] };
            double dist = sqrt(d.x * d.x + d.y * d.y + d.z * d.z);
            energy -= (mass[i] * mass[j]) / dist;
        }
    }
    return (int64_t)(energy * 100000.0);
}

static volatile double g_sink = 0.0;
static int64_t bench_stack_struct(int64_t n) {
    double sum = 0.0;
    for (int64_t i = 0; i < n; i++) {
        Vec2 p = { 1.5, 2.5 };
        p.x += 0.5;
        p.y = p.y * 2.0;
        sum += p.x * p.y;
    }
    g_sink = sum;
    return (int64_t)sum;
}

static int64_t bench_entity_heap(int64_t n) {
    double sum = 0.0;
    for (int64_t i = 0; i < n; i++) {
        Particle * volatile p = (Particle *)malloc(sizeof(Particle));
        p->x = 1.5;
        p->y = 2.5;
        p->x += 0.5;
        p->y = p->y * 2.0;
        sum += p->x * p->y;
        free(p);
    }
    return (int64_t)sum;
}

// Simple open-addressed string->int64 hash table in C for fair dict comparison
typedef struct { char *key; int64_t val; uint8_t state; } DictSlot;
static uint64_t c_hash_str(const char *s) {
    uint64_t h = 14695981039346656037ULL;
    while (*s) { h ^= (uint8_t)*s++; h *= 1099511628211ULL; }
    return h;
}
static int64_t bench_dict_run(char **keys, int64_t n) {
    size_t cap = 262144;
    DictSlot *slots = (DictSlot *)calloc(cap, sizeof(DictSlot));
    int64_t len = 0;
    for (int64_t i = 0; i < n; i++) {
        uint64_t h = c_hash_str(keys[i]) & (cap - 1);
        while (slots[h].state == 1 && strcmp(slots[h].key, keys[i]) != 0) h = (h + 1) & (cap - 1);
        if (slots[h].state != 1) len++;
        slots[h].key = keys[i];
        slots[h].val = i;
        slots[h].state = 1;
    }
    int64_t sum = 0;
    for (int64_t k = 0; k < 500000; k++) {
        const char *key = keys[k % n];
        uint64_t h = c_hash_str(key) & (cap - 1);
        while (slots[h].state != 0) {
            if (slots[h].state == 1 && strcmp(slots[h].key, key) == 0) { sum += slots[h].val; break; }
            h = (h + 1) & (cap - 1);
        }
    }
    for (int64_t r = 0; r < 50000; r++) {
        const char *key = keys[r];
        uint64_t h = c_hash_str(key) & (cap - 1);
        while (slots[h].state != 0) {
            if (slots[h].state == 1 && strcmp(slots[h].key, key) == 0) { slots[h].state = 2; len--; break; }
            h = (h + 1) & (cap - 1);
        }
    }
    free(slots);
    return sum + len;
}

static int64_t bench_list_ops(int64_t n) {
    int64_t cap = 8, len = 0;
    int64_t *arr = (int64_t *)malloc((size_t)cap * sizeof(int64_t));
    for (int64_t i = 0; i < n; i++) {
        if (len >= cap) { cap *= 2; arr = (int64_t *)realloc(arr, (size_t)cap * sizeof(int64_t)); }
        arr[len++] = i;
    }
    int64_t sum = 0;
    for (int64_t j = 0; j < n; j++) sum += arr[j];
    free(arr);
    return sum;
}

static int64_t bench_string_ops_run(const char *text, size_t len) {
    // 1. replace("gamma", "GAMMA")
    char *rep = (char *)malloc(len + 1);
    memcpy(rep, text, len + 1);
    char *p = rep;
    while ((p = strstr(p, "gamma")) != NULL) {
        memcpy(p, "GAMMA", 5);
        p += 5;
    }
    // 2. split("\n") & join(";") (same byte length as replacing '\n' with ';')
    char *joined = (char *)malloc(len + 1);
    for (size_t i = 0; i < len; i++) joined[i] = (rep[i] == '\n') ? ';' : rep[i];
    joined[len] = '\0';
    int64_t total = (int64_t)len;
    for (int i = 0; i < 5000; i++) {
        char buf[64];
        snprintf(buf, sizeof(buf), "%s:%s:%s:%s", "alpha", "beta", "GAMMA", "delta");
        total += (int64_t)strlen(buf);
    }
    free(rep);
    free(joined);
    return total;
}

static int64_t bench_mini_lexer_run(const uint8_t *src, int64_t n) {
    int64_t i = 0, tokens = 0;
    while (i < n) {
        uint8_t c = src[i];
        if (c == 32 || c == 10 || c == 13 || c == 9) {
            i++;
        } else if ((c >= 65 && c <= 90) || (c >= 97 && c <= 122) || c == 95) {
            tokens++;
            i++;
            while (i < n) {
                uint8_t c2 = src[i];
                if ((c2 >= 65 && c2 <= 90) || (c2 >= 97 && c2 <= 122) || (c2 >= 48 && c2 <= 57) || c2 == 95) i++;
                else break;
            }
        } else if (c >= 48 && c <= 57) {
            tokens++;
            i++;
            while (i < n && src[i] >= 48 && src[i] <= 57) i++;
        } else if (c == 34) {
            tokens++;
            i++;
            while (i < n && src[i] != 34) i++;
            if (i < n) i++;
        } else {
            tokens++;
            i++;
        }
    }
    return tokens;
}

static int64_t bench_io_binary_run(const uint8_t *buf, size_t sz, const char *path) {
    FILE *fw = fopen(path, "wb");
    fwrite(buf, 1, sz, fw);
    fclose(fw);
    FILE *fr = fopen(path, "rb");
    uint8_t *rd = (uint8_t *)malloc(sz);
    size_t got = fread(rd, 1, sz, fr);
    fclose(fr);
    int64_t res = (int64_t)got + rd[0] + rd[got - 1];
    free(rd);
    remove(path);
    return res;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        printf("Usage: bench_c <benchmark_name>\n");
        return 1;
    }
    const char *name = argv[1];
    LARGE_INTEGER freq, t0, t1;
    QueryPerformanceFrequency(&freq);
    int64_t check = 0;

    if (strcmp(name, "fib_typed") == 0 || strcmp(name, "fib_dyn") == 0) {
        QueryPerformanceCounter(&t0);
        check = fib_c(35);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "quicksort") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_quicksort();
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "sieve") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_sieve(1000000);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "int_bitwise") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_int_bitwise(100000000);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "fnv1a") == 0) {
        int64_t n = 5000000;
        uint8_t *buf = (uint8_t *)malloc((size_t)n);
        for (int64_t i = 0; i < n; i++) buf[i] = (uint8_t)((i * 31 + 17) & 255);
        QueryPerformanceCounter(&t0);
        check = bench_fnv1a_run(buf, n);
        QueryPerformanceCounter(&t1);
        free(buf);
    } else if (strcmp(name, "mandelbrot") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_mandelbrot(800, 50);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "matmul") == 0) {
        int64_t n = 256;
        double *a = (double *)malloc((size_t)(n * n) * sizeof(double));
        double *b = (double *)malloc((size_t)(n * n) * sizeof(double));
        double *c = (double *)calloc((size_t)(n * n), sizeof(double));
        for (int64_t i = 0; i < n; i++)
            for (int64_t j = 0; j < n; j++) {
                a[i * n + j] = (double)((i + j) % 17) * 0.125;
                b[i * n + j] = (double)((i * 3 + j) % 13) * 0.25;
            }
        QueryPerformanceCounter(&t0);
        check = bench_matmul_run(a, b, c, n);
        QueryPerformanceCounter(&t1);
        free(a); free(b); free(c);
    } else if (strcmp(name, "nbody") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_nbody(500000);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "stack_struct") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_stack_struct(50000000);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "entity_heap") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_entity_heap(1000000);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "dict_ops") == 0) {
        int64_t n = 100000;
        char **keys = (char **)malloc((size_t)n * sizeof(char *));
        for (int64_t i = 0; i < n; i++) {
            keys[i] = (char *)malloc(24);
            snprintf(keys[i], 24, "k_%lld", (long long)i);
        }
        QueryPerformanceCounter(&t0);
        check = bench_dict_run(keys, n);
        QueryPerformanceCounter(&t1);
        for (int64_t i = 0; i < n; i++) free(keys[i]);
        free(keys);
    } else if (strcmp(name, "list_ops") == 0) {
        QueryPerformanceCounter(&t0);
        check = bench_list_ops(500000);
        QueryPerformanceCounter(&t1);
    } else if (strcmp(name, "string_ops") == 0) {
        const char *line = "alpha,beta,gamma,delta,epsilon,zeta,eta,theta";
        size_t llen = strlen(line);
        size_t nlines = 4500;
        size_t tlen = nlines * (llen + 1) - 1;
        char *text = (char *)malloc(tlen + 1);
        char *p = text;
        for (size_t i = 0; i < nlines; i++) {
            memcpy(p, line, llen);
            p += llen;
            if (i + 1 < nlines) *p++ = '\n';
        }
        *p = '\0';
        QueryPerformanceCounter(&t0);
        check = bench_string_ops_run(text, tlen);
        QueryPerformanceCounter(&t1);
        free(text);
    } else if (strcmp(name, "mini_lexer") == 0) {
        const char *sample = "fn compute_sum(x: int, y: int) -> int:\n    let mut total = x + y * 42\n    let msg = \"hello_gran\"\n    if total >= 100:\n        return total - 1\n    return total\n";
        size_t slen = strlen(sample);
        size_t reps = 1250;
        size_t total_len = slen * reps;
        uint8_t *src = (uint8_t *)malloc(total_len);
        for (size_t r = 0; r < reps; r++) memcpy(src + r * slen, sample, slen);
        QueryPerformanceCounter(&t0);
        check = bench_mini_lexer_run(src, (int64_t)total_len);
        QueryPerformanceCounter(&t1);
        free(src);
    } else if (strcmp(name, "io_binary") == 0) {
        size_t sz = 10485760;
        uint8_t *buf = (uint8_t *)malloc(sz);
        memset(buf, 0x5A, sz);
        buf[0] = 0x11;
        buf[sz - 1] = 0x22;
        QueryPerformanceCounter(&t0);
        check = bench_io_binary_run(buf, sz, "benchmarks\\_tmp_io_c.bin");
        QueryPerformanceCounter(&t1);
        free(buf);
    } else {
        printf("Unknown benchmark: %s\n", name);
        return 1;
    }

    double elapsed_ms = (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)freq.QuadPart;
    printf("RESULT %s %lld %.4f\n", name, (long long)check, elapsed_ms);
    return 0;
}
