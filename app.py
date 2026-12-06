from pathlib import Path
from flask import Flask, render_template
from teloce.build import build_project

ROOT = Path(__file__).parent

app = Flask(__name__, static_folder=str(ROOT / 'dist' / 'static'), template_folder=str(ROOT / 'templates'))

@app.route('/')
def home():
    return render_template('index.html', name='Teloce')

if __name__ == '__main__':
    build_project(ROOT, options={'dev': True, 'source_maps': True})
    app.run(debug=True)