# Documentation Officielle du Langage Gran (.gran) — v2.0 Pur Machine

Bienvenue dans la documentation officielle de **Gran v2.0**, un langage de programmation orienté **Entités, Structures & Code Natif**, compilé directement en **binaire exécutable Windows x86-64 autonome (PE32+)** sans GCC, sans NASM et sans LibC.

---

## 1. Philosophie & Principes Fondamentaux

- **Compilateur Direct Pur Machine (`gran_direct.exe`)** : Écrit intégralement en Gran (`gran_direct_compiler.gran`), il émet directement les instructions machine x86-64 et construit les en-têtes binaires Windows PE32+ (4 DLLs : `kernel32.dll`, `user32.dll`, `gdi32.dll`, `winmm.dll`).
- **Zéro Dépendance Externe à l'Exécution** : Chaque `.exe` produit est 100 % autonome (pas de runtime C ni de DLL tierce à distribuer).
- **Syntaxe Épurée par Indentation** : Aucun point-virgule ; blocs délimités par `:` et indentation.
- **Gestion Mémoire Automatique (ARC)** : Les chaînes dynamiques, listes, dictionnaires et entités allouées sur le tas Win32 (`HeapAlloc`) sont gérés par comptage de références automatique (`rt_retain` / `rt_release`).
- **Point d'Entrée Canonique `gran:`** : Déclarez vos entités et fonctions en haut du fichier, puis exécutez votre programme dans le bloc `gran:`.

---

## 2. Structure d'un Programme Gran

```gran
entity Heros:
    var nom
    var hp

    fn subir_degats(self, dmg):
        self.hp -= dmg
        print(self.nom, "perd", dmg, "PV ! Reste :", self.hp)

fn saluer(nom):
    return "Bienvenue " + nom + " !"

gran:
    var joueur = Heros("Arthur", 100)
    print(saluer(joueur.nom))
    joueur.subir_degats(35)
```

---

## 3. Guide de Syntaxe (Gran v2.0 Direct PE32+)

### Variables, Constantes & Globales (`var`, `const`, `null`)
- Les variables utilisent `var` ; les constantes immuables utilisent `const` (toute tentative de réaffectation échoue à la compilation).
- Les variables/constantes déclarées au niveau racine (hors `fn` et `gran:`) sont **globales** et accessibles depuis toutes les fonctions.
- `null` représente la référence nulle (`0`).
- Les entiers sont signés sur **64 bits** ; `true` vaut `1` et `false` vaut `0` à l'exécution.

```gran
const MAX_SPEED = 300000
var score = 0
var nom = "Guerrier"
var actif = true
var vide = null
```

### Opérateurs Arithmétiques, Logiques & Composés
- **Arithmétique entière 64 bits** : `+`, `-`, `*`, `/` (division entière signée), `%` (modulo), `-x` (unaire).
- **Comparaisons** : `==`, `!=`, `<`, `<=`, `>`, `>=`.
- **Logique (court-circuit)** : `and`, `or`, `not`.
- **Opérateurs composés** : `+=`, `-=`, `*=`, `/=`, `%=`, `++`, `--` sur variables, champs d'entités (`obj.champ`) et éléments indexés (`tab[i]`, `dict["cle"]`).

```gran
var a = 10
a += 5    // 15
a -= 3    // 12
a *= 2    // 24
a /= 4    // 6
a %= 5    // 1
a++       // 2
a--       // 1
```

### Affichage (`print`) & Chaînes Dynamiques
- `print(...)` accepte un ou plusieurs arguments séparés par des virgules et les affiche séparés par un espace.
- Les chaînes supportent la concaténation (`+`), l'égalité (`==`, `!=`), `.length()`, l'indexation (`s[i]`), le slicing (`s[a:b]`, `s[:b]`, `s[a:]`), `.replace(old, new)`, `ord(s)` et la conversion entier → chaîne via `str(n)`.

```gran
var hero = "SuperGran"
var hp = 100
var msg = hero + " a " + str(hp) + " PV"
print(msg)
print("Longueur :", msg.length(), "Extrait :", hero[0:5], "Code S :", ord(hero))
print(msg.replace("SuperGran", "Hero"))
```

