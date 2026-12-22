"""Latih AI dan buat laporan turnamen."""
import argparse

from merah_biru.konfigurasi import *
from merah_biru.laporan.ekspor import (simpan_csv_laporan_bluffing,
                                        simpan_csv_laporan_profil, simpan_csv_riwayat)
from merah_biru.laporan.grafik import (tampilkan_plot, tampilkan_plot_bluffing,
                                       tampilkan_plot_insight_tambahan, tampilkan_plot_training)
from merah_biru.laporan.teks import cetak_laporan_bluffing, cetak_laporan_detail
from merah_biru.penyimpanan import cadangkan_model
from merah_biru.turnamen import jalankan_simulasi_turnamen
from merah_biru.util import bulat_positif as _bulat_positif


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


if __name__ == "__main__":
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
