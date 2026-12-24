"""Works out the right answer for a case from its data. The 12 checks are in docs/SPEC.md."""
import copy
import re
from datetime import datetime
from difflib import SequenceMatcher

TITLES = {"mr", "mrs", "ms", "smt", "sri", "shri", "dr", "kum", "master", "baby"}
CLASHES = [
    (("penicillin",), ("cillin",)),
    (("sulfa", "sulpha"), ("sulfa", "sulpha")),
    (("nsaid", "aspirin"), ("aspirin", "ibuprofen", "diclofenac", "aceclofenac", "naproxen")),
]


def visible_papers(case):
    """The case's papers with every hidden value set to None."""
    papers = copy.deepcopy(case["papers"])
    for path in case.get("hidden", []):
        *parents, last = [int(p) if p.isdigit() else p for p in re.findall(r"\w+", path)]
        node = papers
        for p in parents:
            node = node[p]
        if last not in node:
            raise KeyError(path)
        node[last] = None
    return papers


def _low(v):
    return (v or "").strip().lower()


def same(a, b):
    return any(_low(a[k]) and _low(a[k]) == _low(b[k]) for k in ("drug", "salt"))


def _in(row, rows):
    return any(same(row, r) for r in rows)


def _name(v):
    words = re.findall(r"[^\W\d_]+", v.lower())
    return " ".join(sorted(w for w in words if len(w) > 1 and w not in TITLES))


def names_match(a, b):
    return SequenceMatcher(None, _name(a), _name(b)).ratio() >= 0.85


def _days(start, end):
    return (datetime.strptime(end, "%d/%m/%Y") - datetime.strptime(start, "%d/%m/%Y")).days


def _has(text, *words):
    return any(w in _low(text) for w in words)


def check_case(case):
    papers = visible_papers(case)
    old, summary, bill = papers["old_rx"], papers["summary"], papers["bill"]
    failed = {}

    def fail(no, outcome="Review"):
        if failed.get(no) != "Stop":
            failed[no] = outcome

    def compare(no, a, b, ok, outcome="Review"):
        """Something that could not be read is a Review, never a Pass."""
        if a is None or b is None:
            fail(no)
        elif not ok(a, b):
            fail(no, outcome)

    if not (old and summary and bill):
        fail("1")
    rx = old["rx"] if old else []
    meds = summary["meds"] if summary else []
    stopped = summary["stopped"] if summary else []
    lines = bill["lines"] if bill else []

    if summary:
        for paper in filter(None, (old, bill)):
            compare("2", paper["patient_name"], summary["patient_name"], names_match, "Stop")
        if old:
            compare("2", old["age"], summary["age"], lambda a, b: abs(a - b) <= 2, "Stop")
            compare("2", old["sex"], summary["sex"], lambda a, b: a[0].upper() == b[0].upper(), "Stop")
            compare("3", old["rx_date"], summary["admission_date"], lambda a, b: _days(a, b) >= 0)
        if bill:
            compare("3", summary["discharge_date"], bill["bill_date"], lambda a, b: 0 <= _days(a, b) <= 3)

    unread = [r for r in rx + meds + stopped + lines if not r["drug"]] + [m for m in meds if not m["timing"]] + [b for b in lines if not (b["qty"] and b["pack"])]
    if unread or (summary and len(meds) != summary["meds_rows"]):
        fail("4")

    if summary and any(r["drug"] and not _in(r, meds + stopped) for r in rx):
        fail("5")
    if any(_in(s, meds + lines) for s in stopped):
        fail("6", "Stop")

    salts = [x.strip().lower() for m in meds if m["salt"] for x in m["salt"].split("+")]
    if len(salts) != len(set(salts)):
        fail("7")

    for r in rx:
        now = next((m for m in meds if same(r, m)), None)
        if not now or _has(now["status"], "chang", "increas", "decreas", "reduc"):
            continue
        strength = r["strength"] and now["strength"] and _low(r["strength"]) != _low(now["strength"])
        timing = r["timing"] and now["timing"] and _low(r["timing"]) != _low(now["timing"])
        if strength or timing:
            fail("8")

    allergies = summary["allergies"] if summary else None
    for words, salts_hit in CLASHES:
        if _has(allergies, *words) and any(_has(m["salt"], *salts_hit) for m in meds):
            fail("9", "Stop")
    if summary and not allergies:
        fail("9")  # the summary says nothing about allergies
    if allergies and not _has(allergies, "none", "nil", "no known", "not known", "nkda") and any(m["drug"] and not m["salt"] for m in meds):
        fail("9")  # nothing to compare the allergy with

    if bill:
        if any(m["drug"] and not _has(m["status"], "continue") and not _in(m, lines) for m in meds):
            fail("10")
        if summary and any(b["drug"] and not _in(b, meds) for b in lines):
            fail("11")
        for m in meds:
            bought = sum(b["qty"] * b["pack"] for b in lines if same(m, b))
            if bought and m["timing"] != "SOS" and m["per_day"] and m["days"] and bought < m["per_day"] * m["days"]:
                fail("12")

    outcome = "Stop" if "Stop" in failed.values() else "Review" if failed else "Pass"
    return {"outcome": outcome, "checks": sorted(failed, key=int)}
