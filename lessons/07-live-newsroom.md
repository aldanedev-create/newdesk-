# Lesson 7: A live newsroom with `poll`

**Goal:** if a colleague saves a new version of the story, your browser notices and offers to load it. A small "pulse" in the top bar shows the beat and word counts.

**On camera:** this shows a directive that needs no JavaScript at all.

## How `poll` works

```html
<div poll="/api/ticker" interval="5000" poll-target="ticker"></div>
```

- `poll` is the URL of a JSON endpoint.
- `interval` is the time between requests in milliseconds. Teloce enforces a minimum of 1000.
- `poll-target` is the name of the data property that receives the JSON.
- Polling pauses while the browser tab is hidden and retries with backoff after a failure.

Our `/api/ticker` route returns `updated`, `beats` and `words`, so `ticker` ends up holding those three values.

## The banner logic

When you save, the story's `updated` timestamp changes. The poll may still hold the older timestamp for a few seconds. If we showed the banner whenever the two differed, you would get a false "newer version" alert right after your own save.

So we show it only when the **polled** timestamp is later than the one on screen. The timestamps are ISO strings in the same format, so comparing them as text works.

```js
newer() { return Boolean(this.story && this.ticker.updated && this.ticker.updated > this.story.updated); }
```

## Stage 1: Replace `App.vel`

This is the final version of the file.

**File:** `static/js/App.vel`

```html
<template>
  <div class="shell">
    <nav class="tabs" aria-label="Views">
      <strong class="brand">Newsdesk</strong>
      <button type="button" :class="view === 'read' ? 'tab is-on' : 'tab'" @click="view = 'read'">Read</button>
      <button type="button" :class="view === 'write' ? 'tab is-on' : 'tab'" @click="view = 'write'">Write</button>
      <span class="pulse" v-if="ticker.beats">{{ ticker.beats }} beats · {{ ticker.words }} words</span>
    </nav>

    <p v-if="newer" class="banner" role="status">
      A newer version of this story was saved.
      <button type="button" @click="reload">Load it</button>
    </p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="!story && !error" class="loading">Loading story...</p>

    <StoryReader v-if="story && view === 'read'" :story="story" />
    <StoryEditor v-if="story && view === 'write'" :story="story" @saved="onSaved" />

    <div class="poll-sentinel" poll="/api/ticker" interval="5000" poll-target="ticker" aria-hidden="true"></div>
  </div>
</template>
<script>
import StoryReader from "./StoryReader.vel";
import StoryEditor from "./StoryEditor.vel";
import { http } from "../teloce-runtime.js";

export default {
  components: { StoryReader, StoryEditor },
  data() { return { story: null, view: "read", ticker: {}, error: "" }; },
  queryState: { view: { type: "string", key: "view" } },
  computed: {
    newer() { return Boolean(this.story && this.ticker.updated && this.ticker.updated > this.story.updated); }
  },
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
.pulse { font-size: .8rem; color: #5b6b7d; }
.banner { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .6rem 1rem; border-radius: .7rem; background: #fff3cd; color: #5c4400; }
.banner button { border: 0; border-radius: .5rem; padding: .4rem .8rem; background: #14213d; color: #fff; font-weight: 700; cursor: pointer; }
.error { padding: .6rem .8rem; border-radius: .6rem; background: #fdecea; color: #b42318; }
.poll-sentinel { display: none; }
</style>
```

What changed from lesson 6:

- `ticker: {}` in `data()` and the `poll` element at the bottom.
- The top bar shows `{{ ticker.beats }} beats · {{ ticker.words }} words` once the first poll arrives.
- The `newer` computed value and the yellow banner. Its button calls `reload()`, which fetches the story again.
- The poll element is hidden with CSS and has `aria-hidden="true"`, because it is only a data source.

## Run it

Stop the server and start it again, then open `http://127.0.0.1:5000` in your browser.

In a second terminal, act as a colleague and save a new headline. Linux and macOS:

```bash
curl -s http://127.0.0.1:5000/api/story > /tmp/story.json
python - <<'EOF'
import json, urllib.request
story = json.load(open("/tmp/story.json"))
story["title"] = "Edited by a colleague"
req = urllib.request.Request("http://127.0.0.1:5000/api/story", data=json.dumps(story).encode(),
                             method="PUT", headers={"Content-Type": "application/json"})
print(urllib.request.urlopen(req).status)
EOF
```

On Windows, the easiest way is to open the app in two browser windows, save a change in one, and watch the other.

Within about five seconds the yellow banner should appear in the first browser. Click **Load it** and the headline changes and the banner disappears.

## Author note

When I tried adding `in:slide` and `out:fade` transitions to the banner, the banner stayed on screen after `v-if` turned false. I left transitions out. Transitions are covered in the repository's lesson 32 if you want to explore them on a different element.

## If something goes wrong

- **No pulse text in the top bar.** Open the Network tab. You should see a request to `/api/ticker` every five seconds.
- **The banner shows right after you save.** Check that the comparison uses `>` and not `!==`.
- **Nothing happens in a background tab.** That is expected. Polling pauses while the tab is hidden.
