"""
Menyetel DQN dan membandingkannya dengan Q-Learning pada beberapa seed.

Tahap 1: tiap konfigurasi dilatih dan dinilai pada data validasi.
Tahap 2: DQN terbaik, DQN bawaan, dan Q-Learning dilatih ulang dengan seed
         baru, lalu dinilai pada data uji yang belum pernah dipakai.

Pakai: python tala_dqn.py [--turnamen 20000] [--seed 5] [--cepat]
"""
import argparse
import csv
import os
from functools import partial
from multiprocessing import Pool

import numpy as np

from merah_biru.agen import AgenDQN, AgenML
from merah_biru.konfigurasi import HASIL_DIR
from merah_biru.latihan import latih, ukur_sesi
from merah_biru.util import bulat_positif

# hapus file ini jika kode permainan atau agen diubah
CACHE = os.path.join(HASIL_DIR, 'tala_cache.csv')

KANDIDAT = {
    'bawaan': {},
    'lr_kecil': {'learning_rate': 0.0003},
    'lr_besar': {'learning_rate': 0.003},
    'neuron_32': {'neuron': 32},
    'neuron_128': {'neuron': 128},
    'batch_256': {'batch': 256},
    'sering_latih': {'latih_tiap': 2},
    'eksplorasi_cepat_turun': {'exploration_decay': 0.99998},
}
# nilai t dua sisi 95% untuk derajat bebas 1..9
T95 = (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26)


def satu(tugas):
    """Melatih satu agen dan mengembalikan untung rata-ratanya."""
    nama, seed, turnamen, sesi, awal = tugas
    buat = AgenML if nama == 'q' else partial(AgenDQN, seed=seed, **KANDIDAT[nama])
    agen = latih(turnamen, seed=seed, buat=buat)
    return nama, seed, ukur_sesi(agen, sesi, awal=awal)[0]


def jalankan(pool, nama, seeds, turnamen, sesi, awal):
    """Menjalankan tugas; yang sudah ada di cache tidak diulang."""
    tugas = [(n, s, turnamen, sesi, awal) for n in nama for s in seeds]
    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding='utf-8') as f:
            cache = {tuple(b[:-1]): float(b[-1]) for b in csv.reader(f)}
    kunci = lambda t: tuple(str(x) for x in t)
    for n, s, laba in pool.imap(satu, [t for t in tugas if kunci(t) not in cache]):
        print(f"  {n:<24} seed {s:<4} {laba:+.2f}", flush=True)
        t = (n, s, turnamen, sesi, awal)
        cache[kunci(t)] = laba
        with open(CACHE, 'a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow([*t, laba])
    return {n: [cache[kunci(t)] for t in tugas if t[0] == n] for n in nama}


def simpan(nama_file, kolom, baris):
    path = os.path.join(HASIL_DIR, nama_file)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(kolom)
        w.writerows(baris)
    print(f"✓ {path}")


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--turnamen', type=bulat_positif, default=20000)
    p.add_argument('--seed', type=int, default=5, choices=range(2, 11),
                   help='jumlah seed tahap 2')
    p.add_argument('--sesi', type=bulat_positif, default=1000)
    p.add_argument('--cepat', action='store_true')
    a = p.parse_args()
    if a.cepat:
        a.turnamen, a.seed, a.sesi = 500, 2, 50
    a.sesi = max(2, a.sesi)

    with Pool() as pool:
        print("Tahap 1: validasi")
        val = jalankan(pool, list(KANDIDAT), (1, 2), a.turnamen, a.sesi, 0)
        simpan('tuning_dqn.csv', ['konfigurasi', 'laba_validasi'],
               [[n, round(float(np.mean(v)), 2)] for n, v in val.items()])
        terbaik = max(val, key=lambda n: np.mean(val[n]))
        print(f"Terbaik: {terbaik}\n\nTahap 2: uji")
        nama = list(dict.fromkeys(['q', 'bawaan', terbaik]))
        uji = jalankan(pool, nama, range(100, 100 + a.seed), a.turnamen,
                       a.sesi, 1_000_000)

    label = {'q': 'Q-Learning', 'bawaan': 'DQN bawaan'}
    baris = []
    for n, v in uji.items():
        margin = T95[len(v) - 2] * np.std(v, ddof=1) / len(v) ** 0.5
        baris.append([label.get(n, f'DQN {n}'), len(v), round(float(np.mean(v)), 2),
                      round(float(margin), 2)])
        print(f"{baris[-1][0]:<30} {baris[-1][2]:+.2f} ± {baris[-1][3]:.2f}")
    simpan('banding_seed.csv', ['agen', 'jumlah_seed', 'laba', 'margin_95'], baris)
