# Gran

Langage de programmation compilé et **véritablement auto-hébergé** (*Stage-2 == Stage-3*, SHA-256 bit-à-bit identique), à syntaxe par indentation, doté d'un compilateur écrit en Gran (`compiler/gran_direct_compiler.gran`) qui émet directement des exécutables Windows x86-64 natifs (**PE32+**) sans GCC, sans NASM et sans LibC.

## Caractéristiques principales (v2.1)

- **Système de types taggés 64 bits** : `int` (entiers signés 63 bits), `float` (virgule flottante IEEE-754 64 bits via SSE2), `bool` (`true` / `false`), `null`, `string` (`"..."` et `'...'`), `list`, `dict` (rehash dynamique 2x), fonctions première classe (`fn`), `enum`, et types personnalisés (`struct` / `entity`).
- **Types personnalisés (`struct`, `entity`, `enum`)** : valeurs par défaut sur les champs, arguments positionnels et nommés (`Vec2(y: 4.0, x: 3.0)`), méthodes typées (`self`), dispatch par `type_id` sans collisions entre types, et `typeof(x)`.
- **Auto-hébergement complet (Stage-2 == Stage-3)** : `build/gran_direct.exe` compile ses propres sources modulaires (`compiler/*.gran`, ~5 500 lignes) en un binaire PE32+ autonome de ~550 Ko capable de se recompiler lui-même avec une empreinte SHA-256 strictement identique.
- **Émission binaire PE32+ dynamique & sécurisée** : taille `.text` illimitée, table d'imports dynamique (`kernel32.dll`, `user32.dll`, `gdi32.dll`, `winmm.dll`), DEP (`NX_COMPAT`) + ASLR (`DYNAMIC_BASE | HIGH_ENTROPY_VA`) avec section `.reloc`, et respect strict de l'ABI Win64.
- **Analyse sémantique & mémoire ARC** : détection à la compilation des fonctions/variables inconnues, mauvaises arités, mutations de `const`, imports manquants et `break`/`continue` hors boucle ; comptage de références automatique (`rt_retain` / `rt_release`) sur le tas Win32.
- **Bibliothèque standard, Maths & 2D Win32** : `stdlib/stream.gran` (`list_filter`, `list_map`, `list_reduce`, `list_find`, `list_any`, `list_all`), `stdlib/strings.gran`, fonctions mathématiques (`floor`, `ceil`, `round`, `abs`, `sqrt`, `sin`, `cos`, `pow`, `min`, `max`, `clamp`, `random`), I/O fichiers Win32 et API GUI 2D.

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
│   ├── gran_direct_compiler.gran   # Point d'entrée du compilateur natif PE32+ (v2.1)
│   ├── x64_asm.gran                # Encodeur symbolique x86-64 + SSE2 + x87
│   ├── pe_builder.gran             # Constructeur PE32+ dynamique (.text, .idata, .reloc)
│   ├── rt_core.gran                # Valeurs taggées 64 bits, ARC, floats, chaînes, maths
│   ├── rt_containers_sys.gran      # Listes, dicts dynamiques, I/O fichiers & GUI Win32
│   ├── frontend.gran               # Lexer, parser (struct/entity/enum/float) et imports
│   ├── codegen.gran                # Générateur x86-64 Win64 + analyse sémantique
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
