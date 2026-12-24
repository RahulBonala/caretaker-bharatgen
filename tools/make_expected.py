"""Writes cases/EXPECTED.md from cases/cases.json."""
import json
from pathlib import Path

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"


def render(cases):
    out = ["# Expected outcomes", "", "Made from `cases.json` by `python tools/make_expected.py`. Check numbers are in `docs/SPEC.md`.", "",
           "| ID | Set | What is planted | Expected | Must flag |", "| --- | --- | --- | --- | --- |"]
    for c in cases:
        e = c["expected"]
        planted = c["planted"] or f"Nothing. {c['title']}"
        out.append(f"| {c['id']} | {c['set']} | {planted} | {e['outcome']} | {e['must_flag'] or ''} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    cases = json.loads((CASES_DIR / "cases.json").read_text())
    (CASES_DIR / "EXPECTED.md").write_text(render(cases))
