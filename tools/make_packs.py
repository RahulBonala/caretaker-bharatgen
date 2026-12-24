"""Draws each case in cases/cases.json as a scanned looking PDF.

    python tools/make_packs.py --set sample [--only S1]

Writes packs/<set>/<ID>.pdf and packs/<set>/contact-sheet.jpg.
"""
import argparse
import base64
import hashlib
import json
import random
import re
from concurrent.futures import ProcessPoolExecutor
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup
from PIL import Image, ImageDraw, ImageFont

import effects

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "tools/templates"
WIDTH, HEIGHT, SCALE = 827, 1170, 2      # A4 at 100 dpi, drawn at twice that
MAX_BYTES = 1_900_000
WORKERS = 4

CAPSULES = {"Omez", "Mox"}
BEFORE_FOOD = {"Thyronorm", "Pan", "Omez", "Amaryl", "Glycomet GP"}
# Invented price of one strip in rupees, used only to make the bills add up.
PRICE = {
    "Telma": "112.50", "Telma H": "148.00", "Telmikind": "46.00", "Amlong": "52.50", "Stamlo": "61.00", "Concor": "94.00",
    "Met XL": "78.50", "Glycomet": "44.00", "Glycomet GP": "96.00", "Amaryl": "188.00", "Galvus": "214.50", "Thyronorm": "176.00",
    "Ecosprin": "8.50", "Clopilet": "87.00", "Acitrom": "165.00", "Atorva": "72.00", "Rosuvas": "138.00", "Pan": "118.00",
    "Omez": "59.00", "Augmentin": "204.00", "Mox": "106.50", "Azithral": "121.00", "Taxim O": "109.00", "Bactrim DS": "24.00",
    "Ciplox": "42.50", "Dolo": "30.00", "Voveran": "68.00", "Montair LC": "192.00", "Shelcal": "102.00", "Zincovit": "105.00",
    "Lasix": "14.50", "Aldactone": "49.00", "Wysolone": "18.50",
}
HOSPITALS = {
    "a": {"name": "Vennela Tara Hospital", "tag": "Multispeciality care", "place": "14 Sample Road, Hyderabad 500000"},
    "b": {"name": "Neeli Megham Hospital and Research Centre", "tag": "A unit of Neeli Megham Health Trust", "place": "7 Example Street, Warangal 506000"},
    "c": {"name": "Pasupu Thota Medical Centre", "tag": "General medicine, surgery, cardiology", "place": "22 Test Avenue, Vijayawada 520000"},
    "te": {"name": "Vana Jallu Hospital", "tag": "", "place": "3 Sample Colony, Karimnagar 505000",
           "name_te": "వాన జల్లు ఆసుపత్రి", "place_te": "3 శాంపిల్ కాలనీ, కరీంనగర్ 505000"},
}
TEMPLATE_OF = {"old_rx": "old_rx.html", "summary": "summary.html", "bill": "bill.html", "other": "lab_report.html"}


def seed(case, *more):
    return int.from_bytes(hashlib.sha256("/".join([case["id"], *map(str, more)]).encode()).digest()[:8], "big")


@lru_cache
def stylesheet():
    css = []
    for f in sorted((TEMPLATES / "fonts").glob("*.woff2")):
        family, script, weight = re.fullmatch(r"(.+)-(latin|telugu)-(\d+)-normal", f.stem).groups()
        name = family.replace("-", " ").title() + (" Script" if script == "telugu" else "")
        css.append(f"@font-face{{font-family:'{name}';font-weight:{weight};src:url(data:font/woff2;base64,{base64.b64encode(f.read_bytes()).decode()})}}")
    return Markup("\n".join(css) + (TEMPLATES / "base.css").read_text())


@lru_cache
def templates():
    return Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def bill_maths(case):
    rng = random.Random(seed(case, "bill"))
    strengths = {}
    for paper, table in (("old_rx", "rx"), ("summary", "meds")):
        for r in (case["papers"][paper] or {}).get(table, []):
            strengths[r["drug"]] = r["strength"]
    strengths.setdefault("Telma H", "40 mg/12.5 mg")
    rows = []
    for line in case["papers"]["bill"]["lines"]:
        mrp = Decimal(PRICE[line["drug"]])
        rows.append({**line, "strength": strengths.get(line["drug"]) or "", "mrp": mrp, "amount": mrp * line["qty"],
                     "batch": f"{rng.choice('ABDGKMT')}{rng.choice('BCEHNRX')}{rng.randint(1000, 9899)}",
                     "expiry": f"{rng.randint(1, 12):02d}/{rng.randint(28, 29)}"})
    total = sum(r["amount"] for r in rows)
    # Prices include 5 percent GST.
    half = (total * 5 / 210).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return {"rows": rows, "total": total, "cgst": half, "sgst": half, "taxable": total - 2 * half}


