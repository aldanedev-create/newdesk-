# Lesson 1: Project setup

**Goal:** a Flask server that serves a page, and a compiled Teloce component showing "Newsdesk" on screen.

**On camera:** explain that Flask serves the page and the JSON, and Teloce compiles `.vel` files into browser JavaScript.

## Stage 1: Create the folder and environment

Run these in a terminal.

```bash
mkdir newsdesk
cd newsdesk
python -m venv .venv
```

Activate the environment.

```bash
# macOS and Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Create the folders you will need.

```bash
mkdir templates
mkdir static
mkdir static/js
```

## Stage 2: Dependencies

Create `requirements.txt` in the project root.

**File:** `requirements.txt`

```text
Flask>=3.0,<4
teloce-py
```

Install them.

```bash
pip install -r requirements.txt
```

## Stage 3: The build script

`build.py` compiles every `.vel` file under `static/js` into `dist/`. It is the same script you used in episode 1.

**File:** `build.py`

```python
from pathlib import Path
from teloce.build import build_project

if __name__ == "__main__":
    result = build_project(Path(__file__).resolve().parent, options={"dev": True, "source_maps": True})
    print(f"Compiled {result['compiled']} component(s)")
```

## Stage 4: The page

Flask sends this page. It mounts the compiled `App` component into `#app`.

**File:** `templates/index.html`

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>html, body { margin: 0; }</style>
  <title>Newsdesk</title>
</head>
<body>
  <div id="app"></div>
  <script type="module">
    import { mount } from "{{ url_for('static', filename='js/App.js') }}";
    mount("#app");
  </script>
</body>
</html>
```

## Stage 5: A minimal Flask app

We start small and grow `app.py` in the next lesson.

**File:** `app.py`

```python
from pathlib import Path

from flask import Flask, render_template

PROJECT_ROOT = Path(__file__).resolve().parent

app = Flask(
    __name__,
    static_folder=str(PROJECT_ROOT / "dist" / "static"),
    template_folder=str(PROJECT_ROOT / "templates"),
)


@app.get("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    from build import build_project

    build_project(PROJECT_ROOT, options={"dev": True, "source_maps": True})
    app.run(debug=True, port=5000)
```

## Stage 6: The first component

**File:** `static/js/App.vel`

```html
<template>
  <main class="hello">
    <h1>{{ title }}</h1>
    <p>Flask and Teloce-Py are connected.</p>
  </main>
</template>
<script>
export default {
  data() { return { title: "Newsdesk" }; }
};
</script>
<style scoped>
.hello { padding: 3rem; font-family: system-ui, sans-serif; }
</style>
```

## Run it

```bash
python app.py
```

Open `http://127.0.0.1:5000`. You should see **Newsdesk** and the line "Flask and Teloce-Py are connected."

## If something goes wrong

- **Blank page.** Open the browser console. A 404 for `App.js` means the build did not run: run `python build.py` and look for `Compiled 1 component(s)`.
- **`ModuleNotFoundError: teloce`.** The virtual environment is not active, or `pip install` did not finish.
- **Changes do not show.** The build runs when `app.py` starts. After editing a `.vel` file, stop the server and run `python app.py` again, or run `python build.py` and refresh.
