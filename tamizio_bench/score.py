"""Score PII detector predictions against the benchmark.

python -m tamizio_bench.score --gold data/es-v0.1.jsonl --pred preds/presidio.jsonl [--pred preds/x.jsonl ...]
    [--md results/table.md] [--json results/scores.json]

Prediction file: JSONL, one record per document: {"id": "es-0001", "spans": [{"start": 3, "end": 12, "type": "DNI"}]}.
Offsets are Python str indices into the gold text, end exclusive. Missing ids count as "no detections".

Per gold span:
  covered  every letter/digit (Unicode Lu/Ll/Lt/Nd; not º/ª) of the gold span lies inside some predicted span, of any type
           (= the value would be fully masked by redaction). HEADLINE METRIC.
  overlap  at least one character overlaps a predicted span of any type (lenient).
  typed    overlaps a predicted span whose type equals the gold type.
Recall = share of gold spans meeting the criterion. 95% CI: Wilson score interval (spans treated as
independent) plus a document-level cluster bootstrap (2,000 resamples) in the JSON output.
Precision (type-agnostic) = share of predicted spans that overlap any gold span. Text that is not labelled
(cities on their own, company names, order numbers, non-birth dates) counts as a false positive.
"""
import argparse
import collections
import json
import math
import random
import unicodedata
from pathlib import Path

Z = 1.959963984540054
# Characters that must be masked for "covered": letters and decimal digits. Ordinal indicators (º, ª, category Lo)
# and punctuation carry no identifying information and are ignored.
ID_CATS = ("Lu", "Ll", "Lt", "Nd")


def wilson(k, n):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def load(path):
    with open(path, encoding="utf-8") as fh:
        return {r["id"]: r for r in map(json.loads, filter(str.strip, fh))}


def judge(doc, preds):
    """Returns list of per-gold-span results and (n_pred, n_pred_hitting_gold)."""
    text = doc["text"]
    mask = bytearray(len(text))
    for p in preds:
        for i in range(max(0, p["start"]), min(len(text), p["end"])):
            mask[i] = 1
    out = []
    for g in doc["spans"]:
        idx = [i for i in range(g["start"], g["end"]) if unicodedata.category(text[i]) in ID_CATS]
        out.append({
            "type": g["type"], "format": g.get("format", ""), "noisy": doc.get("noisy", False),
            "covered": all(mask[i] for i in idx),
            "overlap": any(mask[i] for i in range(g["start"], g["end"])),
            "typed": any(p["type"] == g["type"] and p["start"] < g["end"] and g["start"] < p["end"] for p in preds),
        })
    hit = sum(any(p["start"] < g["end"] and g["start"] < p["end"] for g in doc["spans"]) for p in preds)
    return out, len(preds), hit


def bootstrap_ci(per_doc, typ, key, reps=2000, seed=0):
    rng = random.Random(seed)
    docs = [[r[key] for r in d if typ in ("ALL", r["type"])] for d in per_doc]
    docs = [d for d in docs if d]
    if not docs:
        return None
    vals = []
    for _ in range(reps):
        s = [docs[rng.randrange(len(docs))] for _ in docs]
        n = sum(len(x) for x in s)
        vals.append(sum(sum(x) for x in s) / n)
    vals.sort()
    return vals[int(0.025 * reps)], vals[int(0.975 * reps) - 1]


def score(gold, pred, min_score=0.0):
    per_doc, n_pred, n_hit = [], 0, 0
    for did, doc in gold.items():
        res, np_, nh = judge(doc, [p for p in pred.get(did, {}).get("spans", []) if p.get("score", 1.0) >= min_score])
        per_doc.append(res)
        n_pred += np_
        n_hit += nh
    rows = [r for d in per_doc for r in d]
    types = sorted({r["type"] for r in rows})
    out = {"per_type": {}, "per_format": {}, "noisy": {}}
    for t in types + ["ALL"]:
        sel = [r for r in rows if t in ("ALL", r["type"])]
        e = {"n": len(sel)}
        for key in ("covered", "overlap", "typed"):
            k = sum(r[key] for r in sel)
            p, lo, hi = wilson(k, len(sel))
            e[key] = {"k": k, "recall": p, "wilson95": [lo, hi]}
        e["covered"]["bootstrap95"] = bootstrap_ci(per_doc, t, "covered")
        out["per_type"][t] = e
    for (t, f), grp in _group(rows):
        k = sum(r["covered"] for r in grp)
        p, lo, hi = wilson(k, len(grp))
        out["per_format"].setdefault(t, {})[f] = {"n": len(grp), "covered": p, "wilson95": [lo, hi]}
    for flag in (False, True):
        sel = [r for r in rows if r["noisy"] == flag]
        k = sum(r["covered"] for r in sel)
        out["noisy"]["noisy" if flag else "clean"] = {"n": len(sel), "covered": wilson(k, len(sel))[0]}
    out["precision"] = {"n_pred": n_pred, "pred_on_gold": n_hit, "precision": n_hit / n_pred if n_pred else float("nan")}
    return out


def _group(rows):
    g = collections.defaultdict(list)
    for r in rows:
        g[(r["type"], r["format"])].append(r)
    return sorted(g.items())


def pct(x):
    return "n/a" if x != x else f"{100 * x:.1f}"


def markdown(results, gold_name):
    names = list(results)
    types = [t for t in next(iter(results.values()))["per_type"] if t != "ALL"] + ["ALL"]
    lines = [f"Recall (covered = value fully masked), 95% Wilson CI. Gold: `{gold_name}`.", "",
             "| Type | n | " + " | ".join(names) + " |", "|---|---:|" + "---|" * len(names)]
    for t in types:
        n = results[names[0]]["per_type"][t]["n"]
        cells = []
        for nm in names:
            c = results[nm]["per_type"][t]["covered"]
            cells.append(f"{pct(c['recall'])} ({pct(c['wilson95'][0])}–{pct(c['wilson95'][1])})")
        lines.append(f"| {'**ALL**' if t == 'ALL' else t} | {n} | " + " | ".join(cells) + " |")
    lines.append("| Precision (type-agnostic) | | " + " | ".join(pct(results[nm]["precision"]["precision"]) for nm in names) + " |")
    lines += ["", "Lenient (any overlap) / typed recall, ALL types: " + "; ".join(
        f"{nm} {pct(results[nm]['per_type']['ALL']['overlap']['recall'])} / {pct(results[nm]['per_type']['ALL']['typed']['recall'])}" for nm in names)]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", required=True)
    ap.add_argument("--pred", action="append", required=True, help="name=path or path (name = file stem)")
    ap.add_argument("--min-score", type=float, default=0.0, help="drop predictions scored below this")
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    gold = load(a.gold)
    results = {}
    for spec in a.pred:
        name, _, path = spec.rpartition("=") if "=" in spec else (Path(spec).stem, "", spec)
        thr = float(name.split("@")[1]) if "@" in name else a.min_score
        results[name] = score(gold, load(path), thr)
    md = markdown(results, Path(a.gold).name)
    print(md)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
