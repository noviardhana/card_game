"""
Melatih AI utama beberapa kali lalu membandingkan hasilnya.

    python ulang_latih.py                     3 kali, 80.000 turnamen
    python ulang_latih.py --kali 5 --turnamen 20000

Hasil: ulangan/<waktu>/run_1, run_2, ... dan ulangan/<waktu>/perbandingan.csv
Folder hasil/ dan model/ai_model.pkl dikembalikan seperti semula setelah selesai.
"""
import argparse
import csv
import os
import re
import shutil
import statistics as st
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

AKAR = Path(__file__).resolve().parent
HASIL, MODEL = AKAR / 'hasil', AKAR / 'model' / 'ai_model.pkl'
# nilai t dua sisi 95% untuk derajat bebas 1..9
T95 = (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26)


def jalankan(log, *argumen):
    """Menjalankan main.py; keluaran disimpan ke log dan dikembalikan."""
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'MPLBACKEND': 'Agg'}
    with open(log, 'w', encoding='utf-8') as f:
        kode = subprocess.run([sys.executable, 'main.py', *argumen], cwd=AKAR, env=env,
                              stdout=f, stderr=subprocess.STDOUT).returncode
    if kode:
        raise SystemExit(f'Perintah {argumen[0]} gagal, lihat {log}')
    return log.read_text(encoding='utf-8')


def baca_csv(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def ukuran(folder, teks_evaluasi):
    """Angka penting satu ulangan."""
    data = {}
    profil = {b['profil']: b for b in baca_csv(folder / 'hasil' / 'laporan_profil.csv')}
    ai = profil['AI_Belajar']
    for nama, kolom in (('Win rate training (%)', 'win_rate_persen'),
                        ('Ronde bertahan', 'rata_rata_ronde_bertahan'),
                        ('Fold (%)', 'fold_persen'), ('Call (%)', 'call_persen'),
                        ('Raise (%)', 'raise_persen')):
        data[nama] = float(ai[kolom])

    riwayat = folder / 'hasil' / 'riwayat_training.csv'
    if riwayat.exists():
        akhir = [float(b['win_rate_persen']) for b in baca_csv(riwayat)
                 if b['win_rate_persen'] != 'nan'][-10:]
        if akhir:
            data['Win rate 10 batch terakhir (%)'] = st.mean(akhir)

    skenario = None
    for baris in teks_evaluasi.splitlines():
        judul = re.match(r'=== (.+) ===', baris.strip())
        if judul:
            skenario = judul.group(1)
        laba = re.match(r'AI\s*:\s*([+-][\d.]+)', baris.strip())
        if laba and skenario:
            data[f'Evaluasi: {skenario} (koin/ronde)'] = float(laba.group(1))
    return data


def bandingkan(semua, path):
    kolom = [f'run_{i}' for i in range(1, len(semua) + 1)]
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ukuran', *kolom, 'rata_rata', 'simpangan_baku', 'margin_95'])
        print('\n' + f"{'Ukuran':<52}" + ''.join(f'{k:>9}' for k in kolom) + '     rata ± 95%')
        for nama in semua[0]:
            x = [d[nama] for d in semua if nama in d]
            if len(x) != len(semua):
                continue
            rata = st.mean(x)
            sd = st.stdev(x) if len(x) > 1 else 0.0
            margin = T95[len(x) - 2] * sd / len(x) ** 0.5 if len(x) > 1 else 0.0
            w.writerow([nama, *x, round(rata, 2), round(sd, 2), round(margin, 2)])
            print(f'{nama:<52}' + ''.join(f'{v:>9.2f}' for v in x) + f'{rata:>9.2f} ± {margin:.2f}')
    print(f'\n✓ {path}')


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--kali', type=int, default=3, choices=range(2, 11))
    p.add_argument('--turnamen', type=int, default=80000)
    p.add_argument('--ronde', type=int, default=20000, help='ronde evaluasi per skenario')
    a = p.parse_args()
    if not (AKAR / 'main.py').exists():
        raise SystemExit('Letakkan skrip ini di root proyek (satu folder dengan main.py).')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    induk = AKAR / 'ulangan' / datetime.now().strftime('%Y%m%d_%H%M%S')
    asli = induk / '_asli'
    asli.mkdir(parents=True)
    if HASIL.exists():
        shutil.copytree(HASIL, asli / 'hasil')
    if MODEL.exists():
        shutil.copy2(MODEL, asli / 'ai_model.pkl')

    semua = []
    try:
        for i in range(1, a.kali + 1):
            folder = induk / f'run_{i}'
            folder.mkdir()
            mulai = time.time()
            print(f'[{i}/{a.kali}] training {a.turnamen:,} turnamen...', flush=True)
            # kosongkan agar berkas lama tidak ikut tersalin; gambar HASIL.md tetap ada
            HASIL.mkdir(exist_ok=True)
            for isi in HASIL.iterdir():
                if isi.name != 'laporan':
                    shutil.rmtree(isi) if isi.is_dir() else isi.unlink()
            jalankan(folder / 'latih.log', 'latih', '--turnamen', str(a.turnamen), '--no-show')
            print(f'[{i}/{a.kali}] evaluasi...', flush=True)
            teks = jalankan(folder / 'evaluasi.log', 'evaluasi', '--ronde', str(a.ronde))
            shutil.copy2(MODEL, folder / 'ai_model.pkl')
            shutil.copytree(HASIL, folder / 'hasil', ignore=shutil.ignore_patterns('laporan'))
            semua.append(ukuran(folder, teks))
            print(f'[{i}/{a.kali}] selesai dalam {(time.time() - mulai) / 60:.1f} menit', flush=True)
    finally:
        # kembalikan hasil dan model semula, juga bila dihentikan di tengah jalan
        if (asli / 'hasil').exists():
            shutil.rmtree(HASIL, ignore_errors=True)
            shutil.copytree(asli / 'hasil', HASIL)
        if (asli / 'ai_model.pkl').exists():
            shutil.copy2(asli / 'ai_model.pkl', MODEL)
        if semua:
            bandingkan(semua, induk / 'perbandingan.csv')


if __name__ == '__main__':
    main()
