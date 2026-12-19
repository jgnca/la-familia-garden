#!/usr/bin/env python3
"""Check the journal before every commit.

    python3 scripts/check.py

Fails (exit 1) on:
- garden.json or changelog.json that doesn't follow the format in README.md
- any image in images/ that carries metadata (EXIF, GPS, XMP, ICC, comments)
- address-like text in tracked files, file names or commit messages:
  street addresses, ZIP codes, GPS coordinates, and any term listed in
  .private-terms.txt (one per line; that file is git-ignored, so the
  street name itself never lands in the public repo)
"""
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
errors = []


def err(msg):
    errors.append(msg)


KINDS = {"plant", "groundcover", "hardscape"}
STATUSES = {"planned", "active", "removed"}
CARE_TYPES = {"water", "feed", "prune", "harvest", "plant", "pest", "other"}
PROBLEM_STATUSES = {"open", "watching", "resolved"}
LOG_TYPES = {"planted", "pruned", "fed", "watered", "treated", "problem", "observed",
             "harvested", "removed", "added", "changed", "system"}
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PLANTED_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


def is_date(s):
    try:
        date.fromisoformat(s)
        return True
    except (TypeError, ValueError):
        return False


def check_months(where, months):
    if not isinstance(months, list) or not months or any(not isinstance(m, int) or not 1 <= m <= 12 for m in months):
        err(f"{where}: months must be a non-empty list of 1-12")


def check_garden(g):
    for key in ("garden", "areas", "yardTasks", "plants"):
        if key not in g:
            err(f"garden.json: missing {key!r}")
    area_ids = set()
    for a in g.get("areas", []):
        if not ID_RE.match(a.get("id", "")):
            err(f"garden.json: bad area id {a.get('id')!r}")
        area_ids.add(a.get("id"))
    for i, t in enumerate(g.get("yardTasks", [])):
        if t.get("type") not in CARE_TYPES:
            err(f"yardTasks[{i}]: bad type {t.get('type')!r}")
        check_months(f"yardTasks[{i}]", t.get("months"))
        if not t.get("task"):
            err(f"yardTasks[{i}]: missing task")
    ids, problem_ids = set(), set()
    for p in g.get("plants", []):
        pid = p.get("id", "")
        w = f"plant {pid!r}"
        if not ID_RE.match(pid):
            err(f"{w}: id must be lowercase-hyphenated")
        if pid in ids:
            err(f"{w}: duplicate id")
        ids.add(pid)
        if not p.get("name"):
            err(f"{w}: missing name")
        if p.get("kind") not in KINDS:
            err(f"{w}: kind must be one of {sorted(KINDS)}")
        if p.get("status") not in STATUSES:
            err(f"{w}: status must be one of {sorted(STATUSES)}")
        if "area" in p and p["area"] not in area_ids:
            err(f"{w}: area {p['area']!r} is not in areas")
        if "planted" in p and not PLANTED_RE.match(str(p["planted"])):
            err(f"{w}: planted must be YYYY, YYYY-MM or YYYY-MM-DD")
        for i, c in enumerate(p.get("care", [])):
            if c.get("type") not in CARE_TYPES:
                err(f"{w} care[{i}]: bad type {c.get('type')!r}")
            check_months(f"{w} care[{i}]", c.get("months"))
            if not c.get("task"):
                err(f"{w} care[{i}]: missing task")
        for pr in p.get("problems", []):
            prid = pr.get("id", "")
            if not ID_RE.match(prid) or prid in problem_ids:
                err(f"{w}: bad or duplicate problem id {prid!r}")
            problem_ids.add(prid)
            if pr.get("status") not in PROBLEM_STATUSES:
                err(f"{w} problem {prid!r}: bad status")
            if not is_date(pr.get("opened")):
                err(f"{w} problem {prid!r}: opened must be YYYY-MM-DD")
            if pr.get("status") == "resolved" and not is_date(pr.get("resolved")):
                err(f"{w} problem {prid!r}: resolved problems need a resolved date")
        for ph in p.get("photos", []):
            if not (ROOT / ph.get("src", "")).is_file():
                err(f"{w}: photo {ph.get('src')!r} not found")
            if not is_date(ph.get("date")) or not ph.get("alt"):
                err(f"{w}: photo {ph.get('src')!r} needs date and alt")
    return ids, problem_ids


