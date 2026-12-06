# Lesson 6: The network APIs

**Goal:** replace hand-written `fetch` calls with Teloce's network clients: `http` for ordinary requests, `action` for named server functions, and `createScope` to cancel requests when a component goes away.

**On camera:** so far we used `fetch`. It works, but every call needs its own error handling, timeout and retry logic. Teloce ships small clients that do this once.

## The three clients

| Client | Use it for | Newsdesk example |
| --- | --- | --- |
| `http` | Normal requests to your own JSON routes | Loading and saving the story |
| `action` | Calling a named function on the server, with optional caching | Story statistics, the headline checker |
| `socket` | A live WebSocket connection | Not used here, see the note at the end |

`poll` from lesson 7 is a directive in a template. These clients are for requests you make from component code.

## How they behave

**`http`**

- Methods: `get`, `post`, `put`, `patch`, `delete`, and more.
- Every response is `{ data, status, ok, ... }`. A response with an error status, such as 400 or 503, **resolves**. You check `res.ok`.
- Only transport failures **throw**, as a `NetworkError` with a `code` of `"timeout"`, `"aborted"` or `"network"`.
- Defaults: a 10 second timeout and no retries. You can change them with `http.setConfig(...)`.
- Retries only replay safe methods (`GET`, `HEAD`, `OPTIONS`, `PUT`, `DELETE`) and only for statuses such as 408, 429 and 5xx, or network errors. `POST` and `PATCH` are never replayed unless you ask.

**`action`**

- `action.call("story.stats", data, options)` posts to `/_teloce/actions/story.stats` with an `X-Teloce-Action: 1` header.
- Success and application errors both **resolve** as `{ success: true, data }` or `{ success: false, error, code, details, status }`.
- Timeouts, offline and aborts throw a `NetworkError`.
- Caching is opt-in: `{ cache: { ttl: 30000 } }`. `action.invalidate("story.*")` clears it.

**`createScope`**

- `const scope = createScope()` gives you `scope.call`, `scope.get`, `scope.post` and `scope.request`.
- Calling `scope.dispose()` in the component's `unmounted` hook aborts any request still running.

## Stage 1: Replace `app.py`

We add two named actions and mount them. Everything else in the file is unchanged from lesson 2.

**File:** `app.py`

```python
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
```

What is new:

- `ActionRegistry()` holds the actions. `@actions.action("story.stats", public=True)` registers a function under a name.
- A handler can take no arguments, `(data)` or `(data, ctx)`. `story_stats()` takes none. `check_headline(data)` receives the payload the browser sent.
- `raise ActionError("validation_error", "Write a headline first.", status=422, details=...)` sends a structured failure to the browser.
- `DispatcherMiddleware` mounts the registry at `/_teloce/actions`, which is where the browser client sends its calls.
- `public=True` skips the registry's `authorize` check. We did not set one, because this is a demo. In real use, add `authorize=` and review lesson 8.

Restart the server, then test an action directly. The `X-Teloce-Action` header is required.

```bash
curl -X POST http://127.0.0.1:5000/_teloce/actions/story.stats -H "Content-Type: application/json" -H "X-Teloce-Action: 1" -d '{"data": {}}'
```

You should get `{"success":true,"data":{"words":35,"minutes":1,"beats":3,"chartRows":5}}` with the default story.

## Stage 2: Replace `App.vel` (use `http`)

**File:** `static/js/App.vel`

