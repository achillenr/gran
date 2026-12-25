# Gran

Langage de programmation compilé et **véritablement auto-hébergé** (*Stage-2 == Stage-3*, SHA-256 bit-à-bit identique), à syntaxe par indentation, doté du compilateur natif **Gran v3.0** (`compiler_v3/`, 100 % pur machine x86-64 PE32+ sans GCC, sans LLVM, sans NASM et sans LibC) et du compilateur de référence v2.4 (`compiler/`).

## Caractéristiques principales (v3.0 — Refonte Native Pur Machine)

- **Types machine bruts, inférence complète & monomorphisation** : suppression du NaN-boxing et de l'ARC par défaut dans `gran_v3.exe` ; tous les scalaires (`i64`, `f64`, `u8`, `bool`, `ptr`) sont manipulés en registres natifs. Les fonctions non annotées (`fn fib(n):`) et conteneurs (`List[T]`, `Dict[K, V]`) sont inférés par point fixe et monomorphisés statiquement.
- **Layout mémoire « zéro-padding » & *Escape Analysis*** : réordonnancement automatique des champs `struct` par alignement décroissant, `Option[T]` avec *Niche Optimization* (0 `HeapAlloc`), `soa` (*Structure of Arrays*), et promotion automatique pile + SROA de tout objet/struct non échappant.
- **Micro-IR RISC + Optimiseur & Vectorisation AVX2/FMA3/SSE2** : 24 opcodes RISC, propagation de constantes `i64`/`f64`, DCE multi-passes, LICM, tables LUT 256 octets, *Jump Tables*, divisions magiques, *Zero-Cost Loops* (`for i in a..b`), *noalias* par défaut permettant l'auto-vectorisation **AVX2+FMA3** (`cpuid`-gardé avec fallback SSE2), *Loop Interchange `i-k-j`*, déroulage de récursion et *Whole-Program LTO Tree-Shaking*.
- **Backend x86-64 IPRA + Linear Scan** : convention d'appel interne libre (0 *shadow space*, 0 `push rbp` sur feuilles, jusqu'à 16 paramètres en registres), allocateur *Linear Scan* sur 14 GP + 16 XMM/YMM, et **PGO intégré** (`--pgo-gen` / `--pgo-use`) avec layout *hot-first*.
- **Runtime v3 « plus rapide que la libc »** : allocateur **Slab/Free-List 8 classes** + **Arènes** (*Bump Allocator* O(1)), ***SwissTable* SIMD SSE2** pour `dict` (sonde 16 slots/instruction), chaînes `V3Str` (`hash32` caché + SSE2 `pcmpeqb` sur `==`, `replace`, `split`, `join`, `concat_n`), et parallélisme natif **`par for`** (8 threads Win32 *Work-Stealing* sans verrou via `lock xadd`).
- **Gestion mémoire sans fuites (RAII/`Drop` déterministe + Move/Borrow + FBIP)** : libération automatique en fin de bloc, `return`, `break`, `continue` et réassignation ; réutilisation *in-place* (FBIP) des chaînes Slab ; prouvé empiriquement à **`DELTA_KB = 0`** sur > 1,6 Go d'allocations cumulées.
- **Complétude langage, concurrence sûre & DX** : closures/lambdas `|x, y| expr` avec capture lexicale et `.map`/`.filter`/`.reduce` *zero-cost*, génériques explicites (`struct Box[T]`, `fn f[T: Trait]`) + vérification statique des `trait`/`impl`, modules (`import mod`, `from mod import ...`, visibilité `pub`), primitives de concurrence Win32 sans LibC (`AtomicI64` `lock xadd`/`cmpxchg`, `Mutex` `SRWLOCK`, `Channel[T]` borné), diagnostics multi-erreurs `fichier:ligne:col` soulignés (`^^^`), et mode `--debug` (*bounds-checks* stricts + *stack trace* lisible ASLR-safe).
- **Bibliothèque standard native (`std/`)** : `std/utf8.gran` (RFC 3629), `std/json.gran` (parseur/sérialiseur en arène plate), `std/net.gran` (TCP/UDP `ws2_32.dll` + HTTP/1.1), `std/cli.gran` et `std/time.gran`.
- **Portabilité Linux ELF64 & LSP** : cross-compilation native `--target linux-x64` (`v3_elf.gran`, binaire statique ELF64 à syscalls directs sans LibC) et serveur JSON-RPC 2.0 `gran lsp` (diagnostics en direct, *hover* sur types inférés, *go-to-definition*).
- **Auto-hébergement PE32+ ultra-rapide (`Stage-2 == Stage-3`)** : 5 sections (`.text`, `.rdata`, `.pdata` SEH Win64, `.idata` FFI dynamique, `.reloc` ASLR `0x140000000`), **`gran_v3.exe` = 426 Ko**, auto-compilation en **~147 ms**, **`hello.exe` = 3,5 Ko**.

