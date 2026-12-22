"""Besar raise, bluff, dan keputusan pemain berbasis aturan."""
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


def tentukan_aksi_batu(kartu_biru):
    if kartu_biru == 'Joker' or kartu_biru == 10:
        return 'call'
    elif kartu_biru >= 8:
        if random.random() < 0.5:
            return 'call'
        return 'fold'
    else:
        return 'fold'


def tentukan_aksi_calling_station(kartu_biru):
    kekuatan = nilai_biru(kartu_biru)

    # [FIX v2.2] Sebelumnya fungsi ini TIDAK PERNAH mengembalikan 'fold'
    # sama sekali (selalu 'call', kadang 'raise'). Karena terapkan_bluff()
    # hanya bisa meng-override keputusan yang ASLINYA 'fold', ini membuat
    # PELUANG_BLUFF['Calling_Station'] (5%) menjadi konfigurasi yang tidak
    # pernah benar-benar terpakai -- bertentangan dengan deskripsi profil
    # ini di dokumentasi ("jarang fold", bukan "tidak pernah fold").
    # Ditambahkan sedikit peluang fold saat kartu sangat lemah supaya
    # perilakunya sesuai deskripsi & bluffing profil ini bisa aktif.
    if kekuatan <= 2 and random.random() < 0.05:
        return 'fold'

    if random.random() < 0.1:
        if kekuatan >= 8:
            return 'raise'

    return 'call'


def tentukan_aksi_maniak(kartu_biru):
    if kartu_biru == 'Joker':
        return 'raise'
    if random.random() < 0.6:
        return 'raise'
    if random.random() < 0.3:
        return 'call'
    return 'fold'


def tentukan_aksi_penakut_bom(kartu_biru):
    if kartu_biru == 'Joker' or kartu_biru == 10:
        return 'fold'

    if kartu_biru >= 7:
        return 'raise'
    if kartu_biru >= 5:
        return 'call'
    return 'fold'


def tentukan_aksi_trapper(kartu_biru, adalah_ronde_awal=True):
    if kartu_biru == 'Joker':
        if adalah_ronde_awal and random.random() < 0.7:
            return 'call'
        return 'raise'

    if kartu_biru >= 8:
        if adalah_ronde_awal and random.random() < 0.5:
            return 'call'
        return 'raise'

    if kartu_biru >= 6:
        return 'call'

    return 'fold'


def tentukan_aksi_pressure_sensitive(kartu_biru, ada_raise_sebelumnya=False):
    kekuatan = nilai_biru(kartu_biru)

    if ada_raise_sebelumnya:
        if kekuatan >= 8:
            return 'call'
        return 'fold'
    else:
        if kekuatan >= 7:
            if random.random() < 0.4:
                return 'raise'
            return 'call'
        if kekuatan >= 4:
            return 'call'
        return 'fold'


def tentukan_aksi_copycat(kartu_biru, trend_ronde='neutral'):
    kekuatan = nilai_biru(kartu_biru)

    if trend_ronde == 'aggressive':
        if kekuatan >= 6:
            return 'raise'
        if kekuatan >= 4:
            return 'call'
        return 'fold'

    if trend_ronde == 'passive':
        if kekuatan >= 5:
            if random.random() < 0.6:
                return 'raise'
            return 'call'
        return 'fold'

    if kekuatan >= 7:
        return 'call'
    if kekuatan >= 4:
        return 'call'
    return 'fold'


def tentukan_aksi_kelly_like(kartu_biru, sisa_koin):
    strength = kartu_biru / 11.0 if isinstance(kartu_biru, int) else 1.0

    if kartu_biru == 'Joker':
        return 'raise'

    if strength > 0.7:
        return 'raise'

    if strength > 0.4:
        return 'call'

    if strength > 0.2 and sisa_koin > 50:
        return 'call'

    return 'fold'


def tentukan_aksi_non_ai(profil, kartu_biru, sisa_koin, ronde_ke=1,
                          ada_raise=False, trend='neutral', boleh_bluff=True):
    """
    Routing for menentukan aksi pemain non-AI berdasarkan profilnya, lalu:
      1. Menerapkan kemungkinan BLUFFING.
      2. Menghitung besar taruhan aktual.

    Mengembalikan tuple: (aksi_final, nilai_taruhan, is_bluff)
    """
    if profil == 'Batu':
        aksi = tentukan_aksi_batu(kartu_biru)
    elif profil == 'Calling_Station':
        aksi = tentukan_aksi_calling_station(kartu_biru)
    elif profil == 'Maniak':
        aksi = tentukan_aksi_maniak(kartu_biru)
    elif profil == 'Penakut_Bom':
        aksi = tentukan_aksi_penakut_bom(kartu_biru)
    elif profil == 'Trapper':
        adalah_ronde_awal = ronde_ke <= 5
        aksi = tentukan_aksi_trapper(kartu_biru, adalah_ronde_awal)
    elif profil == 'Pressure_Sensitive':
        aksi = tentukan_aksi_pressure_sensitive(kartu_biru, ada_raise)
    elif profil == 'Copycat':
        aksi = tentukan_aksi_copycat(kartu_biru, trend)
    elif profil == 'Kelly_like':
        aksi = tentukan_aksi_kelly_like(kartu_biru, sisa_koin)
    else:
        aksi = 'fold'

    is_bluff = False
    if boleh_bluff:
        aksi, is_bluff = terapkan_bluff(aksi, profil, sisa_koin)
    nilai_taruhan = hitung_taruhan(aksi, profil, kartu_biru, sisa_koin)
    return aksi, nilai_taruhan, is_bluff
