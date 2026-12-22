# Documentation Officielle du Langage Gran (.gran) — v2.1 Pur Machine

Bienvenue dans la documentation officielle de **Gran v2.1**, un langage de programmation compilé, **auto-hébergé** (*Stage-2 == Stage-3*) et orienté **Structures, Entités & Code Natif**, compilé directement en **exécutable Windows x86-64 autonome (PE32+)** sans GCC, sans NASM et sans LibC.

---

## 1. Philosophie & Principes Fondamentaux

- **Compilateur Direct Auto-Hébergé (`gran_direct.exe`)** : Écrit intégralement en Gran modulaire (`compiler/*.gran`), il émet directement les instructions machine x86-64/SSE2/x87 et construit les en-têtes binaires Windows PE32+ dynamiques (`.text` illimité, `.idata` multi-DLL, `.reloc` avec DEP + ASLR).
- **Zéro Dépendance Externe à l'Exécution** : Chaque `.exe` produit lie uniquement les DLL système Windows (`kernel32.dll`, `user32.dll`, `gdi32.dll`, `winmm.dll`).
- **Syntaxe Épurée par Indentation** : Aucun point-virgule ; blocs délimités par `:` et indentation.
- **Valeurs Taggées 64 bits & Mémoire ARC** : Distinction exacte à l'exécution entre `null`, `bool`, `int` (63 bits), `float` (IEEE-754 64 bits), `string`, `list`, `dict`, `fn`, `struct`/`entity`, avec comptage de références automatique (`rt_retain` / `rt_release`).
- **Point d'Entrée Canonique `gran:`** : Déclarez vos `enum`, `struct`, `entity`, `const`, globales et fonctions `fn` en haut du fichier, puis exécutez le programme dans `gran:`.

---

## 2. Système de Types (Gran v2.1)

| Type | Littéraux / Création | `typeof(v)` | Notes |
| :--- | :--- | :--- | :--- |
| `int` | `42`, `-10`, `5000000001` | `"int"` | Entier signé 48 bits NaN-boxé (`±140 000 milliards`) |
| `float` | `3.14`, `-0.5`, `1.5e3`, `2.5e-2` | `"float"` | Flottant IEEE-754 64 bits **unboxed** (NaN-boxing + SSE2, zéro `HeapAlloc`) |
| `bool` | `true`, `false` | `"bool"` | Affichage `"true"` / `"false"` |
| `null` | `null` | `"null"` | Référence nulle (`0`) |
| `string` | `"texte"`, `'texte'` | `"string"` | Chaîne UTF-8 dynamique avec ARC |
| `list` | `[1, 2, 3]` | `"list"` | Liste dynamique redimensionnable |
| `dict` | `{"cle": val}`, `{cle: val}` | `"dict"` | Table de hachage FNV-1a à rehash dynamique |
| `fn` | Référence à toute fonction `fn` | `"fn"` | Pointeur de fonction première classe |
| `struct` / `entity` | `NomType(...)` | `"NomType"` | Type utilisateur à champs + méthodes |
| `enum` | `NomEnum.MEMBRE` | `"int"` | Constantes entières évaluées à la compilation |

### Conversions Explicites & Introspection
- `int(v)` : convertit `float` (troncature), `string` (`"-42"`), `bool` ou `int` en `int`.
- `float(v)` : convertit `int`, `string` (`"3.14"`), `bool` ou `float` en `float`.
- `str(v)` : convertit n'importe quelle valeur en `string`.
- `bool(v)` : convertit en `true` / `false` (`null`, `false`, `0`, `0.0`, `""` sont faux).
- `typeof(v)` : retourne le nom du type (`"int"`, `"float"`, `"bool"`, `"null"`, `"string"`, `"list"`, `"dict"`, `"fn"`, ou le nom de la `struct`/`entity`).

---

## 3. Syntaxe du Langage

### Variables, Constantes & Portées (`var`, `const`)
- `var` déclare une variable mutable ; `const` déclare une constante immuable (vérifiée à la compilation).
- Les variables déclarées au niveau racine (hors `fn` et `gran:`) sont **globales**.
- Le masquage de portée (*shadowing*) dans les blocs `if`/`while`/`for` restaure proprement la variable externe à la sortie du bloc.

```gran
const PI = 3.141592653589793
var score = 0
var vitesse = 2.5
var nom = 'Arthur'
var actif = true
```

### Opérateurs Arithmétiques, Logiques & Composés
- **Arithmétique** : `+`, `-`, `*`, `/`, `%`, `-x`.
  - Deux `int` donnent un `int` (`5 / 2 == 2`).
  - Dès qu'un opérande est `float`, l'opération bascule automatiquement en `double` IEEE-754 (`5 / 2.0 == 2.5`).
  - La division et le modulo par zéro (`0` ou `0.0`) retournent `0` / `0.0` sans crash matériel.
- **Comparaisons** : `==`, `!=`, `<`, `<=`, `>`, `>=` (fonctionnent entre `int`, `float`, `string`, `bool`, `null`).
- **Logique (court-circuit)** : `and`, `or`, `not`.
- **Opérateurs composés** : `+=`, `-=`, `*=`, `/=`, `%=`, `++`, `--` (cible évaluée une seule fois).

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
├── pe_builder.gran             # Générateur PE32+ dynamique (.text + .idata + .reloc)
├── rt_core.gran                # Valeurs taggées, ARC, floats, chaînes, maths
├── rt_containers_sys.gran      # Listes, dicts dynamiques, I/O & GUI Win32
├── frontend.gran               # Lexer, parser & résolveur d'imports
├── optimizer.gran              # Constant folding, dead branch & élimination code mort
└── codegen.gran                # Générateur x86-64 Win64, allocateur regs, SSE2 & TCO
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

# Exécuter l'ensemble de la suite de tests (natifs, négatifs, exemples, Python, Stage-2/3)
python tests/run_tests.py
```
