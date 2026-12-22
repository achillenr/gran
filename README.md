# Gran

[![CI](https://github.com/achillenr/gran/actions/workflows/ci.yml/badge.svg)](https://github.com/achillenr/gran/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Langage de programmation compilé orienté entités, à syntaxe par indentation, doté d'un compilateur écrit en Gran (`compiler/gran_direct_compiler.gran`) qui émet directement des exécutables Windows x86-64 natifs (PE32+) sans GCC, sans NASM et sans LibC.

## Caractéristiques principales

- **Émission binaire PE32+ directe** : construction des en-têtes DOS/COFF/PE32+ (`AMD64`), génération d'instructions machine x86-64 (convention Win64), résolution des sauts relatifs (backpatching) et table d'imports dynamique (`kernel32.dll`, `user32.dll`, `gdi32.dll`, `winmm.dll`).
- **Exécutables autonomes** : les binaires produits par `build/gran_direct.exe` ne dépendent d'aucun runtime externe.
- **Gestion mémoire ARC** : comptage de références automatique (`rt_retain` / `rt_release`) sur le tas Win32 (`HeapAlloc`) pour les chaînes dynamiques, listes, dictionnaires FNV-1a et entités.
- **Système de modules & stdlib** : imports récursifs (`import "module.gran"`) avec déduplication des cycles et bibliothèque standard (`stdlib/`).
- **Primitives système & 2D** : I/O fichiers texte/binaire, arguments CLI (`args`), fenêtres Win32, dessin de rectangles et lecture clavier temps réel.
- **Bootstrap reproductible** : `gran/bootstrap.py` reconstruit toute la chaîne (`build/gran.exe` stage-0 puis `build/gran_direct.exe`) depuis un dépôt 100 % sources.

## Exemple

```gran
entity Hero:
    var name
    var hp

    fn take_damage(self, dmg):
        self.hp -= dmg
        print(self.name, "HP:", self.hp)

gran:
    var h = Hero("Arthur", 100)
    h.take_damage(25)
```

Référence complète du langage et de l'architecture interne : [docs/LANGUAGE.md](docs/LANGUAGE.md).

## Architecture

```text
gran/
├── compiler/
│   ├── gran_direct_compiler.gran   # Compilateur natif x86-64 PE32+ (v2.0)
│   └── gran_compiler.gran          # Compilateur bootstrap stage-0 (backend C)
├── gran/
│   ├── bootstrap.py                # Interpréteur stage-0 Python (bootstrap initial)
│   ├── cli.py                      # Point d'entrée CLI unifié (bootstrap, compile, run, repl)
│   ├── lexer.py / parser.py        # Analyseur lexical et syntaxique Python
│   └── runtime.c / runtime.h       # Runtime C du compilateur stage-0
├── stdlib/                         # Bibliothèque standard (strings, stream)
├── examples/                       # Exemples de programmes Gran
├── tests/                          # Suite de 11 tests natifs x86-64 + runner (run_tests.py)
├── docs/LANGUAGE.md                # Spécification du langage
├── pyproject.toml
└── Makefile
```

## Prérequis

- Windows x86-64
- Python 3.10+ (CLI et bootstrap initial)
- MinGW-w64 (`gcc`) uniquement pour l'étape initiale `bootstrap` *(une fois `build/gran_direct.exe` généré, la compilation de programmes `.gran` est autonome)*

## Commandes

Toutes les opérations passent par le `Makefile` (ou par le module CLI `python -m gran.cli`) :

| Action | Via `Makefile` | Commande directe |
| :--- | :--- | :--- |
| Afficher l'aide | `make help` | `python -m gran.cli --help` |
| Construire les compilateurs | `make bootstrap` | `python -m gran.cli bootstrap` |
| Compiler un fichier `.gran` | `make compile FILE=examples/hello_v2.gran OUT=build/hello.exe` | `python -m gran.cli compile examples/hello_v2.gran -o build/hello.exe` |
| Compiler et exécuter | `make run` *(ou `FILE=...`)* | `python -m gran.cli run examples/hello_v2.gran` |
| Lancer le REPL | `make repl` | `python -m gran.cli repl` |
| Exécuter les tests natifs | `make test` | `python tests/run_tests.py` |
| Nettoyer les artefacts | `make clean` | — |

Installation optionnelle de la commande globale `gran` :

```powershell
pip install -e .
gran bootstrap
gran run examples/hello_v2.gran
```

*(Note : `examples/hello_v2.gran`, `examples/space_shooter.gran` et l'ensemble de `tests/` ciblent le compilateur direct v2.0 `build/gran_direct.exe` ; les anciens exemples `01_basics.gran` à `08_system_and_math_demo.gran` illustrent le backend C stage-0 `build/gran.exe`.)*

## Licence

Distribué sous licence [MIT](LICENSE).
