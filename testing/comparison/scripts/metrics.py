"""Test phase: score Joern and retro-doc against the reference with precision, recall and
F-measure, and measure how much of what retro-doc finds is also found by Joern (inclusion).

Input:  results/analysis/results.json (every judgement, written by compare.py)
Output: results/analysis/metrics.json (read by report.py)

Definitions (same for both tools, per family of elements):
    TP = reference element provided correctly by the tool
    FP = element provided by the tool but wrong, or impossible according to the reference
    FN = reference element not found correctly (not provided, wrong, or method without a CFG)
    precision = TP / (TP + FP)      recall = TP / (TP + FN)      F1 = 2PR / (P + R)

Families:
    ast         one AST fact (category x attribute x item)
    cfg_steps   one statement (canonical line) of a reference CFG
    cfg_edges   one edge of a reference CFG (edges towards a `catch` are neutral)
    cfg_labels  one statement of a reference CFG, labelled faithfully by the tool
    complexity  one method, cyclomatic complexity equal to one of the two conventions

Inclusion: among the elements that retro-doc gets right, how many does Joern also get right
(and the other way round). The elements right in retro-doc but not in Joern are listed.

Usage: python scripts/metrics.py
"""

import json
from collections import Counter, OrderedDict

import config

TOOLS = ("joern", "retro_doc")
AST_KEY = {"joern": "joern", "retro_doc": "retro"}   # prefix of the *_present / *_correct columns


def is_step(s):
    """A reference step that is a statement (not the ENTRY / EXIT pseudo-nodes)."""
    return s.lstrip("-").isdigit()