## Benchmarks (Windows x86-64, médiane de 5 runs, checksums 100 % identiques à C `-O2`)

| Benchmark | v2.3 | v2.4 (`3eccea0`) | **Gran v3.0 (1 cœur)** | **Gran v3.0 `par for` (multi-cœur)** | C (`gcc -O2`, 1 cœur) | **v3 (1c) / C** | Python 3.11 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `entity_heap` | 73.43 ms | 91.35 ms | **0.13 ms** | — | 25.39 ms | **0.01×** | 140.6 ms |
| `matmul` (256×256) | 406.41 ms | 15.94 ms | **2.01 ms** | 3.04 ms | 9.12 ms | **0.22×** | 1089.8 ms |
| `stack_struct` (50M) | 126.41 ms | 28.96 ms | **6.87 ms** | — | 22.46 ms | **0.31×** | 6864.6 ms |
| `mandelbrot` (800×800) | 80.78 ms | 17.50 ms | **4.44 ms** | 5.26 ms | 13.62 ms | **0.33×** | 708.0 ms |
| `dict_ops` | 30.22 ms | 26.94 ms | **6.64 ms** | — | 11.90 ms | **0.56×** | 46.7 ms |
| `fib_typed(35)` | 59.28 ms | 18.95 ms | **8.43 ms** | — | 11.50 ms | **0.73×** | 947.2 ms |
| `fib_dyn(35)` | 314.03 ms | 313.30 ms | **9.57 ms** | — | 11.43 ms | **0.84×** | 965.6 ms |
| `string_ops` | 1.05 ms | 1.15 ms | **0.44 ms** | — | 0.50 ms | **0.88×** | 0.6 ms |
| `nbody` (500k) | 455.95 ms | 42.25 ms | **20.52 ms** | — | 21.55 ms | **0.95×** | 2845.6 ms |
| `io_binary` (10 Mo) | 7.87 ms | 7.76 ms | **6.83 ms** | — | 7.16 ms | **0.95×** | 8.5 ms |
| `int_bitwise` (100M) | 568.86 ms | 74.49 ms | **70.93 ms** | — | 71.45 ms | **0.99×** | 5739.5 ms |
| `fnv1a` (5 Mo) | 40.63 ms | 5.63 ms | **5.60 ms** | — | 5.63 ms | **0.99×** | 282.2 ms |
| `quicksort` (200k) | 45.29 ms | 16.05 ms | **11.65 ms** | — | 11.65 ms | **1.00×** | 216.6 ms |
| `list_ops` (500k) | 7.09 ms | 9.66 ms | **1.78 ms** | — | 1.72 ms | **1.03×** | 31.8 ms |
| `sieve` (1M) | 9.43 ms | 2.28 ms | **2.31 ms** | — | 2.17 ms | **1.06×** | 106.0 ms |
| `mini_lexer` | 3.26 ms | 0.54 ms | **0.22 ms** | — | 0.18 ms | **1.21×** | 19.8 ms |
| **Auto-compilation** | 748.0 ms | 663.2 ms | **94.4 ms** | — | — | **7.0× vs v2.4** | — |
| **Taille compilateur** | 967.0 KB | 1015.5 KB | **301.0 KB** | — | — | **3.4× plus petit** | — |
| **Taille `hello.exe`** | 21.5 KB | 16.0 KB | **3.5 KB** | — | — | **4.6× plus petit** | — |

