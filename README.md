# Gran

Langage de programmation compilé et **véritablement auto-hébergé** (*Stage-2 == Stage-3*, SHA-256 bit-à-bit identique), à syntaxe par indentation, doté d'un compilateur écrit en Gran (`compiler/gran_direct_compiler.gran`) qui émet directement des exécutables Windows x86-64 natifs (**PE32+**) sans GCC, sans NASM et sans LibC.

## Caractéristiques principales (v2.2)

- **NaN-Boxing 64 bits & ARC Itératif Sûr** : `int` (48 bits avec auto-promotion transparente en `float` si débordement), `float` (IEEE-754 64 bits **unboxed** via SSE2), `bool`, `null`, `string` (littéraux immortels `.rdata`), `list`, `dict`, `Option`/`Result`, `bytes`/`i64[]`/`f64[]`, `fn`, `struct`/`entity` et `enum`.
- **Sécurité & Ergonomie inspirées de Rust** : `let` immuable par défaut / `let mut`, bloc `defer` LIFO (portée bloc), typage statique graduel (`fn fib(n: int) -> int:`, `struct Vec2 { x: float, y: float }`) avec codegen spécialisé sans tag-checks ni ARC, `Option`/`Result` + `match` exhaustif + opérateur `?`, et `trait`/`impl` vérifiés à la compilation.
- **Contrôle Bas Niveau inspiré de C** : structs valeur scalaires alloués sur la pile (`0 HeapAlloc`, `0 ARC`, 200k itérations < 1 ms), buffers contigus typés (`bytes`/`u8[]`, `i64[]`, `f64[]`) avec `.ptr()` *zero-copy* FFI et `file_read_bytes`/`file_write_bytes`, opérateurs bit-à-bit (`& | ^ ~ << >>`, `0x`/`0b`), et FFI dynamique `extern "dll" fn`.
- **Shell & Scripting CLI Unicode (`*W`)** : `exec`, `shell` (capture `stdout`/`stderr`/code sans deadlock), `input`, `stdin_read`, `env_get`, `env_set`, `cwd`, `chdir`, `mkdir`, `list_dir` — compilés en un seul `.exe` autonome démarrant en ~2 ms.
- **Émission PE32+ Moderne & Auto-Hébergement (Stage-2 == Stage-3)** : 5 sections (`.text`, `.rdata`, `.pdata` SEH Win64, `.idata` à la demande `kernel32.dll`-only sur CLI, `.reloc` avec `ImageBase = 0x140000000` / `HIGH_ENTROPY_VA` ASLR réel) et déterminisme SHA-256 bit-à-bit entre Stage-2 et Stage-3.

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
├── compiler/
│   ├── gran_direct_compiler.gran   # Point d'entrée du compilateur natif PE32+ (v2.2)
│   ├── x64_asm.gran                # Encodeur symbolique x86-64 + SSE2 + x87
│   ├── pe_builder.gran             # Constructeur PE32+ (.text, .rdata, .pdata, .idata, .reloc)
│   ├── rt_core.gran                # NaN-boxing 64 bits, ARC itératif, floats, bitwise, Option/Result
│   ├── rt_containers_sys.gran      # Listes, dicts, buffers typés (u8/i64/f64), I/O & GUI Win32
│   ├── rt_shell.gran               # Runtime Shell & CLI Unicode *W (à la demande)
│   ├── frontend.gran               # Lexer, parser (struct {}, trait/impl, match, extern) & imports
│   ├── typecheck.gran              # Typage statique graduel, traits & match exhaustif
│   ├── optimizer.gran              # Leaf inlining, constant folding, dead branch & code mort
│   ├── codegen.gran                # Générateur x86-64 Win64, structs pile, regs, SSE2, TCO
│   └── gran_compiler.gran          # Compilateur bootstrap stage-0 (backend C)
├── gran/
│   ├── bootstrap.py                # Interpréteur stage-0 Python (bootstrap initial)
│   ├── cli.py                      # CLI unifié (bootstrap, compile, run, repl, --version)
│   ├── lexer.py / parser.py        # Analyseur lexical et syntaxique Python
│   └── runtime.c / runtime.h       # Runtime C du compilateur stage-0
├── stdlib/                         # Bibliothèque standard (stream.gran, strings.gran)
├── examples/                       # 9 exemples complets compatibles Gran v2.1 (CLI + jeux 2D)
├── tests/                          # Suite de tests (natifs, négatifs, exemples, Python, Stage-2/3)
├── docs/LANGUAGE.md                # Spécification complète du langage v2.1
├── pyproject.toml
└── Makefile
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
