"""Penilaian kartu dan peluang menang."""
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
    Perkiraan peluang tangan ini mengalahkan semua lawan yang masih bertahan.
    Kartu Biru lawan dianggap acak dari kartu selain Biru milik sendiri
    (antar lawan dianggap independen).
    """
    saya = (hitung_skor(merah, biru), nilai_biru(biru))
    if saya[0] == float('-inf'):
        return 0.0
    mungkin = [b for b in DECK_DASAR if b != biru]
    peluang = 1.0
    for m in merah_lawan:
        kalah = sum((hitung_skor(m, b), nilai_biru(b)) < saya for b in mungkin)
        peluang *= kalah / len(mungkin)
    return peluang
