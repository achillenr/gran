# Documentation Officielle du Langage Gran (.gran) — v3.0 Pur Machine

Bienvenue dans la documentation officielle de **Gran v3.0**, un langage de programmation compilé, **auto-hébergé** (*Stage-2 == Stage-3*, SHA-256 bit-à-bit identique) combinant la **sécurité inspirée de Rust** (typage statique inféré, `let`/`let mut`, `defer`, `Option`/`Result` à *Niche Optimization*, `match`, `?`, `trait`/`impl`), le **contrôle bas niveau inspiré de C** (`struct` 0-padding pile/SROA, buffers contigus `bytes`/`i64[]`/`f64[]`, `soa`, `arena_new`/`arena_reset`, bitwise, FFI natif `extern "dll" fn`), le **parallélisme natif** (`par for` *Work-Stealing* Win32) et le **scripting CLI Unicode**, compilé directement en **exécutable Windows x86-64 autonome (PE32+)** sans GCC, sans LLVM, sans NASM et sans LibC.

---

## 1. Philosophie & Principes Fondamentaux

- **Compilateur Direct Auto-Hébergé (`gran_direct.exe`)** : Écrit intégralement en Gran modulaire (`compiler/*.gran`), il émet directement les instructions machine x86-64/SSE2/x87 et construit les en-têtes binaires Windows PE32+ modernes (5 sections `.text`/`.rdata`/`.pdata`/`.idata`/`.reloc`, `ImageBase = 0x140000000`, `HIGH_ENTROPY_VA` ASLR réel, tables SEH `.pdata`, chaînes immortelles `.rdata` et imports à la demande).
- **Zéro Dépendance Externe à l'Exécution** : Un binaire CLI n'importe que `kernel32.dll` (les APIs GUI `user32.dll`/`gdi32.dll`, Shell `*W` ou DLL FFI `extern` ne sont liées qu'à la demande).
- **Syntaxe Épurée par Indentation (ou `{}` pour les `struct`)** : Aucun point-virgule ; blocs délimités par `:` et indentation.
- **NaN-Boxing 64 bits & Mémoire ARC Sûre** : Distinction exacte à l'exécution entre `null`, `bool`, `int` (48 bits avec auto-promotion transparente en `float` sur débordement), `float` (IEEE-754 64 bits **unboxed** + NaN canonique), `string`, `list`, `dict`, `Option`/`Result`, `bytes`/`i64[]`/`f64[]`, `fn`, `struct`/`entity`, avec `rt_release` itératif (résistant aux graphes de 200k+ nœuds sans débordement de pile).
- **Point d'Entrée Canonique `gran:`** : Déclarez vos `enum`, `struct`, `entity`, `trait`, `impl`, `extern`, `const`, globales et fonctions `fn` en haut du fichier, puis exécutez le programme dans `gran:`.

---

## 2. Système de Types (Gran v2.2)

| Type | Littéraux / Création | `typeof(v)` | Notes |
| :--- | :--- | :--- | :--- |
| `int` | `42`, `0xFF`, `0b1010`, `1_000_000` | `"int"` | Entier signé 48 bits NaN-boxé (`±140 000 milliards`, auto-promo `float` si overflow) |
| `float` | `3.14`, `-0.5`, `1.5e3`, `2.5e-2` | `"float"` | Flottant IEEE-754 64 bits **unboxed** (NaN-boxing + SSE2, zéro `HeapAlloc`) |
| `bool` | `true`, `false` | `"bool"` | Distinct de `int` (`true != 1`) |
| `null` | `null` | `"null"` | Référence nulle (`0`) |
| `string` | `"texte"`, `'texte'` | `"string"` | Chaîne UTF-8 dynamique avec ARC (littéraux immortels dans `.rdata`) |
| `list` | `[1, 2, 3]` | `"list"` | Liste dynamique redimensionnable |
| `dict` | `{"cle": val}`, `{cle: val}` | `"dict"` | Table de hachage FNV-1a à rehash dynamique et égalité SameValueZero |
| `Option` | `Some(v)`, `None` | `"Option"` | Valeur optionnelle sûre (`.is_some()`, `.is_none()`, `.unwrap()`, `.unwrap_or(d)`) |
| `Result` | `Ok(v)`, `Err(e)` | `"Result"` | Gestion d'erreur sans exception (`.is_ok()`, `.is_err()`, `.unwrap()`, `.unwrap_or(d)`) |
| `bytes` / `u8[]` | `bytes(n)`, `u8_buf(n)`, `file_read_bytes(p)` | `"bytes"` | Buffer contigu d'octets bruts (`.length()`, `.fill(v)`, `.ptr()` zero-copy FFI) |
| `i64[]` / `f64[]` | `i64_buf(n)`, `f64_buf(n)` | `"i64[]"` / `"f64[]"` | Tableaux contigus typés 64 bits natifs (O(1), `.ptr()` zero-copy FFI) |
| `fn` | Référence à toute fonction `fn` | `"fn"` | Pointeur de fonction première classe avec vérification d'arité |
| `struct` / `entity` | `NomType(...)` | `"NomType"` | Type utilisateur (`struct` scalaires non-échappants alloués sur la pile !) |
| `enum` | `NomEnum.MEMBRE` | `"int"` | Constantes entières vérifiées à la compilation |

### Conversions Explicites & Introspection
- `int(v)` : convertit `float` (troncature), `string` (`"-42"`), `bool` ou `int` en `int`.
- `float(v)` : convertit `int`, `string` (`"3.14"`), `bool` ou `float` en `float`.
- `str(v)` : convertit n'importe quelle valeur en `string`.
- `bool(v)` : convertit en `true` / `false` (`null`, `false`, `0`, `0.0`, `""` sont faux).
- `typeof(v)` : retourne le nom du type (`"int"`, `"float"`, `"bool"`, `"null"`, `"string"`, `"list"`, `"dict"`, `"fn"`, ou le nom de la `struct`/`entity`).

---

## 3. Syntaxe du Langage

### Variables, Immutabilité (`let` / `let mut` / `var` / `const`) & `defer`
- `let x = ...` déclare une variable **immuable par défaut** ; `let mut x = ...` (ou son alias `var x = ...`) déclare une variable mutable ; `const` déclare une constante.
- Les annotations de type sont optionnelles (`let n: int = 42`, `fn fib(n: int) -> int:`) : dès qu'une annotation est fournie, `compiler/typecheck.gran` vérifie le programme à la compilation et `codegen.gran` émet du code spécialisé sans vérification dynamique de tag ni ARC.
- `defer <instruction>` ou `defer:` (bloc indenté) planifie une action exécutée automatiquement en ordre **LIFO** à la sortie du bloc courant (sortie normale, `return`, `break`, `continue`, TCO ou propagation `?`).

```gran
let PI: float = 3.141592653589793
let mut score: int = 0
var vitesse = 2.5
defer print("Nettoyage garanti en fin de portee")
```

### Opérateurs Arithmétiques, Bit-à-Bit, Logiques & Composés
- **Arithmétique** : `+`, `-`, `*`, `/`, `%`, `-x`.
  - Deux `int` donnent un `int` (`5 / 2 == 2`) et auto-promeuvent en `float` en cas de débordement 48 bits.
  - Dès qu'un opérande est `float`, l'opération bascule en `double` IEEE-754 (`5 / 2.0 == 2.5`).
  - La division et le modulo par zéro (`0` ou `0.0`) retournent `0` / `0.0` sans crash matériel.
- **Bit-à-bit** : `&`, `|`, `^`, `~`, `<<`, `>>` (gardes strictes `0..47`, précédence plus forte que `==`/`!=`/`<`/`>`).
- **Comparaisons** : `==`, `!=`, `<`, `<=`, `>`, `>=` (`true != 1`, comparaisons d'ordre entre types incompatibles retournent `false`).
- **Logique (court-circuit)** : `and`, `or`, `not`.
- **Opérateurs composés** : `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=`, `++`, `--` (cible évaluée une seule fois).

### `Option` / `Result`, `match` Exhaustif & Opérateur `?`
```gran
fn safe_div(a: float, b: float) -> Result:
    if b == 0.0:
        return Err("division_par_zero")
    return Ok(a / b)

fn pipeline(a: float, b: float, c: float) -> Result:
    let x = safe_div(a, b)?
    let y = safe_div(x, c)?
    return Ok(y + 1.0)

gran:
    let msg = match pipeline(20.0, 2.0, 5.0):
        Ok(v) => "Resultat = " + str(v)
        Err(e) => "Erreur = " + e
    print(msg)
```

### Traits, `impl` & Structs Valeur sur la Pile
```gran
struct Vec2 { x: float, y: float }

trait Printable:
    fn describe(self) -> string

impl Printable for Vec2:
    fn describe(self) -> string:
        return "Vec2(" + str(self.x) + ", " + str(self.y) + ")"

fn show(item: Printable):
    print(item.describe())
```
Les `struct` locaux dont tous les champs sont scalaires (`int`/`float`/`bool`) et qui ne s'échappent pas du bloc courant sont **alloués directement sur la pile `rbp`** avec copie par valeur (0 `HeapAlloc`, 0 ARC).

### FFI Natif (`extern "dll" fn`) & Buffers Contigus Typés
```gran
extern "kernel32.dll" fn GetCurrentProcessId() -> u32
extern "msvcrt.dll" fn c_memset "memset" (dst: ptr, val: i32, count: int) -> ptr

gran:
    let buf: bytes = bytes(64)
    c_memset(buf.ptr(), 0x5A, 64)
    print("PID:", GetCurrentProcessId(), "buf[0]:", buf[0])
```

### Scripting Shell & CLI Unicode (`*W`)
- `exec(cmd)` / `shell(cmd)` : exécute un processus via `CreateProcessW` avec capture non-bloquante `stdout` + `stderr` et retourne `{ "code", "stdout", "stderr" }`.
- `input([prompt])`, `stdin_read()` : lecture ligne par ligne ou complète de `stdin`.
- `env_get(nom)`, `env_set(nom, valeur_ou_null)` : lecture, écriture et suppression de variables d'environnement UTF-8.
- `cwd()`, `chdir(path)`, `mkdir(path)`, `list_dir(path)` : navigation et inspection du système de fichiers Unicode (`*W`).
- `file_read_bytes(path)`, `file_write_bytes(path, buf)` : I/O binaire *zero-copy* sur buffers `bytes`.

### Contrôle de Flux (`if` / `elif` / `else`, `while`, `for..in`, `break`, `continue`)
- `for x in iterable:` fonctionne sur les **listes**, les **chaînes** (caractère par caractère) et les **dictionnaires** (itération sur les clés), sans jamais détruire la collection source.
- `break` et `continue` nettoient proprement les variables locales de la boucle (et sont rejetés à la compilation hors d'une boucle).

### Fonctions (`fn`) & Fonctions Première Classe
- Nombre arbitraire de paramètres (convention Win64 : 4 premiers registres + pile) et récursivité complète.
- Les fonctions peuvent être stockées dans des variables et passées en argument (ex. `stdlib/stream.gran`).
- Dans `gran:`, `return <code>` termine immédiatement le processus avec le code de sortie Windows indiqué.

```gran
import "stream.gran"

fn est_pair(n):
    return (n % 2) == 0

fn doubler(n):
    return n * 2

gran:
    var res = list_map(list_filter([1, 2, 3, 4], est_pair), doubler)
    print(res.join(", ")) // 4, 8
```

### Types Utilisateur : `struct`, `entity` et `enum`
- `struct` et `entity` permettent de créer vos propres types composés avec :
  - champs avec ou sans mot-clé `var`, annotation de type optionnelle (`x: float = 0.0`), et **valeurs par défaut** ;
  - constructeurs avec **arguments positionnels et/ou nommés** (`Vec2(y: 4.0, x: 3.0)`) ;
  - **méthodes** (`fn nom(self, ...)`) dispatchées exactement par `type_id` (zéro collision entre types, même lorsque deux types partagent des noms de champs ou de méthodes comme `.length()` ou `.add()`).
- `enum` définit un ensemble de constantes entières auto-incrémentées (avec valeurs explicites optionnelles).

```gran
enum Etat:
    EN_ATTENTE
    ACTIF = 10
    TERMINE

struct Vec2:
    x = 0.0
    y = 0.0

    fn length(self):
        return sqrt(self.x * self.x + self.y * self.y)

    fn add(self, other):
        return Vec2(self.x + other.x, self.y + other.y)

gran:
    var a = Vec2(y: 4.0, x: 3.0)
    var b = a.add(Vec2(1.0, 2.0))
    print(a.length(), b.x, b.y, Etat.TERMINE) // 5.0 4.0 6.0 11
```

### Chaînes, Listes & Dictionnaires
- **Chaînes (`string`)** :
  - `+`, `==`, `!=`, `<`, `>`, `s[i]` (indices négatifs supportés), `s[a:b]` / `s[:b]` / `s[a:]`
  - `.length()`, `.contains(sub)`, `.replace(old, new)`, `.to_upper()`, `.to_lower()`, `.trim()`, `.split(delim)`
  - `ord(s)`, `chr(code)`
- **Listes (`list`)** :
  - `[...]`, `xs[i]` (indices négatifs + vérification de bornes -> `null` hors bornes), `xs[a:b]`
  - `.length()`, `.first()`, `.last()`, `.add(val)`, `.remove(idx)`, `.contains(val)`, `.join(sep)`
- **Dictionnaires (`dict`)** :
  - `{"k": v}` ou `{k: v}`, `d[k]`, `d[k] = v`, rehash automatique 2x dès 75 % de charge
  - `.length()`, `.contains(k)` (exact même pour les valeurs `0`, `false`, `null`), `.remove(k)`, `.keys()`, `.values()`

### Bibliothèque Mathématique Intégrée
- `floor(x)`, `ceil(x)`, `round(x)`, `abs(x)`
- `sqrt(x)`, `sin(x)`, `cos(x)`, `pow(base, exp)`
- `min(a, b)`, `max(a, b)`, `clamp(val, lo, hi)`, `random(min, max)`

### Modules (`import`), Système, Fichiers & GUI 2D Win32
- `import "module.gran"` résout relativement au fichier courant, au dossier de travail, à `stdlib/` et au dossier du compilateur ; les imports manquants sont signalés à la compilation et les cycles sont dédupliqués.
- `args` : liste globale des arguments CLI (`args[0]` = exécutable).
- Fichiers : `file_exists(p)`, `file_read(p)`, `file_write(p, txt)`, `file_write_bytes(p, bytes)`, `file_remove(p)`.
- GUI 2D Win32 : `rgb(r, g, b)`, `window_create(titre, w, h)`, `window_poll(hwnd)`, `window_clear(hwnd, color)`, `draw_rect(hwnd, x, y, w, h, color)`, `sleep(ms)`, `get_ticks()`, `get_key(vk)`.

---

## 4. Architecture du Compilateur Modulaire

```text
compiler/
├── gran_direct_compiler.gran   # Pilote CLI, orchestration & passes de patch
├── x64_asm.gran                # Encodeur symbolique x86-64 / SSE2 / x87
├── pe_builder.gran             # Générateur PE32+ (.text, .rdata, .pdata, .idata, .reloc)
├── rt_core.gran                # NaN-boxing, ARC itératif, floats, bitwise, Option/Result
├── rt_containers_sys.gran      # Listes, dicts, buffers typés (u8/i64/f64), I/O & GUI Win32
├── rt_shell.gran               # Runtime Shell & CLI Unicode *W (à la demande)
├── frontend.gran               # Lexer, parser & résolveur d'imports
├── typecheck.gran              # Typage statique graduel, traits/impl & match exhaustif
├── optimizer.gran              # Leaf inlining, constant folding, dead branch & code mort
└── codegen.gran                # Générateur x86-64 Win64, structs pile, regs, SSE2 & TCO
```

Chaîne d'auto-hébergement vérifiée en CI :
1. **Stage-0** : Python (`gran/bootstrap.py`) exécute `compiler/gran_compiler.gran` -> produit `build/gran.exe`.
2. **Stage-1** : `build/gran.exe` compile `compiler/gran_direct_compiler.gran` -> produit `build/gran_direct.exe`.
3. **Stage-2** : `build/gran_direct.exe` compile `compiler/gran_direct_compiler.gran` -> produit `build/gran_direct_stage2.exe`.
4. **Stage-3** : `build/gran_direct_stage2.exe` compile `compiler/gran_direct_compiler.gran` -> produit `build/gran_direct_stage3.exe`.
5. **Vérification** : `SHA-256(Stage-2) == SHA-256(Stage-3)` (point fixe déterministe bit-à-bit).

---

## 5. Commandes CLI & Tests

```powershell
# Bootstrap + vérification complète de l'auto-hébergement Stage-2 == Stage-3
python -m gran.cli bootstrap --verify-selfhost

# Compiler et exécuter un fichier
python -m gran.cli run examples/hello_v2.gran
python -m gran.cli compile examples/06_game_pong.gran -o build/pong.exe

# Compiler directement avec le binaire natif autonome (sans Python)
.\build\gran_direct.exe examples\hello_v2.gran -o build\hello.exe

# Lancer le REPL interactif (supporte les blocs multi-lignes)
python -m gran.cli repl

# Exécuter l'ensemble de la suite de tests (natifs, négatifs, exemples, Python, Stage-2/3, v3.0)
python tests/run_tests.py

# Bootstrap & auto-hébergement Gran v3.0 (Stage-2 == Stage-3, 301 Ko, ~95 ms)
python -m gran.cli bootstrap --v3 --verify-selfhost
python -m gran.cli compile benchmarks/bench_suite.gran --v3 -o build/bench.exe
```

---

## 6. Architecture & Nouveautés Gran v3.0 (`compiler_v3/`)

Le compilateur natif **Gran v3.0** (`build/gran_v3.exe`, 301 Ko, auto-compilation en ~95 ms) remplace le modèle dynamique NaN-boxing/ARC par une architecture statique typée 100 % pur machine :

- **Inférence statique complète & Monomorphisation (`v3_types_mono.gran`)** : même sans annotations explicites (`fn fib(n):`), les types sont inférés par point fixe sur le graphe d'appels et monomorphisés (`fib$i64`, `List[T]`, `Dict[K, V]`).
- **Layout mémoire optimal & *Escape Analysis*** :
  - Champs de `struct` réordonnés automatiquement par alignement décroissant (0 *padding*).
  - `Option[T]` avec *Niche Optimization* (aucune allocation tas ; `None` encodé sur `0` pour pointeurs et `2` pour `bool`).
  - `soa` (*Structure of Arrays*) aligné 32 octets.
  - Tout `struct`/`entity` qui ne s'échappe pas est promu sur la pile + SROA en registres (`0 HeapAlloc`).
- **Micro-IR RISC + Optimiseur & Vectorisation (`v3_ir_opt.gran`, `v3_backend_x64.gran`)** :
  - 24 opcodes RISC, propagation de constantes `i64`/`f64`, DCE multi-passes, LICM, tables LUT 256 octets, divisions magiques, *Zero-Cost Loops* (`for i in a..b`), *Whole-Program LTO Tree-Shaking*.
  - Sémantique **`noalias` par défaut** sur les buffers/slices paramètres : auto-vectorisation **AVX2+FMA3** (`cpuid`-gardé avec fallback SSE2), *Loop Interchange `i-k-j`* sur produits matriciels et déroulage de récursion.
  - **IPRA** (ABI interne libre sans *shadow space* ni `push rbp` sur feuilles, jusqu'à 16 paramètres) + **Linear Scan** sur 14 GP + 16 XMM/YMM + **PGO** (`--pgo-gen` / `--pgo-use`).
- **Runtime haute vitesse (`v3_rt.gran`)** :
  - **Slab / Free-List 8 classes** + **Arènes** (`arena_new`, `arena_alloc`, `arena_reset`, `arena_free`).
  - ***SwissTable* SIMD SSE2** pour `dict` (`pcmpeqb` + `pmovmskb` sur 16 slots/instruction).
  - **`V3Str`** (`hash32` caché + SSE2 sur `==`, `replace`, `split`, `join`, `concat_n`).
  - **Parallélisme natif `par for i in a..b:`** : pool de 8 threads Win32 *Work-Stealing* sans verrou (`lock xadd`).
