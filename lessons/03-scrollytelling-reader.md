# Lesson 3: The scrollytelling reader

**Goal:** a column of story beats. As you scroll, the beat in the middle of the screen becomes active.

**On camera:** this is the heart of the episode. Show the three pieces: `v-scrolly` on the container, `v-step` on each step, and the `@step` event.

## How the scrolly directives work

- `v-scrolly` goes on a container. It watches the steps inside it.
- Each step carries a **name**. Teloce reads the name from a `v-step` attribute, or from `data-v-step`.
- When a step crosses the middle band of the screen, Teloce marks it active, sets `data-teloce-active-step` on the container and fires a `step` event. `$event.detail.name` is the step's name.
- A step also becomes active when it receives keyboard focus, so keyboard readers can use it too. That is why every step gets `tabindex="0"`.

Because our beats come from a loop, each one gets its name from data: `:data-v-step="beat.name"`.

## Stage 1: Replace `App.vel`

For now the shell only loads the story and shows the reader.

**File:** `static/js/App.vel`

```html
<template>
  <div class="shell">
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="!story && !error" class="loading">Loading story...</p>
    <StoryReader v-if="story" :story="story" />
  </div>
</template>
<script>
import StoryReader from "./StoryReader.vel";

export default {
  components: { StoryReader },
  data() { return { story: null, error: "" }; },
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
    }
  }
};
</script>
<style scoped>
.shell { min-height: 100vh; padding: 0 max(1.25rem, calc((100% - 70rem) / 2)) 4rem; background: #f6f3ee; font-family: system-ui, sans-serif; }
.error { padding: .6rem .8rem; border-radius: .6rem; background: #fdecea; color: #b42318; }
</style>
```

## Stage 2: Create `StoryReader.vel`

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
      <section v-for="beat in story.beats" :key="beat.id" :data-v-step="beat.name" tabindex="0"
               :class="beat.name === active ? 'beat is-active' : 'beat'">
        <h2>{{ beat.heading }}</h2>
        <p>{{ beat.body }}</p>
      </section>
    </div>

    <p class="status">Active step: {{ active }}</p>
  </article>
</template>
<script>
export default {
  props: { story: Object },
  data() { return { active: "", ready: false }; },
  mounted() { this.ready = true; }
};
</script>
<style scoped>
.reader { color: #172033; font: 1.05rem/1.6 Georgia, serif; }
.masthead { padding: clamp(2rem, 6vw, 4rem) 0 1rem; max-width: 46rem; }
.eyebrow { margin: 0; font: 800 .75rem system-ui, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #d6452b; }
h1 { margin: .4rem 0; font-size: clamp(2.2rem, 7vw, 3.8rem); line-height: 1.05; letter-spacing: -.03em; }
.byline { margin: 0; color: #5b6b7d; font-family: system-ui, sans-serif; }
.stage { max-width: 40rem; }
.beat { min-height: 70vh; display: flex; flex-direction: column; justify-content: center; padding: 1rem 1.25rem; border-left: 4px solid #d5dbe6; opacity: .45; transition: opacity .3s, border-color .3s; outline-offset: 4px; }
.beat.is-active { opacity: 1; border-color: #d6452b; }
.beat h2 { margin: 0 0 .5rem; font-size: 1.5rem; }
.beat p { margin: 0; }
.status { position: fixed; right: 1rem; bottom: 1rem; margin: 0; padding: .4rem .8rem; border-radius: 2rem; background: #14213d; color: #fff; font: 600 .8rem system-ui, sans-serif; }
</style>
```

Point out each part:

- `v-for="beat in story.beats"` with `:key="beat.id"` draws one `<section>` per beat.
- `:data-v-step="beat.name"` names the step.
- `@step="active = $event.detail.name"` stores the active name in `active`.
- `:class="beat.name === active ? 'beat is-active' : 'beat'"` styles the active beat.
- The small status pill at the bottom shows `active` so viewers can see it change.

## The `ready` flag

Notice `:data-steps="ready ? story.beats.length : 0"` and `mounted() { this.ready = true; }`.

In testing with teloce-py 0.3.4, `v-scrolly` was attached before the looped beats existed, so it found no steps and never started. A bound attribute that changes after mount makes Teloce re-attach the directive, and now the steps exist. As a bonus, the value changes when you add or remove beats, so the directive re-attaches then too.

This is fixed in the teloce-py source after 0.3.4, so a newer release will not need it. The attribute is harmless to keep, and it keeps the app working on 0.3.4.

## Run it

```bash
python app.py
```

Open `http://127.0.0.1:5000` and scroll. The status pill should change from `beat-1` to `beat-2` to `beat-3`, and the active beat should become bright with a red bar on its left.

Press Tab to move through the beats with the keyboard. Each focused beat becomes active.

## If something goes wrong

- **The pill never changes.** Check that `:data-steps` and the `mounted()` line are both present.
- **The page is blank.** Look for a red error in the browser console. A typo in an import path, such as `./StoryReader.vel`, is the usual cause.
- **Steps flicker between two beats.** The beats are too short. The CSS sets `min-height: 70vh` so only one beat is in the middle band at a time.
