# Makefile pour le compilateur Gran Pur Machine x86-64 Natif (PE32+)
PYTHON ?= python

.PHONY: help bootstrap build-compiler clean test FORCE

# Règle par défaut affichant l'aide
help:
	@echo ==============================================
	@echo   Compilateur Gran Pur Machine - Aide Makefile
	@echo ==============================================
	@echo Pour construire gran.exe et gran_direct.exe depuis les sources :
	@echo   make bootstrap
	@echo Pour compiler un script .gran vers .exe (Pur x86-64 direct) :
	@echo   make mon_fichier.gran
	@echo   make mon_fichier.exe
	@echo Pour recompiler gran_direct.exe :
	@echo   make build-compiler
	@echo Pour executer les suites de tests :
	@echo   make test
	@echo ==============================================

# Bootstrap complet depuis les sources (Stage-0 Python -> gran.exe -> gran_direct.exe)
bootstrap:
	@$(PYTHON) -m gran.cli bootstrap

# Recompiler le compilateur direct gran_direct.exe depuis gran_direct_compiler.gran
build-compiler:
	@.\gran.exe gran_direct_compiler.gran -o gran_direct.exe
	@echo [OK] Compilateur direct recompile : gran_direct.exe

# Règle permettant de taper directement : make fichier.gran
%.gran: FORCE
	@$(PYTHON) -m gran.cli compile $@ -o $(basename $@).exe
	@echo [OK] Binaire genere directement (Zero GCC/NASM) : $(basename $@).exe

# Règle permettant aussi de taper : make fichier.exe
%.exe: %.gran
	@$(PYTHON) -m gran.cli compile $< -o $@
	@echo [OK] Binaire genere directement (Zero GCC/NASM) : $@

# Tests (100% Gran pur via gran_direct.exe)
test:
	@.\gran_direct.exe tests/test_core.gran -o tests/test_core.exe && tests\test_core.exe
	@.\gran_direct.exe tests/test_foundations.gran -o tests/test_foundations.exe && tests\test_foundations.exe
	@.\gran_direct.exe tests/test_selfhost_primitives.gran -o tests/test_selfhost_primitives.exe && tests\test_selfhost_primitives.exe
	@.\gran_direct.exe tests/test_lists_and_methods.gran -o tests/test_lists_and_methods.exe && tests\test_lists_and_methods.exe
	@.\gran_direct.exe tests/test_dict.gran -o tests/test_dict.exe && tests\test_dict.exe
	@.\gran_direct.exe tests/test_entities.gran -o tests/test_entities.exe && tests\test_entities.exe
	@.\gran_direct.exe tests/test_oop_methods.gran -o tests/test_oop_methods.exe && tests\test_oop_methods.exe
	@.\gran_direct.exe tests/test_dynamic_strings.gran -o tests/test_dynamic_strings.exe && tests\test_dynamic_strings.exe
	@.\gran_direct.exe tests/test_arc_lifecycle.gran -o tests/test_arc_lifecycle.exe && tests\test_arc_lifecycle.exe
	@.\gran_direct.exe tests/test_import_module.gran -o tests/test_import_module.exe && tests\test_import_module.exe
	@.\gran_direct.exe tests/test_import_stdlib.gran -o tests/test_import_stdlib.exe && tests\test_import_stdlib.exe
	@del /Q tests\*.exe tests\_tmp_io.txt tests\_tmp_bytes.bin 2>nul || exit 0
	@echo [OK] Tous les tests Gran ont reussi.

# Nettoyage des binaires et fichiers temporaires générés (conserve gran.exe et gran_direct.exe)
clean:
	@del /Q examples\*.exe 2>nul || exit 0
	@del /Q tests\*.exe tests\_tmp_io.txt tests\_tmp_bytes.bin 2>nul || exit 0
	@del /Q *.obj *.asm _gran_build.c 2>nul || exit 0
	@echo [OK] Binaires et fichiers temporaires supprimes.

FORCE: