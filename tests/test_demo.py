"""The live test on the demo page gives the same answers as the workflow in the Playground."""
import json
import re
import subprocess

import pytest

import build_docs as docs

NODE = r"""
const G = require(process.argv[1] + '/docs/checks.js'), fs = require('fs');
const load = (p) => JSON.parse(fs.readFileSync(process.argv[1] + '/' + p));
const say = (x) => x.map((r) => r.id + (r.kind === 'fail' ? '!' : '')).sort();
const real = {}, exact = {}, mistakes = [];
for (const r of load('results/raw/final-1.json')) {
  const id = r.file.replace('.pdf', ''), c = G.check(r.facts);
  real[id] = { page: say(c.found), outcome: c.outcome, workflow: r.decision.rules.filter((x) => x.status !== 'pass' && x.id !== 'route').map((x) => x.id + (x.status === 'fail' ? '!' : '')).sort(), said: r.decision.outcome.status };
  if (!id.startsWith('C')) continue;
  for (const m of G.MISTAKES) { const f = structuredClone(r.facts), done = m.apply(f), x = G.check(f); mistakes.push([id, m.id, done, x.outcome === m.out, x.checks[m.check - 1].out !== 'OK']); }
}
for (const [id, f] of Object.entries(load('cases/engine-input.json'))) { const c = G.check(f); exact[id] = { outcome: c.outcome, hit: c.checks.filter((x) => x.why).map((x) => x.n) }; }
console.log(JSON.stringify({ real, exact, mistakes }));
"""
STATUS = {"approve": "Pass", "refer": "Review", "reject": "Stop"}
CASES = json.loads((docs.ROOT / "cases/cases.json").read_text())


@pytest.fixture(scope="module")
def answers():
    return json.loads(subprocess.run(["node", "-e", NODE, str(docs.ROOT)], capture_output=True, text=True, check=True).stdout)


def test_same_rules_as_the_workflow_on_every_real_reading(answers):
    assert len(answers["real"]) == 40
    for case, x in answers["real"].items():
        assert (x["page"], x["outcome"]) == (x["workflow"], STATUS[x["said"]]), case


def test_expected_outcome_from_the_exact_values(answers):
    for c in CASES:
        x, flag = answers["exact"][c["id"]], c["expected"]["must_flag"]
        assert x["outcome"] == c["expected"]["outcome"], c["id"]
        assert not flag or int(re.match(r"\d+", flag)[0]) in x["hit"], c["id"]


def test_every_one_tap_mistake_is_caught_on_every_clean_pack(answers):
    assert len(answers["mistakes"]) == 15 * 6 and all(all(m[2:]) for m in answers["mistakes"])


PAPERS = {
    "Old prescription": ({"Name": "Asha Rao", "Age": "60", "Sex": "F", "Date": "01/12/2026"}, [("Telma", "40 mg", "1-0-0", "30")]),
    "Discharge summary": ({"Name": "Asha Rao", "Age": "60", "Sex": "F", "Admitted": "10/12/2026", "Discharged": "14/12/2026", "Allergies": "None known"}, [("Telma", "Telmisartan", "40 mg", "1-0-0", "30", "Continue"), ("Pan", "Pantoprazole", "40 mg", "1-0-0", "10", "New")]),
    "Pharmacy bill": ({"Name": "Asha Rao", "Date": "14/12/2026"}, [("Telma", "40 mg", "2", "15"), ("Pan", "40 mg", "1", "10")]),
}


def own_papers(page):
    """Someone adds a photo and a PDF, types what they say, and gets a live decision. Nothing is sent."""
    sent = []
    page.on("request", lambda r: sent.append(r.url) if not r.url.startswith(("blob:", "file:", "data:")) else None)
    page.set_input_files("#own", [docs.DOCS / "img/s2-summary.jpg", docs.ROOT / "packs/sample/S2.pdf"])
    assert page.input_value("#pack") == "own" and page.inner_text("#outcome") == "Ready" and page.is_visible("#own-help") and not page.is_visible("#mist")
    page.wait_for_function("document.querySelector('#sheet img').naturalWidth > 0")
    page.click("text=Paper 2")
    assert page.is_visible("#pdf") and page.get_attribute("#sheet", "href").startswith("blob:")
    for title, (top, rows) in PAPERS.items():
        for label, value in top.items():
            page.fill(f'[aria-label="{title}, {label}"]', value)
        for i, row in enumerate(rows, 1):
            if i > 1:
                page.click(f'[aria-label="Add a medicine to the {title.lower()}"]')
            for box, value in zip(page.query_selector_all(f'[aria-label^="{title}, medicine {i}, "]'), row, strict=True):
                box.fill(value)
        assert page.inner_text("#outcome") == ("Pass" if title == "Pharmacy bill" else "Review" if title == "Discharge summary" else page.inner_text("#outcome"))
    page.fill('[aria-label="Discharge summary, Allergies"]', "Penicillin")
    page.fill('[aria-label="Discharge summary, medicine 2, Salt"]', "Amoxicillin")
    assert page.inner_text("#outcome") == "Stop" and "clashes" in page.inner_text("#why")
    page.click("#undo")
    assert page.inner_text("#outcome") == "Ready"
    page.set_input_files("#own", [docs.ROOT / "README.md"])
    assert "photos or PDF" in page.inner_text("#own-note")
    page.select_option("#pack", "P10")
    assert page.inner_text("#outcome") == "Stop" and page.inner_text("#read-h") == "What Patram read" and page.is_visible("#mist") and not sent


def test_the_page_itself():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (1280, 390):
            page, errors = browser.new_page(viewport={"width": width, "height": 900}), []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto((docs.DOCS / "index.html").as_uri())
            assert page.inner_text("#outcome") == "Stop" and page.evaluate("document.documentElement.scrollWidth") <= width
            for c in (c for c in CASES if c["set"] == "final"):
                page.select_option("#pack", c["id"])
                assert page.inner_text("#outcome") == c["expected"]["outcome"], c["id"]
                assert page.inner_text("#source").endswith(f"{c['expected']['outcome']}."), c["id"]
            page.select_option("#pack", "C1")
            assert "9:00 AM" in page.inner_text("#plan")
            for button, outcome in (("Drop a medicine from the new list", "Review"), ("Swap in another patient's bill", "Stop")):
                page.click(f"text={button}")
                assert page.inner_text("#outcome") == outcome and "No reminder calls yet" in page.inner_text("#plan")
                page.click("#undo")
                assert page.inner_text("#outcome") == "Pass"
            page.fill('[aria-label="Discharge summary, Allergies"]', "Aspirin")
            page.fill('[aria-label="Discharge summary, medicine 1, Salt"]', "Aspirin")
            assert page.inner_text("#outcome") == "Stop"
            page.wait_for_function("document.querySelector('#sheet img').naturalWidth > 0")
            own_papers(page)
            assert page.evaluate("document.documentElement.scrollWidth") <= width and errors == []
        browser.close()
