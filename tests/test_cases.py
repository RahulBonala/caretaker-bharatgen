import copy
import json
import re
from pathlib import Path

import pytest

import engine_input
import make_expected
import oracle

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "cases/cases.json").read_text())
BY_ID = {c["id"]: c for c in CASES}
SPEC = (ROOT / "docs/SPEC.md").read_text()
FINAL = [c for c in CASES if c["set"] == "final"]
ids = lambda c: c["id"]


def spec_rows():
    """ID -> (expected outcome, must flag) from the tables in the spec."""
    rows = {}
    for line in SPEC.splitlines():
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if not re.fullmatch(r"[STCP]\d+", cells[0]):
            continue
        rows[cells[0]] = ("Pass", None) if cells[0][0] == "C" else (cells[2], cells[3] or None)
    return rows


def spec_medicines():
    text = SPEC.split("## Medicines to use")[1].split("##")[0].split("for this test only.")[1]
    out = {}
    for m in re.finditer(r"([A-Z][\w ]*?) \(([^)]+)\) ?([^.]*(?:\.\d[^.]*)*)\.", text):
        brand, salt, rest = m.groups()
        *strengths, pack = [x.strip() for x in rest.split(",") if x.strip()]
        out[brand.strip()] = (salt, strengths, int(pack))
    return out


def test_counts():
    count = lambda s: sum(c["set"] == s for c in CASES)
    assert (count("sample"), count("practice"), count("final")) == (3, 12, 40)
    assert sum(c["id"].startswith("C") for c in FINAL) == 15
    assert sum(c["id"].startswith("P") for c in FINAL) == 25


def test_ids_match_spec():
    ours = {c["id"]: (c["expected"]["outcome"], c["expected"]["must_flag"]) for c in CASES}
    assert len(ours) == len(CASES)
    assert ours == spec_rows()


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_checker_agrees(case):
    assert oracle.check_case(case)["outcome"] == case["expected"]["outcome"]


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_right_reason(case):
    checks = oracle.check_case(case)["checks"]
    if case["expected"]["must_flag"]:
        assert case["planted"]
        assert case["expected"]["must_flag"] in checks
    else:
        assert case["planted"] is None
        assert checks == []


def test_one_stop_reason():
    for c in CASES:
        stops = {"2", "6", "9"} & set(oracle.check_case(c)["checks"])
        assert len(stops) == (c["expected"]["outcome"] == "Stop"), (c["id"], stops)


def test_medicines_known():
    known = spec_medicines()
    assert len(known) == 33 and known["Telma H"] == ("Telmisartan + Hydrochlorothiazide", ["40 mg/12.5 mg"], 15)
    for c in CASES:
        p = c["papers"]
        rows = [(r, "rx") for r in (p["old_rx"] or {}).get("rx", [])]
        rows += [(r, "meds") for r in p["summary"]["meds"]] + [(r, "stopped") for r in p["summary"]["stopped"]]
        rows += [(r, "lines") for r in (p["bill"] or {}).get("lines", [])]
        for r, kind in rows:
            salt, strengths, pack = known[r["drug"]]
            assert r["salt"] in (None, salt), (c["id"], r)
            if kind in ("rx", "meds"):
                assert r["strength"] in (strengths or [None]), (c["id"], r)
                want = None if r["timing"] == "SOS" else sum(map(int, r["timing"].split("-")))
                assert r["per_day"] == want, (c["id"], r)
            if kind == "lines":
                assert r["pack"] == pack, (c["id"], r)


def test_varied():
    assert len({c["papers"]["summary"]["patient_name"] for c in CASES}) >= 45
    lists = [tuple(sorted((m["drug"], str(m["strength"]), m["timing"]) for m in c["papers"]["summary"]["meds"])) for c in FINAL]
    assert len(set(lists)) == len(FINAL)


def test_order_lists_the_papers_present():
    for c in CASES:
        assert sorted(c["order"]) == sorted(k for k, v in c["papers"].items() if v), c["id"]


@pytest.mark.parametrize("path", [
    "old_rx.patient_name", "bill.patient_name", "old_rx.age", "summary.sex", "old_rx.rx_date",
    "bill.bill_date", "summary.meds[0].timing", "summary.meds[1].drug", "old_rx.rx[0].drug"])
def test_unreadable_never_passes(path):
    c = copy.deepcopy(BY_ID["S1"])
    c["hidden"] = [path]
    assert oracle.check_case(c)["outcome"] == "Review"


def test_engine_input_shape():
    e = engine_input.to_engine(BY_ID["P23"])
    home = [r for r in e["med"]["rows"] if r["paper"] == "home"]
    assert e["sp"]["documents"] == len(e["sp"]["items"]) == e["each"]["count"] == len(e["each"]["items"]) == 3
    assert [h["rows"] for h in e["each"]["items"]] == [3, 4, 3]
    assert [r["no"] for r in home] == [1, 2, 3, 4] and [r["timing"] for r in home].count(None) == 1
    assert [r["drug"] for r in engine_input.to_engine(BY_ID["P4"])["med"]["stopped"]] == ["Acitrom"]
    lab = engine_input.to_engine(BY_ID["T10"])
    assert [h["kind"] for h in lab["each"]["items"]] == ["prescription", "discharge summary", "other"]
    assert not [r for r in lab["med"]["rows"] if r["paper"] == "bill"]


def test_generated_files_are_current():
    assert (ROOT / "cases/engine-input.json").read_text() == engine_input.render(CASES)
    assert (ROOT / "cases/EXPECTED.md").read_text() == make_expected.render(CASES)
