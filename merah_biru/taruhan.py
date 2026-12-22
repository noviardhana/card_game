"""Besar raise dan bluff."""
import random

from .kartu import nilai_biru
from .konfigurasi import *

def hitung_besar_raise(sisa_koin, minimal=None, gaya='normal'):
    """
    Menghitung besar taruhan saat aksi 'raise'.
    """
    if minimal is None:
        minimal = NILAI_TARUHAN['raise']

    if sisa_koin <= minimal:
        return sisa_koin

    if gaya == 'kecil':
        pecahan = random.random() ** 3       # skew ke 0 (dekat minimal)
    elif gaya == 'besar':
        pecahan = random.random() ** 0.3     # skew ke 1 (dekat all-in)
    else:
        pecahan = random.random()            # merata

    besar = minimal + (sisa_koin - minimal) * pecahan
    return int(round(besar))


def hitung_besar_raise_kelly(kartu_biru, sisa_koin, minimal=None):
    """
    Ukuran raise khusus profil Kelly_like: proporsional terhadap kekuatan
    kartu & bankroll.
    """
    if minimal is None:
        minimal = NILAI_TARUHAN['raise']

    if sisa_koin <= minimal:
        return sisa_koin

    kekuatan = nilai_biru(kartu_biru) / 11.0
    besar = minimal + (sisa_koin - minimal) * kekuatan
    return int(round(min(sisa_koin, max(minimal, besar))))


def hitung_taruhan(aksi, profil, kartu_biru, sisa_koin):
    """
    Mengubah aksi ('fold'/'call'/'raise') menjadi nilai koin yang harus
    dibayar.
    """
    if aksi == 'fold' or sisa_koin <= 0:
        return 0
    if aksi == 'call':
        return min(NILAI_TARUHAN['call'], sisa_koin)

    if profil == 'Kelly_like':
        return hitung_besar_raise_kelly(kartu_biru, sisa_koin)

    gaya = GAYA_RAISE_PROFIL.get(profil, 'normal')
    return hitung_besar_raise(sisa_koin, gaya=gaya)


def terapkan_bluff(aksi, profil, sisa_koin):
    """
    Memberi kesempatan SETIAP profil (termasuk AI_Belajar) untuk BLUFFING:
    meng-override keputusan asli 'fold' menjadi 'raise'.

    Mengembalikan tuple: (aksi_final, is_bluff)
    is_bluff = True jika keputusan asli fold di-override menjadi raise.
    """
    if aksi != 'fold' or sisa_koin <= 0:
        return aksi, False

    peluang = PELUANG_BLUFF.get(profil, 0.05)
    if random.random() < peluang:
        return 'raise', True
    return aksi, False
