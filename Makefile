PYTHON ?= python
FILE   ?= examples/hello_v2.gran
OUT    ?= build/out.exe

.DEFAULT_GOAL := help
.PHONY: help bootstrap build-compiler compile run repl test clean

help: ## Affiche les commandes disponibles
	@echo "Gran - Commandes disponibles :"
	@echo "  make bootstrap                    Construit build/gran.exe et build/gran_direct.exe depuis les sources"
	@echo "  make build-compiler               Recompile build/gran_direct.exe via build/gran.exe"
	@echo "  make compile FILE=<src> OUT=<exe> Compile un fichier .gran en executable PE32+ autonome"
	@echo "  make run FILE=<src>               Compile et execute un fichier .gran"
	@echo "  make repl                         Lance la console interactive Gran"
	@echo "  make test                         Execute la suite complete de tests natifs (11 tests)"
	@echo "  make clean                        Supprime les artefacts de compilation et fichiers temporaires"

bootstrap: ## Construit la chaine complete depuis les sources (Stage-0 Python -> gran.exe -> gran_direct.exe)
	$(PYTHON) -m gran.cli bootstrap

build-compiler: ## Recompile gran_direct.exe depuis compiler/gran_direct_compiler.gran
	./build/gran.exe compiler/gran_direct_compiler.gran -o build/gran_direct.exe

compile: ## Compile FILE vers OUT via gran_direct.exe
	$(PYTHON) -m gran.cli compile $(FILE) -o $(OUT)

run: ## Compile et execute FILE
	$(PYTHON) -m gran.cli run $(FILE)

repl: ## Lance le REPL interactif
	$(PYTHON) -m gran.cli repl

test: ## Execute tous les tests natifs x86-64
	$(PYTHON) tests/run_tests.py

clean: ## Nettoie build/, caches Python et binaires temporaires
	$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in [pathlib.Path('build'), *pathlib.Path('.').rglob('__pycache__')]]; [p.unlink(missing_ok=True) for p in [*pathlib.Path('tests').glob('*.exe'), *pathlib.Path('tests').glob('_tmp_*'), *pathlib.Path('examples').glob('*.exe'), pathlib.Path('_gran_build.c')]]"
