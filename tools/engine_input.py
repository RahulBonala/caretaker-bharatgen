"""Turns cases into the data the Playground's Check block would see if every page were read perfectly.

sp is the Split block, each is "Who and when" (the top of every paper), and med is "Every medicine row".
"""
import json
from pathlib import Path

from oracle import visible_papers

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"
SPLIT_KIND = {"old_rx": "Prescription", "summary": "Discharge summary", "bill": "Pharmacy bill", "other": "Lab report"}
KIND = {"old_rx": "prescription", "summary": "discharge summary", "bill": "pharmacy bill", "other": "other"}
# On each paper: what the general "date" field means there, and the table with the medicines that count.
DATE = {"old_rx": "rx_date", "bill": "bill_date"}
TABLE = {"old_rx": ("rx", "prescription"), "summary": ("meds", "home"), "bill": ("lines", "bill")}
HEAD = ["patient_name", "age", "sex", "date", "admission_date", "discharge_date", "allergies"]
ROW = ["drug", "salt", "strength", "timing", "days", "status", "pack", "qty"]


def to_engine(case):
    papers = visible_papers(case)
    parts, heads, rows, stopped = [], [], [], []
    for name in case["order"]:
        two_pages = name == "summary" and case["print"]["split_at"]
        parts.append({"type": SPLIT_KIND[name], "page_count": 2 if two_pages else 1})
        paper = papers[name] if name in TABLE else {}
        head = {"kind": KIND[name], **{k: paper.get(k) for k in HEAD}, "rows": None}
        if name in DATE:
            head["date"] = paper[DATE[name]]
        if name in TABLE:
            table, label = TABLE[name]
            head["rows"] = len(paper[table])
            rows += [{"paper": label, "no": n, **{k: r.get(k) for k in ROW}} for n, r in enumerate(paper[table], 1)]
        if name == "summary":
            stopped = [{"no": n, "drug": r["drug"], "salt": r["salt"]} for n, r in enumerate(paper["stopped"], 1)]
        heads.append(head)
    return {"sp": {"documents": len(parts), "items": parts}, "each": {"count": len(heads), "items": heads}, "med": {"rows": rows, "stopped": stopped}}


def render(cases):
    return json.dumps({c["id"]: to_engine(c) for c in cases}, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    cases = json.loads((CASES_DIR / "cases.json").read_text())
    (CASES_DIR / "engine-input.json").write_text(render(cases))
