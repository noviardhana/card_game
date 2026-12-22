"""Mesin satu ronde (dipakai training, evaluasi, dan God Mode)."""
from . import kartu
from .kartu import nilai_biru
from .profil import tentukan_aksi_non_ai
from .taruhan import hitung_taruhan, terapkan_bluff
from .konfigurasi import *

def bagi_pot(kontribusi, skor, biru):
    """
    Membagi pot dengan side pot: pemain hanya bisa memenangkan bagian pot
    sebesar kontribusinya sendiri dari tiap lawan.

    skor: {id_pemain: skor} untuk pemain yang tidak fold.
    Mengembalikan (pembayaran, daftar_pot).
    daftar_pot berisi (jumlah, pemenang atau None jika seri Bom Joker).
    """
    pembayaran = [0] * len(kontribusi)
    daftar_pot = []
    batas = sorted({kontribusi[i] for i in skor})
    bawah = 0
    for level in batas:
        jumlah = sum(min(k, level) - min(k, bawah) for k in kontribusi)
        if level == batas[-1]:
            # sisa dari pemain fold yang kontribusinya paling besar
            jumlah += sum(max(0, k - level) for k in kontribusi)
        berhak = [i for i in skor if kontribusi[i] >= level]
        pemenang = max(berhak, key=lambda i: (skor[i], nilai_biru(biru[i])))
        if skor[pemenang] == float('-inf'):
            # seri Bom Joker: tiap pemain bertahan menerima kembali bagiannya
            for i in berhak:
                pembayaran[i] += level - bawah
            daftar_pot.append((jumlah, None))
        else:
            pembayaran[pemenang] += jumlah
            daftar_pot.append((jumlah, pemenang))
        bawah = level
    return pembayaran, daftar_pot


