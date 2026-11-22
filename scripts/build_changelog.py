#!/usr/bin/env python3
"""Rebuild GARDEN-LOG.md and SYSTEM-CHANGES.md from changelog.json.

Also fills in the `commit` field of entries that have been committed but
don't have one yet (the first commit whose changelog.json contains the
entry's summary). Run it before every commit; commit hashes for the
entries in this commit are filled in by the next run.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = "https://github.com/jgnca/la-familia-garden"

TYPE_LABELS = {
    "planted": "Planted", "pruned": "Pruned", "fed": "Fed", "watered": "Watered",
    "treated": "Treated", "problem": "Problem", "observed": "Observed",
    "harvested": "Harvested", "removed": "Removed", "added": "Added", "changed": "Changed",
}


def load(name):
    with open(ROOT / name, encoding="utf-8") as f:
        return json.load(f)


def find_commit(summary):
    """Oldest commit that added this summary text to changelog.json, or None."""
    try:
        out = subprocess.run(
            ["git", "log", "--reverse", "--format=%h", "-S", summary, "--", "changelog.json"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return out[0] if out else None


def main():
    log = load("changelog.json")
    garden = load("garden.json")
    names = {p["id"]: p["name"] for p in garden["plants"]}
    problems = {pr["id"]: pr["title"] for p in garden["plants"] for pr in p.get("problems", [])}

    changed = False
    for e in log:
        if not e.get("commit"):
            c = find_commit(e["summary"])
            if c:
                e["commit"] = c
                changed = True
    if changed:
        with open(ROOT / "changelog.json", "w", encoding="utf-8") as f:
            json.dump(log, f, indent=2, ensure_ascii=False)
            f.write("\n")

    # Newest first; within a day, keep the reverse of file order (latest added first).
    ordered = [e for _, e in sorted(enumerate(log), key=lambda t: (t[1]["date"], t[0]), reverse=True)]

    # GARDEN-LOG.md
    lines = ["# Garden log", "",
             "Everything that happened in the garden, newest first. Generated from `changelog.json` by "
             "`scripts/build_changelog.py`; don't edit by hand.", ""]
    day = None
    for e in ordered:
        if e["type"] == "system":
            continue
        if e["date"] != day:
            day = e["date"]
            lines += [f"## {day}", ""]
        plant = names.get(e.get("plant"), e.get("plant", ""))
        text = f"- **{plant}**, {TYPE_LABELS.get(e['type'], e['type']).lower()}: {e['summary']}"
        if e.get("problem"):
            text += f" _(Problem: {problems.get(e['problem'], e['problem'])}"
            text += ", resolved)_" if e.get("resolves") else ")_"
        lines.append(text)
        if e.get("why"):
            lines.append(f"  - Why: {e['why']}")
        if e.get("followUp"):
            lines.append(f"  - Follow-up {e['followUp']['date']}: {e['followUp']['task']}")
        for ph in e.get("photos", []):
            lines.append(f"  - Photo: [{ph}]({ph})")
    lines.append("")
    (ROOT / "GARDEN-LOG.md").write_text("\n".join(lines), encoding="utf-8")

    # SYSTEM-CHANGES.md
    lines = ["# System changes", "",
             "Changes to the site, data format and scripts, newest first. Generated from `changelog.json` by "
             "`scripts/build_changelog.py`; don't edit by hand.", ""]
    for e in ordered:
        if e["type"] != "system":
            continue
        commit = f"[`{e['commit']}`]({REPO_URL}/commit/{e['commit']})" if e.get("commit") else "_not committed yet_"
        lines += [f"## {e['date']}: {e['summary']}", ""]
        if e.get("why"):
            lines.append(f"- Why: {e['why']}")
        if e.get("files"):
            lines.append("- Files: " + ", ".join(f"`{x}`" for x in e["files"]))
        lines += [f"- Commit: {commit}", ""]
    (ROOT / "SYSTEM-CHANGES.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"Built GARDEN-LOG.md and SYSTEM-CHANGES.md from {len(log)} entries"
          + (" (filled in commit hashes)" if changed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