def lab_rows(case):
    rng = random.Random(seed(case, "lab"))
    return [("Haemoglobin", f"{rng.uniform(10.8, 13.6):.1f}", "g/dL", "12.0 - 16.0"), ("Total WBC count", f"{rng.randint(62, 104) * 100}", "/cumm", "4000 - 11000"),
            ("Platelet count", f"{rng.uniform(1.8, 3.6):.1f}", "lakh/cumm", "1.5 - 4.5"), ("Random blood sugar", f"{rng.randint(148, 236)}", "mg/dL", "70 - 140"),
            ("Serum creatinine", f"{rng.uniform(.7, 1.2):.1f}", "mg/dL", "0.6 - 1.2"), ("Sodium", f"{rng.randint(134, 142)}", "mmol/L", "135 - 145"),
            ("Potassium", f"{rng.uniform(3.6, 4.8):.1f}", "mmol/L", "3.5 - 5.1")]


def html_pages(case):
    """[(paper, page html)] in the pack's order."""
    hidden = set(case["hidden"])
    fx = {}
    for e in case["effects"]:
        if e["type"] in ("stamp", "signature", "extra_line", "pen_correction"):
            fx[e["type"], e["paper"]] = e
    scramble_rng = random.Random(seed(case, "scramble"))

    def scramble(like):
        """Random letters under a smudge, so the hidden value is not even in the picture."""
        return re.sub(r"[A-Za-z0-9]", lambda m: scramble_rng.choice("aceonrsuvxz"), str(like))

    def field(path, value):
        if value is None:
            return ""
        if path in hidden:
            return Markup('<span data-smudged>{}</span>').format(scramble(value))
        return Markup('<span data-f="{}">{}</span>').format(path, value)

    def in_row(row_path, text):
        """Extra words in a row, such as Tab. or After food, are smudged with the row."""
        return Markup('<span data-smudged>{}</span>').format(scramble(text)) if f"{row_path}.drug" in hidden else text

    def jitter(key, size=1.0):
        r = random.Random(seed(case, "ink", key))
        return Markup(f"transform:rotate({r.uniform(-1.1, 1.1) * size:.2f}deg) translate({r.uniform(-3, 5) * size:.1f}px,{r.uniform(-2, 2) * size:.1f}px)")

    def sign(key, **size):
        return Markup(effects.signature_svg(random.Random(seed(case, "sign", key)), **size))

    def stamp(ring, middle):
        return Markup(effects.stamp_svg(random.Random(seed(case, "stamp")), ring, middle))

    number = 1000 + seed(case, "number") % 9000
    base = dict(css=stylesheet(), case=case, extra=case["print"], hospital=HOSPITALS[case["style"]["letterhead"]], letterhead=case["style"]["letterhead"],
                f=field, in_row=in_row, jitter=jitter, sign=sign, stamp=stamp, fx=fx, number=number,
                form=lambda d: "Cap." if d in CAPSULES else "Tab.", food=lambda d: "Before food" if d in BEFORE_FOOD else "After food")
    pages = []
    for paper in case["order"]:
        template = templates().get_template(TEMPLATE_OF[paper])
        if paper == "bill":
            pages.append((paper, template.render(**base, bill=bill_maths(case))))
        elif paper == "other":
            pages.append((paper, template.render(**base, results=lab_rows(case))))
        elif paper == "summary":
            split = case["print"]["split_at"]
            meds = list(enumerate(case["papers"]["summary"]["meds"]))
            parts = [meds[:split], meds[split:]] if split else [meds]
            for i, part in enumerate(parts):
                pages.append((paper, template.render(**base, meds=part, page=i + 1, pages=len(parts))))
        else:
            pages.append((paper, template.render(**base)))
    return pages


MEASURE_JS = """() => {
  const box = e => { const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height] };
  const all = s => [...document.querySelectorAll(s)];
  const flow = all('.body *').filter(e => !e.closest('svg') && !e.closest('.overlay'));
  return {
    text: document.body.textContent.replace(/\\s+/g, ' '),
    fields: all('[data-f]').map(e => [e.dataset.f, e.textContent]),
    rows: Object.fromEntries(all('[data-row]').map(e => [e.dataset.row, box(e)])),
    cells: Object.fromEntries(all('[data-cell]').map(e => [e.dataset.cell, box(e)])),
    struck: all('[data-struck]').map(e => e.textContent),
    clipped: flow.filter(e => !e.matches('.struck') && e.scrollWidth > e.clientWidth + 1 && e.clientWidth && getComputedStyle(e).display != 'inline').map(e => e.className + ': ' + e.textContent.trim().slice(0, 40)),
    bottom: Math.max(...flow.map(e => e.getBoundingClientRect().bottom)),
    right: Math.max(...flow.map(e => e.getBoundingClientRect().right)),
    footer_top: document.querySelector('footer').getBoundingClientRect().top,
    width: innerWidth,
  }
}"""

_page = None


def browser_page():
    """One browser for each worker process."""
    global _page
    if _page is None:
        from playwright.sync_api import sync_playwright
        browser = sync_playwright().start().chromium.launch()
        _page = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=SCALE).new_page()
    return _page