```html
<template>
  <div class="shell">
    <nav class="tabs" aria-label="Views">
      <strong class="brand">Newsdesk</strong>
      <button type="button" :class="view === 'read' ? 'tab is-on' : 'tab'" @click="view = 'read'">Read</button>
      <button type="button" :class="view === 'write' ? 'tab is-on' : 'tab'" @click="view = 'write'">Write</button>
    </nav>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="!story && !error" class="loading">Loading story...</p>

    <StoryReader v-if="story && view === 'read'" :story="story" />
    <StoryEditor v-if="story && view === 'write'" :story="story" @saved="onSaved" />
  </div>
</template>
<script>
import StoryReader from "./StoryReader.vel";
import StoryEditor from "./StoryEditor.vel";
import { http } from "teloce-runtime";

export default {
  components: { StoryReader, StoryEditor },
  data() { return { story: null, view: "read", error: "" }; },
  queryState: { view: { type: "string", key: "view" } },
  created() {
    // One place to configure every http call in the app.
    http.setConfig({ timeout: 8000, retry: { retries: 2, delay: 300 } });
  },
  mounted() { this.reload(); },
  methods: {
    async reload() {
      try {
        const res = await http.get("/api/story");
        if (!res.ok) throw new Error("The story could not be loaded (HTTP " + res.status + ").");
        this.story = res.data;
        this.error = "";
      } catch (error) {
        // Only transport failures throw. They carry a code.
        if (error.code === "timeout") this.error = "The server is taking too long to answer.";
        else if (error.code === "network") this.error = "Cannot reach the server. Check your connection.";
        else this.error = error.message;
      }
    },
    onSaved(story) { this.story = story; this.view = "read"; }
  }
};
</script>
<style scoped>
.shell { min-height: 100vh; padding: 0 max(1.25rem, calc((100% - 70rem) / 2)) 4rem; background: #f6f3ee; font-family: system-ui, sans-serif; }
.tabs { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: .5rem; padding: .8rem 0; background: #f6f3eeee; }
.brand { margin-right: auto; letter-spacing: -.02em; }
.tab { border: 0; border-radius: 2rem; padding: .45rem 1rem; background: transparent; font-weight: 700; cursor: pointer; color: #5b6b7d; }
.tab.is-on { background: #14213d; color: #fff; }
.error { padding: .6rem .8rem; border-radius: .6rem; background: #fdecea; color: #b42318; }
</style>
```

What changed from lesson 5:

- `import { http } from "../teloce-runtime.js";`. The build writes this shared runtime file next to your components, and it re-exports the network clients. The teloce-py source after 0.3.4 also accepts the package-style form `import { http } from "teloce/runtime"` and rewrites it for you. These lessons use the relative path because it works on released 0.3.4.
- `created()` calls `http.setConfig({ timeout: 8000, retry: { retries: 2, delay: 300 } })`. This one line gives every `http` call an 8 second timeout and up to two retries of safe requests.
- `reload()` now reads `res.ok`, `res.status` and `res.data`. It no longer parses JSON by hand.
- The `catch` only sees transport failures, so it switches on `error.code` to show a friendly message.

## Stage 3: Replace `StoryEditor.vel` (use `action` and `createScope`)

**File:** `static/js/StoryEditor.vel`

