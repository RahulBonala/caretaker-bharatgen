"""Turns cases into the data the Playground's Check block would see if every page were read perfectly."""
import json
from pathlib import Path

from oracle import visible_papers

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"
KINDS = {"old_rx": "Old prescription", "summary": "Discharge summary", "bill": "Pharmacy bill", "other": "Other paper"}


def to_engine(case):
    papers = visible_papers(case)
    items = []
    for name in case["order"]:
        # Only the kind of an "other" paper is read.
        item = {"kind": KINDS[name], **({} if name == "other" else papers[name])}
        if name == "summary":
            item["meds_rows"] = len(item["meds"])
        items.append(item)
    return {"sp": {"documents": len(items)}, "fe": {"items": items}}


def render(cases):
    return json.dumps({c["id"]: to_engine(c) for c in cases}, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    cases = json.loads((CASES_DIR / "cases.json").read_text())
    (CASES_DIR / "engine-input.json").write_text(render(cases))
