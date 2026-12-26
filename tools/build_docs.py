"""Builds everything the judges see from one file, results/summary.json.

    python tools/build_docs.py

If results/raw/final-1.json is there it is scored first, with final-2.json and baseline.json when they are there too,
and results/summary.json is written again. Until then the results say TO FILL. The video link is the one thing
to type by hand: "video" in results/summary.json.
"""
import datetime
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import markdown
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup
from PIL import Image, ImageDraw

import lock
import score

ROOT = Path(__file__).resolve().parent.parent
RAW, SUMMARY, DOCS, SUB = ROOT / "results/raw", ROOT / "results/summary.json", ROOT / "docs", ROOT / "submission"
FILL = "TO FILL"
NAME = "caretaker_bharatgen"
RED, AMBER = "#b91c1c", "#b45309"
PAPER_NAMES = {"old_rx": "Old prescription", "summary": "Discharge summary", "bill": "Pharmacy bill"}
GROUP = {"outcome": 25, "named_check": 25, "stop_passed": 7, "clean_flagged": 15, "repeat": 40}

CHECKS = [
    (1, "All three papers are in the pack", "Review"), (2, "All papers are for the same patient", "Stop"),
    (3, "The dates make sense", "Review"), (4, "Every medicine name and timing could be read", "Review"),
    (5, "Every old medicine was continued or stopped", "Review"), (6, "No stopped medicine came back", "Stop"),
    (7, "No salt is on the new list twice", "Review"), (8, "No dose changed without a remark", "Review"),
    (9, "Nothing clashes with a written allergy", "Stop"), (10, "Every new medicine is on the bill", "Review"),
    (11, "Every billed medicine is on the new list", "Review"), (12, "Enough tablets were bought", "Review"),
]


# --- results ---

def summarise(s):
    """The part of a score that the pages need."""
    r = s["reading"]
    failed = {x["id"] for x in s["rows"] if x["actual"] and (not x["correct"] or x["right_reason"] is False)}
    wrong = sorted(r["wrong"], key=lambda w: w["file"].removesuffix(".pdf") not in failed)  # first the misreads that did harm
    return {
        "measures": {m["key"]: {k: m[k] for k in ("value", "of", "target", "met", "baseline")} for m in s["measures"]},
        "not_finished": s["not_finished"], "changed": s["changed"], "baseline_not_finished": s["baseline_not_finished"],
        "wrong_outcomes": [{k: x[k] for k in ("id", "planted", "expected", "actual")} for x in s["rows"] if x["actual"] and not x["correct"]],
        "wrong_reasons": [{k: x[k] for k in ("id", "planted", "must_flag", "flagged")} for x in s["rows"] if x["correct"] and x["right_reason"] is False],
        "reading": {"packs": r["packs"], "papers": r["papers"], "wrong_total": len(r["wrong"]), "added_total": len(r["added"]),
                    "added_files": list(dict.fromkeys(a["file"].removesuffix(".pdf") for a in r["added"])), "wrong": wrong[:3]},
    }


def refresh_summary():
    old = json.loads(SUMMARY.read_text()) if SUMMARY.exists() else {}
    new = {"video": old.get("video"), "locked": None, "results": None}
    if (ROOT / "LOCK.md").exists():
        date, commit, _ = lock.parse((ROOT / "LOCK.md").read_text())
        new["locked"] = {"date": date, "commit": commit}
    if (RAW / "final-1.json").exists():
        extra = {k: RAW / f for k, f in (("compare", "final-2.json"), ("baseline", "baseline.json")) if (RAW / f).exists()}
        s = score.score_files(RAW / "final-1.json", **extra)
        if len(s["rows"]) != 40:
            raise SystemExit("results/raw/final-1.json is not the final set.")
        score.write_files(s, ROOT / "results/final-1")
        new["results"] = summarise(s)
    SUMMARY.parent.mkdir(exist_ok=True)
    SUMMARY.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
    return new


def failure_lines(r):
    if not r:
        return [f"Packs that ended wrong, and why: {FILL}", f"Values that were misread, with the file: {FILL}"]
    wrong, reasons, read = r["wrong_outcomes"], r["wrong_reasons"], r["reading"]
    out = [f"{x['id']}. {x['planted'] or 'A clean pack'}. Expected {x['expected']}, got {x['actual']}." for x in wrong[:3]]
    out += [f"{x['id']}. {x['planted']}. Right outcome, but check {x['must_flag']} did not flag it." for x in reasons[:2]]
    out += [f"{w['file']}, {PAPER_NAMES[w['paper']].lower()}, {w['where'].replace('_', ' ')}: printed {w['printed']}, read as {'nothing' if w['read'] is None else w['read']}." for w in read["wrong"]]
    if r["not_finished"]:
        out.append("Did not finish, and not counted as correct: " + ", ".join(x["id"] for x in r["not_finished"]) + ".")
    if read["added_total"]:
        out.append(f"Patram filled in {read['added_total']} values where the paper prints nothing. Packs: {', '.join(read['added_files'][:6])}.")
    out.append(f"In all, wrong outcomes: {len(wrong)}. Misread values: {read['wrong_total']}. The full list is in the results folder.")
    return out