```html
<template>
  <form v-if="draft" class="editor" @submit.prevent="save">
    <h2>Story desk</h2>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <aside v-if="stats" class="stats" aria-label="Story statistics">
      <strong>{{ stats.words }}</strong> words · about <strong>{{ stats.minutes }}</strong> min read · <strong>{{ stats.beats }}</strong> beats
      <span class="hint">(last saved version)</span>
    </aside>

    <label>Headline <input v-model="draft.title" maxlength="120" /></label>
    <button type="button" class="ghost" @click="checkHeadline">Check headline</button>
    <p v-if="headlineError" class="error" role="alert">{{ headlineError }}</p>
    <ul v-if="tips.length" class="tips">
      <li v-for="tip in tips" :key="tip">{{ tip }}</li>
    </ul>
    <label>Byline <input v-model="draft.byline" maxlength="80" /></label>

    <h3>Chart data</h3>
    <div class="row" v-for="(row, index) in draft.chart" :key="row.key">
      <input v-model="row.label" maxlength="20" aria-label="Label" />
      <input v-model="row.value" type="number" min="0" aria-label="Value" />
      <button type="button" class="ghost" :disabled="draft.chart.length <= 2" @click="removeRow(index)">Remove</button>
    </div>
    <button type="button" class="ghost" @click="addRow">+ Add row</button>

    <h3>Beats</h3>
    <fieldset v-for="(beat, index) in draft.beats" :key="beat.key" class="beat-card">
      <legend>Beat {{ index + 1 }}</legend>
      <label>Heading <input v-model="beat.heading" maxlength="80" use:focusWhen="{ enabled: beat.fresh }" /></label>
      <label>Text <textarea v-model="beat.body" rows="3" maxlength="600"></textarea></label>
      <label>Highlight bar
        <select @change="beat.highlight = Number($event.target.value)">
          <option value="-1" :selected="beat.highlight === -1">None</option>
          <option v-for="(row, i) in draft.chart" :key="row.key" :value="i" :selected="beat.highlight === i">{{ row.label }}</option>
        </select>
      </label>
      <label>Chart note <input v-model="beat.note" maxlength="60" placeholder="Shown on the chart" /></label>
      <div class="actions">
        <button type="button" class="ghost" :disabled="index === 0" @click="move(index, -1)">Up</button>
        <button type="button" class="ghost" :disabled="index === draft.beats.length - 1" @click="move(index, 1)">Down</button>
        <button type="button" class="ghost danger" :disabled="draft.beats.length <= 1" @click="removeBeat(index)">Remove</button>
      </div>
    </fieldset>
    <button type="button" class="ghost" @click="addBeat">+ Add beat</button>

    <div class="save-bar">
      <button :disabled="saving">{{ saving ? "Saving..." : "Save story" }}</button>
    </div>
  </form>
</template>
<script>
import { action, createScope } from "../teloce-runtime.js";

function focusWhen(node, params) {
  if (params && params.enabled) queueMicrotask(() => node.focus());
  return { destroy() {} };
}

export default {
  props: { story: Object },
  data() {
    return { draft: null, nextKey: 1, saving: false, error: "", stats: null, tips: [], headlineError: "" };
  },
  created() {
    // Props are not available inside data(), so copy the story here.
    const draft = JSON.parse(JSON.stringify(this.story));
    let key = 0;
    draft.chart.forEach((row) => { row.key = ++key; });
    draft.beats.forEach((beat) => { beat.key = ++key; beat.fresh = false; });
    this.draft = draft;
    this.nextKey = key + 1;
    // Requests made through the scope are cancelled when this component goes away.
    this.scope = createScope();
    this.loadStats();
  },
  unmounted() { this.scope.dispose(); },
  methods: {
    async loadStats() {
      try {
        // Cached for 30 seconds. Saving the story clears this cache.
        const result = await this.scope.call("story.stats", {}, { cache: { ttl: 30000 } });
        if (result.success) this.stats = result.data;
      } catch (error) {
        // A failed stats call is not worth interrupting the writer for.
      }
    },
    async checkHeadline() {
      this.headlineError = "";
      this.tips = [];
      try {
        const result = await this.scope.call("story.check_headline", { title: this.draft.title });
        if (result.success) this.tips = result.data.tips;
        else this.headlineError = result.error;   // for example the 422 "Write a headline first."
      } catch (error) {
        this.headlineError = error.code === "network" ? "Cannot reach the server." : "The check could not run.";
      }
    },
    addRow() { this.draft.chart.push({ key: this.nextKey++, label: "New", value: 10 }); },
    removeRow(index) {
      this.draft.chart.splice(index, 1);
      this.draft.beats.forEach((beat) => { if (beat.highlight >= this.draft.chart.length) beat.highlight = -1; });
    },
    addBeat() {
      this.draft.beats.push({ key: this.nextKey++, heading: "", body: "", highlight: -1, note: "", fresh: true });
    },
    removeBeat(index) { this.draft.beats.splice(index, 1); },
    move(index, delta) {
      const [beat] = this.draft.beats.splice(index, 1);
      this.draft.beats.splice(index + delta, 0, beat);
    },
    async save() {
      this.saving = true;
      this.error = "";
      try {
        const payload = {
          title: this.draft.title,
          byline: this.draft.byline,
          chart: this.draft.chart.map((row) => ({ label: row.label, value: Number(row.value) })),
          beats: this.draft.beats.map((beat) => ({
            heading: beat.heading, body: beat.body, note: beat.note, highlight: Number(beat.highlight)
          }))
        };
        const res = await this.scope.request({ method: "PUT", url: "/api/story", data: payload });
        if (!res.ok) throw new Error((res.data && res.data.error) || "Could not save.");
        action.invalidate("story.*");   // stats are out of date now
        this.$emit("saved", res.data);
      } catch (error) {
        this.error = error.message;
      } finally {
        this.saving = false;
      }
    }
  }
};
</script>
<style scoped>
.editor { max-width: 46rem; margin: 0 auto; padding-bottom: 6rem; font: 1rem/1.5 system-ui, sans-serif; color: #172033; }
h2 { font-size: 2rem; margin: 1rem 0; }
h3 { margin: 2rem 0 .5rem; }
label { display: block; margin: .6rem 0; font-weight: 600; font-size: .9rem; }
input, textarea, select { display: block; width: 100%; margin-top: .25rem; padding: .6rem .8rem; border: 1px solid #cbd6e8; border-radius: .6rem; font: inherit; font-weight: 400; background: #fff; }
.row { display: grid; grid-template-columns: 1fr 8rem auto; gap: .5rem; margin-bottom: .5rem; }
.row input { margin: 0; }
.beat-card { margin: 1rem 0; padding: 1rem; border: 1px solid #dbe3f0; border-radius: .9rem; background: #fff; }
.beat-card legend { padding: 0 .4rem; font-weight: 800; color: #d6452b; }
.actions { display: flex; gap: .5rem; margin-top: .5rem; }
button { border: 0; border-radius: .6rem; padding: .65rem 1rem; background: #14213d; color: #fff; font: 700 .9rem system-ui, sans-serif; cursor: pointer; }
button:disabled { opacity: .45; cursor: not-allowed; }
.ghost { background: #eef2f8; color: #14213d; }
.danger { color: #b42318; }
.stats { margin: 0 0 1rem; padding: .7rem 1rem; border-radius: .7rem; background: #eaf1fb; font-size: .9rem; }
.hint { color: #5b6b7d; font-size: .8rem; }
.tips { margin: .5rem 0; padding: .6rem 1rem .6rem 1.8rem; border-radius: .6rem; background: #eef7ee; font-size: .9rem; }
.save-bar { position: sticky; bottom: 0; padding: 1rem 0; background: linear-gradient(transparent, #f6f3ee 40%); }
.error { padding: .6rem .8rem; border-radius: .6rem; background: #fdecea; color: #b42318; }
</style>
```

