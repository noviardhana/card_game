"""Ekspor laporan ke CSV."""
import csv

from ..konfigurasi import *
from .metrik import hitung_metrik_bluffing

def simpan_csv_laporan_profil(statistik, path=CSV_LAPORAN_PROFIL):
    """
    Menyimpan ringkasan lengkap per profil (win rate, ronde bertahan,
    distribusi aksi, & metrik bluffing) ke file CSV di folder 'hasil/'.
    """
    metrik = hitung_metrik_bluffing(statistik)

    kolom = [
        'profil', 'jumlah_kemunculan', 'jumlah_kemenangan', 'win_rate_persen',
        'rata_rata_ronde_bertahan',
        'fold_persen', 'call_persen', 'raise_persen',
        'bluff_attempt', 'bluff_menang', 'win_rate_bluff_persen',
        'persentase_raise_yang_bluff', 'avg_raise_jujur', 'avg_raise_bluff',
    ]

    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(kolom)

        for p in PILIHAN_PROFIL:
            muncul = statistik['jumlah_kemunculan'][p]
            menang = statistik['kemenangan_profil'][p]
            ronde = statistik['total_ronde_bertahan'][p]
            aksi = statistik['total_aksi'][p]

            win_rate = (menang / muncul * 100) if muncul > 0 else 0
            rata_ronde = (ronde / muncul) if muncul > 0 else 0
            total_aksi = aksi['fold'] + aksi['call'] + aksi['raise']
            fold_pct = (aksi['fold'] / total_aksi * 100) if total_aksi > 0 else 0
            call_pct = (aksi['call'] / total_aksi * 100) if total_aksi > 0 else 0
            raise_pct = (aksi['raise'] / total_aksi * 100) if total_aksi > 0 else 0

            m = metrik[p]

            writer.writerow([
                p, muncul, menang, round(win_rate, 2),
                round(rata_ronde, 2),
                round(fold_pct, 2), round(call_pct, 2), round(raise_pct, 2),
                m['bluff_attempt'], m['bluff_menang'], round(m['win_rate_bluff'], 2),
                round(m['persentase_bluff_dari_raise'], 2),
                round(m['avg_raise_asli'], 2), round(m['avg_raise_bluff'], 2),
            ])

    print(f"✓ Laporan profil (CSV) disimpan ke: {path}")


def simpan_csv_laporan_bluffing(statistik, path=CSV_LAPORAN_BLUFFING):
    """
    Menyimpan tabel khusus perbandingan bluffing vs performa umum,
    plus ringkasan global, ke file CSV di folder 'hasil/'.
    """
    metrik = hitung_metrik_bluffing(statistik)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'profil', 'bluff_attempt', 'bluff_menang', 'win_rate_bluff_persen',
            'win_rate_turnamen_persen', 'nilai_bluff_koin', 'margin_95'
        ])

        for p in PILIHAN_PROFIL:
            m = metrik[p]
            v = m['nilai_bluff']
            writer.writerow([
                p, m['bluff_attempt'], m['bluff_menang'],
                round(m['win_rate_bluff'], 2), round(m['win_rate_turnamen'], 2),
                '' if v is None else round(v, 2),
                '' if v is None else round(m['margin_bluff'], 2),
            ])

        total_bluff = sum(statistik['bluff_attempt'].values())
        total_bluff_menang = sum(statistik['bluff_menang'].values())
        win_rate_global = (total_bluff_menang / total_bluff * 100) if total_bluff > 0 else 0

        writer.writerow([])
        writer.writerow(['RINGKASAN_GLOBAL', '', '', '', '', ''])
        writer.writerow(['total_bluff_attempt', total_bluff])
        writer.writerow(['total_bluff_menang', total_bluff_menang])
        writer.writerow(['win_rate_bluff_global_persen', round(win_rate_global, 2)])
        writer.writerow(['bom_joker_negatif_total', statistik['bom_negatif_total']])
        writer.writerow(['bom_joker_positif_total (double joker)', statistik['bom_positif_total']])
        writer.writerow(['seri_bom_joker_total (pot direfund, tanpa pemenang)', statistik['seri_bom_joker_total']])

    print(f"✓ Laporan bluffing (CSV) disimpan ke: {path}")


def simpan_csv_riwayat(statistik, path=os.path.join(HASIL_DIR, 'riwayat_training.csv')):
    """Win rate AI dan eksplorasi per batch (dipakai dashboard)."""
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['turnamen', 'win_rate_persen', 'eksplorasi'])
        writer.writerows(statistik['riwayat_training'])
