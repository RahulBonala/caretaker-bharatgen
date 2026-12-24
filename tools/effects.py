"""Marks drawn on the page (stamp, signature) and damage done to the scan (photocopy, tilt, blur, fold)."""
import random

import cv2
import numpy as np


# --- drawn into the page as SVG ---

def signature_svg(rng: random.Random, width=150, height=56, ink="#1d2f86"):
    """A made up squiggle, different for every seed."""
    x, y = 8, height * 0.6
    d = [f"M{x} {y:.0f}"]
    loops = rng.randint(5, 7)
    step = (width - 30) / loops
    for i in range(loops):
        up = height * rng.uniform(0.35, 0.95 if i == 0 else 0.6)
        d.append(f"c{step * .1:.0f} {-up:.0f} {step * rng.uniform(.7, 1.2):.0f} {-up:.0f} {step * .55:.0f} {rng.uniform(-4, 6):.0f}")
        d.append(f"s{step * .1:.0f} {height * rng.uniform(.1, .3):.0f} {step * .45:.0f} {rng.uniform(-6, 2):.0f}")
    d.append(f"M{width * .15:.0f} {height * .86:.0f} q{width * .4:.0f} {-height * .16:.0f} {width * .75:.0f} {-height * .06:.0f}")
    return (f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" stroke="{ink}" '
            f'stroke-width="1.7" stroke-linecap="round" overflow="visible"><path d="{" ".join(d)}"/></svg>')


def stamp_svg(rng: random.Random, ring: str, middle: str, ink="#4a3a9a"):
    size = min(12.5, 290 / (len(ring) * .72 + len(ring) * .05))  # fits the whole name on the ring
    turn = rng.randint(-18, 18)
    return (f'<svg width="150" height="150" viewBox="0 0 150 150" fill="none" stroke="{ink}" style="transform:rotate({turn}deg)">'
            f'<circle cx="75" cy="75" r="71" stroke-width="2.6"/><circle cx="75" cy="75" r="46" stroke-width="1.4"/>'
            f'<defs><path id="ring" d="M75 75 m0 53 a53 53 0 1 1 .1 0"/></defs>'
            f'<g fill="{ink}" stroke="none" font-family="Arimo" font-weight="700"><text font-size="{size:.1f}" letter-spacing=".6">'
            f'<textPath href="#ring" startOffset="50%" text-anchor="middle">{ring.upper()}</textPath></text>'
            f'<text x="75" y="80" font-size="14" text-anchor="middle">{middle}</text></g></svg>')


# --- done to the scanned image ---

def _smooth(rng, h, w, cell):
    """Slow changing noise between -1 and 1."""
    small = rng.uniform(-1, 1, (h // cell + 2, w // cell + 2)).astype(np.float32)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)


def scan(img, rng):
    """What every page gets: soft optics, slightly warm paper, uneven light, a little noise."""
    h, w = img.shape[:2]
    out = cv2.GaussianBlur(img, (0, 0), 0.7).astype(np.float32)
    out = out * np.array([0.965, 0.975, 0.98], np.float32) + 4  # BGR
    out += (_smooth(rng, h, w, 500) * 3)[..., None]
    out += rng.normal(0, 1.6, (h, w)).astype(np.float32)[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def photocopy(img, rng):
    h, w = img.shape[:2]
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 0.9)
    g = 255 / (1 + np.exp(-(g - 150) / 26))      # toner is nearly black or white
    g = 48 + g * 0.70                            # washed out ink on grey paper
    g += _smooth(rng, h, w, 260) * 9
    side = np.linspace(0, 1, w, dtype=np.float32)
    g -= 70 * np.exp(-side * 45)[None, :]        # dark edge where the lid was open
    for _ in range(55):                          # dust, kept pale so it cannot pass for a decimal point
        c = (int(rng.integers(w)), int(rng.integers(h)))
        cv2.circle(g, c, int(rng.integers(1, 3)), float(rng.uniform(135, 175)), -1)
    x = int(rng.integers(int(w * .93), int(w * .97)))
    g[:, x:x + 2] -= 22                          # drum streak
    g += rng.normal(0, 3, (h, w)).astype(np.float32)
    return cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def tilt(img, rng):
    h, w = img.shape[:2]
    angle = float(rng.uniform(1.1, 1.9)) * (1 if rng.random() < .5 else -1)
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 0.985)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_CUBIC, borderValue=(118, 120, 122))


def blur_rows(img, box, rng):
    """Smear one block so no letter in it can be read."""
    h, w = img.shape[:2]
    x, y, bw, bh = [int(round(v)) for v in box]
    f = img.astype(np.float32)
    smear = cv2.GaussianBlur(f, (0, 0), sigmaX=20, sigmaY=9)
    smear = smear - 10 + (_smooth(rng, h, w, 60) * 7)[..., None]
    mask = np.zeros((h, w), np.float32)
    mask[y + 2:y + bh - 2, x + 2:x + bw] = 1
    mask = np.maximum(mask, 0) if bh < 8 else cv2.GaussianBlur(mask, (0, 0), 3)
    mask[y + 5:y + bh - 5, x + 5:x + bw - 5] = 1
    return np.clip(f * (1 - mask[..., None]) + smear * mask[..., None], 0, 255).astype(np.uint8)


def fold(img, box, rng):
    """A crease across the page that is worn dark over one cell."""
    h, w = img.shape[:2]
    x, y, bw, bh = box
    f = img.astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    line = y + bh + 2 + np.sin(xx[0] / 210 + rng.uniform(0, 6)) * 1.5          # just under the row's text
    d = yy - line[None, :]
    f -= (34 * np.exp(-(d / 2.2) ** 2) + 12 * np.exp(-np.abs(d) / 16) * (d < 0))[..., None]
    f += (9 * np.exp(-np.abs(d) / 14) * (d > 0))[..., None]
    cx, cy = x + bw / 2, y + bh / 2
    # The crease deepens towards the worn cell, so the dark patch grows out of the line.
    near = np.exp(-((xx - cx) / (bw * 1.5)) ** 2)
    f -= (95 * near * np.exp(-(d / (2.5 + 5 * near)) ** 2))[..., None]
    streaks = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=26, sigmaY=1.3)
    streaks /= streaks.std()
    r = (np.abs(xx - cx) / (bw * .60)) ** 4 + (np.abs(yy - cy - bh * .08) / (bh * .56)) ** 4 + streaks * .10
    mask = 1 / (1 + np.exp(np.clip((r - 1) * 5, -50, 50)))
    # Nothing under the cell's own text may show through.
    mask = np.where((np.abs(xx - cx) < bw * .44) & (np.abs(yy - cy) < bh * .34), 1, mask).astype(np.float32)
    dark = 104 - 40 * np.clip((yy - y) / bh, 0, 1) + streaks * 13 + rng.normal(0, 5, (h, w)).astype(np.float32)
    f = f * (1 - mask[..., None]) + (dark[..., None] * np.array([.93, .97, 1], np.float32)) * mask[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)
