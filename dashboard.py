"""
Dashboard web dari isi folder hasil/ dan simulasi/.

  python dashboard.py            membuat hasil/dashboard.html
  python dashboard.py --serve    membuka server lokal; muat ulang untuk data terbaru
"""
import argparse
import base64
import csv
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HASIL = Path('hasil')
CSS = """:root{color-scheme:light dark}body{font-family:system-ui,sans-serif;margin:0 auto;
max-width:1100px;padding:16px}section{margin:32px 0}.gulir{overflow-x:auto}
table{border-collapse:collapse;font-size:14px}td,th{border:1px solid #8886;padding:4px 10px}
img{max-width:100%;background:#fff}nav a{margin-right:12px}svg{width:100%;max-width:700px}"""

# (judul, file CSV, kolom nilai untuk grafik batang atau None)
TABEL = [
    ('Profil pemain', 'laporan_profil.csv', 'win_rate_persen'),
    ('Bluffing', 'laporan_bluffing.csv', None),
    ('Perbandingan agen', 'banding_agen.csv', 'laba'),
    ('Penyetelan DQN (validasi)', 'tuning_dqn.csv', 'laba_validasi'),
    ('Uji beberapa seed', 'banding_seed.csv', 'laba'),
] + [(f'Eksperimen: {n}', f'eksperimen/{n}.csv', None)
     for n in ('bom_joker', 'duel', 'lawan_baru', 'modal_awal', 'learning_rate')]


def baca(path):
    """Baris CSV sampai baris kosong pertama."""
    baris = []
    with open(path, newline='', encoding='utf-8') as f:
        for b in csv.reader(f):
            if not b:
                break
            baris.append(b)
    return baris


def tabel(baris):
    sel = lambda tag, b: ''.join(f'<{tag}>{html.escape(x)}</{tag}>' for x in b)
    isi = ''.join(f'<tr>{sel("td", b)}</tr>' for b in baris[1:])
    return f'<div class="gulir"><table><tr>{sel("th", baris[0])}</tr>{isi}</table></div>'


def batang(baris, kolom):
    k = baris[0].index(kolom)
    data = [(b[0], float(b[k])) for b in baris[1:] if b[k]]
    if not data:
        return ''
    bawah = min(0, min(v for _, v in data))
    rentang = max(0, max(v for _, v in data)) - bawah or 1
    nol = 200 - bawah / rentang * 420
    isi = ''
    for i, (nama, v) in enumerate(data):
        x = 200 + (v - bawah) / rentang * 420
        y = i * 24
        isi += (f'<text x="190" y="{y + 15}" text-anchor="end">{html.escape(nama)}</text>'
                f'<rect x="{min(x, nol):.1f}" y="{y + 3}" width="{abs(x - nol):.1f}" '
                f'height="16" fill="#3498db"/><text x="{max(x, nol) + 6:.1f}" y="{y + 15}">{v:g}</text>')
    return (f'<svg viewBox="0 0 700 {len(data) * 24}" font-size="12" '
            f'fill="currentColor">{isi}</svg>')


def garis(baris, kolom, judul):
    k = baris[0].index(kolom)
    data = [(float(b[0]), float(b[k])) for b in baris[1:] if b[k] != 'nan']
    if len(data) < 2:
        return ''
    x0, x1 = data[0][0], data[-1][0]
    atas = max(v for _, v in data) or 1
    titik = ' '.join(f'{(x - x0) / (x1 - x0) * 680 + 10:.1f},{170 - v / atas * 150:.1f}'
                     for x, v in data)
    return (f'<h3>{judul} (maks {atas:.3g}, turnamen {x0:g} sampai {x1:g})</h3>'
            f'<svg viewBox="0 0 700 180"><polyline points="{titik}" fill="none" '
            f'stroke="#e67e22" stroke-width="2"/><path d="M10 170H690" stroke="#888"/></svg>')


def gambar(path):
    data = base64.b64encode(path.read_bytes()).decode()
    return (f'<figure><img src="data:image/png;base64,{data}" alt="{path.stem}">'
            f'<figcaption>{path.stem}</figcaption></figure>')


def buat_halaman():
    bagian = []
    riwayat = HASIL / 'riwayat_training.csv'
    if riwayat.exists():
        b = baca(riwayat)
        bagian.append(('Training', garis(b, 'win_rate_persen', 'Win rate AI (%)')
                       + garis(b, 'eksplorasi', 'Eksplorasi')))
    for judul, nama, kolom in TABEL:
        path = HASIL / nama
        if path.exists() and len(baris := baca(path)) > 1:
            bagian.append((judul, (batang(baris, kolom) if kolom else '') + tabel(baris)))
    png = sorted(HASIL.glob('*.png')) + sorted(HASIL.glob('*/*.png'))
    png += sorted(Path('simulasi').glob('*.png'))[-1:]      # turnamen God Mode terakhir
    if png:
        bagian.append(('Grafik', ''.join(map(gambar, png))))

    menu = ''.join(f'<a href="#b{i}">{j}</a>' for i, (j, _) in enumerate(bagian))
    isi = ''.join(f'<section id="b{i}"><h2>{j}</h2>{x}</section>'
                  for i, (j, x) in enumerate(bagian))
    kosong = '<p>Belum ada data. Jalankan simulasi_turnamen.py terlebih dahulu.</p>'
    return ('<!doctype html><html lang="id"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Dashboard Merah-Biru</title><style>{CSS}</style>'
            f'<h1>Turnamen Kartu Merah-Biru</h1><nav>{menu}</nav>{isi or kosong}</html>')


class Penangan(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        data = buat_halaman().encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--serve', action='store_true')
    p.add_argument('--port', type=int, default=8000)
    a = p.parse_args()
    if a.serve:
        print(f'Buka http://127.0.0.1:{a.port}  (Ctrl+C untuk berhenti)')
        try:
            ThreadingHTTPServer(('127.0.0.1', a.port), Penangan).serve_forever()
        except KeyboardInterrupt:
            pass
    else:
        HASIL.mkdir(exist_ok=True)
        (HASIL / 'dashboard.html').write_text(buat_halaman(), encoding='utf-8')
        print(f"✓ {HASIL / 'dashboard.html'}")