def local_time(utc):
    """24/12/2026 13:14 UTC as 24 December 2026, 6:44 PM IST."""
    t = datetime.datetime.strptime(utc, "%d/%m/%Y %H:%M UTC") + datetime.timedelta(hours=5, minutes=30)
    return f"{t.day} {t:%B %Y}, {t.hour % 12 or 12}:{t:%M %p} IST"


def view(summary):
    """The words and numbers the templates print."""
    r = summary["results"]
    rows = []
    for key, label, target, more in score.MEASURES:
        m = r["measures"][key] if r else {"value": None, "baseline": None, "met": None}
        of = GROUP[key]
        met = {None: "", True: "Met", False: "Missed"}[m["met"]]
        if met == "Missed" and not more and m["value"] <= target:
            met = "Incomplete"  # the count is low only because some packs never finished
        rows.append({"key": key, "label": label, "target": f"0 of {of}" if target == 0 else f"{target} or {'more' if more else 'fewer'} of {of}",
                     "result": FILL if m["value"] is None else f"{m['value']} of {of}", "met": met,
                     "baseline": f"{m['baseline']} of {of}" if m["baseline"] is not None else {"named_check": "It names no check", "repeat": "Not run"}.get(key, FILL)})
    if r:  # a run we never made leaves no empty row behind
        rows = [x for x in rows if x["key"] != "repeat" or x["result"] != FILL]
    plain = not r or r["measures"]["outcome"]["baseline"] is not None
    reading = []
    for paper, name in PAPER_NAMES.items():
        right, total = r["reading"]["papers"][paper] if r else (0, 0)
        reading.append({"paper": name, "share": f"{100 * right / total:.1f}% ({right} of {total})" if total else FILL})
    return {"rows": rows, "m": {x["key"]: x for x in rows}, "reading": reading, "failures": failure_lines(r), "checks": CHECKS, "plain": plain,
            "repeated": not r or r["measures"]["repeat"]["value"] is not None, "video": summary["video"],
            "locked": f"on {local_time(summary['locked']['date'])}, before the runs we count" if summary["locked"] else None}


# --- pictures of real sample pages ---

