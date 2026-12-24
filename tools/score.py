"""Compares a batch download from the Playground with the expected outcomes.

    python tools/score.py results/raw/final-1.json --out results/final-1
        [--compare results/raw/final-2.json] [--baseline results/raw/baseline.json]

Writes final-1.csv, final-1.md and final-1-misreads.csv, and prints the five measures from docs/SPEC.md.
"""
import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTCOME = {"approve": "Pass", "refer": "Review", "reject": "Stop"}
FINISHED = {"done", "needs_review"}
# Measure, what it says, target for the 40 final packs, True when more is better.
MEASURES = [
    ("outcome", "Packs with a planted mistake that end in the expected outcome", 23, True),
    ("named_check", "Packs with a planted mistake that are flagged by the right check", 22, True),
    ("stop_passed", "Packs that should stop but pass", 0, False),
    ("clean_flagged", "Clean packs that are flagged", 2, False),
    ("repeat", "Packs with the same outcome in a second run", 38, True),
]
FIELDS = {"old_rx": (["patient_name", "age", "sex", "rx_date"], {"rx": "row"}),
          "summary": (["patient_name", "age", "sex", "admission_date", "discharge_date", "allergies"], {"meds": "new list row", "stopped": "stopped row"}),
          "bill": (["patient_name", "bill_date"], {"lines": "row"})}
COLUMNS = {"rx": ["drug", "salt", "strength", "timing", "days"], "meds": ["drug", "salt", "strength", "timing", "days", "status"],
           "stopped": ["drug", "salt"], "lines": ["drug", "salt", "pack", "qty"]}
NUMBERS = {"age", "days", "pack", "qty", "no"}
DATE_STYLES = ["%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y", "%d/%m/%y"]


# --- outcomes ---

def by_case(runs, cases):
    """{case id: run}. One run for each pack, and only packs we know."""
    known, out = {c["id"] for c in cases}, {}
    for r in runs:
        name = Path(r["file"]).stem.upper()
        if name not in known:
            raise SystemExit(f"{r['file']} is not one of the packs being scored.")
        if name in out:
            raise SystemExit(f"{r['file']} is in the results twice. Keep one run for each pack.")
        out[name] = r
    return out


def outcome_of(run):
    """(outcome, None), or (None, why it did not finish)."""
    if run is None:
        return None, "not in the file"
    if run["status"] not in FINISHED:
        return None, run["status"]
    outcome = OUTCOME.get(((run.get("decision") or {}).get("outcome") or {}).get("status"))
    return outcome, None if outcome else "no outcome"


def flagged_checks(run):
    rules = (run.get("decision") or {}).get("rules") or []
    found = {m[0] for r in rules if r["status"] in ("flag", "fail") and (m := re.match(r"\d+", str(r["id"])))}
    return sorted(found, key=int)


def count_outcomes(cases, got):
    """The three measures that need only an outcome for each pack."""
    planted = [c for c in cases if c["expected"]["must_flag"]]
    stops = [c for c in cases if c["expected"]["outcome"] == "Stop"]
    clean = [c for c in cases if not c["expected"]["must_flag"]]
    return {"outcome": (sum(got[c["id"]] == c["expected"]["outcome"] for c in planted), planted),
            "stop_passed": (sum(got[c["id"]] == "Pass" for c in stops), stops),
            "clean_flagged": (sum(got[c["id"]] in ("Review", "Stop") for c in clean), clean)}


def score(runs, cases, engine, compare=None, baseline=None):
    first = by_case(runs, cases)
    got, rows, not_finished = {}, [], []
    for c in cases:
        i, want = c["id"], c["expected"]
        got[i], why = outcome_of(first.get(i))
        flagged = flagged_checks(first[i]) if got[i] else []
        correct = got[i] == want["outcome"]
        rows.append({"id": i, "planted": c["planted"], "expected": want["outcome"], "actual": got[i], "why": why, "must_flag": want["must_flag"], "flagged": flagged,
                     "correct": correct, "right_reason": None if not want["must_flag"] else correct and want["must_flag"] in flagged})
        if why:
            not_finished.append({"id": i, "why": why})

    counts = count_outcomes(cases, got)
    planted = counts["outcome"][1]
    counts["named_check"] = (sum(r["must_flag"] in r["flagged"] for r in rows if r["must_flag"]), planted)
    changed = None
    if compare is not None:
        second = {i: outcome_of(r)[0] for i, r in by_case(compare, cases).items()}
        same = [c["id"] for c in cases if got[c["id"]] and got[c["id"]] == second.get(c["id"])]
        counts["repeat"] = (len(same), cases)
        changed = [{"id": c["id"], "first": got[c["id"]], "second": second.get(c["id"])} for c in cases if c["id"] not in same]

    base, base_missing = {}, []
    if baseline is not None:
        said = {c["id"]: str((baseline.get(c["id"]) or {}).get("outcome")).strip().capitalize() for c in cases}
        said = {i: v if v in OUTCOME.values() else None for i, v in said.items()}
        base_missing = [i for i, v in said.items() if not v]
        base = {k: v[0] for k, v in count_outcomes(cases, said).items()}

    final = len(cases) == 40
    measures = []
    for key, label, target, more in MEASURES:
        value, group = counts.get(key, (None, cases))
        # "Few packs flagged" means nothing for packs that never finished, so those targets need every pack.
        ok = None if value is None else value >= target if more else value <= target and all(got[c["id"]] for c in group)
        measures.append({"key": key, "label": label, "value": value, "of": len(group), "target": target if final else None, "more_is_better": more,
                         "met": ok if final or ok is None else None, "baseline": base.get(key)})
    return {"rows": rows, "not_finished": not_finished, "changed": changed, "measures": measures, "baseline_not_finished": base_missing,
            "reading": reading({i: r for i, r in first.items() if got[i]}, engine)}


