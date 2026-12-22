"""Agen lanjutan: multi-agent, perbandingan agen, dan penyetelan DQN."""
from .agen import AgenDQN, AgenML, AgenModelLawan
from .konfigurasi import HASIL_DIR, JUMLAH_PEMAIN, bulat_positif
from .latihan import LAWAN, latih, turnamen, ukur_sesi
from .penyimpanan import cadangkan_model
import random
import argparse
import csv
import os
from functools import partial
import numpy as np
from multiprocessing import Pool

def latih_multi_agen(jumlah, n_agen=4, buat=AgenML, seed=1):
    """
    Independent learners: tiap agen punya model sendiri dan menghadapi agen
    lain yang juga terus berubah. Kursi sisanya diisi pemain berbasis aturan.

    Mengembalikan (daftar_agen, jumlah_juara_per_agen).
    """
    if not 2 <= n_agen <= JUMLAH_PEMAIN:
        raise ValueError(f"n_agen harus 2 sampai {JUMLAH_PEMAIN}")
    random.seed(seed)
    daftar = [buat(f'Agen{i}') for i in range(n_agen)]
    juara = [0.0] * n_agen
    for _ in range(jumlah):
        kursi = random.sample(range(JUMLAH_PEMAIN), n_agen)
        profil = [random.choice(LAWAN) for _ in range(JUMLAH_PEMAIN)]
        for k in kursi:
            profil[k] = 'AI_Belajar'
        pemenang = turnamen(profil, dict(zip(kursi, daftar)))
        for i, k in enumerate(kursi):
            if k in pemenang:
                juara[i] += 1 / len(pemenang)
    return daftar, juara


# nilai t dua sisi 95% untuk derajat bebas 1..9
BANTUAN_AGEN = """Melatih agen lanjutan.

  python main.py agen dqn        Deep Q-Network        -> ai_model_dqn.pkl
  python main.py agen lawan      Opponent modeling     -> ai_model_lawan.pkl
  python main.py agen marl       Multi-agent RL        -> ai_model_marl_N.pkl
  python main.py agen banding    Latih semua & bandingkan (tabel CSV)"""
BANTUAN_TALA = """Menyetel DQN dan membandingkannya dengan Q-Learning pada beberapa seed.

Tahap 1: tiap konfigurasi dilatih dan dinilai pada data validasi.
Tahap 2: DQN terbaik, DQN bawaan, dan Q-Learning dilatih ulang dengan seed
         baru, lalu dinilai pada data uji yang belum pernah dipakai.

Pakai: python main.py tala [--turnamen 20000] [--seed 5] [--cepat]"""
T95 = (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26)
KELAS = {'q': AgenML, 'dqn': AgenDQN, 'lawan': AgenModelLawan}


def simpan(agen, path):
    cadangkan_model(path)
    agen.simpan_model(path)


def latih_satu(jenis, args, seed):
    if jenis == 'marl':
        daftar, juara = latih_multi_agen(args.turnamen, args.agen, seed=seed)
        for i, agen in enumerate(daftar):
            if seed == 1:
                simpan(agen, f'ai_model_marl_{i}.pkl')
            print(f"  {agen.nama}: juara {100 * juara[i] / args.turnamen:.1f}% turnamen")
        return daftar[max(range(len(daftar)), key=juara.__getitem__)]
    buat = partial(AgenDQN, seed=seed) if jenis == 'dqn' else KELAS[jenis]
    agen = latih(args.turnamen, seed=seed, buat=buat)
    if jenis != 'q' and seed == 1:        # ai_model.pkl utama tidak diubah
        simpan(agen, f'ai_model_{jenis}.pkl')
    return agen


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


def simpan_tabel(nama_file, kolom, baris):
    path = os.path.join(HASIL_DIR, nama_file)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(kolom)
        w.writerows(baris)
    print(f"✓ {path}")


def main_agen():
    parser = argparse.ArgumentParser(description=BANTUAN_AGEN,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('jenis', choices=['dqn', 'lawan', 'marl', 'banding'])
    parser.add_argument('--turnamen', type=bulat_positif, default=20000)
    parser.add_argument('--agen', type=int, default=4, choices=range(2, 9),
                        help='jumlah agen untuk marl')
    parser.add_argument('--sesi', type=bulat_positif, default=2000,
                        help='sesi uji (30 ronde per sesi)')
    parser.add_argument('--seed', type=int, default=3, choices=range(2, 11),
                        help='jumlah seed training')
    args = parser.parse_args()

    baris = []
    for jenis in ['q', 'lawan', 'dqn', 'marl'] if args.jenis == 'banding' else [args.jenis]:
        print(f"\n=== {jenis.upper()}: {args.turnamen:,} turnamen ===", flush=True)
        nilai = []
        for seed in range(1, args.seed + 1):
            agen = latih_satu(jenis, args, seed)
            # data uji terpisah dari yang dipakai saat menyetel
            nilai.append(ukur_sesi(agen, max(2, args.sesi), awal=2_000_000)[0])
            print(f"  seed {seed}: {nilai[-1]:+.2f}", flush=True)
        rata = float(np.mean(nilai))
        margin = float(T95[len(nilai) - 2] * np.std(nilai, ddof=1) / len(nilai) ** 0.5)
        print(f"  Untung lawan pemain aturan: {rata:+.2f} ± {margin:.2f} koin/ronde")
        baris.append([jenis, args.turnamen, args.seed, round(rata, 2), round(margin, 2)])

    if args.jenis == 'banding':
        path = os.path.join(HASIL_DIR, 'banding_agen.csv')
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['agen', 'turnamen_latih', 'jumlah_seed', 'laba', 'margin_95'])
            w.writerows(baris)
        print(f"\n✓ {path}")


def main_tala():
    p = argparse.ArgumentParser(description=BANTUAN_TALA,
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
        simpan_tabel('tuning_dqn.csv', ['konfigurasi', 'laba_validasi'],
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
    simpan_tabel('banding_seed.csv', ['agen', 'jumlah_seed', 'laba', 'margin_95'], baris)
