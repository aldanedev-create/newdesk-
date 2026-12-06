# Lesson 8: Polish and ship

**Goal:** review what you built, fix the gaps that matter before real users arrive, and give viewers ideas to extend it.

## What you built

- A Flask API with validation, server-owned ids and file storage.
- A scrolling reader driven by `v-scrolly` and `v-step`.
- A chart with `v-chart-annotation`.
- An editor using `v-model`, `use:` actions, `$emit` and `queryState`.
- Live updates with `poll`.
- A network layer with `http`, `action`, `createScope` and Flask `ActionRegistry`.

## Security checklist

1. **The editor has no login.** Anyone who opens the app can save changes through `PUT /api/story`, and anyone can call the two actions we marked `public=True`. Before you publish, add authentication to the route, and pass an `authorize=` function to `ActionRegistry(...)` so actions check who is calling.
2. **Text is escaped.** `{{ ... }}` writes text, not HTML, so a beat that contains `<script>` is shown as plain text. Keep it that way: do not use `v-html` on story text. If you ever need rich text, sanitize it on the server first.
3. **The server rebuilds every story.** `clean_story` trims, limits and re-creates the story, so extra fields from a browser are dropped.
4. **Limits.** Headline 120, byline 80, beat heading 80, beat text 600, note 60, chart rows 2 to 12, beats 1 to 12. Change them in one place.
5. **One file, one process.** `story.json` and the in-memory `story` variable are fine for a demo. With several server processes, each would hold its own copy. Use a database for anything bigger.

## Accessibility checklist

- Beats have `tabindex="0"`, so the keyboard can reach them, and focusing one activates it.
- Error messages use `role="alert"` and the banner uses `role="status"`.
- The chart note is a real `aside` with `role="note"`, created by `v-chart-annotation`.
- Colors: check the contrast of any colors you change.

## Going live

Before deploying:

1. Remove `debug=True` from `app.run(...)`, or better, do not use `app.run` in production at all. Run Flask behind a production server.
2. Review the build options in `build.py`. `"dev": True` and `"source_maps": True` are meant for development.
3. Read the repository's production guidance for deployment options: `docs/production.md` and `docs/lessons/06-production.md`.

## Challenges for viewers

1. **Draft and publish.** Add a `published` flag so the Read view shows only the published version while the writer edits a draft.
2. **A second chart type.** Make a line chart component and let each story choose.
3. **Shareable steps.** Use `queryState` so `?step=beat-2` opens the story at that beat. Scrolling to the right beat on load is the extra challenge.
4. **Export.** Add a button that downloads the chart data as CSV. The repository's lesson 44 shows `downloadRowsAsCsv`.
5. **Images.** Give each beat an optional image URL and validate it on the server.
6. **Several stories.** Add `/api/stories` and a list page.
7. **Live editing with sockets.** Teloce also has a `socket` client and a `ChannelHub` on the Python side. They need a server with WebSocket support, such as FastAPI, so they do not fit Flask's development server. Try them if you move the backend to an ASGI framework.

## Recap for the closing minute

- Flask owns the data and the rules.
- `v-scrolly` plus `v-step` turn scrolling into state.
- Your chart is just data and markup. `v-chart-annotation` adds the note.
- Components stay small and talk through props and events.
- `http` and `action` give you timeouts, retries, caching and clear errors without hand-written `fetch` code.
- `poll` brings in live data with no JavaScript.

Thanks for watching. See you in episode 3.
