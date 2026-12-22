"""All file locations used by the scripts (single place to edit).

Inputs can be overridden with environment variables:
    JAVATEST_SRC       analysed Java project
    RETRO_DOC_EXPORT   retro-doc export of that project (ast.json / cfg/*.json per source file)
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent           # testing/comparison/
TESTING = ROOT.parent                                   # retro-doc/testing/
GRAPH_EXPORTS = TESTING / "graphs_exports" / "results"   # by-retro-doc/ and by-joern/
REPO = TESTING.parent                                   # retro-doc/


def display_path(path):
    """Path as written in results: relative to the project root ("retro-doc/..."), absolute if outside."""
    path = Path(path).resolve()
    try:
        return (Path(REPO.name) / path.relative_to(REPO)).as_posix()
    except ValueError:
        return path.as_posix()

# ----------------------------------------------------------------------------- inputs
SOURCES = Path(os.environ.get("JAVATEST_SRC")
               or TESTING / "repos_test" / "JavaTest")
RETRO_DOC = Path(os.environ.get("RETRO_DOC_EXPORT")
                 or GRAPH_EXPORTS / "by-retro-doc" / "JavaTest")
PROJECT_NAME = SOURCES.name

# ----------------------------------------------------------------------------- outputs
BY_JOERN = GRAPH_EXPORTS / "by-joern"                   # Joern AST / CFG laid out like retro-doc (next to by-retro-doc/)
RESULTS = ROOT / "results"
JOERN = RESULTS / "joern"
JOERN_GRAPHSON = JOERN / "graphson" / "export.json"     # full Joern graph, JSON
JAVAP = RESULTS / "reference" / "javap"                 # disassembled bytecode (reference)
ANALYSIS = RESULTS / "analysis"
RESULTS_JSON = ANALYSIS / "results.json"               # every judgement (compare.py)
METRICS_JSON = ANALYSIS / "metrics.json"                # precision / recall / F1 and inclusion (metrics.py)
REPORT_MD = ANALYSIS / "report.md"                      # results report (report.py)
VERSIONS_TXT = RESULTS / "versions.txt"                 # tool versions written by run_all.sh