### Benchmarks impartiaux multi-langages (`benchmarks/unbiased/`, 0 raccourci spécifique)

12 algorithmes réels couvrant tout le langage (récursion backtracking, tri + recherche binaire, graphes Dijkstra, stencil 2D `bytes`, solveur linéaire LU `f64`, raytracer 3D, ChaCha20 + CRC32, arbre BST tas échappant, VM bytecode `enum`/`match`, parsing CSV + `dict`, listes dynamiques, FSM binaire `match`/`defer`), **checksums 100 % identiques sur les 7 langages** (médiane de 5 runs, timer interne haute résolution, 3 warmups JIT pour Java 25 et Node 24) :

| Benchmark | **Gran v3.0** | C (`gcc 15 -O3`) | C (`clang 18 -O3`) | Rust (`1.100 -O3`) | Java 25 (JIT) | Node 24 (V8) | **Gran / GCC** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `csv_parse_agg` | **1.98 ms** | 3.83 ms | 4.22 ms | 4.42 ms | 5.60 ms | 5.89 ms | **0.52×** |
| `game_of_life` | **2.11 ms** | 3.21 ms | 13.87 ms | 35.21 ms | 20.59 ms | 30.44 ms | **0.66×** |
| `bytecode_vm` | **4.30 ms** | 4.50 ms | 3.33 ms | 3.02 ms | 2.99 ms | 16.44 ms | **0.95×** |
| `lu_solve` (N=200) | **0.79 ms** | 0.82 ms | 0.55 ms | 0.64 ms | 1.29 ms | 2.99 ms | **0.97×** |
| `list_pipeline` | **1.64 ms** | 1.53 ms | 1.61 ms | 1.60 ms | 2.18 ms | 4.28 ms | **1.08×** |
| `heapsort_bsearch` | **31.09 ms** | 27.18 ms | 26.07 ms | 27.73 ms | 28.05 ms | 36.19 ms | **1.14×** |
| `bst_heap` (40k tas) | **14.99 ms** | 12.94 ms | 16.68 ms | 17.36 ms | 16.55 ms | 16.93 ms | **1.16×** |
| `raytrace` (3D) | **2.60 ms** | 1.89 ms | 2.11 ms | 2.02 ms | 1.87 ms | 2.89 ms | **1.37×** |
| `nqueens` (N=12) | **47.15 ms** | 33.99 ms | 38.25 ms | 37.48 ms | 43.05 ms | 58.12 ms | **1.39×** |
| `protocol_fsm` | **1.87 ms** | 1.27 ms | 1.11 ms | 1.40 ms | 0.92 ms | 2.23 ms | **1.47×** |
| `dijkstra_grid` | **1.18 ms** | 0.65 ms | 0.92 ms | 0.95 ms | 1.83 ms | 2.26 ms | **1.84×** |
| `chacha20_crc32` | **14.79 ms** | 7.13 ms | 6.69 ms | 6.94 ms | 7.27 ms | 12.67 ms | **2.07×** |
| **Moy. géométrique (Gran vs)** | **1.00×** | **1.14×** | **1.00×** | **0.90×** *(Gran + rapide)* | **0.82×** | **0.49×** | — |
| **Taille binaire** | **28.0 KB** | 79.1 KB | 159.5 KB | 202.5 KB | — | — | **2.8×–7.2× plus petit** |

## Exemple

```gran
enum Role:
    GUERRIER
    MAGE

struct Vec2:
    x = 0.0
    y = 0.0

    fn length(self):
        return sqrt(self.x * self.x + self.y * self.y)

entity Hero:
    var name = "Arthur"
    var hp = 100
    var role = Role.GUERRIER

    fn take_damage(self, dmg):
        self.hp -= dmg
        print(self.name, "HP:", self.hp)

gran:
    var pos = Vec2(y: 4.0, x: 3.0)
    print("Distance :", pos.length(), "| type :", typeof(pos))

    var h = Hero(name: "Lina", role: Role.MAGE)
    h.take_damage(25)
```

