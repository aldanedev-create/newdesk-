import json
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from teloce.bridge import ActionError, ActionRegistry
from werkzeug.middleware.dispatcher import DispatcherMiddleware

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


# ---- Teloce actions: named server functions the browser calls with `action.call(...)` ----
actions = ActionRegistry()


@actions.action("story.stats", public=True)
def story_stats():
    words = sum(len(beat["body"].split()) for beat in story["beats"])
    return {
        "words": words,
        "minutes": max(1, round(words / 200)),
        "beats": len(story["beats"]),
        "chartRows": len(story["chart"]),
    }


@actions.action("story.check_headline", public=True)
def check_headline(data):
    title = str((data or {}).get("title", "")).strip()
    if not title:
        raise ActionError("validation_error", "Write a headline first.", status=422,
                          details={"title": ["required"]})
    tips = []
    if len(title) > 70:
        tips.append(f"{len(title)} characters is long. Aim for 70 or fewer.")
    if len(title) > 8 and title.isupper():
        tips.append("All capitals reads as shouting. Use sentence case.")
    if title.endswith("?"):
        tips.append("A question headline can feel like clickbait. Can you state the answer?")
    return {"length": len(title), "tips": tips or ["Looks good."]}


# Mount the actions under /_teloce/actions, where the browser client expects them.
app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {"/_teloce/actions": actions.wsgi_app})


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