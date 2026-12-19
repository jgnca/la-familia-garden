# La Familia Garden

Our backyard garden journal: what's due this month, every plant, and its history. It works like the La Familia Recipe Book (github.com/jgnca/la-familia-recipes).

- Repo: github.com/jgnca/la-familia-garden (public)
- Site: https://jgnca.github.io/la-familia-garden/ (GitHub Pages, free)
- Climate: Oakland, CA, Sunset zone 17 / USDA 10a. Rainy season Nov to Mar, dry foggy summers, warmest weeks in Sep and Oct.

## Ground rules

1. **John approves every change before it is pushed**, unless he says "go ahead" for that change. Show him the drafted garden.json and changelog.json changes (a short diff or the new entries) and wait.
2. **Every change is logged** in `changelog.json` in the same commit as the change. No silent edits.
3. **Privacy (the repo and its history are public):**
   - Name only "Oakland, CA". Never the street, address, cross streets, neighborhood, ZIP, or neighbors' names, in data, notes, file names or commit messages.
   - Describe locations relative to the yard ("Back fence, left corner").
   - Photos: only John's own, added with `scripts/add_photo.py` (strips all metadata, including GPS). No house numbers, street signs, car plates, neighbors' houses or faces in frame.
   - Run `python3 scripts/check.py` before every commit. It fails on any image with metadata and on address-like text (street addresses, ZIP codes, coordinates). To also block specific words, such as the street name, list them one per line in `.private-terms.txt`; that file is git-ignored, so the words themselves never reach the repo. A slip that gets pushed must be scrubbed from git history, not just edited.
4. **No photo, no placeholder.** Entries without photos show no photo area.

## Files

| File | Role |
| --- | --- |
| `garden.json` | All plants and ground covers, yard areas, yard-wide seasonal tasks |
| `changelog.json` | Source of truth for every garden event and every site change |
| `index.html` | The whole site: This month, Plants, Log tabs (phone first) |
| `GARDEN-LOG.md` | Generated garden history, newest first. Never edit by hand |
| `SYSTEM-CHANGES.md` | Generated admin log (files touched, commit links). Never edit by hand |
| `scripts/build_changelog.py` | Rebuilds both Markdown logs; fills in commit hashes |
| `scripts/add_photo.py` | Adds a dated, metadata-free photo to a plant |
| `scripts/check.py` | Validates the JSON, image metadata and privacy rules |
| `images/` | Photos, named `<plant-id>-<YYYY-MM-DD>.jpg` |

## garden.json format

```json
{
  "garden": { "name": "La Familia Garden", "city": "Oakland, CA", "sunsetZone": "17", "usdaZone": "10a",
              "seasonNotes": { "11": "Rains start. Turn irrigation down or off after soaking rains…" } },
  "areas": [ { "id": "back-fence", "name": "Back fence" } ],
  "yardTasks": [
    { "type": "water", "months": [11,12,1,2,3], "task": "Rainy season: irrigation off after a soaking rain; water only in dry spells over 2 weeks." }
  ],
  "plants": [
    {
      "id": "avocado-tree",
      "kind": "plant",
      "status": "active",
      "name": "Avocado tree",
      "variety": "Unknown",
      "botanical": "Persea americana",
      "area": "back-fence",
      "location": "Back fence, left of the shed",
      "planted": "2018",
      "plantedNote": "Approximate; here when we moved in",
      "careSummary": { "water": "…", "feeding": "…", "pruning": "…" },
      "care": [
        { "type": "feed", "months": [2,5,8], "task": "Avocado/citrus fertilizer, a third of the year's amount", "detail": "optional longer text" }
      ],
      "problems": [
        { "id": "avocado-fruit-drop", "opened": "2026-11-22", "status": "open", "title": "Some fruit turns black and drops before ripening" }
      ],
      "notes": "Paragraphs separated by newlines.",
      "photos": [ { "src": "images/avocado-tree-2026-11-22.jpg", "date": "2026-11-22", "alt": "Short description" } ],
      "addedAt": "2026-11-22T18:00:00Z"
    }
  ]
}
```

Rules:

- `seasonNotes`: one short Oakland note per month (keys "1" to "12"), shown at the top of This month.
- `areas` may stay empty until yard areas are named; `area` and `location` are optional.
- `id`: lowercase-hyphenated, never changes once created (history points to it).
- `kind`: `plant`, `groundcover` (for example the pea gravel) or `hardscape` (patio, paths, bins, built features).
- `status`: `planned`, `active` or `removed`. Never delete an entry; set `removed` so its history survives.
- `planted`: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, as precise as known; context in `plantedNote`. Unknown fields are left out, not filled with guesses.
- `care[].type`: `water`, `feed`, `prune`, `harvest`, `plant`, `pest`, `other`. `months` are 1–12. These drive the This month view, so every recurring task needs months. For a `planned` entry, This month shows only its `plant` tasks.
- `problems[].status`: `open`, `watching` or `resolved` (add `"resolved": "YYYY-MM-DD"`).
- `photos` is optional; the newest is shown first.
- Care timing should suit Oakland's climate. When adding or changing care advice, check it against UC Master Gardener or UC IPM guidance and mention the source in the log entry's `why`.

## Logging changes: changelog.json

Add one entry per change, in the same commit, then run `python3 scripts/build_changelog.py`.

Garden entry (shown on the plant's History, the Log tab and GARDEN-LOG.md):

```json
{
  "date": "2026-11-22",
  "plant": "avocado-tree",
  "type": "problem",
  "problem": "avocado-fruit-drop",
  "summary": "About 6 small fruit, black and shriveled, on the ground under the left side.",
  "why": "Noticed while raking.",
  "followUp": { "date": "2026-12-06", "task": "Count new drops; check soil moisture 6 in. down" },
  "photos": ["images/avocado-tree-2026-11-22.jpg"]
}
```

- `type`: `planted`, `pruned`, `fed`, `watered`, `treated`, `problem`, `observed`, `harvested`, `removed`, or `added` / `changed` for edits to the entry itself.
- `changed` entries give old and new values (for example "variety Unknown → Hass", "feeding months Mar → Feb, May, Aug").
- `why` is expected except for `added` and `observed`. If John asked for it, say so ("John asked to…").
- `problem` links to a problem id. Add `"resolves": true` on the entry that closes it, and set the problem's status in garden.json in the same commit.
- `followUp` is optional and shows on This month until a later entry for that plant has `"followUpDone": "<the follow-up date>"`.
- Don't log routine watering; log schedule changes, new irrigation, or unusual watering (heat-wave soak).

System entry (admin log only, for changes to the site, scripts, icons, layout):

```json
{ "date": "2026-11-22", "type": "system", "summary": "What changed.", "why": "Why.", "files": ["index.html"] }
```

`commit` is filled in automatically by the build script after the entry is committed.

## Adding a photo

```
python3 scripts/add_photo.py <plant-id> path/to/photo.jpg --alt "Short description" [--date YYYY-MM-DD]
```

Turns it upright, crops to 4:3, resizes to 1200×900, re-encodes from pixels only (no EXIF, GPS, device or time data), saves `images/<plant-id>-<date>.jpg` and appends it to the plant's `photos`. Log it (usually on the garden entry it illustrates, in `photos`), then run the check.

## Checklist for every change

1. Draft the garden.json edit and the changelog.json entry (and photo, if any).
2. Run `python3 scripts/build_changelog.py` and `python3 scripts/check.py`.
3. Show John the change and wait for approval (unless he said go ahead).
4. Commit everything together with a plain message (no address details) and push to `main`. GitHub Pages republishes in a minute or two.
