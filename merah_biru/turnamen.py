"""Training: turnamen, statistik, dan perintah `latih`."""
from .konfigurasi import bulat_positif as _bulat_positif
from .laporan import *
from .penyimpanan import cadangkan_model
from .ronde import putar_meja
import random
from . import kartu
from .agen import AgenML
from .konfigurasi import *
import argparse

def jalankan_satu_turnamen(agen_cerdas):
    """
    Menjalankan satu turnamen 8 pemain hingga tersisa satu pemain.
    Sekaligus mencatat statistik bluffing & kemunculan Bom Joker.
    """
    koin_pemain = [KOIN_AWAL] * JUMLAH_PEMAIN
    pemain_aktif = [True] * JUMLAH_PEMAIN
    profil_pemain = [random.choice(PILIHAN_PROFIL) for _ in range(JUMLAH_PEMAIN)]
    ronde_bertahan = [0] * JUMLAH_PEMAIN
    aksi_pemain = [{'fold': 0, 'call': 0, 'raise': 0} for _ in range(JUMLAH_PEMAIN)]

    # --- Tracking: Bluffing & Bom Joker ---
    bluff_attempt = [0] * JUMLAH_PEMAIN        # jumlah kali profil ini bluff
    bluff_menang = [0] * JUMLAH_PEMAIN         # jumlah kali bluff berujung menang ronde
    raise_asli_sum = [0] * JUMLAH_PEMAIN       # total nilai raise JUJUR (bukan bluff)
    raise_asli_count = [0] * JUMLAH_PEMAIN
    raise_bluff_sum = [0] * JUMLAH_PEMAIN      # total nilai raise saat BLUFF
    raise_bluff_count = [0] * JUMLAH_PEMAIN
    bom_negatif_total = 0                      # jumlah tangan kena "Bom Joker" (-inf)
    bom_positif_total = 0                      # jumlah tangan "Double Joker" (+inf)
    seri_bom_joker_total = 0                   # jumlah ronde "seri" (semua bertahan = -inf, pot direfund)

    # per kursi, kelompok [bluff, tetap fold]: [n, jumlah, jumlah kuadrat]
    uji_bluff = [[[0, 0, 0], [0, 0, 0]] for _ in range(JUMLAH_PEMAIN)]

    ronde_ke = 0
    pertama = random.randrange(JUMLAH_PEMAIN) - 1
    meja = putar_meja(profil_pemain, koin_pemain, pemain_aktif, agen_cerdas, pertama)

    for ronde_ke, kartu_merah, kartu_biru, r, tersingkir in meja:
        hadir = [pemain_aktif[i] or i in tersingkir for i in range(JUMLAH_PEMAIN)]
        for i in range(JUMLAH_PEMAIN):
            if hadir[i]:
                skor_i = kartu.hitung_skor(kartu_merah[i], kartu_biru[i])
                if skor_i == float('-inf'):
                    bom_negatif_total += 1
                elif skor_i == float('inf'):
                    bom_positif_total += 1

        if any(w is None for _, w in r['daftar_pot']):
            seri_bom_joker_total += 1

        for i in range(JUMLAH_PEMAIN):
            if i in r['niat_fold']:
                g = uji_bluff[i][0 if r['niat_fold'][i] else 1]
                g[0] += 1
                g[1] += r['laba'][i]
                g[2] += r['laba'][i] ** 2
            for aksi in r['aksi'][i]:
                aksi_pemain[i][aksi] += 1
            for pemain, besar, is_bluff in r['raise_info']:
                if pemain != i:
                    continue
                if is_bluff:
                    bluff_attempt[i] += 1
                    raise_bluff_sum[i] += besar
                    raise_bluff_count[i] += 1
                    if r['pemenang'] == i:
                        bluff_menang[i] += 1
                else:
                    raise_asli_sum[i] += besar
                    raise_asli_count[i] += 1

        for i in tersingkir:
            ronde_bertahan[i] = ronde_ke

    if sum(pemain_aktif) == 1:
        pemenang = pemain_aktif.index(True)
    else:
        pemenang = koin_pemain.index(max(koin_pemain))

    ronde_bertahan[pemenang] = ronde_ke

    return {
        'profil_pemain': profil_pemain,
        'pemenang': pemenang,
        'ronde_per_pemain': ronde_bertahan,
        'aksi_per_pemain': aksi_pemain,
        'bluff_attempt': bluff_attempt,
        'bluff_menang': bluff_menang,
        'raise_asli_sum': raise_asli_sum,
        'raise_asli_count': raise_asli_count,
        'raise_bluff_sum': raise_bluff_sum,
        'raise_bluff_count': raise_bluff_count,
        'bom_negatif_total': bom_negatif_total,
        'bom_positif_total': bom_positif_total,
        'seri_bom_joker_total': seri_bom_joker_total,
        'uji_bluff': uji_bluff,
    }


