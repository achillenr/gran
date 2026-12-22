# Gran

Langage de programmation compilé orienté entités, à syntaxe par indentation, disposant d'un compilateur écrit en Gran (`gran_direct_compiler.gran`) qui émet directement des exécutables Windows x86-64 natifs (PE32+) sans passer par GCC, NASM ni la LibC.

## Caractéristiques principales

- **Émission binaire PE32+ directe** : construction des en-têtes DOS/COFF/PE32+ (`AMD64`), génération d'instructions machine x86-64 (convention d'appel Win64), résolution des sauts relatifs (backpatching) et table d'imports dynamique (`kernel32.dll`, `user32.dll`, `gdi32.dll`, `winmm.dll`).
- **Exécutables autonomes** : les binaires produits par `gran_direct.exe` ne dépendent d'aucun runtime externe.
- **Gestion mémoire ARC** : comptage de références automatique (`rt_retain` / `rt_release`) sur le tas Win32 (`HeapAlloc`) pour les chaînes dynamiques, listes, dictionnaires FNV-1a et entités.
- **Système de modules & stdlib** : imports récursifs (`import "module.gran"`) avec déduplication des cycles et modules standards (`stdlib/strings.gran`, `stdlib/stream.gran`).
- **Primitives système et graphique 2D** : lecture/écriture de fichiers texte et binaires, arguments CLI (`args`), création de fenêtres Win32, dessin de rectangles et lecture clavier temps réel.
- **Bootstrap reproductible depuis les sources** : le module `gran/bootstrap.py` permet de reconstruire la chaîne complète (`gran.exe` stage-0 puis `gran_direct.exe`) sans aucun binaire précompilé dans le dépôt.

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

Pour la référence complète de la syntaxe, du runtime et de l'architecture interne, voir [DOCS.md](DOCS.md).

## Structure du dépôt

```text
gran/
├── gran_direct_compiler.gran   # Compilateur natif x86-64 PE32+ (v2.0)
├── gran_compiler.gran          # Compilateur bootstrap stage-0 (backend C)
├── gran/
│   ├── bootstrap.py            # Interpréteur stage-0 Python pour le bootstrap initial
│   ├── cli.py                  # Interface CLI (bootstrap, compile, run, repl)
│   ├── lexer.py / parser.py    # Analyseur lexical et syntaxique Python
│   └── runtime.c / runtime.h   # Runtime C utilisé par le compilateur stage-0
├── stdlib/                     # Modules standards (strings, stream)
├── examples/                   # Programmes d'exemple (bases, modules, Pong, Space Shooter)
├── tests/                      # Suite de tests natifs écrits en Gran
├── legacy/                     # Anciens prototypes modulaires PE/x64
├── DOCS.md                     # Documentation détaillée du langage
└── Makefile
```

## Prérequis

- Windows x86-64
- Python 3.10+ (uniquement pour la CLI et le bootstrap initial)
- MinGW-w64 (`gcc`) pour construire `gran.exe` et `gran_direct.exe` lors de l'étape unique de bootstrap *(une fois `gran_direct.exe` construit, la compilation de programmes `.gran` ne requiert plus GCC)*

## Démarrage rapide

### 1. Construire les compilateurs depuis les sources

```powershell
python -m gran.cli bootstrap
```

Cette commande exécute `gran_compiler.gran` via le bootstrapper Python pour générer `gran.exe`, puis compile `gran_direct_compiler.gran` en `gran_direct.exe`.

### 2. Compiler et exécuter un programme

```powershell
# Compiler vers un .exe autonome (sans GCC ni NASM)
python -m gran.cli compile examples/08_system_and_math_demo.gran -o demo.exe
.\demo.exe

# Compiler et exécuter directement
python -m gran.cli run examples/08_system_and_math_demo.gran

# Utiliser le compilateur natif directement (sans Python)
.\gran_direct.exe examples/space_shooter.gran -o space_shooter.exe

# Lancer la console interactive (REPL)
python -m gran.cli repl
```

*(Note : les anciens exemples `01_basics.gran` à `07_nasm_demo.gran` utilisent la syntaxe v1/Streams du compilateur stage-0 `gran.exe` ; `08_system_and_math_demo.gran`, `space_shooter.gran` et l'ensemble de `tests/` ciblent le compilateur direct v2.0 `gran_direct.exe`.)*

### 3. Lancer la suite de tests

```powershell
make test
```

Ou sous PowerShell :

```powershell
foreach ($t in @(
    "tests/test_core.gran",
    "tests/test_foundations.gran",
    "tests/test_selfhost_primitives.gran",
    "tests/test_lists_and_methods.gran",
    "tests/test_dict.gran",
    "tests/test_entities.gran",
    "tests/test_oop_methods.gran",
    "tests/test_dynamic_strings.gran",
    "tests/test_arc_lifecycle.gran",
    "tests/test_import_module.gran",
    "tests/test_import_stdlib.gran"
)) {
    $exe = $t -replace '\.gran$', '.exe'
    .\gran_direct.exe $t -o $exe
    & ".\$exe"
}
```

## Licence

Distribué sous licence [MIT](LICENSE).