### Contrôle de Flux (`if` / `elif` / `else`, `while`, `for..in`, `break`, `continue`)

```gran
var hp = 35
if hp <= 0:
    print("Mort")
elif hp < 50 and hp > 0:
    print("Blesse")
else:
    print("Pleine forme")

var i = 0
var somme = 0
while i < 10:
    i++
    if i == 3:
        continue
    if i > 5:
        break
    somme += i

for item in [10, 20, 30]:
    print(item)
```

### Fonctions (`fn`) & Code de Sortie (`return`)
- Définissez des fonctions (récursivité supportée) avec un nombre quelconque de paramètres (les 4 premiers via registres Win64 `RCX`, `RDX`, `R8`, `R9`, et les suivants sur la pile) et une taille de pile locale dynamique (`disp32`, illimitée).
- Dans `gran:`, `return <code>` termine immédiatement le processus avec le code de sortie Windows spécifié.

```gran
fn fact(n):
    if n <= 1:
        return 1
    return n * fact(n - 1)
```

### Entités & Méthodes (`entity`, `self`)
- Les entités déclarent des champs (`var`) et des méthodes (`fn methode(self, ...)`).
- L'instanciation utilise des **arguments positionnels** dans l'ordre des champs.

```gran
entity Player:
    var x
    var y
    var hp

    fn move(self, dx, dy):
        self.x += dx
        self.y += dy

gran:
    var p = Player(10, 20, 100)
    p.move(5, -3)
    print(p.x, p.y, p.hp)
```

### Listes Dynamiques
- Création avec `[...]`, lecture/écriture via `liste[index]`, et méthodes natives :
  - `.add(val)` : ajoute un élément en fin de liste (avec réallocation dynamique).
  - `.remove(idx)` : supprime et retourne l'élément à l'indice `idx` en décalant les suivants.
  - `.length()` : retourne le nombre d'éléments.
  - `.first()` : retourne le premier élément.
  - `.last()` : retourne le dernier élément.

```gran
var items = [10, 20, 30]
items.add(40)
items[1] = 99
print(items.first(), items[1], items.last(), items.length())
```

### Dictionnaires / Tables de Hachage (FNV-1a)
- Clés chaînes ou entières, accès et modification via `dict[cle]`, plus les méthodes :
  - `.length()` : nombre d'entrées.
  - `.contains(cle)` : retourne `1` si la clé existe, `0` sinon.
  - `.remove(cle)` : supprime une entrée.

```gran
var stats = { "force": 18, "or": 250 }
stats["or"] += 50
stats["mana"] = 40
if stats.contains("force"):
    print("Force :", stats["force"])
stats.remove("mana")
```

### Modules & Imports (`import`)
- `import "module.gran"` résout le chemin relativement au fichier source courant, à la racine du projet ou dans `stdlib/`.
- Les imports circulaires (`a.gran` ↔ `b.gran`) sont automatiquement dédupliqués.

```gran
import "math_module.gran"
import "stdlib/stream.gran"
```

### Système, Arguments CLI (`args`) & Fichiers I/O
- `args` : liste globale des arguments de ligne de commande (`args[0]` = exécutable, `args[1..]` = arguments passés).
- `file_exists(chemin)` : retourne `1` si le fichier existe, `0` sinon.
- `file_read(chemin)` : lit intégralement un fichier en chaîne dynamique.
- `file_write(chemin, texte)` : écrit une chaîne dans un fichier (`1` si succès, `0` sinon).
- `file_write_bytes(chemin, liste_octets)` : écrit une liste d'octets (`0..255`) en binaire natif (`1` si succès, `0` sinon).

### API Graphique Win32 2D Intégrée
- `window_create(titre, largeur, hauteur)` → handle de fenêtre Win32
- `window_poll(win)` → traite les événements Windows (`1` tant que la fenêtre reste ouverte, `0` à la fermeture)
- `window_clear(win, couleur_rgb_int)` → remplit l'arrière-plan
- `draw_rect(win, x, y, w, h, couleur_rgb_int)` → dessine un rectangle plein
- `sleep(ms)`, `get_ticks()`, `get_key(vk_code)`