def mainkan_ronde(profil_pemain, koin_pemain, pemain_aktif, kartu_merah,
                  kartu_biru, agen, ronde_ke, trend, log=None,
                  pertama_sebelumnya=-1):
    """
    Menjalankan satu ronde lengkap. koin_pemain diubah langsung.

    Giliran pertama pindah ke pemain aktif berikutnya setiap ronde.
    Raise dibatasi sebesar pot (kecuali aksi all_in), dan setelah 1 raise
    + MAKS_RERAISE re-raise hanya boleh call atau fold.
    """
    catat = log or (lambda pesan: None)
    # `agen` boleh satu agen (dipakai semua kursi AI) atau dict {kursi: agen}
    agen_kursi = agen.get if isinstance(agen, dict) else (lambda i: agen)
    semua_agen = list({id(a): a for a in (agen.values() if isinstance(agen, dict)
                                          else [agen])}.values())
    n = len(profil_pemain)
    aktif = [i for i in range(n) if pemain_aktif[i]]
    koin_awal = list(koin_pemain)
    kontribusi = [0] * n
    taruhan = [0] * n              # di luar ante
    masih_main = set(aktif)
    aksi_ronde = [[] for _ in range(n)]
    raise_info = []                # (id, level taruhan, is_bluff)
    giliran = sorted(aktif, key=lambda j: (j - pertama_sebelumnya - 1) % n)
    keputusan_ai = []              # (id, state, aksi, legal)
    niat_fold = {}                 # id -> True jika diundi jadi bluff
    taruhan_tertinggi = 0
    raise_count = 0

    def bayar(i, jumlah):
        koin_pemain[i] -= jumlah
        kontribusi[i] += jumlah

    for i in aktif:
        bayar(i, min(NILAI_ANTE, koin_pemain[i]))

    def putuskan(i):
        """Satu giliran pemain i. Mengembalikan True jika ia raise."""
        nonlocal taruhan_tertinggi, raise_count
        profil = profil_pemain[i]
        koin = koin_pemain[i]
        harga = max(NILAI_TARUHAN['call'], taruhan_tertinggi) - taruhan[i]
        boleh_raise = (raise_count < 1 + MAKS_RERAISE
                       and koin > taruhan_tertinggi - taruhan[i])
        is_bluff = False
        pilihan_ai = None

        if profil == 'AI_Belajar':
            id_lawan = [j for j in sorted(masih_main) if j != i]
            a = agen_kursi(i)
            state = a.dapatkan_state(kartu_merah[i], kartu_biru[i],
                                     [kartu_merah[j] for j in id_lawan],
                                     sum(kontribusi), min(harga, koin), koin,
                                     id_lawan=id_lawan)
            legal = ('fold', 'call') + (AKSI_RAISE_AI if boleh_raise else ())
            aksi = pilihan_ai = a.pilih_aksi(state, legal)
        else:
            aksi, _, _ = tentukan_aksi_non_ai(
                profil, kartu_biru[i], koin, ronde_ke,
                raise_count > 0, trend, boleh_bluff=False)

        # Bluff diundi paling banyak sekali per ronde, saat niat fold DAN
        # raise memungkinkan, sehingga kedua kelompok uji A/B sebanding.
        if aksi == 'fold' and boleh_raise and i not in niat_fold:
            aksi, is_bluff = terapkan_bluff(aksi, profil, koin)
            niat_fold[i] = is_bluff
            if is_bluff:
                pilihan_ai = None      # hasil acak, tidak dipelajari AI

        level = 0                      # total taruhan sesudah raise
        if aksi == 'raise' or aksi in AKSI_RAISE_AI:
            if not boleh_raise:
                aksi = 'call'
            else:
                minimal = taruhan_tertinggi + NILAI_TARUHAN['raise']
                batas_pot = taruhan_tertinggi + sum(kontribusi) + harga
                if aksi == 'all_in':               # satu-satunya yang boleh > pot
                    level = taruhan[i] + koin
                else:
                    if aksi == 'raise_kecil':
                        level = minimal
                    elif aksi == 'raise_pot':
                        level = batas_pot
                    else:
                        level = taruhan[i] + hitung_taruhan(
                            'raise', profil, kartu_biru[i], koin)
                    level = min(max(level, minimal), batas_pot)
                level = min(level, taruhan[i] + koin)
                if level <= taruhan_tertinggi:
                    aksi, is_bluff = 'call', False
                else:
                    aksi = 'raise'

        if aksi == 'fold':
            masih_main.discard(i)
            dibayar = 0
        elif aksi == 'call':
            dibayar = min(harga, koin)
        else:
            dibayar = level - taruhan[i]
            raise_info.append((i, level, is_bluff))
            raise_count += 1

        bayar(i, dibayar)
        taruhan[i] += dibayar
        taruhan_tertinggi = max(taruhan_tertinggi, taruhan[i])
        aksi_ronde[i].append(aksi)
        for pengamat in semua_agen:      # aksi bersifat publik
            pengamat.amati(i, aksi)
        if pilihan_ai is not None:
            keputusan_ai.append((i, state, pilihan_ai, legal))

        tanda = ' 🎭[BLUFF]' if is_bluff else ''
        catat(f"   Pemain {i} ({profil}): {aksi.upper():<5} bayar {dibayar} koin, "
              f"sisa {koin_pemain[i]}{tanda}")
        return aksi == 'raise'

    def setelah(i):
        """Pemain aktif lain, berurutan mulai dari kiri pemain i."""
        return sorted((j for j in aktif if j != i), key=lambda j: (j - i) % n)

    for i in aktif:
        if koin_pemain[i] == 0:
            aksi_ronde[i].append('call')
            catat(f"   Pemain {i} ({profil_pemain[i]}): ALL-IN dari ante")

    # Antrean giliran. Setiap raise membuat semua pemain lain yang masih
    # bermain mendapat giliran lagi.
    antrean = [i for i in giliran if koin_pemain[i] > 0]
    while antrean:
        i = antrean.pop(0)
        if putuskan(i):
            antrean = [j for j in setelah(i)
                       if j in masih_main and koin_pemain[j] > 0]

    # Tren ronde ini dipakai Copycat di ronde berikutnya. Yang dihitung
    # hanya pemain aktif, bukan pemain yang sudah tereliminasi.
    jumlah_fold = len(aktif) - len(masih_main)
    trend_baru = 'neutral'
    if raise_count >= 3:
        trend_baru = 'aggressive'
    if jumlah_fold * 2 >= len(aktif):
        trend_baru = 'passive'

    pot = sum(kontribusi)
    skor = {i: kartu.hitung_skor(kartu_merah[i], kartu_biru[i])
            for i in sorted(masih_main)}
    if skor:
        pembayaran, daftar_pot = bagi_pot(kontribusi, skor, kartu_biru)
    else:
        pembayaran, daftar_pot = list(kontribusi), []   # semua fold: refund

    for i in range(n):
        koin_pemain[i] += pembayaran[i]

    # Reward AI = untung/rugi bersih satu ronde (ante ikut dihitung)
    for a in semua_agen:
        a.akhiri_ronde([(i, state, aksi, legal, koin_pemain[i] - koin_awal[i])
                        for i, state, aksi, legal in keputusan_ai
                        if agen_kursi(i) is a])

    return {
        'pot': pot,
        'skor': skor,
        'daftar_pot': daftar_pot,
        'pemenang': daftar_pot[0][1] if daftar_pot else None,
        'aksi': aksi_ronde,
        'raise_info': raise_info,
        'niat_fold': niat_fold,
        'laba': [koin_pemain[i] - koin_awal[i] for i in range(n)],
        'trend': trend_baru,
        'pertama': giliran[0],
    }
