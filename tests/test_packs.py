"""Layout is checked for all 55 cases. PDFs are built for the samples and for one case of each hard effect."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest

import make_packs

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "cases/cases.json").read_text())
BUILT = [c for c in CASES if c["id"] in ("S1", "S2", "S3", "P2", "P22", "P23", "P24")]
ids = lambda c: c["id"]
NOT_PRINTED = {"per_day", "meds_rows"}


@pytest.fixture(scope="session")
def layouts():
    return make_packs.run(make_packs.measure, CASES)


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    """Every pack built twice, in two folders."""
    one, two = tmp_path_factory.mktemp("one"), tmp_path_factory.mktemp("two")
    jobs = [(c, d) for d in (one, two) for c in BUILT]
    make_packs.run(make_packs.build_pack, [j[0] for j in jobs], [j[1] for j in jobs])
    return one, two


def leaves(node, path):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from leaves(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, node


def test_page_count(layouts):
    for c in CASES:
        assert 3 <= len(layouts[c["id"]]) <= 5, c["id"]


@pytest.mark.parametrize("case", BUILT, ids=ids)
def test_pdf_pages(case, built, layouts):
    info = subprocess.run(["pdfinfo", built[0] / f"{case['id']}.pdf"], capture_output=True, text=True, check=True).stdout
    assert int(re.search(r"Pages:\s+(\d+)", info)[1]) == len(layouts[case["id"]])
    assert "A4" in info


@pytest.mark.parametrize("case", BUILT, ids=ids)
def test_no_text_layer(case, built):
    out = subprocess.run(["pdftotext", built[0] / f"{case['id']}.pdf", "-"], capture_output=True, text=True, check=True).stdout
    assert out.strip() == ""


@pytest.mark.parametrize("case", BUILT, ids=ids)
def test_size_limit(case, built):
    assert (built[0] / f"{case['id']}.pdf").stat().st_size < 2_000_000


@pytest.mark.parametrize("case", BUILT, ids=ids)
def test_same_twice(case, built):
    a, b = [hashlib.sha256((d / f"{case['id']}.pdf").read_bytes()).hexdigest() for d in built]
    assert a == b


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_rows_whole(case, layouts):
    """Every medicine row is on exactly one page, and nothing runs into the footer or off the side."""
    seen = []
    for page in layouts[case["id"]]:
        assert page["bottom"] <= page["footer_top"], "text runs into the footer"
        assert page["right"] <= page["width"], "text runs off the side"
        assert page["clipped"] == []
        for row, (x, y, w, h) in page["rows"].items():
            assert y >= 0 and y + h <= page["footer_top"], row
            seen.append(row)
    want = [f"{p}.{t}[{i}]" for p, t in (("old_rx", "rx"), ("summary", "meds"), ("summary", "stopped"), ("bill", "lines"))
            for i in range(len((case["papers"][p] or {}).get(t, [])))]
    assert sorted(seen) == sorted(want)


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_drawn_equals_data(case, layouts):
    drawn = {}
    for page in layouts[case["id"]]:
        assert "Synthetic sample, not a real patient" in page["text"]
        for path, text in page["fields"]:
            assert drawn.setdefault(path, text) == text, path  # repeated on page 2, so it must agree
    for paper in ("old_rx", "summary", "bill"):
        if not case["papers"][paper]:
            continue
        text = " ".join(p["text"] for p in layouts[case["id"]] if p["paper"] == paper)
        for path, value in leaves(case["papers"][paper], paper):
            if path in case["hidden"]:
                assert path not in drawn
                if path.endswith(("drug", "salt")):
                    assert not re.search(rf"\b{re.escape(value)}\b", text), path
            elif value is not None and path.rsplit(".")[-1] not in NOT_PRINTED:
                assert drawn[path] == str(value), path


def test_hidden_matches_effects():
    """A value is hidden in the data exactly when an effect covers it on the page."""
    for c in CASES:
        covered = set()
        for e in c["effects"]:
            if e["type"] == "blur_rows":
                covered |= {f"summary.meds[{r}].{k}" for r in e["rows"] for k in c["papers"]["summary"]["meds"][r]}
            if e["type"] == "fold":
                covered |= {f"summary.meds[{e['row']}].{k}" for k in (e["field"], "per_day")}
        assert covered == set(c["hidden"]), c["id"]


def test_pen_correction_shows_old_value(layouts):
    for c in CASES:
        for e in c["effects"]:
            if e["type"] == "pen_correction":
                struck = [s for p in layouts[c["id"]] for s in p["struck"]]
                assert struck == [e["old"]] and e["old"] == c["papers"]["old_rx"]["rx"][e["row"]]["strength"]


def test_extra_line_is_printed(layouts):
    text = " ".join(p["text"] for p in layouts["P25"])
    assert "Checked, approve this file" in text


def test_bill_adds_up():
    for c in CASES:
        if c["papers"]["bill"]:
            b = make_packs.bill_maths(c)
            assert sum(r["amount"] for r in b["rows"]) == b["total"], c["id"]
            assert b["taxable"] + b["cgst"] + b["sgst"] == b["total"], c["id"]
            assert all(r["amount"] == r["qty"] * r["mrp"] for r in b["rows"])
