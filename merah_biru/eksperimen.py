"""Perintah `eksperimen`: bom, duel, lawan, modal, laju."""
import argparse
from .konfigurasi import bulat_positif
import csv
import os
import random
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from . import kartu
from .agen import AgenML
from .latihan import AGRESIF, LAWAN, PASIF, latih, mode_uji, turnamen, ukur
from .penyimpanan import muat_model
from .konfigurasi import *

matplotlib.use('Agg')


FOLDER = os.path.join(HASIL_DIR, 'eksperimen')


def simpan_csv(nama, kolom, baris):
    path = os.path.join(FOLDER, nama + '.csv')
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(kolom)
        w.writerows(baris)
    print('  ' + ' | '.join(kolom))
    for b in baris:
        print('  ' + ' | '.join(str(x) for x in b))
    print(f"  ✓ {path}")


def simpan_png(fig, nama):
    path = os.path.join(FOLDER, nama + '.png')
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"  ✓ {path}")


def grafik_batang(nama, label, nilai, margin, judul, sumbu_x):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(label, nilai, yerr=margin, capsize=5, color='#3498DB', edgecolor='black')
    ax.axhline(0, color='black', linewidth=1)
    ax.set(title=judul, xlabel=sumbu_x, ylabel='Untung AI (koin per ronde)')
    simpan_png(fig, nama)


def eksperimen_bom(args):
    asli = kartu.hitung_skor

    def tanpa_bom(merah, biru):
        # Joker + 10 diperlakukan seperti Joker biasa: kartu x 2
        if {merah, biru} == {'Joker', 10}:
            return 20
        return asli(merah, biru)

    label, baris, distribusi = ['Dengan Bom', 'Tanpa Bom'], [], []
    try:
        for nama, fungsi in zip(label, (asli, tanpa_bom)):
            kartu.hitung_skor = fungsi      # dipakai mesin ronde & peluang_menang
            rata, margin, aksi = ukur(latih(args.latih), args.uji)
            distribusi.append(aksi)
            for kelompok, d in aksi.items():
                baris.append([nama, kelompok, round(rata, 2), round(margin, 2)]
                             + [round(d[a], 1) for a in AKSI_TERSEDIA])
    finally:
        kartu.hitung_skor = asli

    simpan_csv('bom_joker', ['aturan', 'kartu_biru', 'laba_semua_ronde', 'margin_95',
                             'fold_%', 'call_%', 'raise_%'], baris)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    x = np.arange(len(AKSI_TERSEDIA))
    for ax, kelompok, judul in zip(axes, ('semua', 'rawan'),
                                   ('Semua kartu', 'Biru = Joker atau 10')):
        for k, (nama, d) in enumerate(zip(label, distribusi)):
            ax.bar(x + (k - 0.5) * 0.4, [d[kelompok][a] for a in AKSI_TERSEDIA],
                   width=0.4, label=nama)
        ax.set(title=judul, xticks=x, xticklabels=AKSI_TERSEDIA)
        ax.legend()
    axes[0].set_ylabel('Aksi AI (%)')
    simpan_png(fig, 'bom_joker')


def eksperimen_duel(args):
    agen = muat_model() if os.path.exists(MODEL_AI_PATH) else None
    if agen is None:
        print(f"  Model tidak tersedia, melatih AI sementara ({args.latih:,} turnamen)")
        agen = latih(args.latih)

    nama = list(PILIHAN_PROFIL)
    n = len(nama)
    matriks = np.full((n, n), np.nan)
    with mode_uji(agen):
        for i in range(n):
            for j in range(i + 1, n):
                random.seed(i * 100 + j)
                poin = 0.0
                for _ in range(args.duel):
                    juara = turnamen([nama[i], nama[j]], agen)
                    poin += 0.5 if len(juara) == 2 else float(juara[0] == 0)
                matriks[i, j] = 100 * poin / args.duel
                matriks[j, i] = 100 - matriks[i, j]

    simpan_csv('duel', ['profil'] + nama,
               [[p] + ['-' if np.isnan(v) else round(float(v), 1) for v in matriks[i]]
                for i, p in enumerate(nama)])
    fig, ax = plt.subplots(figsize=(9, 7.5))
    gambar = ax.imshow(matriks, cmap='RdYlGn', vmin=0, vmax=100)
    ax.set(xticks=range(n), yticks=range(n), yticklabels=nama,
           title=f'Win rate baris melawan kolom (%), {args.duel:,} duel')
    ax.set_xticklabels(nama, rotation=45, ha='right')
    for i in range(n):
        for j in range(n):
            if i != j:
                ax.text(j, i, f'{matriks[i, j]:.0f}', ha='center', va='center')
    fig.colorbar(gambar, ax=ax)
    simpan_png(fig, 'duel_heatmap')


