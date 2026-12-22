from pathlib import Path
import re

# Read direct parser from gran_direct_compiler.gran
compiler_code = Path("gran_direct_compiler.gran").read_text(encoding="utf-8")

# Let's run a test by compiling test_import_stdlib with print debugging in gran_direct_compiler.gran or inspect with python
print("Inspecting with python...")
