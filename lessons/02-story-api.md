# Lesson 2: The story API

**Goal:** Flask owns the story. It serves it as JSON, validates edits and saves them to a file.

**On camera:** explain the rule that the browser is never trusted. The server checks every edit and creates the ids and step names itself.

## The data model

A story looks like this. You do not need to type it, it is in the code below.

```json
{
  "title": "The Quiet Rise of Night Buses",
  "byline": "By Ada Reporter",
  "chart": [{ "label": "2019", "value": 12 }],
  "beats": [
    { "id": 1, "name": "beat-1", "heading": "A city that never sleeps",
      "body": "Night bus ridership has quietly tripled since 2019.",
      "highlight": -1, "note": "" }
  ],
  "updated": "2026-11-23T12:45:10+00:00"
}
```

- `chart` is the data behind the bar chart.
- Each **beat** is one step of the story. `highlight` is the index of the bar to turn red, or `-1` for none. `note` is the text shown on the chart.
- `name` is the step name used by `v-step` in lesson 3. The server generates it.
- `updated` is a timestamp. Lesson 7 uses it to detect new versions.

## Stage 1: Replace `app.py`

This version handles the story and its routes. We add Teloce actions to the same file in lesson 6.

**File:** `app.py`

```python
import json
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_FILE = PROJECT_ROOT / "story.json"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


DEFAULT_STORY = {
    "title": "The Quiet Rise of Night Buses",
    "byline": "By Ada Reporter",
    "chart": [
        {"label": "2019", "value": 12},
        {"label": "2020", "value": 18},
        {"label": "2021", "value": 31},
        {"label": "2022", "value": 54},
        {"label": "2023", "value": 47},
    ],
    "beats": [
        {"id": 1, "name": "beat-1", "heading": "A city that never sleeps",
         "body": "Night bus ridership has quietly tripled since 2019, and nobody planned for it.",
         "highlight": -1, "note": ""},
        {"id": 2, "name": "beat-2", "heading": "The 2022 peak",
         "body": "At its busiest, the night network carried 54 thousand riders a night.",
         "highlight": 3, "note": "Peak: 54k riders"},
        {"id": 3, "name": "beat-3", "heading": "A small dip",
         "body": "Ridership slipped in 2023 as two late routes were cut.",
         "highlight": 4, "note": "Two routes cut"},
    ],
    "updated": now(),
}


def load_story():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return json.loads(json.dumps(DEFAULT_STORY))


def save_story(data):
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


story = load_story()

app = Flask(
    __name__,
    static_folder=str(PROJECT_ROOT / "dist" / "static"),
    template_folder=str(PROJECT_ROOT / "templates"),
)


def clean_story(payload):
    """Validate the JSON sent by the editor. Returns (story, error)."""
    if not isinstance(payload, dict):
        return None, "Send a JSON object."
    title = str(payload.get("title", "")).strip()
    byline = str(payload.get("byline", "")).strip()
    if not title or len(title) > 120:
        return None, "Title must contain 1-120 characters."
    if len(byline) > 80:
        return None, "Byline must be 80 characters or fewer."

    chart = []
    for row in payload.get("chart", []):
        try:
            value = float(row.get("value", 0))
        except (TypeError, ValueError):
            return None, "Chart values must be numbers."
        label = str(row.get("label", "")).strip()[:20]
        if not label or value < 0:
            return None, "Each chart row needs a label and a value of 0 or more."
        chart.append({"label": label, "value": value})
    if not 2 <= len(chart) <= 12:
        return None, "A chart needs 2-12 rows."

    beats = []
    raw_beats = payload.get("beats", [])
    if not 1 <= len(raw_beats) <= 12:
        return None, "A story needs 1-12 beats."
    for number, beat in enumerate(raw_beats, start=1):
        heading = str(beat.get("heading", "")).strip()
        body = str(beat.get("body", "")).strip()
        note = str(beat.get("note", "")).strip()
        if not heading or len(heading) > 80:
            return None, f"Beat {number}: heading must contain 1-80 characters."
        if len(body) > 600:
            return None, f"Beat {number}: body must be 600 characters or fewer."
        if len(note) > 60:
            return None, f"Beat {number}: note must be 60 characters or fewer."
        try:
            highlight = int(beat.get("highlight", -1))
        except (TypeError, ValueError):
            highlight = -1
        if not -1 <= highlight < len(chart):
            highlight = -1
        # The server owns ids and step names, so a browser cannot invent them.
        beats.append({"id": number, "name": f"beat-{number}", "heading": heading,
                      "body": body, "highlight": highlight, "note": note})

    return {"title": title, "byline": byline, "chart": chart, "beats": beats, "updated": now()}, None


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/story")
def get_story():
    return jsonify(story)


@app.put("/api/story")
def put_story():
    global story
    cleaned, error = clean_story(request.get_json(silent=True))
    if error:
        return jsonify({"error": error}), 400
    story = cleaned
    save_story(story)
    return jsonify(story)


@app.get("/api/ticker")
def ticker():
    words = sum(len(b["body"].split()) for b in story["beats"])
    return jsonify({"updated": story["updated"], "beats": len(story["beats"]), "words": words})


if __name__ == "__main__":
    from build import build_project

    build_project(PROJECT_ROOT, options={"dev": True, "source_maps": True})
    app.run(debug=True, port=5000)
```

Walk through it on camera:

- `DEFAULT_STORY` is used the first time. After the first save, the story lives in `story.json`.
- `clean_story` rebuilds the story from scratch. It trims text, limits lengths, converts chart values to numbers, and ignores anything it does not recognize. It returns `(story, error)`.
- Beat `id` and `name` are created here (`beat-1`, `beat-2`, and so on), so a browser cannot invent them.
- `GET /api/story` returns the story. `PUT /api/story` validates and saves it. `GET /api/ticker` returns a few small numbers that lesson 7 polls.

## Run it

Start the server.

```bash
python app.py
```

In a second terminal, test the API.

```bash
curl http://127.0.0.1:5000/api/story
curl http://127.0.0.1:5000/api/ticker
```

Now send an invalid edit.

```bash
curl -X PUT http://127.0.0.1:5000/api/story -H "Content-Type: application/json" -d '{"title": "", "beats": []}'
```

You should get a `400` response with a message like `{"error":"Title must contain 1-120 characters."}`.

On Windows PowerShell, use this instead of the last command.

```powershell
Invoke-RestMethod -Method Put -Uri http://127.0.0.1:5000/api/story -ContentType "application/json" -Body '{"title": "", "beats": []}'
```

PowerShell will report the 400 as an error and show the same message.

## If something goes wrong

- **`405 Method Not Allowed`.** You used `curl` without `-X PUT`.
- **A "Send a JSON object." error.** The `Content-Type: application/json` header is missing.
- **Want to reset the story?** Stop the server and delete `story.json`.