def check_log(log, plant_ids, problem_ids):
    if not isinstance(log, list):
        err("changelog.json must be a list")
        return
    for i, e in enumerate(log):
        w = f"changelog[{i}]"
        t = e.get("type")
        if t not in LOG_TYPES:
            err(f"{w}: bad type {t!r}")
        if not is_date(e.get("date")):
            err(f"{w}: date must be YYYY-MM-DD")
        if not e.get("summary"):
            err(f"{w}: missing summary")
        if t == "system":
            if not e.get("files"):
                err(f"{w}: system entries need files")
            continue
        if e.get("plant") not in plant_ids:
            err(f"{w}: plant {e.get('plant')!r} not in garden.json")
        if t not in ("added", "observed") and not e.get("why"):
            err(f"{w}: why is expected for {t!r} entries")
        if "problem" in e and e["problem"] not in problem_ids:
            err(f"{w}: problem {e['problem']!r} not in garden.json")
        fu = e.get("followUp")
        if fu and (not is_date(fu.get("date")) or not fu.get("task")):
            err(f"{w}: followUp needs date and task")
        if "followUpDone" in e and not is_date(e["followUpDone"]):
            err(f"{w}: followUpDone must be a date")
        for ph in e.get("photos", []):
            if not (ROOT / ph).is_file():
                err(f"{w}: photo {ph!r} not found")


ALLOWED_JPEG_INFO = {"jfif", "jfif_version", "jfif_unit", "jfif_density", "dpi", "progressive",
                     "progression", "adobe", "adobe_transform"}
RAW_MARKERS = [b"Exif\x00", b"http://ns.adobe.com/xap", b"ICC_PROFILE", b"<x:xmpmeta", b"Photoshop 3.0"]


def check_images():
    folder = ROOT / "images"
    if not folder.exists():
        return
    for f in sorted(folder.rglob("*")):
        if not f.is_file() or f.name.startswith("."):
            continue
        rel = f.relative_to(ROOT).as_posix()
        if f.suffix.lower() not in (".jpg", ".jpeg"):
            err(f"{rel}: only .jpg photos made by scripts/add_photo.py belong in images/")
            continue
        try:
            with Image.open(f) as im:
                extra = set(im.info) - ALLOWED_JPEG_INFO
                if extra or len(im.getexif()):
                    err(f"{rel}: has metadata ({', '.join(sorted(extra)) or 'EXIF'}); re-add it with scripts/add_photo.py")
        except Exception as ex:  # noqa: BLE001
            err(f"{rel}: can't be read ({ex})")
            continue
        data = f.read_bytes()
        for m in RAW_MARKERS:
            if m in data:
                err(f"{rel}: contains a metadata block ({m!r})")
                break


STREET = (r"street|st|avenue|ave|boulevard|blvd|road|rd|drive|dr|lane|ln|court|ct|place|pl|terrace|ter|"
          r"way|circle|cir|highway|hwy|parkway|pkwy")
PATTERNS = [
    (re.compile(rf"\b\d{{1,6}}\s+(?:[NSEW]\.?\s+)?[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)?\s+(?:{STREET})\b\.?", re.I),
     "street address"),
    (re.compile(r"\b9[0-6]\d{3}(?:-\d{4})?\b"), "California ZIP code"),
    (re.compile(r"\b3[2-9]\.\d{3,}\s*,?\s*-?12[0-4]\.\d{3,}"), "GPS coordinates"),
    (re.compile(r"\b(?:lat|latitude|lng|lon|longitude)\b\s*[:=]", re.I), "GPS coordinates"),
]


def private_terms():
    f = ROOT / ".private-terms.txt"
    if not f.exists():
        return []
    return [t.strip() for t in f.read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")]


def scan_text(label, text, terms):
    for rx, what in PATTERNS:
        m = rx.search(text)
        if m:
            err(f"{label}: looks like a {what}: {m.group(0)!r}")
    low = text.lower()
    for t in terms:
        if t.lower() in low:
            err(f"{label}: contains a private term from .private-terms.txt")


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def check_privacy():
    terms = private_terms()
    files = set(git("ls-files").split("\n")) | set(git("ls-files", "--others", "--exclude-standard").split("\n"))
    files = {f for f in files if f and (ROOT / f).is_file()}
    for f in sorted(files):
        scan_text(f"file name {f}", f, terms)
        if f.startswith("images/") or f == "scripts/check.py":
            continue  # check.py holds the patterns themselves
        try:
            text = (ROOT / f).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        scan_text(f, text, terms)
    for i, msg in enumerate(git("log", "--format=%B%x00").split("\x00")):
        if msg.strip():
            scan_text(f"commit message ({msg.strip().splitlines()[0][:50]!r})", msg, terms)


def main():
    try:
        garden = json.loads((ROOT / "garden.json").read_text(encoding="utf-8"))
        log = json.loads((ROOT / "changelog.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as ex:
        print(f"FAIL: {ex}")
        return 1
    plant_ids, problem_ids = check_garden(garden)
    check_log(log, plant_ids, problem_ids)
    check_images()
    check_privacy()
    if errors:
        print(f"FAIL: {len(errors)} problem(s)")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"OK: {len(plant_ids)} entries, {len(log)} log entries, images clean, no address-like text")
    return 0


if __name__ == "__main__":
    sys.exit(main())
