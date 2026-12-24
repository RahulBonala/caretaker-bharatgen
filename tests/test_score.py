"""A small made up run, with every number worked out by hand."""
import copy
import csv
import json
from pathlib import Path

import pytest

import score

ROOT = Path(__file__).resolve().parent.parent
ENGINE = json.loads((ROOT / "cases/engine-input.json").read_text())
ALL = {c["id"]: c for c in json.loads((ROOT / "cases/cases.json").read_text())}
STATUS = {"Pass": "approve", "Review": "refer", "Stop": "reject"}


def run(case_id, outcome, flagged=(), status="done", facts=None):
    """One entry of the Playground's batch download."""
    rules = [{"id": i, "label": "", "status": "pass", "detail": ""} for i in ("1", "2a", "2b", "5", "6", "9", "11")]
    for r in rules:
        r["status"] = dict(flagged).get(r["id"], "pass")
    facts = copy.deepcopy(ENGINE[case_id]) if facts is None else facts
    return {"run": 1, "file": f"{case_id}.pdf", "status": status, "error": None,
            "decision": {"outcome": {"status": STATUS.get(outcome), "title": "", "summary": ""}, "rules": rules}, "facts": facts, "skipped": [], "log": {}}


def cases(*ids):
    return [ALL[i] for i in ids]


# P4 expects Stop on 6, P10 Stop on 9, P16 Stop on 2, P1 Review on 5, C1 and C2 Pass.
IDS = ("P4", "P10", "P16", "P1", "C1", "C2")
FIRST = [
    run("P4", "Stop", {"6": "fail", "11": "flag"}.items(), status="needs_review"),   # correct Stop
    run("P10", "Pass"),                                                              # missed Stop
    run("P16", "Stop", {"2b": "fail"}.items()),                                      # correct, and 2b counts as check 2
    run("P1", "Review", {"11": "flag"}.items()),                                     # correct for the wrong reason
    run("C1", "Review", {"5": "flag"}.items()),                                      # false alarm
    run("C2", "Pass"),
]


def values(measures):
    return {m["key"]: (m["value"], m["of"]) for m in measures}


def test_five_measures():
    second = copy.deepcopy(FIRST)
    second[1] = run("P10", "Stop", {"9": "fail"}.items())
    s = score.score(FIRST, cases(*IDS), ENGINE, compare=second)
    assert values(s["measures"]) == {
        "outcome": (3, 4),       # P4, P16, P1
        "named_check": (2, 4),   # P4, P16
        "stop_passed": (1, 3),   # P10
        "clean_flagged": (1, 2), # C1
        "repeat": (5, 6),        # all but P10
    }


def test_rows_say_right_reason():
    rows = {r["id"]: r for r in score.score(FIRST, cases(*IDS), ENGINE)["rows"]}
    assert (rows["P1"]["correct"], rows["P1"]["right_reason"]) == (True, False)
    assert (rows["P4"]["correct"], rows["P4"]["right_reason"], rows["P4"]["flagged"]) == (True, True, ["6", "11"])
    assert (rows["P10"]["correct"], rows["P10"]["right_reason"]) == (False, False)
    assert rows["C1"]["right_reason"] is None


@pytest.mark.parametrize("status", ["halted", "failed", "stopped"])
def test_not_finished_is_never_correct(status):
    runs = [run("P4", "Stop", {"6": "fail"}.items(), status=status), run("C1", "Pass", status=status)]
    s = score.score(runs, cases("P4", "P10", "C1"), ENGINE)
    assert [(n["id"], n["why"]) for n in s["not_finished"]] == [("P4", status), ("P10", "not in the file"), ("C1", status)]
    assert values(s["measures"])["outcome"] == (0, 2) and values(s["measures"])["named_check"] == (0, 2)
    assert not any(r["correct"] for r in s["rows"])
    # Nothing passed by mistake, but only because nothing finished, so the target is not met.
    assert values(s["measures"])["stop_passed"] == (0, 2)
    assert not any(m["met"] for m in s["measures"] if m["met"] is not None)
    assert s["reading"]["packs"] == 0


def test_done_without_an_outcome_is_not_finished():
    r = run("P4", None)
    assert score.score([r], cases("P4"), ENGINE)["not_finished"][0]["why"] == "no outcome"
    r["decision"] = None
    assert score.score([r], cases("P4"), ENGINE)["not_finished"][0]["why"] == "no outcome"


def test_repeat_needs_both_runs_finished():
    second = [run("P4", "Stop", status="failed")]
    s = score.score([run("P4", "Stop", {"6": "fail"}.items())], cases("P4"), ENGINE, compare=second)
    assert values(s["measures"])["repeat"] == (0, 1)


def test_strange_files_are_refused():
    with pytest.raises(SystemExit, match="twice"):
        score.score([FIRST[0], FIRST[0]], cases("P4"), ENGINE)
    with pytest.raises(SystemExit, match="X9"):
        score.score([{**FIRST[0], "file": "X9.pdf"}], cases("P4"), ENGINE)


def test_perfect_reading():
    s = score.score([run("P23", "Review")], cases("P23"), ENGINE)
    assert s["reading"]["wrong"] == [] and s["reading"]["added"] == []
    # Old prescription: 4 fields and 3 rows of 4. Bill: 2 fields and 3 rows of 3.
    # Summary: 6 fields and 4 rows of 6, less the folded timing.
    assert s["reading"]["papers"] == {"old_rx": [16, 16], "summary": [29, 29], "bill": [11, 11]}