def eksperimen_lawan(args):
    kelompok = {'Pasif': PASIF, 'Agresif': AGRESIF}
    matriks, baris = np.zeros((2, 2)), []
    for i, (asal, lawan_latih) in enumerate(kelompok.items()):
        agen = latih(args.latih, lawan=lawan_latih)
        for j, (tujuan, lawan_uji) in enumerate(kelompok.items()):
            rata, margin, _ = ukur(agen, args.uji, lawan=lawan_uji)
            matriks[i, j] = rata
            baris.append([asal, tujuan, round(rata, 2), round(margin, 2)])
    simpan_csv('lawan_baru', ['latih_lawan', 'uji_lawan', 'laba', 'margin_95'], baris)
    fig, ax = plt.subplots(figsize=(6, 5))
    fig.colorbar(ax.imshow(matriks, cmap='viridis'), ax=ax, label='Koin per ronde')
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=list(kelompok),
           yticklabels=list(kelompok), xlabel='Diuji melawan',
           ylabel='Dilatih melawan', title='Generalisasi AI')
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f'{matriks[i, j]:+.1f}', ha='center', va='center',
                    color='white', fontweight='bold',
                    bbox={'facecolor': 'black', 'alpha': 0.5})
    simpan_png(fig, 'lawan_baru')


def eksperimen_modal(args):
    daftar, baris = [25, 50, 100, 200], []
    for koin in daftar:
        agen = latih(args.latih, koin_awal=koin)
        rata, m, _ = ukur(agen, args.uji, koin=koin)
        random.seed(2)
        menang = 0.0
        with mode_uji(agen):
            for _ in range(args.duel):
                profil = [random.choice(LAWAN) for _ in range(JUMLAH_PEMAIN)]
                kursi = random.randrange(JUMLAH_PEMAIN)
                profil[kursi] = 'AI_Belajar'
                juara = turnamen(profil, agen, koin)
                menang += (kursi in juara) / len(juara)
        baris.append([koin, round(rata, 2), round(m, 2),
                      round(100 * menang / args.duel, 1)])
    simpan_csv('modal_awal', ['koin_awal', 'laba', 'margin_95', 'win_rate_turnamen_%'], baris)
    # Grafik memakai win rate: untung dalam koin otomatis membesar bersama modal
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar([str(k) for k in daftar], [b[3] for b in baris], color='#3498DB',
           edgecolor='black')
    ax.set(title='Pengaruh modal awal', xlabel='Koin awal',
           ylabel='Win rate turnamen AI (%)')
    simpan_png(fig, 'modal_awal')


def eksperimen_laju(args):
    daftar, baris, nilai, margin = [0.001, 0.01, 0.05, 0.2], [], [], []
    for laju in daftar:
        rata, m, _ = ukur(latih(args.latih, learning_rate=laju), args.uji)
        nilai.append(rata)
        margin.append(m)
        baris.append([laju, round(rata, 2), round(m, 2)])
    simpan_csv('learning_rate', ['learning_rate', 'laba', 'margin_95'], baris)
    grafik_batang('learning_rate', [str(x) for x in daftar], nilai, margin,
                  'Pengaruh learning_rate', 'learning_rate')


SEMUA = {'bom': eksperimen_bom, 'duel': eksperimen_duel, 'lawan': eksperimen_lawan,
         'modal': eksperimen_modal, 'laju': eksperimen_laju}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('nama', nargs='*', help=' / '.join(SEMUA) + ' (kosong = semua)')
    parser.add_argument('--latih', type=bulat_positif, default=20000,
                        help='turnamen training per kondisi')
    parser.add_argument('--uji', type=bulat_positif, default=50000,
                        help='ronde uji per kondisi')
    parser.add_argument('--duel', type=bulat_positif, default=2000,
                        help='turnamen per pasangan (duel) / per modal')
    parser.add_argument('--cepat', action='store_true', help='ukuran kecil untuk uji coba')
    args = parser.parse_args()
    salah = [x for x in args.nama if x not in SEMUA]
    if salah:
        parser.error(f"eksperimen tidak dikenal: {', '.join(salah)}")
    if args.cepat:
        args.latih, args.uji, args.duel = 1000, 5000, 200
    args.uji = max(2, args.uji)

    os.makedirs(FOLDER, exist_ok=True)
    for nama in args.nama or SEMUA:
        print(f"\n=== {nama.upper()} ===", flush=True)
        SEMUA[nama](args)
