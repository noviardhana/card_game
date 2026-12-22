"""Penilaian kartu dan peluang menang."""
from functools import lru_cache
from math import perm

from .konfigurasi import *

def nilai_biru(kartu):
    """Nilai numerik kartu Biru for tie-break (Joker dianggap 11)."""
    return 11 if kartu == 'Joker' else kartu


def hitung_skor(merah, biru):
    """
    Menghitung skor akhir tangan seorang pemain dari kartu Merah & Birunya.

    Urutan aturan:
    1. Merah=Joker DAN Biru=Joker -> +inf (menang mutlak)
    2. (Merah=Joker DAN Biru=10) ATAU (Biru=Joker DAN Merah=10)
       -> -inf ("Bom Joker": kalah mutlak)
    3. Hanya salah satu Joker -> kartu lain x 2
    4. Tidak ada Joker -> Merah + Biru
    """
    if merah == 'Joker' and biru == 'Joker':
        return float('inf')
    elif (merah == 'Joker' and biru == 10) or (biru == 'Joker' and merah == 10):
        return float('-inf')
    elif merah == 'Joker':
        return biru * 2
    elif biru == 'Joker':
        return merah * 2
    else:
        return merah + biru


def peluang_menang(merah, biru, merah_lawan):
    """
    Peluang tepat tangan ini mengalahkan semua lawan yang masih bertahan.
    Kartu Biru lawan diambil tanpa pengembalian dari kartu selain Biru sendiri.
    """
    # hitung_skor ikut jadi kunci cache karena eksperimen dapat menggantinya
    return _peluang(merah, biru, tuple(sorted(merah_lawan, key=nilai_biru)), hitung_skor)


@lru_cache(maxsize=None)
def _peluang(merah, biru, merah_lawan, skor):
    saya = (skor(merah, biru), nilai_biru(biru))
    if saya[0] == float('-inf'):
        return 0.0
    mungkin = [b for b in DECK_DASAR if b != biru]
    # cara[mask] = banyaknya pembagian kartu Biru (mask) yang semuanya kalah
    cara = {0: 1}
    for m in merah_lawan:
        kalah = [1 << k for k, b in enumerate(mungkin) if (skor(m, b), nilai_biru(b)) < saya]
        baru = {}
        for mask, jumlah in cara.items():
            for bit in kalah:
                if not mask & bit:
                    baru[mask | bit] = baru.get(mask | bit, 0) + jumlah
        cara = baru
    return sum(cara.values()) / perm(len(mungkin), len(merah_lawan))
