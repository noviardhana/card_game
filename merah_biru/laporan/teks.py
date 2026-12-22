"""Laporan teks di terminal."""
from ..konfigurasi import *
from .metrik import hitung_metrik_bluffing

def cetak_laporan_bluffing(statistik):
    """Mencetak laporan pengaruh bluffing terhadap kemenangan per profil."""
    metrik = hitung_metrik_bluffing(statistik)

    print(f"\n{'='*90}")
    print(f"PENGARUH BLUFFING TERHADAP HASIL KEMENANGAN")
    print(f"{'='*90}\n")
    header = (f"{'Profil':<20}{'Bluff':>8}{'Menang':>9}{'WinRate Bluff':>16}"
              f"{'WinRate Turnamen':>18}{'Avg Raise Asli':>17}{'Avg Raise Bluff':>18}")
    print(header)
    print('-' * len(header))
    for p in PILIHAN_PROFIL:
        m = metrik[p]
        print(f"{p:<20}{m['bluff_attempt']:>8}{m['bluff_menang']:>9}"
              f"{m['win_rate_bluff']:>15.2f}%{m['win_rate_turnamen']:>17.2f}%"
              f"{m['avg_raise_asli']:>17.1f}{m['avg_raise_bluff']:>18.1f}")

    print(f"\nCatatan:")
    print(f"  - 'WinRate Bluff'     : dari semua percobaan bluff profil ini, berapa % yang")
    print(f"                          berhasil memenangkan pot ronde tersebut.")
    print(f"  - 'WinRate Turnamen'  : win-rate keseluruhan profil ini di semua turnamen")
    print(f"                          (dipakai sebagai pembanding/baseline).")
    print(f"  - 'Avg Raise Asli'    : rata-rata besar taruhan saat raise JUJUR (bukan bluff).")
    print(f"  - 'Avg Raise Bluff'   : rata-rata besar taruhan saat raise hasil BLUFF.")

    print("\nNILAI BLUFF = rata-rata koin (jadi bluff) - (tetap fold), selang 95%:")
    for p in PILIHAN_PROFIL:
        v, m = metrik[p]['nilai_bluff'], metrik[p]['margin_bluff']
        if v is None:
            print(f"  {p:<20} data kurang")
            continue
        arti = ('menguntungkan' if v - m > 0 else
                'merugikan' if v + m < 0 else 'belum jelas')
        print(f"  {p:<20}{v:>+8.2f} ± {m:.2f}  ({arti})")
    print(f"\n  Total ronde 'seri Bom Joker' (semua bertahan kalah mutlak, pot direfund):")
    print(f"    {statistik['seri_bom_joker_total']:,}")
    print(f"{'='*90}\n")

    return metrik


def cetak_laporan_detail(statistik):
    """Cetak laporan statistik lengkap per profil."""
    print(f"\n{'='*80}")
    print(f"LAPORAN DETAIL SIMULASI TURNAMEN")
    print(f"{'='*80}\n")

    for profil in PILIHAN_PROFIL:
        muncul = statistik['jumlah_kemunculan'].get(profil, 0)
        if muncul == 0:
            continue

        menang = statistik['kemenangan_profil'].get(profil, 0)
        ronde = statistik['total_ronde_bertahan'].get(profil, 0)
        aksi = statistik['total_aksi'].get(profil, {'fold': 0, 'call': 0, 'raise': 0})

        win_rate = (menang / muncul * 100) if muncul > 0 else 0
        rata_ronde = (ronde / muncul) if muncul > 0 else 0

        total_aksi = aksi['fold'] + aksi['call'] + aksi['raise']
        fold_pct = (aksi['fold'] / total_aksi * 100) if total_aksi > 0 else 0
        call_pct = (aksi['call'] / total_aksi * 100) if total_aksi > 0 else 0
        raise_pct = (aksi['raise'] / total_aksi * 100) if total_aksi > 0 else 0

        print(f"PROFIL: {profil}")
        print(f"  Kemunculan: {muncul:4d}  |  Kemenangan: {menang:3d}  |  Win Rate: {win_rate:6.2f}%")
        print(f"  Rata-rata Ronde Bertahan: {rata_ronde:.2f}")
        print(f"  Aksi - Fold: {fold_pct:5.1f}%  |  Call: {call_pct:5.1f}%  |  Raise: {raise_pct:5.1f}%")
        print(f"  Total Aksi: {total_aksi:5d}  (Fold: {aksi['fold']:4d}, Call: {aksi['call']:4d}, Raise: {aksi['raise']:4d})")
        print()

    print(f"{'='*80}\n")
