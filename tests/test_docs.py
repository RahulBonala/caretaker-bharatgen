"""The judges' pages: complete, within the limits, and safe to fill with one command."""
import json
import re
import subprocess
import zipfile

import pytest

import build_docs as docs
import score

CASES = [c for c in json.loads((docs.ROOT / "cases/cases.json").read_text()) if c["set"] == "final"]
ENGINE = json.loads((docs.ROOT / "cases/engine-input.json").read_text())
TEXTS = ["README.md", "submission/write-up.md", "submission/video-script.md", "docs/index.html"]
STATUS = {"Pass": "approve", "Review": "refer", "Stop": "reject"}


def made_up_results():
    """A bad run with long failure lines, so the pages are tested at their fullest."""
    runs = []
    for c in CASES:
        want = c["expected"]
        facts = json.loads(json.dumps(ENGINE[c["id"]]))
        if c["id"] in ("P2", "P25", "P17"):
            next(h for h in facts["each"]["items"] if h["kind"] == "discharge summary")["patient_name"] = "Somebody Else With A Long Name"
        outcome = "Pass" if c["id"] in ("P2", "P14", "P17", "P25") else want["outcome"]
        flag = want["must_flag"] if c["id"] not in ("P9", "P24") else "3a"
        runs.append({"run": 1, "file": f"{c['id']}.pdf", "status": "failed" if c["id"] == "C4" else "done", "error": None, "facts": facts,
                     "decision": {"outcome": {"status": STATUS[outcome]}, "rules": [{"id": flag, "status": "flag"}] if flag else []}})
    baseline = {c["id"]: {"outcome": "Review", "reason": ""} for c in CASES}
    s = score.score(runs, CASES, ENGINE, compare=runs, baseline=baseline)
    return docs.view({"video": "https://example.com/video", "locked": {"date": "26/12/2026 10:00 UTC", "commit": "a" * 40}, "results": docs.summarise(s)})


def pages(pdf):
    return int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout)[1])


@pytest.fixture(scope="module")
def filled(tmp_path_factory):
    folder = tmp_path_factory.mktemp("filled")
    v = made_up_results()
    docs.write_pdfs(v, folder)
    return v, folder


def test_filled_pages_have_nothing_left(filled):
    v, folder = filled
    for name in ("README.md", "write-up.md", "video-script.md"):
        assert docs.FILL not in docs.render(name, **v), name
    html = docs.render("index.html", sizes={"sample": "", "practice": "", "final": ""}, **v)
    assert docs.FILL not in html
    assert v["m"]["outcome"]["result"] == "21 of 25" and "21 of 25" in html and "Missed" in html
    assert (v["m"]["clean_flagged"]["result"], v["m"]["clean_flagged"]["met"]) == ("0 of 15", "Incomplete")   # C4 did not finish
    text = subprocess.run(["pdftotext", folder / f"{docs.NAME}_write_up.pdf", "-"], capture_output=True, text=True, check=True).stdout
    assert docs.FILL not in text and "21 of 25" in text


def test_slides_show_the_counted_run():
    with zipfile.ZipFile(docs.SUB / f"{docs.NAME}_presentation.pptx") as z:
        text = "".join(re.findall(r"<a:t>([^<]*)</a:t>", z.read("ppt/slides/slide9.xml").decode()))
    m = json.loads(docs.SUMMARY.read_text())["results"]["measures"]
    for key in ("outcome", "named_check", "stop_passed", "clean_flagged"):
        assert f"{m[key]['value']} of {docs.GROUP[key]}" in text, key


def test_page_limits(filled):
    for folder in (docs.SUB, filled[1]):
        assert pages(folder / f"{docs.NAME}_write_up.pdf") <= 2


def test_pages_match_the_summary():
    v = docs.view(json.loads(docs.SUMMARY.read_text()))
    for path, name in (("README.md", "README.md"), ("submission/write-up.md", "write-up.md"), ("submission/video-script.md", "video-script.md")):
        assert (docs.ROOT / path).read_text() == docs.render(name, **v), "run python tools/build_docs.py"


def test_plain_words():
    for path in TEXTS:
        text = (docs.ROOT / path).read_text()
        assert "\u2014" not in text and "\u2013" not in text, path
        assert "made up" in text and "pharmacist has the last word" in text, path


def test_demo_page_needs_nothing_from_outside():
    html = (docs.DOCS / "index.html").read_text()
    assert "gradient" not in html and len(re.findall("<script", html)) == len(re.findall(r'<script src="[a-z-]+[.]js"></script>', html)) == 3
    for script in ("checks.js", "demo-data.js", "demo.js"):
        assert not re.search(r"https?:|fetch\(|XMLHttp|sendBeacon", (docs.DOCS / script).read_text()), script
    used = re.findall(r'src="([^"]+)"|url\(([^)]+)\)|href="(downloads/[^"]+)"', html)
    for link in (next(filter(None, u)) for u in used):
        assert not link.startswith(("http", "//")) and (docs.DOCS / link).exists(), link


def test_downloads_are_the_real_files():
    assert (docs.DOCS / "downloads/going-home-check.json").read_bytes() == (docs.ROOT / "workflow/going-home-check.json").read_bytes()
    assert (docs.DOCS / "downloads/EXPECTED.md").read_bytes() == (docs.ROOT / "cases/EXPECTED.md").read_bytes()


def test_video_is_short_enough():
    rows = re.findall(r"^\| \d:\d\d \| .+? \| (.+) \|$", docs.render("video-script.md", **made_up_results()), re.M)
    assert len(" ".join(rows).split()) <= 160 / 60 * 135      # 2 minutes 40 seconds at 135 words a minute
