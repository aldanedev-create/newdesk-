# Lesson 5: The editor

**Goal:** a Write view where the reporter edits the headline, chart data and beats, then saves to Flask.

**On camera:** this lesson is the busiest. Take it in four short steps: build the form, make the lists editable, add the `use:` action, then wire it into the app.

## Concepts in this lesson

- **`v-model`** keeps an input and your data in sync. It works inside `v-for` rows, too.
- **`created()`.** In testing, props were not available inside `data()`, so we copy the story into an editable `draft` in `created()`. We edit a copy so unsaved changes never leak into the reader.
- **`use:` actions.** A small function that receives one DOM element. We use one to focus the heading of a newly added beat.
- **`$emit`.** After saving, the editor tells its parent with `this.$emit("saved", data)`.
- **`queryState`.** Keeps the current tab in the URL, such as `?view=write`.

## Stage 1: Create `StoryEditor.vel`

**File:** `static/js/StoryEditor.vel`

```html
<template>
  <form v-if="draft" class="editor" @submit.prevent="save">
    <h2>Story desk</h2>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <label>Headline <input v-model="draft.title" maxlength="120" /></label>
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
function focusWhen(node, params) {
  if (params && params.enabled) queueMicrotask(() => node.focus());
  return { destroy() {} };
}

export default {
  props: { story: Object },
  data() { return { draft: null, nextKey: 1, saving: false, error: "" }; },
  created() {
    // Props are not available inside data(), so copy the story here.
    const draft = JSON.parse(JSON.stringify(this.story));
    let key = 0;
    draft.chart.forEach((row) => { row.key = ++key; });
    draft.beats.forEach((beat) => { beat.key = ++key; beat.fresh = false; });
    this.draft = draft;
    this.nextKey = key + 1;
  },
  methods: {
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
        const response = await fetch("/api/story", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not save.");
        this.$emit("saved", data);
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
.save-bar { position: sticky; bottom: 0; padding: 1rem 0; background: linear-gradient(transparent, #f6f3ee 40%); }
.error { padding: .6rem .8rem; border-radius: .6rem; background: #fdecea; color: #b42318; }
</style>
```

Walk through it on camera:

- **Draft copy.** `JSON.parse(JSON.stringify(this.story))` makes a deep copy. Each chart row and beat gets a `key` for `v-for`, because new rows have no server id yet.
- **Chart rows.** Each row has two `v-model` inputs. The Remove button is disabled when only two rows are left, matching the server rule.
- **Beat cards.** Each card has a heading, text, a highlight picker and a note. Up, Down and Remove use `splice`.
- **`use:focusWhen`.** The function is declared above `export default`. It focuses the heading only when `fresh` is true, so only a newly added beat steals focus. It returns `{ destroy() {} }`, which is the cleanup hook for actions.
- **The highlight picker.** It uses `@change` and `:selected` instead of `v-model`. In testing, `v-model` on a `<select>` with looped options did not pre-select the saved value, and this version does. That is fixed in the teloce-py source after 0.3.4. This version works on both.
- **`save()`.** It builds a clean payload, sends it with `PUT`, shows any server error in the red box, and emits `saved` on success.

## Stage 2: Replace `App.vel`

The shell now has Read and Write tabs. It still uses plain `fetch`, which we upgrade in lesson 6.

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

export default {
  components: { StoryReader, StoryEditor },
  data() { return { story: null, view: "read", error: "" }; },
  queryState: { view: { type: "string", key: "view" } },
  mounted() { this.reload(); },
  methods: {
    async reload() {
      try {
        const response = await fetch("/api/story");
        if (!response.ok) throw new Error("The story could not be loaded.");
        this.story = await response.json();
        this.error = "";
      } catch (error) {
        this.error = error.message;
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

What changed from lesson 3:

- A `view` value (`"read"` or `"write"`) decides which component is shown.
- `queryState: { view: { type: "string", key: "view" } }` reads `?view=write` on load and updates the URL when `view` changes. A reader can bookmark or share the Write tab.
- `@saved="onSaved"` listens for the editor's event. `onSaved(story)` stores the new story and switches back to Read.

## Run it

Stop the server and start it again.

```bash
python app.py
```

Try this sequence on camera:

1. Click **Write**. Notice the URL changes to `?view=write`.
2. Change the highlight on beat 2 to **2021**.
3. Click **Down** on beat 1 to reorder.
4. Click **+ Add beat**. The cursor jumps into the new heading field. Type a heading.
5. Click **Save story**. You land on the Read view with your changes.
6. Refresh the page. Your changes are still there, because Flask saved them to `story.json`.

Now test validation. In the Write view, clear the headline and click **Save story**. You should see "Title must contain 1-120 characters." in a red box.

## If something goes wrong

- **`"undefined" is not valid JSON` in the console.** The draft is being built in `data()` instead of `created()`.
- **Changing a field does nothing to the preview.** The editor edits a copy on purpose. Changes appear in the Read view after you save.
- **Save does nothing.** Open the Network tab and look at the `PUT /api/story` response.
