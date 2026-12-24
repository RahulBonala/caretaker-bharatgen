"""Writes LOCK.md: the date, the commit and a SHA-256 fingerprint of everything that must not change once scoring starts.

    python tools/lock.py
"""
import hashlib
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXED = ["cases/cases.json", "cases/EXPECTED.md", "workflow/going-home-check.json"]


def locked_files(root=ROOT):
    packs = sorted((root / "packs/final").glob("*.pdf"), key=lambda p: (p.stem[0], int(p.stem[1:])))
    return FIXED + [str(p.relative_to(root)) for p in packs]


def fingerprints(root=ROOT):
    return {f: hashlib.sha256((root / f).read_bytes()).hexdigest() for f in locked_files(root)}


def render(date, commit, prints):
    rows = "\n".join(f"| {name} | `{sha}` |" for name, sha in prints.items())
    return (f"# Lock\n\nThese files were fixed before the first scored run. `pytest tests/test_lock.py` checks that none of them has changed.\n\n"
            f"- Date: {date}\n- Commit: {commit}\n\n| File | SHA-256 |\n| --- | --- |\n{rows}\n")


def parse(text):
    """(date, commit, {file: sha})"""
    return (re.search(r"^- Date: (.+)$", text, re.M)[1], re.search(r"^- Commit: (\w+)$", text, re.M)[1],
            dict(re.findall(r"^\| (\S+) \| `([0-9a-f]{64})` \|$", text, re.M)))


def main(root=ROOT):
    out = root / "LOCK.md"
    if out.exists():
        raise SystemExit("LOCK.md is already there. A new lock means a new test, so delete the old one yourself if you mean it.")
    git = lambda *a: subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, check=True).stdout.strip()
    files = locked_files(root)
    if len(files) != len(FIXED) + 40:
        raise SystemExit(f"packs/final has {len(files) - len(FIXED)} PDFs, not 40.")
    # The commit written in the lock has to hold exactly these files.
    changed = git("status", "--porcelain", "--untracked-files=all", "--", *files)
    if changed:
        raise SystemExit("Commit these files first:\n" + changed)
    out.write_text(render(datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC"), git("rev-parse", "HEAD"), fingerprints(root)))
    print(f"LOCK.md written with {len(files)} files. Commit it before the first scored run.")


if __name__ == "__main__":
    main()