def picture(name, pdf, page, crop, rings, colour):
    """Cuts one part out of a sample page and rings the planted mistake. Sizes are in 1/100 inch."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "200", "-f", str(page), "-l", str(page), "-singlefile", "-png", ROOT / f"packs/sample/{pdf}.pdf", f"{tmp}/p"], check=True)
        img = Image.open(f"{tmp}/p.png").convert("RGB")
    ink = Image.new("L", (img.width * 2, img.height * 2))
    pen = ImageDraw.Draw(ink)
    for box in rings:
        pen.ellipse([v * 4 for v in box], outline=255, width=15)
    img.paste(Image.new("RGB", img.size, colour), mask=ink.resize(img.size, Image.LANCZOS))
    img.crop([v * 2 for v in crop]).save(DOCS / f"img/{name}.jpg", quality=82)


def pictures():
    picture("s3-summary-page-1", "S3", 2, (24, 24, 803, 407), [(38, 256, 262, 308)], RED)
    picture("s3-summary-page-2", "S3", 3, (24, 24, 803, 330), [(78, 128, 376, 190)], RED)
    picture("s2-prescription", "S2", 1, (24, 24, 803, 430), [(54, 204, 524, 264)], AMBER)
    picture("s2-summary", "S2", 2, (24, 460, 803, 750), [], AMBER)
    # Closer cuts for the slides, all the same shape.
    picture("s3-allergy-close", "S3", 2, (28, 160, 448, 376), [(38, 256, 262, 308)], RED)
    picture("s3-augmentin-close", "S3", 3, (28, 64, 448, 280), [(78, 128, 376, 190)], RED)
    picture("s2-thyronorm-close", "S2", 1, (56, 134, 476, 350), [(62, 210, 404, 258)], AMBER)
    picture("s2-summary-close", "S2", 2, (40, 462, 460, 678), [], AMBER)


# --- downloads for the demo page ---

def downloads():
    sizes = {}
    shutil.copy(ROOT / "workflow/going-home-check.json", DOCS / "downloads/going-home-check.json")
    shutil.copy(ROOT / "cases/EXPECTED.md", DOCS / "downloads/EXPECTED.md")
    for s in ("sample", "practice", "final"):
        path = DOCS / f"downloads/{s}-packs.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
            for pdf in sorted((ROOT / f"packs/{s}").glob("*.pdf")):
                z.writestr(zipfile.ZipInfo(f"{s}-packs/{pdf.name}", (2026, 1, 1, 0, 0, 0)), pdf.read_bytes())  # fixed date, so a zip changes only when a pack does
        sizes[s] = f"{path.stat().st_size / 1e6:.0f} MB"
    return sizes


# --- the live test on the demo page ---

def demo_data():
    """Writes the 40 final packs for the page: their papers as pictures, and what Patram read in the counted run."""
    runs = {r["file"].removesuffix(".pdf"): r for r in json.loads((RAW / "final-1.json").read_text())}
    folder = DOCS / "img/packs"
    folder.mkdir(exist_ok=True)
    out = []
    for c in json.loads((ROOT / "cases/cases.json").read_text()):
        if c["set"] != "final":
            continue
        pdf = ROOT / f"packs/final/{c['id']}.pdf"
        done = sorted(folder.glob(f"{c['id']}-*.webp"))
        if not done or done[0].stat().st_mtime < pdf.stat().st_mtime:
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run(["pdftoppm", "-r", "121", "-png", pdf, f"{tmp}/p"], check=True)
                for n, page in enumerate(sorted(Path(tmp).glob("*.png")), 1):
                    Image.open(page).convert("RGB").save(folder / f"{c['id']}-{n}.webp", quality=72, method=6)
            done = sorted(folder.glob(f"{c['id']}-*.webp"))
        run = runs[c["id"]]
        out.append({"id": c["id"], "title": c["title"], "planted": c["planted"], "expected": c["expected"]["outcome"], "workflow": score.outcome_of(run)[0], "pages": len(done), "facts": run["facts"]})
    (DOCS / "demo-data.js").write_text("// Written by tools/build_docs.py from results/raw/final-1.json.\nwindow.GHC_PACKS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")


# --- pages ---

def render(name, **more):
    env = Environment(loader=FileSystemLoader(SUB / "templates"), undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True,
                      autoescape=lambda n: bool(n) and n.endswith(".html"))
    env.filters["fill"] = lambda v: Markup('<span class="fill">TO FILL</span>') if v == FILL else v
    env.filters["chip"] = lambda v: Markup(f'<b class="chip {v.lower()}">{v}</b>')
    return env.get_template(name).render(**more)


def print_pdf(page, html, out, **options):
    # Saved beside the templates for a moment, so its links to docs/ work.
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=SUB, delete=False) as f:
        f.write(html)
    try:
        page.goto(Path(f.name).as_uri())
        page.evaluate("document.fonts.ready.then(() => 1)")
        page.pdf(path=out, print_background=True, **options)
    finally:
        Path(f.name).unlink()


def write_pdfs(v, folder):
    from playwright.sync_api import sync_playwright
    body = markdown.markdown(render("write-up.md", **v), extensions=["tables"]).replace(FILL, '<span class="fill">TO FILL</span>')
    with sync_playwright() as p:
        page = p.chromium.launch().new_page()
        print_pdf(page, render("write-up.html", body=Markup(body)), folder / f"{NAME}_write_up.pdf", format="A4", margin={"top": "13mm", "bottom": "12mm", "left": "16mm", "right": "16mm"})


THEME = {"dk1": "1A1A1A", "lt1": "FFFFFF", "dk2": "14532D", "lt2": "EDF5EF", "accent1": "14532D", "accent2": "B45309", "accent3": "B91C1C",
         "accent4": "15803D", "accent5": "A7D3B4", "accent6": "595959", "hlink": "14532D", "folHlink": "14532D"}


def write_deck():
    """The slides as PowerPoint, with our colours in the theme, and the same slides as PDF."""
    out = SUB / f"{NAME}_presentation.pptx"
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.pptx"
        subprocess.run(["node", ROOT / "tools/make_deck.js", raw], check=True, stdout=subprocess.DEVNULL)
        colours = '<a:clrScheme name="Caretaker BharatGen">' + "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in THEME.items()) + "</a:clrScheme>"
        with zipfile.ZipFile(raw) as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
            for item in (i for i in old.infolist() if not i.is_dir()):
                data = old.read(item)
                if re.fullmatch(r"ppt/theme/theme\d+[.]xml", item.filename):
                    data = re.sub(r"<a:clrScheme.*?</a:clrScheme>", colours, data.decode(), flags=re.S).encode()
                new.writestr(item, data)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", SUB, out], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    summary = refresh_summary()
    v = view(summary)
    pictures()
    if summary["results"]:
        demo_data()
    pages = {ROOT / "README.md": render("README.md", **v), SUB / "write-up.md": render("write-up.md", **v),
             SUB / "video-script.md": render("video-script.md", **v), DOCS / "index.html": render("index.html", sizes=downloads(), **v)}
    for path, text in pages.items():
        path.write_text(text)
    write_pdfs(v, SUB)
    write_deck()
    left = [str(path.relative_to(ROOT)) for path, text in pages.items() if FILL in text]
    print("Built. " + ("Still TO FILL in: " + ", ".join(left) if left else "Nothing is left to fill."))


if __name__ == "__main__":
    main()
