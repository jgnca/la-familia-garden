#!/usr/bin/env python3
"""Add a metadata-free, dated photo to a plant.

    python3 scripts/add_photo.py <plant-id> path/to/photo.jpg --alt "Short description" [--date YYYY-MM-DD]

Turns the photo upright, crops it to 4:3, resizes to 1200x900 and re-encodes
it from pixels only, so no EXIF, GPS, device or time data survives. Saves
images/<plant-id>-<date>.jpg and appends it to the plant's `photos` in
garden.json. HEIC (iPhone) photos need `pip install pillow-heif`.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
W, H = 1200, 900

try:  # optional HEIC support
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plant_id")
    ap.add_argument("photo")
    ap.add_argument("--alt", required=True, help="Short description of what the photo shows")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="YYYY-MM-DD (default: today)")
    a = ap.parse_args()

    dt.date.fromisoformat(a.date)  # validates
    garden_path = ROOT / "garden.json"
    garden = json.loads(garden_path.read_text(encoding="utf-8"))
    plant = next((p for p in garden["plants"] if p["id"] == a.plant_id), None)
    if not plant:
        sys.exit(f"No plant with id {a.plant_id!r}. Ids: {', '.join(p['id'] for p in garden['plants'])}")

    img = Image.open(a.photo)
    img = ImageOps.exif_transpose(img)          # apply camera rotation before dropping EXIF
    img = ImageOps.fit(img.convert("RGB"), (W, H), Image.LANCZOS)
    clean = Image.frombytes("RGB", img.size, img.tobytes())  # pixels only, no metadata carried over

    images = ROOT / "images"
    images.mkdir(exist_ok=True)
    stem = f"{a.plant_id}-{a.date}"
    out, n = images / f"{stem}.jpg", 2
    while out.exists():
        out, n = images / f"{stem}-{n}.jpg", n + 1
    clean.save(out, "JPEG", quality=85, optimize=True, progressive=True)

    src = out.relative_to(ROOT).as_posix()
    photos = plant.setdefault("photos", [])
    photos.append({"src": src, "date": a.date, "alt": a.alt})
    photos.sort(key=lambda p: p["date"])
    garden_path.write_text(json.dumps(garden, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {src} and added it to {a.plant_id}. Log it in changelog.json, then run scripts/check.py.")


if __name__ == "__main__":
    main()