def load(html):
    page = browser_page()
    page.set_content(html)
    page.evaluate("document.fonts.ready.then(() => 1)")
    return page


def measure(case, _=None):
    out = []
    for paper, html in html_pages(case):
        out.append({"paper": paper, **load(html).evaluate(MEASURE_JS)})
    return out


def draw_pages(case):
    images = []
    for n, (paper, html) in enumerate(html_pages(case)):
        page = load(html)
        m = page.evaluate(MEASURE_JS)
        img = cv2.imdecode(np.frombuffer(page.screenshot(), np.uint8), cv2.IMREAD_COLOR)[:2339]
        rng = np.random.default_rng(seed(case, "scan", n))
        kinds = {}
        for e in case["effects"]:
            if e["paper"] in ("all", paper):
                kinds[e["type"]] = e
        img = effects.scan(img, rng)
        if "blur_rows" in kinds:
            boxes = [m["cells"][f"summary.meds[{r}].{side}"] for r in kinds["blur_rows"]["rows"] for side in ("medicine", "status")
                     if f"summary.meds[{r}]" in m["rows"]]
            if boxes:
                x, y = min(b[0] for b in boxes), min(b[1] for b in boxes)
                right, bottom = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
                img = effects.blur_rows(img, [v * SCALE for v in (x, y, right - x, bottom - y)], rng)
        if "fold" in kinds:
            cell = m["cells"].get(f"summary.meds[{kinds['fold']['row']}].{kinds['fold']['field']}")
            if cell:
                img = effects.fold(img, [v * SCALE for v in cell], rng)
        if "photocopy" in kinds:
            img = effects.photocopy(img, rng)
        if "tilt" in kinds:
            img = effects.tilt(img, rng)
        images.append(img)
    return images


def write_pdf(jpegs, path):
    """One JPEG on each A4 page. Written by hand so there is no date in it and the same case gives the same file."""
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(jpegs), b" ".join(b"%d 0 R" % (3 + 3 * i) for i in range(len(jpegs))))]
    draw = b"q 595.28 0 0 841.89 0 0 cm /Im0 Do Q"
    for i, (data, w, h) in enumerate(jpegs):
        n = 3 + 3 * i
        objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << /XObject << /Im0 %d 0 R >> >> /Contents %d 0 R >>" % (n + 1, n + 2))
        objects.append(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % (w, h, len(data)) + data + b"\nendstream")
        objects.append(b"<< /Length %d >>\nstream\n" % len(draw) + draw + b"\nendstream")
    out, offsets = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % n + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, start)
    Path(path).write_bytes(out)


def build_pack(case, folder):
    """Writes <ID>.pdf and returns small pictures of its pages for the contact sheet."""
    images = draw_pages(case)
    for quality in (80, 72, 64, 56, 48):
        jpegs = [(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes(), img.shape[1], img.shape[0]) for img in images]
        if sum(len(j[0]) for j in jpegs) <= MAX_BYTES:
            break
    else:
        raise RuntimeError(f"{case['id']} is over the size limit")
    write_pdf(jpegs, Path(folder) / f"{case['id']}.pdf")
    return [cv2.resize(img, (330, 467), interpolation=cv2.INTER_AREA) for img in images]


def run(work, cases, extra=None):
    """Runs `work` on every case in parallel. Returns {case id: result}."""
    with ProcessPoolExecutor(WORKERS) as pool:
        return dict(zip([c["id"] for c in cases], pool.map(work, cases, extra or [None] * len(cases))))


def contact_sheet(thumbs, path):
    font = ImageFont.load_default(18)
    cols, w, h = 5, 345, 505
    tiles = [(f"{i} page {n + 1}", t) for i, pages in thumbs.items() for n, t in enumerate(pages)]
    sheet = Image.new("RGB", (cols * w + 15, -(-len(tiles) // cols) * h + 15), "white")
    pen = ImageDraw.Draw(sheet)
    for k, (label, t) in enumerate(tiles):
        x, y = 15 + k % cols * w, 10 + k // cols * h
        pen.text((x, y), label, fill="black", font=font)
        sheet.paste(Image.fromarray(cv2.cvtColor(t, cv2.COLOR_BGR2RGB)), (x, y + 26))
    sheet.save(path, quality=80)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", required=True, choices=["sample", "practice", "final"])
    ap.add_argument("--only", help="one case ID; the contact sheet is left as it is")
    ap.add_argument("--out", type=Path, default=ROOT / "packs")
    args = ap.parse_args()
    cases = [c for c in json.loads((ROOT / "cases/cases.json").read_text()) if c["set"] == args.set and args.only in (None, c["id"])]
    if not cases:
        ap.error(f"no case {args.only} in the {args.set} set")
    folder = args.out / args.set
    folder.mkdir(parents=True, exist_ok=True)
    thumbs = run(build_pack, cases, [folder] * len(cases))
    if not args.only:
        contact_sheet(thumbs, folder / "contact-sheet.jpg")
    print(f"{len(cases)} packs in {folder}")


if __name__ == "__main__":
    main()