def test_reading_ignores_case_spaces_and_date_style():
    f = copy.deepcopy(ENGINE["P23"])
    rx, _, bill = f["each"]["items"]
    rx["patient_name"] = "PURUSHOTHAM  ACHARI KOLLURI"
    f["med"]["rows"][0]["strength"] = "5MG"
    rx["age"] = "68"
    rx["date"] = "2026-11-18"
    bill["date"] = "6 Dec 2026"
    assert score.score([run("P23", "Review", facts=f)], cases("P23"), ENGINE)["reading"]["wrong"] == []


def test_wrong_values_are_listed():
    f = copy.deepcopy(ENGINE["P23"])
    rows = f["med"]["rows"]                      # 3 on the prescription, 4 on the new list, 3 on the bill
    rows[1]["drug"] = "Atorvo"
    f["each"]["items"][2]["date"] = "12/06/2026" # day and month swapped is a wrong date
    del rows[3]                                  # a missed row: 6 values lost, later rows still line up
    rows[3]["timing"] = "0-0-1"                  # a guess at what the fold hides
    s = score.score([run("P23", "Review", facts=f)], cases("P23"), ENGINE)["reading"]
    assert s["papers"] == {"old_rx": [15, 16], "summary": [23, 29], "bill": [10, 11]}
    assert {(w["file"], w["where"], w["printed"], w["read"]) for w in s["wrong"] if w["paper"] != "summary"} == {
        ("P23.pdf", "row 2 drug", "Atorva", "Atorvo"), ("P23.pdf", "bill_date", "06/12/2026", "12/06/2026")}
    assert {w["where"] for w in s["wrong"] if w["paper"] == "summary"} == {f"new list row 1 {k}" for k in ("drug", "salt", "strength", "timing", "days", "status")}
    assert [(a["where"], a["read"]) for a in s["added"]] == [("new list row 2 timing", "0-0-1")]


def test_a_skipped_paper_counts_as_misread():
    f = copy.deepcopy(ENGINE["P23"])
    f["each"]["items"].pop()
    f["med"]["rows"] = [r for r in f["med"]["rows"] if r["paper"] != "bill"]
    s = score.score([run("P23", "Review", facts=f)], cases("P23"), ENGINE)["reading"]
    assert s["papers"]["bill"] == [0, 11]


def test_baseline_column():
    base = {"P4": {"outcome": "Stop", "reason": ""}, "P10": {"outcome": "Pass", "reason": ""}, "P16": {"outcome": "review", "reason": ""},
            "P1": {"outcome": "Review", "reason": ""}, "C1": {"outcome": "Pass", "reason": ""}}
    s = score.score(FIRST, cases(*IDS), ENGINE, baseline=base)
    assert {m["key"]: m["baseline"] for m in s["measures"]} == {
        "outcome": 2, "named_check": None, "stop_passed": 1, "clean_flagged": 0, "repeat": None}
    assert s["baseline_not_finished"] == ["C2"]


def test_baseline_is_read_from_the_playground_file(tmp_path):
    raw = tmp_path / "b.json"
    answers = {"P4": "Stop\nAcitrom was stopped.", "P1": "**Review**: a tablet is missing", "C1": "I cannot tell."}
    raw.write_text(json.dumps([{"file": f"{i}.pdf", "log": {"entries": [{"id": "d1", "answer": ""}, {"id": "a1", "answer": a}]}} for i, a in answers.items()]))
    got = score.load_baseline(raw)
    assert {i: v["outcome"] for i, v in got.items()} == {"P4": "Stop", "P1": "Review", "C1": None}


def test_command_writes_the_files(tmp_path, capsys):
    raw = tmp_path / "s.json"
    raw.write_text(json.dumps([run("S1", "Pass"), run("S2", "Review", {"5": "flag"}.items()), run("S3", "Stop", {"9": "fail"}.items())]))
    score.main([str(raw), "--out", str(tmp_path / "out")])
    assert "2 of 2" in capsys.readouterr().out
    rows = list(csv.DictReader((tmp_path / "out.csv").open()))
    assert [r["ID"] for r in rows] == ["S1", "S2", "S3"] and rows[2]["Right reason"] == "yes"
    assert "| S3 | Stop | Stop | 9 | 9 | yes | yes |" in (tmp_path / "out.md").read_text()
    assert (tmp_path / "out-misreads.csv").exists()


def test_final_targets_match_the_spec():
    spec = (ROOT / "docs/SPEC.md").read_text()
    assert "23 or more of 25" in spec and "22 or more" in spec and "0 of the 7 Stop packs pass" in spec
    assert "2 or fewer of 15" in spec and "38 or more of 40" in spec
    final = [c for c in ALL.values() if c["set"] == "final"]
    good = [run(c["id"], c["expected"]["outcome"], {k: "fail" for k in [c["expected"]["must_flag"]] if k in ("1", "5", "6", "9", "11")}.items()) for c in final]
    m = {x["key"]: x for x in score.score(good, final, ENGINE)["measures"]}
    assert {k: (v["target"], v["of"]) for k, v in m.items()} == {
        "outcome": (23, 25), "named_check": (22, 25), "stop_passed": (0, 7), "clean_flagged": (2, 15), "repeat": (38, 40)}
    assert m["outcome"]["met"] and m["stop_passed"]["met"] and m["clean_flagged"]["met"]
    assert m["repeat"]["met"] is None and not m["named_check"]["met"]


def test_a_value_marked_unreadable_is_not_a_guess():
    f = copy.deepcopy(ENGINE["P23"])
    hidden = next(r for r in f["med"]["rows"] if r["paper"] == "home" and r["timing"] is None)
    hidden["timing"] = "<heavy_blur></heavy_blur>"
    assert score.score([run("P23", "Review", facts=f)], cases("P23"), ENGINE)["reading"]["added"] == []
