# Episode 2: Build "Newsdesk", a scrollytelling story app

In episode 1 you built a chat app. In this episode you build something a journalist could actually use: **Newsdesk**, a small app where a reporter writes a data story as a series of "beats", and readers scroll through it while a chart changes beside the text.

The backend is **Flask**. The front end is **Teloce-Py** `.vel` components. The star of the episode is the set of Teloce directives made for storytelling.

## What you will build

- **Read view.** A headline, a byline, a sticky bar chart and a column of story beats. As the reader scrolls, the active beat lights up, one bar turns red and a note appears on the chart.
- **Write view.** An editor for the headline, chart data and beats. You can add, reorder and remove beats, pick which bar each beat highlights, and save.
- **Network layer.** The app uses Teloce's `http` and `action` clients for requests, retries, caching and cleanup.
- **Live newsroom.** If a colleague saves a new version, a banner appears in your browser without a refresh.
- **Flask API.** JSON routes that validate and store the story in a file.

## What viewers learn

| Teloce feature | What it does | Lesson |
| --- | --- | --- |
| `v-for` with `:key` | Draws a list of beats and chart bars | 3, 4 |
| `v-scrolly` and `v-step` | Tracks which beat is on screen | 3 |
| `@step` and `$event.detail.name` | Receives the active step | 3 |
| `props`, `computed`, `components` | Splits the app into small components | 4 |
| `v-chart-annotation` | Puts a note on the chart | 4 |
| `v-model` | Two-way form fields | 5 |
| `use:` actions | Small behavior attached to one element | 5 |
| `$emit` | A child tells its parent something happened | 5 |
| `queryState` | Keeps the current view in the URL | 5 |
| `http` client | Fetch with timeouts, retries and clean errors | 6 |
| `action` client and Flask `ActionRegistry` | Named server functions with caching | 6 |
| `createScope` | Cancels requests when a component goes away | 6 |
| `poll` and `poll-target` | Checks the server on a timer | 7 |

## Before you start

- Python 3.10 or newer.
- Episode 1's setup knowledge: a virtual environment and `pip install`.
- These lessons were tested with **teloce-py 0.3.4** built from the project's `main` branch. Run `pip show teloce-py` to see your version. If your installed release is older and the scrolly directives do nothing, install the newest code with `pip install git+https://github.com/aldanedev-create/teloce-py.git`.

## How to follow the lessons

Every code block that belongs in a file starts with a line like this:

**File:** `static/js/App.vel`

Create the file at that path, relative to the project folder, and paste the whole block. When a lesson says **Replace**, the new file replaces the old one completely. Blocks without a **File:** line are commands to run in a terminal.

## The finished project

```text
newsdesk/
├── app.py                  Flask routes and validation
├── build.py                Compiles the .vel files
├── requirements.txt
├── story.json              Created automatically on the first save
├── templates/
│   └── index.html          The page that loads the app
└── static/
    └── js/
        ├── App.vel         The shell: tabs, loading, live banner
        ├── StoryReader.vel The scrolling story
        ├── BarChart.vel    The chart and its annotation
        └── StoryEditor.vel The writing desk
```

`dist/` is created by the build. Never edit it.

## Lessons

1. `01-project-setup.md`: folder, Flask, build, a first component.
2. `02-story-api.md`: the story data and the JSON routes.
3. `03-scrollytelling-reader.md`: `v-scrolly`, `v-step` and the reading experience.
4. `04-chart-and-annotations.md`: the chart component and `v-chart-annotation`.
5. `05-the-editor.md`: forms, `use:` actions, events and URL state.
6. `06-network-apis.md`: `http`, `action`, `createScope` and Flask actions.
7. `07-live-newsroom.md`: `poll` and the "newer version" banner.
8. `08-polish-and-ship.md`: security, accessibility, going live and challenges.

## Suggested video chapters

| Chapter | Lesson | Rough length |
| --- | --- | --- |
| The idea and the demo | 0 | 3 min |
| Setup and first render | 1 | 6 min |
| The Flask API | 2 | 8 min |
| Scrollytelling | 3 | 10 min |
| Chart and annotations | 4 | 10 min |
| The editor | 5 | 14 min |
| Network APIs | 6 | 12 min |
| Live updates | 7 | 6 min |
| Wrap-up and challenges | 8 | 4 min |