---

## 4. Utilisation CLI, Makefile & Structure du Dépôt

### Commandes CLI
```bash
# Compiler un script .gran en .exe via Python + gran_direct.exe
python -m gran.cli compile mon_fichier.gran -o mon_fichier.exe

# Compiler et exécuter immédiatement
python -m gran.cli run mon_fichier.gran

# Compiler directement sans Python
.\gran_direct.exe mon_fichier.gran -o mon_fichier.exe

# Console interactive (REPL)
python -m gran.cli repl
```

### Makefile
```bash
# Recompiler gran_direct.exe depuis gran_direct_compiler.gran (via gran.exe)
make build-compiler

# Compiler un fichier spécifique
make examples/01_basics.gran

# Exécuter toute la suite de tests 100 % Gran (via gran_direct.exe)
make test

# Nettoyer les binaires générés (conserve gran.exe et gran_direct.exe)
make clean
```

### Organisation des Dossiers
- `gran_direct_compiler.gran` / `gran_direct.exe` : compilateur direct PE32+ x86-64 actif (v2.0).
- `gran_compiler.gran` / `gran.exe` : compilateur bootstrap stage-0 (utilisé pour recompiler `gran_direct.exe`).
- `gran/` : CLI Python (`cli.py`), lexer/parser/diagnostics Python et runtime C historique.
- `stdlib/` : modules standards Gran (`stream.gran`, `strings.gran`).
- `examples/` : programmes d'exemple (`.gran`).
- `tests/` : suite de tests 100 % Gran pur (`test_core.gran` et tests spécialisés `.gran`) compilés et exécutés directement par `gran_direct.exe`.
- `legacy/` : anciens prototypes modulaires (`pe_builder.gran`, `x64_emitter.gran`, `memory.gran`, `runtime_core.gran`, etc.).

---

## 5. Architecture Technique du Compilateur Direct PE32+

Le compilateur `gran_direct_compiler.gran` réalise l'ensemble de la chaîne en un seul exécutable autonome :
1. **Lexer & Parser Descendant Récursif** : Tokenisation avec gestion d'indentation (`INDENT`/`DEDENT`) et résolution récursive des `import`.
2. **Constructeur PE32+ Multi-DLL** : En-têtes DOS/COFF/PE32+ (`AMD64`), section `.text` exécutable et section `.idata` liant `kernel32.dll`, `user32.dll`, `gdi32.dll` et `winmm.dll`.
3. **Émetteur x86-64 & Convention Win64** : Passage de 4 paramètres dans `RCX`, `RDX`, `R8`, `R9` et des paramètres 5+ sur la pile, shadow space de 32 octets, variables locales adressées en `disp32` (`[RBP - offset]`) avec frame dynamique, table de variables globales dans `R15`, et résolution des sauts relatifs (backpatching).
4. **Runtime ARC & Win32 Embarqué** : Primitives machine `rt_alloc`, `rt_free`, `rt_retain`, `rt_release`, `args` (`GetCommandLineA`), I/O fichiers Win32 (`CreateFileA`, `ReadFile`, `WriteFile`, `GetFileSize`, `GetFileAttributesA`), chaînes dynamiques, listes, tables de hachage FNV-1a et boucle de messages Win32 injectées directement dans `.text`.

---

## 6. Limitations Actuelles & Feuille de Route

Les fonctionnalités issues des prototypes Python/C (`v0.x`) suivantes ne sont **pas encore portées** sur le compilateur direct PE32+ (`gran_direct.exe`) :
- Nombres à virgule flottante (`float`, `sin`, `cos`, `sqrt`, etc. — seuls les entiers 64 bits sont supportés).
- Arguments nommés et valeurs par défaut dans les constructeurs d'entités.
- Interpolation de chaînes `{expr}` et slices de listes `tab[a:b]`.
- Closures / lambdas (`=>`) et appels dynamiques de fonctions passées en paramètre (`stdlib/stream.gran` en chaînage natif).
- Gestion d'exceptions (`try / catch / throw`) et bus d'événements (`on / emit`).
- Affichage textuel `true`/`false` (les booléens s'affichent actuellement comme `1`/`0`).
