"""Perhitungan metrik bluffing."""
from ..konfigurasi import *

def nilai_bluff(kelompok):
    """
    Selisih rata-rata koin (jadi bluff - tetap fold) dan setengah lebar
    selang kepercayaan 95% (perkiraan). None jika sampel kurang.
    """
    if min(g[0] for g in kelompok) < 2:
        return None, None
    rata, var = [], []
    for n, s, s2 in kelompok:
        rata.append(s / n)
        var.append(max(0, s2 - s * s / n) / (n - 1) / n)
    return rata[0] - rata[1], 1.96 * (var[0] + var[1]) ** 0.5


def hitung_metrik_bluffing(statistik):
    """
    Menghitung metrik pengaruh bluffing per profil:
    - jumlah percobaan bluff
    - jumlah bluff yang berujung menang ronde
    - win-rate bluff (persentase bluff yang sukses menang ronde)
    - rata-rata besar raise saat bluff vs raise jujur
    - win-rate turnamen keseluruhan (pembanding baseline)

    Mengembalikan dict per profil, siap dipakai untuk plot & CSV.
    """
    hasil = {}
    for p in PILIHAN_PROFIL:
        attempt = statistik['bluff_attempt'][p]
        menang = statistik['bluff_menang'][p]
        muncul = statistik['jumlah_kemunculan'][p]
        menang_turnamen = statistik['kemenangan_profil'][p]

        win_rate_bluff = (menang / attempt * 100) if attempt > 0 else 0
        win_rate_turnamen = (menang_turnamen / muncul * 100) if muncul > 0 else 0

        raise_asli_sum = statistik['raise_asli_sum'][p]
        raise_asli_count = statistik['raise_asli_count'][p]
        raise_bluff_sum = statistik['raise_bluff_sum'][p]
        raise_bluff_count = statistik['raise_bluff_count'][p]

        avg_raise_asli = (raise_asli_sum / raise_asli_count) if raise_asli_count > 0 else 0
        avg_raise_bluff = (raise_bluff_sum / raise_bluff_count) if raise_bluff_count > 0 else 0

        total_raise = raise_asli_count + raise_bluff_count
        persentase_bluff_dari_raise = (raise_bluff_count / total_raise * 100) if total_raise > 0 else 0

        selisih, margin = nilai_bluff(statistik['uji_bluff'][p])
        hasil[p] = {
            'nilai_bluff': selisih,
            'margin_bluff': margin,
            'bluff_attempt': attempt,
            'bluff_menang': menang,
            'win_rate_bluff': win_rate_bluff,
            'win_rate_turnamen': win_rate_turnamen,
            'avg_raise_asli': avg_raise_asli,
            'avg_raise_bluff': avg_raise_bluff,
            'persentase_bluff_dari_raise': persentase_bluff_dari_raise,
        }
    return hasil
