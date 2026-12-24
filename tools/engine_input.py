"""Turns cases into the data the Playground's Check block would see if every page were read perfectly.

sp is the Split block, e1 the old prescription, e2 the discharge summary, e3 the pharmacy bill.
A paper that is not in the pack has no entry, because its block is skipped.
"""
import json
from pathlib import Path

from oracle import visible_papers

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"
KINDS = {"old_rx": "Old prescription", "summary": "Discharge summary", "bill": "Pharmacy bill", "other": "Other paper"}
BLOCKS = {"old_rx": "e1", "summary": "e2", "bill": "e3"}
NUMBERED = ("rx", "meds", "lines")  # tables whose rows also carry their printed row number


def to_engine(case):
    papers = visible_papers(case)
    data = {"sp": {"documents": len(case["order"]), "items": [{"type": KINDS[name]} for name in case["order"]]}}
    for name, block in BLOCKS.items():
        if papers[name]:
            read = dict(papers[name])
            for table in NUMBERED:
                if table in read:
                    read[table] = [{"no": n, **row} for n, row in enumerate(read[table], 1)]
            data[block] = read
    data["e2"]["meds_rows"] = len(data["e2"]["meds"])
    return data


def render(cases):
    return json.dumps({c["id"]: to_engine(c) for c in cases}, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    cases = json.loads((CASES_DIR / "cases.json").read_text())
    (CASES_DIR / "engine-input.json").write_text(render(cases))