# --- reading ---

def as_date(v):
    text = re.sub(r"[T ]\d{2}:\d{2}.*$", "", str(v).strip())
    for style in DATE_STYLES:
        try:
            return datetime.strptime(text, style).date()
        except ValueError:
            pass
    return None


def same_value(key, a, b):
    if a is None or b is None:
        return a is b
    if key.endswith("_date"):
        return as_date(a) is not None and as_date(a) == as_date(b)
    if key in NUMBERS:
        try:
            return float(a) == float(b)
        except (TypeError, ValueError):
            return False
    squash = lambda v: re.sub(r"\s+", "", str(v)).casefold()
    return squash(a) == squash(b)


# Patram's own way of saying that it could not read something.
UNREADABLE = re.compile(r"\s*(<(heavy_blur|illegible_complete)>\s*</\2>|<IDK>)\s*", re.I)


def blank(v):
    return v is None or (isinstance(v, str) and (not v.strip() or bool(UNREADABLE.fullmatch(v))))


def pair_rows(want, got, keys):
    """Lines up printed rows with read rows in order, so one missed row does not make every later row wrong."""
    like = lambda a, b: 0.01 + sum(not blank(a.get(k)) and same_value(k, a[k], b.get(k)) for k in keys + ["no"])
    best = [[(0, None)] * (len(got) + 1) for _ in range(len(want) + 1)]
    for i in range(len(want), -1, -1):
        for j in range(len(got), -1, -1):
            options = []
            if i < len(want) and j < len(got):
                options.append((like(want[i], got[j]) + best[i + 1][j + 1][0], "both"))
            if i < len(want):
                options.append((best[i + 1][j][0], "missed"))
            if j < len(got):
                options.append((best[i][j + 1][0], "added"))
            if options:
                best[i][j] = max(options, key=lambda o: o[0])
    i = j = 0
    while i < len(want) or j < len(got):
        step = best[i][j][1]
        yield (i if step != "added" else None), (j if step != "missed" else None)
        i, j = i + (step != "added"), j + (step != "missed")


def by_paper(facts):
    """Sorts what the workflow read into the three papers. Works for a run and for cases/engine-input.json."""
    heads = [h for h in (facts.get("each") or {}).get("items") or [] if isinstance(h, dict)]
    med = facts.get("med") or {}
    rows = [r for r in med.get("rows") or [] if isinstance(r, dict)]
    out = {}
    for paper, kind, label in (("old_rx", "prescription", "prescription"), ("summary", "discharge", "home"), ("bill", "bill", "bill")):
        mine = [h for h in heads if kind in str(h.get("kind") or "").lower()]
        # A paper can be cut into two parts, so take the first part that has the value.
        value = lambda key: next((h[key] for h in mine if not blank(h.get(key))), None)
        out[paper] = {key: value("date" if key in ("rx_date", "bill_date") else key) for key in FIELDS[paper][0]} if mine else {}
        on_it = [r for r in rows if label in str(r.get("paper") or "").lower()]
        out[paper][{"old_rx": "rx", "summary": "meds", "bill": "lines"}[paper]] = on_it
    out["summary"]["stopped"] = [r for r in rows if "stopped" in str(r.get("paper") or "").lower()] + list(med.get("stopped") or [])
    return out


def reading(runs, engine):
    """Share of printed values read correctly, for packs that finished."""
    papers = {p: [0, 0] for p in FIELDS}
    wrong, added = [], []

    def look(file, paper, where, key, printed, read):
        read = None if blank(read) else read
        if printed is None:
            if read is not None:
                added.append({"file": file, "paper": paper, "where": where, "read": read})
            return
        ok = same_value(key, printed, read)
        papers[paper][0] += ok
        papers[paper][1] += 1
        if not ok:
            wrong.append({"file": file, "paper": paper, "where": where, "printed": printed, "read": read})

    for i, run in runs.items():
        printed, seen = by_paper(engine[i]), by_paper(run.get("facts") or {})
        for paper, (fields, tables) in FIELDS.items():
            want, got = printed[paper], seen[paper]
            for key in fields:
                look(run["file"], paper, key, key, want.get(key), got.get(key))
            for table, name in tables.items():
                a, b = want.get(table) or [], [r for r in got.get(table) or [] if isinstance(r, dict)]
                for w, g in pair_rows(a, b, COLUMNS[table]):
                    where = f"{name} {w + 1}" if w is not None else f"extra {name} {g + 1}"
                    for key in COLUMNS[table]:
                        look(run["file"], paper, f"{where} {key}", key, a[w].get(key) if w is not None else None, b[g].get(key) if g is not None else None)
    return {"packs": len(runs), "papers": papers, "wrong": wrong, "added": added}


