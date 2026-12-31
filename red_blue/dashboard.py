"""The `dashboard` command: a web page built from results/ and simulations/."""
import argparse
import base64
import csv
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RESULTS_DIR_PATH = Path('results')
CSS = """:root{color-scheme:light dark}body{font-family:system-ui,sans-serif;margin:0 auto;
max-width:1100px;padding:16px}section{margin:32px 0}.gulir{overflow-x:auto}
table{border-collapse:collapse;font-size:14px}td,th{border:1px solid #8886;padding:4px 10px}
img{max-width:100%;background:#fff}nav a{margin-right:12px}svg{width:100%;max-width:700px}svg.batang{min-width:560px}"""

# (title, CSV file, value column for the bar chart, or None)
TABLES = [
    ('Player profiles', 'profile_report.csv', 'win_rate_percent'),
    ('Bluffing', 'bluff_report.csv', None),
    ('Agent comparison', 'agent_comparison.csv', 'profit'),
    ('DQN tuning (validation)', 'dqn_tuning.csv', 'validation_profit'),
    ('Multi-seed test', 'seed_comparison.csv', 'profit'),
] + [(f'Experiment: {n}', f'eksperimen/{n}.csv', None)
     for n in ('joker_bomb', 'duel', 'new_opponents', 'starting_stake', 'learning_rate')]


def read_rows(path):
    """CSV rows up to the first empty row."""
    rows = []
    with open(path, newline='', encoding='utf-8') as f:
        for b in csv.reader(f):
            if not b:
                break
            rows.append(b)
    return rows


def render_table(rows):
    sel = lambda tag, b: ''.join(f'<{tag}>{html.escape(x)}</{tag}>' for x in b)
    content = ''.join(f'<tr>{sel("td", b)}</tr>' for b in rows[1:])
    return f'<div class="gulir"><table><tr>{sel("th", rows[0])}</tr>{content}</table></div>'


def bar_chart(rows, column):
    k = rows[0].index(column)
    data = [(b[0], float(b[k])) for b in rows[1:] if b[k]]
    if not data:
        return ''
    lower_bound = min(0, min(v for _, v in data))
    span = max(0, max(v for _, v in data)) - lower_bound or 1
    zero_x = 200 - lower_bound / span * 420
    content = ''
    for i, (name, v) in enumerate(data):
        x = 200 + (v - lower_bound) / span * 420
        y = i * 24
        content += (f'<text x="190" y="{y + 15}" text-anchor="end">{html.escape(name)}</text>'
                f'<rect x="{min(x, zero_x):.1f}" y="{y + 3}" width="{abs(x - zero_x):.1f}" '
                f'height="16" fill="#3498db"/><text x="{max(x, zero_x) + 6:.1f}" y="{y + 15}">{v:g}</text>')
    return (f'<div class="gulir"><svg class="batang" viewBox="0 0 700 {len(data) * 24}" '
            f'font-size="13" fill="currentColor">{content}</svg></div>')


def line_chart(rows, column, heading):
    k = rows[0].index(column)
    data = [(float(b[0]), float(b[k])) for b in rows[1:] if b[k] != 'nan']
    if len(data) < 2:
        return ''
    x0, x1 = data[0][0], data[-1][0]
    upper_bound = max(v for _, v in data) or 1
    point_list = ' '.join(f'{(x - x0) / (x1 - x0) * 680 + 10:.1f},{170 - v / upper_bound * 150:.1f}'
                     for x, v in data)
    return (f'<h3>{heading} (max {upper_bound:.3g}, tournaments {x0:g} to {x1:g})</h3>'
            f'<svg viewBox="0 0 700 180"><polyline points="{point_list}" fill="none" '
            f'stroke="#e67e22" stroke-width="2"/><path d="M10 170H690" stroke="#888"/></svg>')


def image(path):
    data = base64.b64encode(path.read_bytes()).decode()
    return (f'<figure><img src="data:image/png;base64,{data}" alt="{path.stem}">'
            f'<figcaption>{path.stem}</figcaption></figure>')


def build_page():
    section = []
    history = RESULTS_DIR_PATH / 'training_history.csv'
    if history.exists():
        b = read_rows(history)
        section.append(('Training', line_chart(b, 'win_rate_percent', 'AI win rate (%)')
                       + line_chart(b, 'exploration', 'Exploration')))
    for heading, name, column in TABLES:
        path = RESULTS_DIR_PATH / name
        if path.exists() and len(rows := read_rows(path)) > 1:
            section.append((heading, (bar_chart(rows, column) if column else '') + render_table(rows)))
    png = sorted(RESULTS_DIR_PATH.glob('*.png')) + sorted(RESULTS_DIR_PATH.glob('*/*.png'))
    png += sorted(Path('simulations').glob('*.png'))[-1:]      # latest God Mode tournament
    if png:
        section.append(('Charts', ''.join(map(image, png))))

    menu = ''.join(f'<a href="#b{i}">{j}</a>' for i, (j, _) in enumerate(section))
    content = ''.join(f'<section id="b{i}"><h2>{j}</h2>{x}</section>'
                  for i, (j, x) in enumerate(section))
    empty_message = '<p>No data yet. Run main.py train first.</p>'
    return ('<!doctype html><html lang="en-GB"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Red-Blue Dashboard</title><style>{CSS}</style>'
            f'<h1>Red-Blue Card Tournament</h1><nav>{menu}</nav>{content or empty_message}</html>')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        data = build_page().encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--serve', action='store_true')
    p.add_argument('--port', type=int, default=8000)
    a = p.parse_args()
    if a.serve:
        print(f'Open http://127.0.0.1:{a.port}  (Ctrl+C to stop)')
        try:
            ThreadingHTTPServer(('127.0.0.1', a.port), Handler).serve_forever()
        except KeyboardInterrupt:
            pass
    else:
        RESULTS_DIR_PATH.mkdir(exist_ok=True)
        (RESULTS_DIR_PATH / 'dashboard.html').write_text(build_page(), encoding='utf-8')
        print(f"✓ {RESULTS_DIR_PATH / 'dashboard.html'}")
