# Teloce-Py Episode 2: Newsdesk

Build **Newsdesk**, a scrollytelling data-story app. A reporter writes a story as a series of "beats", and readers scroll through it while a chart changes beside the text.

**Backend:** Flask · **Frontend:** [Teloce-Py](https://github.com/aldanedev-create/teloce-py) `.vel` components

📺 **Watch the video:** [ADD YOUR VIDEO LINK HERE](https://youtube.com/)

![Newsdesk demo: scrolling the story highlights a bar and shows a chart note](demo.gif)

## What you build

- **Read view:** a headline, byline, sticky bar chart and a column of story beats. As you scroll, the active beat lights up, one bar turns red and a note appears on the chart.
- **Write view:** an editor for the headline, chart data and beats. Add, reorder and remove beats, pick which bar each beat highlights, and save.
- **Network layer:** Teloce's `http` and `action` clients handle requests, retries, caching and cleanup.
- **Live newsroom:** when a colleague saves a new version, a banner appears in your browser without a refresh.
- **Flask API:** JSON routes that validate the story and store it in a file.

## What you'll learn

| Teloce feature | What it does | Lesson |
| --- | --- | --- |
| `v-for` with `:key` | Draws the beats and chart bars | 3, 4 |
| `v-scrolly` and `v-step` | Tracks which beat is on screen | 3 |
| `@step` and `$event.detail.name` | Receives the active step | 3 |
| `props`, `computed`, `components` | Splits the app into small components | 4 |
| `v-chart-annotation` | Puts a note on the chart | 4 |
| `v-model` | Two-way form fields | 5 |
| `use:` actions | Small behavior attached to one element | 5 |
| `$emit` | A child tells its parent something happened | 5 |
| `queryState` | Keeps the current view in the URL | 5 |
| `http` client | Fetch with timeouts, retries and clean errors | 6 |
| `action` client + Flask `ActionRegistry` | Named server functions with caching | 6 |
| `createScope` | Cancels requests when a component goes away | 6 |
| `poll` and `poll-target` | Checks the server on a timer, no JS needed | 7 |

## Quick start (finished project)

Requires **Python 3.10+**.

```bash
cd final-project
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>.

`python app.py` compiles the `.vel` files into `dist/` and starts the server. After editing a `.vel` file, restart it or run `python build.py` and refresh.

> Tested with **teloce-py 0.3.4** built from the project's `main` branch. Check yours with `pip show teloce-py`. If the scrolly directives do nothing, install the newest code:
>
> ```bash
> pip install git+https://github.com/aldanedev-create/teloce-py.git
> ```

## Start from scratch

The video starts from Teloce's project generator instead of an empty folder:

```bash
teloce create newsdesk --template flask
cd newsdesk
```

This scaffolds a Flask project with `app.py`, `templates/index.html`, `static/js/App.vel`, `requirements.txt`, `teloce.config.json`, and the AI-assistant files (`AGENTS.md`, `CLAUDE.md`, `docs/teloce/`). Then follow the lessons, replacing the generated files with the ones in each lesson.

Useful flags: `--no-install` (skip dependency install), `--no-git`, `--no-ai-docs`. Lesson 1 shows the same setup done by hand if you'd rather see every file get created.

## Follow along step by step

Start with [`00-overview.md`](00-overview.md), then work through the lessons in order. Each code block starts with a **File:** line telling you where to put it.

| # | Lesson | Topic |
| --- | --- | --- |
| 1 | [`01-project-setup.md`](lessons/01-project-setup.md) | Folder, Flask, build, a first component |
| 2 | [`02-story-api.md`](lessons/00-overview.md02-story-api.md) | The story data and JSON routes |
| 3 | [`03-scrollytelling-reader.md`](lessons/03-scrollytelling-reader.md) | `v-scrolly`, `v-step` and the reading experience |
| 4 | [`04-chart-and-annotations.md`](lessons/04-chart-and-annotations.md) | The chart component and `v-chart-annotation` |
| 5 | [`05-the-editor.md`](lessons/05-the-editor.md) | Forms, `use:` actions, events and URL state |
| 6 | [`06-network-apis.md`](lessons/06-network-apis.md) | `http`, `action`, `createScope` and Flask actions |
| 7 | [`07-live-newsroom.md`](lessons/07-live-newsroom.md) | `poll` and the "newer version" banner |
| 8 | [`08-polish-and-ship.md`](lessons/08-polish-and-ship.md) | Security, accessibility, going live, challenges |

## Project structure

```text
final-project/
├── app.py                  Flask routes and validation
├── build.py                Compiles the .vel files
├── requirements.txt
├── story.json              Created automatically on first save
├── templates/
│   └── index.html          The page that loads the app
└── static/js/
    ├── App.vel             Shell: tabs, loading, live banner
    ├── StoryReader.vel     The scrolling story
    ├── BarChart.vel        The chart and its annotation
    └── StoryEditor.vel     The writing desk
```

`dist/` is generated by the build. Never edit it.

## API

| Method | Route | Description |
| --- | --- | --- |
| `GET` | `/api/story` | Fetch the current story |
| `PUT` | `/api/story` | Validate and save the story |
| `GET` | `/api/ticker` | Last-updated time plus beat and word counts (polled every 5s) |
| `POST` | `/_teloce/actions/...` | Teloce actions: `story.stats`, `story.check_headline` |

## Before you deploy

This is a demo app. Before putting it online:

- **Add authentication.** `PUT /api/story` and the two `public=True` actions have no login.
- **Remove `debug=True`** and run Flask behind a production server.
- **Turn off dev build options** (`dev` and `source_maps`) in `build.py`.
- **Use a database** instead of `story.json` if you run more than one process.

See [lesson 8](08-polish-and-ship.md) for the full security and accessibility checklists.

## Challenges

1. **Draft and publish:** add a `published` flag so readers only see the published version.
2. **A second chart type:** build a line chart component and let each story choose.
3. **Shareable steps:** use `queryState` so `?step=beat-2` opens the story at that beat.
4. **Export:** a button that downloads the chart data as CSV.
5. **Images:** an optional image URL per beat, validated on the server.
6. **Several stories:** add `/api/stories` and a list page.
7. **Live editing with sockets:** move to an ASGI backend such as FastAPI and try Teloce's `socket` client.

## Using AI assistants

`final-project/` includes `AGENTS.md`, `CLAUDE.md` and `docs/teloce/`, generated with `teloce ai-docs`, so tools like Claude Code can write correct Teloce code against the real docs.

## Series

- **Episode 1:** a chat app
- **Episode 2:** Newsdesk (this repo)
- **Episode 3:** coming soon

## License

Add your license here (e.g. MIT).