# --- output ---

def yes_no(v):
    return "" if v is None else "yes" if v else "no"


def write_files(s, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    head = ["ID", "Expected", "Actual", "Must flag", "Flagged", "Correct", "Right reason"]
    table = [[r["id"], r["expected"], r["actual"] or f"Not finished ({r['why']})", r["must_flag"] or "", ", ".join(r["flagged"]),
              yes_no(r["correct"]), yes_no(r["right_reason"])] for r in s["rows"]]
    with open(f"{out}.csv", "w", newline="") as f:
        csv.writer(f).writerows([head, *table])
    with open(f"{out}-misreads.csv", "w", newline="") as f:
        csv.writer(f).writerows([["File", "Paper", "Where", "Printed", "Read"],
                                 *[[w["file"], w["paper"], w["where"], w["printed"], w["read"]] for w in s["reading"]["wrong"]],
                                 *[[a["file"], a["paper"], a["where"], "(nothing readable is printed here)", a["read"]] for a in s["reading"]["added"]]])
    line = lambda cells: "| " + " | ".join(map(str, cells)) + " |"
    text = [f"# Results: {out.name}", "", "```", report(s), "```", "", line(head), line(["---"] * len(head)), *map(line, table)]
    Path(f"{out}.md").write_text("\n".join(text) + "\n")


def report(s):
    out = []
    for m in s["measures"]:
        value = "not run" if m["value"] is None else f"{m['value']} of {m['of']}"
        if m["target"] is not None:
            value += f" (target {m['target']} or {'more' if m['more_is_better'] else 'fewer'}{'' if m['met'] is None else ', met' if m['met'] else ', NOT met' if m['more_is_better'] or m['value'] > m['target'] else ', NOT met because some packs did not finish'})"
        out.append(f"{m['label']}: {value}" + (f". One plain prompt: {m['baseline']} of {m['of']}" if m["baseline"] is not None else ""))
    out.append("Not finished: " + (", ".join(f"{n['id']} ({n['why']})" for n in s["not_finished"]) or "none"))
    if s["baseline_not_finished"]:
        out.append("Plain prompt gave no usable answer: " + ", ".join(s["baseline_not_finished"]))
    if s["changed"]:
        out.append("Different in the second run: " + ", ".join(f"{c['id']} ({c['first'] or 'not finished'}, then {c['second'] or 'not finished'})" for c in s["changed"]))
    r = s["reading"]
    for paper, (right, total) in r["papers"].items():
        out.append(f"Read correctly, {paper}: {right} of {total}" + (f" ({100 * right / total:.1f}%)" if total else ""))
    out.append(f"Wrong values: {len(r['wrong'])}. Values read where nothing readable is printed: {len(r['added'])}. Packs counted: {r['packs']}")
    return "\n".join(out)


def load(path):
    return json.loads(Path(path).read_text())


def load_baseline(path):
    """{case id: {outcome, reason}}, from the Playground's batch download of workflow/baseline.json."""
    data = load(path)
    if isinstance(data, dict):
        return data
    out = {}
    for run in data:
        answer = next((e["answer"] for e in reversed((run.get("log") or {}).get("entries") or []) if e.get("answer")), "")
        word = re.search(r"\b(pass|review|stop)\b", answer, re.I)
        out[Path(run["file"]).stem.upper()] = {"outcome": word[1].capitalize() if word else None, "reason": answer.strip()}
    return out


def score_files(raw, compare=None, baseline=None):
    runs, every = load(raw), load(ROOT / "cases/cases.json")
    # Score the whole set the files belong to, so a pack that is missing is seen.
    sets = {c["set"] for c in every if c["id"] in {Path(r["file"]).stem.upper() for r in runs}}
    if len(sets) != 1:
        raise SystemExit(f"{raw} should hold packs from one set, and it has {sorted(sets) or 'none we know'}.")
    cases = [c for c in every if c["set"] in sets]
    return score(runs, cases, load(ROOT / "cases/engine-input.json"), compare and load(compare), baseline and load_baseline(baseline))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raw")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--compare")
    ap.add_argument("--baseline")
    a = ap.parse_args(argv)
    s = score_files(a.raw, a.compare, a.baseline)
    write_files(s, a.out)
    print(report(s))


if __name__ == "__main__":
    main()
