#!/usr/bin/env bash
# Full, reproducible pipeline: checks the tool versions, deletes results/ and
# graphs_exports/results/by-joern/, then regenerates everything from scratch, up to the report.
#
# Usage (Git Bash, from any folder):   bash scripts/run_all.sh
# Usage (PowerShell, from testing/comparison):   & "C:\Program Files\Git\bin\bash.exe" scripts/run_all.sh
#   (not .\run_all.sh, which only opens the file; not plain "bash", which may be WSL's bash)
#
# Optional environment variables:
#   JOERN_HOME              Joern installation folder        (default: /c/Developpement/Joern-cli)
#   JAVATEST_SRC            analysed Java project            (default: see scripts/config.py)
#   RETRO_DOC_EXPORT        retro-doc export of that project (default: see scripts/config.py)
#   EXPECTED_JOERN_VERSION  Joern version the study is fixed on        (default below)
#   EXPECTED_JAVAC_VERSION  major javac version the study is fixed on  (default below)
set -euo pipefail

# Versions the study is fixed on. The run stops if the installed tools differ: change these
# values only after deciding to move the study to another version (see 07-retro-doc-vs-joern-run.md).
EXPECTED_JOERN_VERSION="${EXPECTED_JOERN_VERSION:-4.0.697}"
EXPECTED_JAVAC_VERSION="${EXPECTED_JAVAC_VERSION:-21}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"     # testing/comparison/
TESTING="$(cd "$ROOT/.." && pwd)"                             # retro-doc/testing/
JOERN_HOME="${JOERN_HOME:-/c/Developpement/Joern-cli}"
export JAVATEST_SRC="${JAVATEST_SRC:-$TESTING/repos_test/JavaTest}"
RES="$ROOT/results"
BY_JOERN="$TESTING/graphs_exports/results/by-joern"                  # must match config.BY_JOERN
export PYTHONDONTWRITEBYTECODE=1                                # no __pycache__ in scripts/

REPO="$(cd "$TESTING/.." && pwd)"                             # retro-doc/
win() { cygpath -w "$1"; }   # Joern's .bat scripts expect Windows paths
# Path as written in results: relative to the project root ("retro-doc/..."), unchanged if outside.
rel() { local p; p="$(cd "$1" && pwd)"; case "$p" in "$REPO"/*) echo "$(basename "$REPO")/${p#"$REPO"/}";; *) echo "$p";; esac; }

echo "== 0. Check the tool versions (nothing is deleted if they differ)"
JOERN_VERSION="$(ls "$JOERN_HOME/lib" 2>/dev/null | sed -n 's/^io\.joern\.joern-cli-\(.*\)\.jar$/\1/p')"
JAVAC_FULL="$(javac -version 2>&1)"                                       # e.g. "javac 21.0.2"
JAVAC_MAJOR="$(echo "$JAVAC_FULL" | sed -n 's/^javac \([0-9]*\).*/\1/p')"
if [ "$JOERN_VERSION" != "$EXPECTED_JOERN_VERSION" ] || [ "$JAVAC_MAJOR" != "$EXPECTED_JAVAC_VERSION" ]; then
  echo "== STOPPED: the study is fixed on Joern $EXPECTED_JOERN_VERSION and javac $EXPECTED_JAVAC_VERSION," >&2
  echo "   found Joern '${JOERN_VERSION:-not found in $JOERN_HOME/lib}' and '$JAVAC_FULL'." >&2
  echo "   Install the expected versions, or see 07-retro-doc-vs-joern-run.md to move the study to other ones." >&2
  exit 1
fi

echo "== 1. Clean results/"
rm -rf "$RES"
mkdir -p "$RES/joern" "$RES/reference/javap" "$RES/analysis"
{
  echo "joern: $JOERN_VERSION (expected: $EXPECTED_JOERN_VERSION)"
  echo "javac: $JAVAC_FULL (expected major version: $EXPECTED_JAVAC_VERSION)"
  echo "python: $(python --version 2>&1)"
  echo "sources: $(rel "$JAVATEST_SRC")"
} > "$RES/versions.txt"

echo "== 2. Joern: build the Code Property Graph (cpg.bin)"
"$JOERN_HOME/joern-parse.bat" "$(win "$JAVATEST_SRC")" --language javasrc -o "$(win "$RES/joern/cpg.bin")"

echo "== 3. Joern: export the native AST and CFG (one DOT file per method)"
"$JOERN_HOME/joern-export.bat" "$(win "$RES/joern/cpg.bin")" --repr ast --format dot -o "$(win "$RES/joern/ast_dot")"
"$JOERN_HOME/joern-export.bat" "$(win "$RES/joern/cpg.bin")" --repr cfg --format dot -o "$(win "$RES/joern/cfg_dot")"

echo "== 4. Joern: export the full graph as JSON (input of the comparison)"
"$JOERN_HOME/joern-export.bat" "$(win "$RES/joern/cpg.bin")" --repr all --format graphson -o "$(win "$RES/joern/graphson")"

echo "== 5. Joern: copy laid out like the retro-doc export, in graphs_exports/results/by-joern (for side-by-side reading)"
rm -rf "$BY_JOERN"
python "$TESTING/graphs_exports/scripts/export_graphs_joern.py"

echo "== 6. Reference: compile with javac, disassemble with javap"
CLASSES="$(mktemp -d)"
javac -g -parameters -encoding UTF-8 -d "$CLASSES" $(find "$JAVATEST_SRC" -name "*.java")
for f in $(find "$CLASSES" -name "*.class"); do
  javap -p -v -c -l "$f" | grep -v -E "^Classfile |^  Last modified |^  SHA-256 checksum " \
    > "$RES/reference/javap/$(basename "$f" .class).txt"
done
rm -rf "$CLASSES"

echo "== 7. Judge Joern and retro-doc against the reference"
python "$ROOT/scripts/compare.py"

echo "== 8. Test phase: precision, recall, F-measure and inclusion"
python "$ROOT/scripts/metrics.py"

echo "== 9. Write the report"
python "$ROOT/scripts/report.py"

if python -c "import json,sys; sys.exit(any(not c['passed'] for c in json.load(open(sys.argv[1], encoding='utf-8'))['checks']))" \
     "$(win "$RES/analysis/results.json")"; then
  echo "== Done. Report: $RES/analysis/report.md"
else
  echo "== FAILED: at least one consistency check failed (see section 1 of results/analysis/report.md)" >&2
  exit 1
fi
