# Lesson 4: The chart and chart annotations

**Goal:** a sticky bar chart beside the story. When a beat becomes active, its bar turns red and a note appears on the chart.

**On camera:** Teloce does not draw charts for you. `v-chart-annotation` only adds an accessible note on top of whatever chart you build. We draw the bars with plain `v-for` so there is nothing to install.

## How `v-chart-annotation` works

Put it on the chart's container and give it an object.

```html
<figure v-chart-annotation="{ text: 'Peak: 54k riders', x: 64, position: 'top' }">
```

- `text` is the note.
- `x` is a percentage from the left edge of the container.
- `position` is `'top'` or `'bottom'`.
- If the value is not an object (for example `null`), no note is shown.

Teloce creates the note as an `<aside role="note">` with the class `teloce-chart-annotation`.

## Stage 1: Create `BarChart.vel`

**File:** `static/js/BarChart.vel`

```html
<template>
  <figure class="chart" v-chart-annotation="annotation">
    <div class="bars">
      <div v-for="(row, index) in rows" :key="row.label" class="col">
        <span class="val">{{ row.value }}</span>
        <div :class="index === highlight ? 'bar is-hot' : 'bar'" :style="'height:' + pct(row) + '%'"></div>
        <span class="lab">{{ row.label }}</span>
      </div>
    </div>
  </figure>
</template>
<script>
export default {
  props: { rows: Array, highlight: Number, note: String },
  computed: {
    max() { return Math.max(1, ...this.rows.map((row) => Number(row.value) || 0)); },
    annotation() {
      if (!this.note) return null;
      const count = this.rows.length || 1;
      const x = this.highlight >= 0 ? ((this.highlight + 0.5) / count) * 100 : 50;
      return { text: this.note, x: Math.round(x), position: "top" };
    }
  },
  methods: {
    pct(row) { return Math.round(((Number(row.value) || 0) / this.max) * 100); }
  }
};
</script>
<style scoped>
.chart { position: relative; margin: 0; padding: 3rem 1rem 1rem; border-radius: 1rem; background: #fff; border: 1px solid #e3e8f0; box-shadow: 0 1rem 3rem #1b2a4012; }
.bars { display: flex; align-items: flex-end; gap: .6rem; height: 16rem; }
.col { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: .25rem; }
.bar { width: 100%; border-radius: .4rem .4rem 0 0; background: #c9d6ea; transition: height .4s ease, background .3s ease; }
.bar.is-hot { background: #d6452b; }
.val { font-size: .8rem; color: #5b6b7d; }
.lab { font-size: .8rem; font-weight: 700; color: #243349; }
@media (max-width: 52rem) { .bars { height: 8rem; } .chart { padding-top: 2.5rem; } }
</style>
<style>
.teloce-chart-annotation { padding: .35rem .6rem; border-radius: .5rem; background: #14213d; color: #fff; font: 600 .8rem system-ui, sans-serif; white-space: nowrap; transform: translateX(-50%); }
</style>
```

Point out each part:

- **`props`.** The chart receives `rows` (the data), `highlight` (the bar index to turn red) and `note` (the text).
- **`computed: max`.** The tallest value, used to scale every bar. `Math.max(1, ...)` avoids dividing by zero.
- **`computed: annotation`.** Returns `null` when there is no note. Otherwise it returns an object, with `x` set to the middle of the highlighted bar.
- **`pct(row)`.** Turns a value into a bar height in percent. It is used in `:style="'height:' + pct(row) + '%'"`.
- **The second `<style>` block has no `scoped`.** The annotation is created by Teloce at runtime, so scoped styles would not reach it. Styling `.teloce-chart-annotation` globally fixes that.
- `transition: height` on `.bar` animates the bars when you edit data later.

## Stage 2: Replace `StoryReader.vel`

The reader now shows the chart next to the beats, and passes the active beat's `highlight` and `note` to it.

**File:** `static/js/StoryReader.vel`