What changed from lesson 5:

- **A scope per editor.** `created()` makes `this.scope = createScope()` and `unmounted()` calls `this.scope.dispose()`. If the writer switches to the Read tab while a request is running, it is cancelled.
- **`loadStats()`.** Calls the `story.stats` action with a 30 second cache and shows the numbers in a blue panel.
- **`checkHeadline()`.** Calls `story.check_headline`. On success it shows the tips. On failure `result.success` is false and `result.error` holds the server's message, for example "Write a headline first."
- **`save()`.** Uses `scope.request({ method: "PUT", url: "/api/story", data: payload })` and checks `res.ok`. After a successful save it calls `action.invalidate("story.*")`, because the cached statistics are now out of date.

## Run it

Stop the server and start it again.

```bash
python app.py
```

Try each client on camera:

1. **Statistics.** Click **Write**. A blue panel shows words, reading time and beats.
2. **The cache.** Open the browser's Network tab and filter for `story.stats`. Click **Read**, then **Write** again. No second request appears, because the result is cached for 30 seconds.
3. **Headline checker.** Type `A VERY LOUD HEADLINE ABOUT BUSES` and click **Check headline**. You see a tip about all capitals. Clear the headline and click again. You see the red error "Write a headline first.", which is the 422 failure from the server.
4. **Invalidation.** Make the first beat's text longer and click **Save story**. Click **Write** again. The word count is updated and a new `story.stats` request appears, because saving cleared the cache.
5. **Retries.** In DevTools, right-click the `/api/story` request and block it, or throttle to Offline, then refresh. After the retries the page shows "Cannot reach the server. Check your connection."

## If something goes wrong

- **`403` with `csrf_failed` from `curl`.** Add `-H "X-Teloce-Action: 1"`.
- **`404 action_not_found`.** The action name is misspelled, or the `DispatcherMiddleware` line is missing.
- **A 404 for `teloce-runtime.js`.** Run `python build.py`. The import path `../teloce-runtime.js` is relative to `dist/static/js/`.
- **The stats never refresh after saving.** Check that `action.invalidate("story.*")` runs before `$emit`.

## A note about sockets

Teloce also has a `socket` client and a Python `ChannelHub` for WebSocket channels. They need a server that speaks WebSockets, such as FastAPI. Flask's development server cannot, which is why Newsdesk uses `poll` for live updates in lesson 7. We do not build or test sockets in this episode.