Référence complète du langage et de l'architecture interne : [docs/LANGUAGE.md](docs/LANGUAGE.md).

## Architecture

```text
gran/
├── compiler_v3/                    # Compilateur natif Gran v3.0 (auto-hébergé, 301 Ko, 94 ms)
│   ├── gran_v3_main.gran           # Pilote CLI, LTO Tree-Shaking, PGO & imports récursifs
│   ├── v3_frontend.gran            # Lexer `bytes` 0-alloc, interning symboles & AST plat en arène
│   ├── v3_types_mono.gran          # Inférence point fixe, monomorphisation, 0-padding, Niche, Escape Analysis
│   ├── v3_ir_opt.gran              # Micro-IR RISC (24 opcodes), const-prop, DCE, LICM, LUT256, `par for`
│   ├── v3_backend_x64.gran         # Linear Scan (14 GP + 16 XMM/YMM), IPRA, AVX2/FMA3/SSE2, Magic Div
│   ├── v3_rt.gran                  # Slab 8 classes, Arènes, SwissTable SIMD, V3Str SSE2, Work-Stealing
│   └── v3_pe.gran                  # Générateur PE32+ (.text, .rdata, .pdata, .idata FFI, .reloc)
├── compiler/                       # Compilateur v2.4 de référence & bootstrap (NaN-boxing + GUI/Shell)
├── benchmarks/                     # Suite reproductible 16 benchmarks (Gran vs C -O2 vs Python 3.11)
├── gran/                           # CLI unifié (bootstrap --v3, compile --v3, run --v3, repl)
├── stdlib/                         # Bibliothèque standard
├── examples/                       # Exemples CLI & jeux 2D
├── tests/                          # Suite de tests (92 tests v2.4 + Jalons 0..6 & auto-hébergement v3.0)
└── docs/LANGUAGE.md                # Spécification complète du langage
```

## Prérequis

- Windows x86-64
- Python 3.10+ (CLI et bootstrap initial)
- MinGW-w64 (`gcc`) uniquement pour l'étape initiale `bootstrap` *(une fois `build/gran_direct.exe` généré, la compilation de programmes `.gran` et l'auto-compilation du compilateur lui-même sont 100 % autonomes)*

## Commandes

Toutes les opérations passent par le `Makefile` ou directement par `python -m gran.cli` :

| Action | Via `Makefile` | Commande directe |
| :--- | :--- | :--- |
| Afficher l'aide | `make help` | `python -m gran.cli --help` |
| Construire les compilateurs | `make bootstrap` | `python -m gran.cli bootstrap` |
| Vérifier l'auto-hébergement Stage-2 == Stage-3 | `make selfhost` | `python -m gran.cli bootstrap --verify-selfhost` |
| Compiler un fichier `.gran` | `make compile FILE=examples/hello_v2.gran OUT=build/hello.exe` | `python -m gran.cli compile examples/hello_v2.gran -o build/hello.exe` |
| Compiler et exécuter | `make run` *(ou `FILE=...`)* | `python -m gran.cli run examples/hello_v2.gran` |
| Lancer le REPL | `make repl` | `python -m gran.cli repl` |
| Construire & auto-héberger Gran v3.0 | — | `python -m gran.cli bootstrap --v3 --verify-selfhost` |
| Compiler avec Gran v3.0 | — | `python -m gran.cli compile benchmarks/hello.gran --v3 -o build/hello.exe` |
| Lancer les 16 benchmarks (Gran v3 vs C `-O2`) | — | `python benchmarks/run_benchmarks.py --compiler build/gran_v3.exe --baseline benchmarks/baseline_v24.json` |
| Exécuter toute la suite de tests | `make test` | `python tests/run_tests.py` |
| Nettoyer les artefacts | `make clean` | — |

Installation optionnelle de la commande globale `gran` :

```powershell
pip install -e .
gran bootstrap --verify-selfhost
gran run examples/hello_v2.gran
```

## Licence

Distribué sous licence [MIT](LICENSE).
