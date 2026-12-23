"""Perintah `evaluasi`: untung AI per ronde dibanding strategi acuan."""
from .agen import AgenML
from .konfigurasi import *
from .konfigurasi import bulat_positif
from .penyimpanan import muat_model
from .ronde import mainkan_ronde
import argparse
import csv
import os
import random
import matplotlib.pyplot as plt
import numpy as np

class Tetap(AgenML):
    """Acuan: selalu memilih aksi yang sama."""
    def __init__(self, aksi):
        super().__init__(aksi, exploration_rate=0)
        self.aksi = aksi

    def pilih_aksi(self, state, legal=AKSI_AI):
        return self.aksi

    def belajar(self, *args):
        pass


SKENARIO = {
    '100 koin, ronde 10, tren netral': {},
    '25 koin': {'koin': 25},
    '50 koin': {'koin': 50},
    'Ronde 1-5': {'ronde_ke': (1, 5)},
    'Tren agresif': {'tren': 'aggressive'},
    'Tren pasif': {'tren': 'passive'},
}


def uji(agen, jumlah_ronde, koin=KOIN_AWAL, ronde_ke=(10, 10), tren='neutral'):
    """Mengembalikan daftar untung/rugi AI per ronde."""
    lawan = [p for p in PILIHAN_PROFIL if p != 'AI_Belajar']
    hasil = []
    for nomor in range(jumlah_ronde):
        random.seed(nomor)                   # meja & kartu sama untuk semua agen
        profil = [random.choice(lawan) for _ in range(JUMLAH_PEMAIN)]
        kursi = random.randrange(JUMLAH_PEMAIN)
        profil[kursi] = 'AI_Belajar'
        merah = random.sample(DECK_DASAR, JUMLAH_PEMAIN)
        biru = random.sample(DECK_DASAR, JUMLAH_PEMAIN)
        sebelum = random.randrange(JUMLAH_PEMAIN)
        ke = random.randint(*ronde_ke)
        agen.mulai_meja()
        r = mainkan_ronde(profil, [koin] * JUMLAH_PEMAIN,
                            [True] * JUMLAH_PEMAIN, merah, biru, agen,
                            ke, tren, pertama_sebelumnya=sebelum)
        hasil.append(r['laba'][kursi])
    return hasil


def ringkas(x):
    n = len(x)
    rata = sum(x) / n
    var = sum((v - rata) ** 2 for v in x) / (n - 1)
    return rata, 1.96 * (var / n) ** 0.5


def simpan_hasil(rekap, folder=HASIL_DIR):
    """
    Menyimpan evaluasi ke evaluasi.csv dan evaluasi.png.
    rekap: {skenario: {strategi: (rata-rata, setengah selang 95%)}}
    """
    os.makedirs(folder, exist_ok=True)
    path_csv = os.path.join(folder, 'evaluasi.csv')
    with open(path_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['skenario', 'strategi', 'koin_per_ronde', 'margin_95'])
        for nama, data in rekap.items():
            for strategi, (rata, margin) in data.items():
                w.writerow([nama, strategi, round(rata, 2), round(margin, 2)])

    x = np.arange(len(rekap))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    warna = {'AI': '#C0392B', 'Selalu call': '#2C6FBB', 'Selalu fold': '#A8B0B8'}
    for geser, (strategi, w_) in zip((-0.27, 0, 0.27), warna.items()):
        ax.bar(x + geser, [d[strategi][0] for d in rekap.values()], 0.27,
               yerr=[d[strategi][1] for d in rekap.values()], label=strategi, color=w_)
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace(', ', '\n') for n in rekap], fontsize=8)
    ax.set(title='Evaluasi Enam Skenario', ylabel='koin/ronde')
    ax.legend(ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.18))
    path_png = os.path.join(folder, 'evaluasi.png')
    fig.savefig(path_png, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"\n✓ Grafik disimpan ke: {path_png}")
    print(f"✓ CSV disimpan ke: {path_csv}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ronde', type=bulat_positif, default=20000)
    parser.add_argument('--model', default=MODEL_AI_PATH)
    args = parser.parse_args()
    n = max(2, args.ronde)

    agen = muat_model(args.model)
    if agen is None:
        raise SystemExit(1)
    agen.exploration_rate = 0.0
    agen.beku = True                         # jangan belajar saat diuji
    PELUANG_BLUFF['AI_Belajar'] = 0.0

    rekap = {}
    for nama, opsi in SKENARIO.items():
        dasar = uji(agen, n, **opsi)
        print(f"\n=== {nama} ===")
        rekap[nama] = {'AI': ringkas(dasar)}
        print("AI           : {:+.2f} ± {:.2f} koin/ronde".format(*rekap[nama]['AI']))
        for aksi in ('call', 'fold'):
            acuan = uji(Tetap(aksi), n, **opsi)
            rekap[nama]['Selalu ' + aksi] = ringkas(acuan)
            print("Selalu {:<6}: {:+.2f} ± {:.2f} koin/ronde".format(
                aksi, *rekap[nama]['Selalu ' + aksi]))
            print("  AI - acuan : {:+.2f} ± {:.2f}".format(
                *ringkas([a - b for a, b in zip(dasar, acuan)])))

    simpan_hasil(rekap)