def jalankan_simulasi_turnamen(jumlah_turnamen, agen_cerdas=None, lanjut_training=False):
    """
    Menjalankan `jumlah_turnamen` turnamen dengan opsi lanjut/fresh training,
    sekaligus mengagregasi statistik bluffing & insight tambahan.
    """
    if not isinstance(jumlah_turnamen, int) or jumlah_turnamen <= 0:
        raise ValueError("jumlah_turnamen harus berupa bilangan bulat positif")

    if agen_cerdas is None:
        if lanjut_training:
            agen_cerdas = AgenML.muat_model(MODEL_AI_PATH)
            if agen_cerdas is None:
                print("⚠ Model tidak ditemukan, membuat agen baru...")
                agen_cerdas = AgenML("AlphaBot")
        else:
            agen_cerdas = AgenML("AlphaBot")

    statistik = {
        'total_turnamen': jumlah_turnamen,
        'jumlah_kemunculan': {p: 0 for p in PILIHAN_PROFIL},
        'kemenangan_profil': {p: 0 for p in PILIHAN_PROFIL},
        'total_aksi': {p: {'fold': 0, 'call': 0, 'raise': 0}
                      for p in PILIHAN_PROFIL},
        'total_ronde_bertahan': {p: 0 for p in PILIHAN_PROFIL},

        # --- Statistik Bluffing ---
        'bluff_attempt': {p: 0 for p in PILIHAN_PROFIL},
        'bluff_menang': {p: 0 for p in PILIHAN_PROFIL},
        'uji_bluff': {p: [[0, 0, 0], [0, 0, 0]] for p in PILIHAN_PROFIL},
        'raise_asli_sum': {p: 0 for p in PILIHAN_PROFIL},
        'raise_asli_count': {p: 0 for p in PILIHAN_PROFIL},
        'raise_bluff_sum': {p: 0 for p in PILIHAN_PROFIL},
        'raise_bluff_count': {p: 0 for p in PILIHAN_PROFIL},

        # --- Statistik Bom Joker ---
        'bom_negatif_total': 0,
        'bom_positif_total': 0,
        'seri_bom_joker_total': 0,
    }

    print(f"\n{'='*70}")
    print(f"Memulai simulasi {jumlah_turnamen:,} turnamen ({JUMLAH_PEMAIN} Pemain/Meja)")
    print(f"Model AI: {agen_cerdas.nama}")
    print(f"Exploration Rate: {agen_cerdas.exploration_rate:.4f}")
    print(f"{'='*70}\n")

    # Riwayat per batch (maksimal sekitar 50 titik) untuk kurva training
    ukuran_batch = max(1, jumlah_turnamen // 50)
    riwayat = []                      # (turnamen ke-, win rate AI, eksplorasi)
    menang_batch = muncul_batch = 0

    for nomor in range(1, jumlah_turnamen + 1):
        hasil = jalankan_satu_turnamen(agen_cerdas)
        profil_pemain = hasil['profil_pemain']

        for i in range(JUMLAH_PEMAIN):
            profil = profil_pemain[i]
            statistik['jumlah_kemunculan'][profil] += 1
            statistik['total_ronde_bertahan'][profil] += hasil['ronde_per_pemain'][i]
            for aksi in AKSI_TERSEDIA:
                statistik['total_aksi'][profil][aksi] += \
                    hasil['aksi_per_pemain'][i][aksi]

            statistik['bluff_attempt'][profil] += hasil['bluff_attempt'][i]
            statistik['bluff_menang'][profil] += hasil['bluff_menang'][i]
            for k in range(2):
                for m in range(3):
                    statistik['uji_bluff'][profil][k][m] += hasil['uji_bluff'][i][k][m]
            statistik['raise_asli_sum'][profil] += hasil['raise_asli_sum'][i]
            statistik['raise_asli_count'][profil] += hasil['raise_asli_count'][i]
            statistik['raise_bluff_sum'][profil] += hasil['raise_bluff_sum'][i]
            statistik['raise_bluff_count'][profil] += hasil['raise_bluff_count'][i]

        statistik['kemenangan_profil'][profil_pemain[hasil['pemenang']]] += 1
        statistik['bom_negatif_total'] += hasil['bom_negatif_total']
        statistik['bom_positif_total'] += hasil['bom_positif_total']
        statistik['seri_bom_joker_total'] += hasil['seri_bom_joker_total']

        muncul_batch += hasil['profil_pemain'].count('AI_Belajar')
        menang_batch += profil_pemain[hasil['pemenang']] == 'AI_Belajar'
        if nomor % ukuran_batch == 0 or nomor == jumlah_turnamen:
            rate = 100 * menang_batch / muncul_batch if muncul_batch else float('nan')
            riwayat.append((nomor, rate, agen_cerdas.exploration_rate))
            menang_batch = muncul_batch = 0

    statistik['riwayat_training'] = riwayat

    print(f"\n{'='*70}")
    print(f"ISI OTAK AI (ATURAN BOM JOKER)")
    print(f"Setelah {jumlah_turnamen:,} Turnamen")
    print(f"{'='*70}\n")

    for state, q_values in sorted(agen_cerdas.q_table.items()):
        jumlah = agen_cerdas.keputusan_per_state[state]
        dicoba = [a for a in q_values if jumlah[a]]
        aksi_terbaik = max(dicoba, key=q_values.get) if dicoba else 'fold'
        q_ringkas = {k: round(v, 3) for k, v in q_values.items() if jumlah[k]}
        print(f"  [{state:<22}] → {aksi_terbaik.upper():5} | {q_ringkas}")
        print(f"      sampel: {sum(jumlah.values()):,}")

    print(f"\n{'='*70}")
    stats_ai = agen_cerdas.dapatkan_statistik()
    print(f"STATISTIK AI:")
    print(f"  Total Keputusan: {stats_ai['total_keputusan']:,}")
    print(f"  Total Reward: {stats_ai['total_reward']:.1f}")
    print(f"  Rata-rata Reward: {stats_ai['avg_reward']:.3f}")
    print(f"  Exploration Rate: {stats_ai['exploration_rate']:.4f}")
    print(f"  Jumlah State Belajar: {stats_ai['num_states']}")
    print(f"  Avg Reward per Aksi: {stats_ai['avg_reward_per_aksi']}")
    print(f"{'='*70}\n")

    statistik['agen_cerdas'] = agen_cerdas
    return statistik


def _parse_argumen():
    parser = argparse.ArgumentParser(
        description="Simulasi Turnamen Kartu Merah-Biru dengan Aturan Bom Joker"
    )
    parser.add_argument('--turnamen', type=_bulat_positif, default=None,
                         help='Jumlah turnamen yang dijalankan (default: 1000)')
    parser.add_argument('--lanjut', action='store_true',
                         help='Lanjutkan training model AI sebelumnya jika ada')
    parser.add_argument('--no-show', action='store_true',
                         help='Jangan tampilkan jendela plot (hanya simpan PNG)')
    return parser.parse_args()


def main():
    print("\n" + "="*70)
    print("SIMULASI TURNAMEN KARTU 'MERAH-BIRU' DENGAN ATURAN 'BOM JOKER'")
    print("8 Pemain x 9 Profil x Q-Learning AI dengan Model Persistence")
    print("Raise Variatif (10-AllIn), Bluffing, & Analisis Pengaruhnya")
    print(f"Output CSV & PNG akan disimpan di folder: '{HASIL_DIR}/'")
    print("="*70 + "\n")

    args = _parse_argumen()

    if args.turnamen is not None or args.lanjut or args.no_show:
        lanjut = args.lanjut
        jumlah_turnamen = args.turnamen or 1000
        tampilkan_plot_flag = not args.no_show
    else:
        print("Pilihan:")
        print("  1. Training AI baru (fresh start)")
        print("  2. Lanjut training AI sebelumnya")
        pilihan = ''
        while pilihan not in ('1', '2'):
            pilihan = input("Pilih (1 or 2): ").strip()
        lanjut = (pilihan == '2')

        jumlah_turnamen = None
        while jumlah_turnamen is None:
            teks = input("Jumlah turnamen (default 1000): ").strip() or '1000'
            try:
                jumlah_turnamen = _bulat_positif(teks)
            except argparse.ArgumentTypeError as e:
                print(f"⚠ Jumlah turnamen {e}.")
        tampilkan_plot_flag = True

    cadangkan_model()

    statistik = jalankan_simulasi_turnamen(jumlah_turnamen, lanjut_training=lanjut)

    agen = statistik['agen_cerdas']
    agen.simpan_model(MODEL_AI_PATH)

    cetak_laporan_detail(statistik)
    tampilkan_plot(statistik, tampilkan=tampilkan_plot_flag)

    cetak_laporan_bluffing(statistik)
    tampilkan_plot_bluffing(statistik, tampilkan=tampilkan_plot_flag)

    tampilkan_plot_insight_tambahan(statistik, tampilkan=tampilkan_plot_flag)
    tampilkan_plot_training(statistik, tampilkan=tampilkan_plot_flag)

    simpan_csv_laporan_profil(statistik)
    simpan_csv_laporan_bluffing(statistik)
    simpan_csv_riwayat(statistik)

    print("\n✓ Simulasi selesai!")
    print(f"  - Model AI tersimpan di      : {MODEL_AI_PATH}")
    print(f"  - Grafik utama               : {PNG_PLOT_UTAMA}")
    print(f"  - Grafik pengaruh bluffing   : {PNG_PLOT_BLUFFING}")
    print(f"  - Grafik insight tambahan    : {PNG_PLOT_INSIGHT}")
    print(f"  - CSV laporan per profil     : {CSV_LAPORAN_PROFIL}")
    print(f"  - CSV laporan bluffing       : {CSV_LAPORAN_BLUFFING}")
    print(f"  - Total simulasi AI: {agen.dapatkan_statistik()['total_keputusan']:,} keputusan")