```html
<template>
  <article class="reader">
    <header class="masthead">
      <p class="eyebrow">Data story</p>
      <h1>{{ story.title }}</h1>
      <p class="byline">{{ story.byline }}</p>
    </header>

    <div class="stage" v-scrolly :data-steps="ready ? story.beats.length : 0" @step="active = $event.detail.name">
      <div class="chart-pane">
        <BarChart :rows="story.chart" :highlight="current.highlight" :note="current.note" />
      </div>
      <div class="beats">
        <section v-for="beat in story.beats" :key="beat.id" :data-v-step="beat.name" tabindex="0"
                 :class="beat.name === active ? 'beat is-active' : 'beat'">
          <h2>{{ beat.heading }}</h2>
          <p>{{ beat.body }}</p>
        </section>
      </div>
    </div>
  </article>
</template>
<script>
import BarChart from "./BarChart.vel";

export default {
  components: { BarChart },
  props: { story: Object },
  data() { return { active: "", ready: false }; },
  mounted() { this.ready = true; },
  computed: {
    current() {
      return this.story.beats.find((beat) => beat.name === this.active) || this.story.beats[0]
        || { highlight: -1, note: "" };
    }
  }
};
</script>
<style scoped>
.reader { color: #172033; font: 1.05rem/1.6 Georgia, serif; }
.masthead { padding: clamp(2rem, 6vw, 4rem) 0 1rem; max-width: 46rem; }
.eyebrow { margin: 0; font: 800 .75rem system-ui, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #d6452b; }
h1 { margin: .4rem 0; font-size: clamp(2.2rem, 7vw, 3.8rem); line-height: 1.05; letter-spacing: -.03em; }
.byline { margin: 0; color: #5b6b7d; font-family: system-ui, sans-serif; }
.stage { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 2rem; align-items: start; }
.chart-pane { position: sticky; top: 4.5rem; }
.beat { min-height: 70vh; display: flex; flex-direction: column; justify-content: center; padding: 1rem 1.25rem; border-left: 4px solid #d5dbe6; opacity: .45; transition: opacity .3s, border-color .3s; outline-offset: 4px; }
.beat.is-active { opacity: 1; border-color: #d6452b; }
.beat h2 { margin: 0 0 .5rem; font-size: 1.5rem; }
.beat p { margin: 0; }
@media (max-width: 52rem) {
  .stage { grid-template-columns: 1fr; }
  .chart-pane { top: 3.5rem; z-index: 2; }
  .beat { min-height: 75vh; justify-content: flex-end; padding-bottom: 12vh; background: #f7f8fb; }
}
</style>
```

What changed from lesson 3:

- `import BarChart` and `components: { BarChart }` make `<BarChart>` available.
- A `current` computed value finds the active beat. Before any step is active it falls back to the first beat.
- `<BarChart :rows="story.chart" :highlight="current.highlight" :note="current.note" />` links the story to the chart.
- The `.stage` is now a two-column grid. `.chart-pane` uses `position: sticky` so the chart stays on screen while the beats scroll past.
- On narrow screens the grid becomes one column and the chart sticks to the top.
- The status pill from lesson 3 is gone.

## Run it

Stop the server and start it again so the new files are compiled.

```bash
python app.py
```

Scroll the story:

- Beat 1: no bar is highlighted and there is no note.
- Beat 2: the **2022** bar turns red and the note "Peak: 54k riders" appears above it.
- Beat 3: the **2023** bar turns red and the note changes to "Two routes cut".

Resize the window below about 830 pixels wide. The chart should stay pinned to the top and the text should scroll underneath.

## If something goes wrong

- **The chart is missing.** Check the `import BarChart from "./BarChart.vel";` line and the `components` entry.
- **The note appears but is unstyled.** The second, unscoped `<style>` block in `BarChart.vel` is missing.
- **The note is hidden behind the top bar.** The sticky `top` value in `.chart-pane` is too small.