def scores(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p and r else (0.0 if r is not None else None)  # nothing provided -> F1 = 0
    rnd = lambda v: None if v is None else round(v, 4)
    return {"tp": tp, "fp": fp, "fn": fn, "precision": rnd(p), "recall": rnd(r), "f1": rnd(f)}


def inclusion(correct):
    """correct: {tool: set of ids judged correct}."""
    j, r = correct["joern"], correct["retro_doc"]
    rate = lambda a, b: round(len(a & b) / len(a), 4) if a else None
    return {"retro_doc_correct": len(r), "also_correct_in_joern": len(r & j), "retro_doc_in_joern": rate(r, j),
            "joern_correct": len(j), "also_correct_in_retro_doc": len(j & r), "joern_in_retro_doc": rate(j, r)}


# ============================================================================ families
def ast_family(rows):
    """TP/FP/FN of AST facts, plus the ids of the correct facts per tool."""
    c = {t: Counter() for t in TOOLS}
    correct = {t: set() for t in TOOLS}
    for i, row in enumerate(rows):
        for t in TOOLS:
            k = AST_KEY[t]
            if row[f"{k}_correct"] is True:
                c[t]["tp"] += 1
                correct[t].add(i)
            else:
                c[t]["fn"] += 1
                c[t]["fp"] += row[f"{k}_present"]
    return c, correct


def cfg_families(cfg_rows):
    """TP/FP/FN of the four CFG families, plus the ids of the correct elements per tool."""
    fam = OrderedDict((k, {t: Counter() for t in TOOLS}) for k in ("cfg_steps", "cfg_edges", "cfg_labels", "complexity"))
    correct = {k: {t: set() for t in TOOLS} for k in fam}
    ref_size = Counter()
    for r in cfg_rows:
        m = r["method"]
        ref = r["reference"]
        steps = [s for s in ref["steps"] if is_step(s)]
        edges = ref["edges"]
        ref_size.update(cfg_steps=len(steps), cfg_edges=len(edges), cfg_labels=len(steps), complexity=1)
        for t in TOOLS:
            d = r[t]
            if d is None:  # no CFG for this method: every reference element is missed
                for k, n in (("cfg_steps", len(steps)), ("cfg_edges", len(edges)), ("cfg_labels", len(steps)),
                             ("complexity", 1)):
                    fam[k][t]["fn"] += n
                continue
            ok_steps = [s for s in d["steps_ok"] if is_step(s)]
            fam["cfg_steps"][t].update(tp=len(ok_steps), fn=len([s for s in d["steps_missing"] if is_step(s)]),
                                       fp=len([s for s in d["steps_extra"] if is_step(s)]))
            correct["cfg_steps"][t] |= {(m, s) for s in ok_steps}

            fam["cfg_edges"][t].update(tp=len(d["edges_ok"]), fn=len(d["edges_missing"]),
                                       fp=len(d["edges_impossible"]))
            correct["cfg_edges"][t] |= {(m, e) for e in d["edges_ok"]}

            lab_ok = set(d["labels_ok_steps"]) & set(steps)
            fam["cfg_labels"][t].update(tp=len(lab_ok), fn=len(steps) - len(lab_ok), fp=len(d["labels_altered"]))
            correct["cfg_labels"][t] |= {(m, s) for s in lab_ok}

            cc = d["cc_tool"]
            conform = cc is not None and cc in (ref["cc_classic"], ref["cc_extended"])
            fam["complexity"][t].update(tp=int(conform), fn=int(not conform), fp=int(cc is not None and not conform))
            if conform:
                correct["complexity"][t].add(m)
    return fam, correct, ref_size


def cfg_counts(cfg_rows):
    """Raw counters per tool, for the detail tables of the report."""
    out = {}
    for t in TOOLS:
        c = Counter()
        for r in cfg_rows:
            d = r[t]
            if d is None:
                c["methods_without_cfg"] += 1
                c["constructors_without_cfg"] += r["constructor"]
                continue
            c["methods_with_cfg"] += 1
            for k in ("edges_ok", "edges_missing", "edges_impossible", "exceptional_edges_ok",
                      "exceptions_approximate", "labels_altered"):
                c[k] += len(d[k])
            for k in ("labels_faithful", "labels_implicit", "labels_synthetic", "raw_nodes"):
                c[k] += d[k]
            c["fully_correct_cfgs"] += not (d["steps_missing"] or d["edges_impossible"] or d["edges_missing"])
            c["cc_classic"] += d["cc_tool"] == r["reference"]["cc_classic"]
            c["cc_extended"] += d["cc_tool"] == r["reference"]["cc_extended"]
        out[t] = dict(sorted(c.items()))
    return out


# ============================================================================ main
FAMILY_NAMES = OrderedDict([
    ("ast", ("AST facts", "fact")),
    ("cfg_steps", ("CFG steps", "statement")),
    ("cfg_edges", ("CFG edges", "edge")),
    ("cfg_labels", ("CFG node labels", "statement")),
    ("complexity", ("Cyclomatic complexity", "method")),
])


def main():
    R = json.load(open(config.RESULTS_JSON, encoding="utf-8"))
    A, C = R["ast"], R["cfg"]

    ast_c, ast_ok = ast_family(A)
    cfg_c, cfg_ok, ref_size = cfg_families(C)
    counters = {"ast": ast_c, **cfg_c}
    correct = {"ast": ast_ok, **cfg_ok}
    ref_size["ast"] = len(A)

    families = []
    for key, (name, unit) in FAMILY_NAMES.items():
        fam = {"key": key, "name": name, "unit": unit, "reference": ref_size[key]}
        for t in TOOLS:
            c = counters[key][t]
            fam[t] = scores(c["tp"], c["fp"], c["fn"])
        fam["inclusion"] = inclusion(correct[key])
        only = sorted(correct[key]["retro_doc"] - correct[key]["joern"], key=str)
        if key == "ast":
            fam["retro_doc_only"] = [{k: A[i][k] for k in ("category", "attribute", "item", "reference", "retro_doc", "joern")}
                                     for i in only]
        else:
            fam["retro_doc_only"] = [x if isinstance(x, str) else list(x) for x in only]
        fam["joern_only_count"] = len(correct[key]["joern"] - correct[key]["retro_doc"])
        families.append(fam)

    # per category x attribute detail of the AST
    groups = OrderedDict()
    for r in A:
        groups.setdefault((r["category"], r["attribute"]), []).append(r)
    ast_detail = []
    for (cat, att), rows in groups.items():
        c, _ = ast_family(rows)
        ast_detail.append({"category": cat, "attribute": att, "reference": len(rows),
                           "provided": {t: sum(r[f"{AST_KEY[t]}_present"] for r in rows) for t in TOOLS},
                           **{t: scores(c[t]["tp"], c[t]["fp"], c[t]["fn"]) for t in TOOLS}})

    f1s = {t: [f[t]["f1"] for f in families if f[t]["f1"] is not None] for t in TOOLS}
    macro = {t: round(sum(v) / len(v), 4) if v else None for t, v in f1s.items()}

    conclusions = {
        "joern_finds_all_retro_doc_finds": all(not f["retro_doc_only"] for f in families),
        "families_where_joern_misses_retro_doc": [f["key"] for f in families if f["retro_doc_only"]],
        "joern_better_f1": [f["key"] for f in families if (f["joern"]["f1"] or 0) > (f["retro_doc"]["f1"] or 0)],
        "retro_doc_better_f1": [f["key"] for f in families if (f["retro_doc"]["f1"] or 0) > (f["joern"]["f1"] or 0)],
        "equal_f1": [f["key"] for f in families if (f["retro_doc"]["f1"] or 0) == (f["joern"]["f1"] or 0)],
    }

    out = {"families": families, "macro_f1": macro, "conclusions": conclusions,
           "ast_detail": ast_detail, "cfg_counts": cfg_counts(C), "methods_with_code": len(C)}
    config.METRICS_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for f in families:
        print(f"{f['name']:<24} F1 Joern {f['joern']['f1']}  retro-doc {f['retro_doc']['f1']}  "
              f"(retro-doc correct also correct in Joern: {f['inclusion']['retro_doc_in_joern']})")
    print(f"-> {config.METRICS_JSON}")


if __name__ == "__main__":
    main()
