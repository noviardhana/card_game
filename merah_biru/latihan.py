"""Melatih dan menguji agen."""
import random
from contextlib import contextmanager

import numpy as np

from .agen import AgenML
from .ronde import mainkan_ronde
from .konfigurasi import *

LAWAN = [p for p in PILIHAN_PROFIL if p != 'AI_Belajar']
PASIF = ['Batu', 'Calling_Station', 'Penakut_Bom', 'Pressure_Sensitive']
AGRESIF = ['Maniak', 'Trapper', 'Copycat', 'Kelly_like']
MAKS_RONDE = 1000      # pengaman agar turnamen pasti selesai


def turnamen(profil, agen, koin_awal=KOIN_AWAL):
    """Satu turnamen. Mengembalikan daftar kursi juara (lebih dari satu = seri)."""
    n = len(profil)
    koin, aktif = [koin_awal] * n, [True] * n
    trend, pertama, ronde = 'neutral', random.randrange(n) - 1, 0
    for a in (agen.values() if isinstance(agen, dict) else [agen]):
        a.mulai_meja()
    while sum(aktif) > 1 and ronde < MAKS_RONDE:
        ronde += 1
        r = mainkan_ronde(profil, koin, aktif,
                            random.sample(DECK_DASAR, n),
                            random.sample(DECK_DASAR, n),
                            agen, ronde, trend, pertama_sebelumnya=pertama)
        trend, pertama = r['trend'], r['pertama']
        aktif = [a and k > 0 for a, k in zip(aktif, koin)]
    sisa = [i for i in range(n) if aktif[i]]
    terbanyak = max(koin[i] for i in sisa)
    return [i for i in sisa if koin[i] == terbanyak]


def latih(jumlah, lawan=LAWAN, koin_awal=KOIN_AWAL, learning_rate=None, seed=1,
          buat=AgenML):
    """Melatih AI baru: 1 kursi AI melawan 7 lawan dari daftar `lawan`."""
    random.seed(seed)
    opsi = {} if learning_rate is None else {'learning_rate': learning_rate}
    agen = buat('Eksperimen', **opsi)
    for _ in range(jumlah):
        profil = [random.choice(lawan) for _ in range(JUMLAH_PEMAIN)]
        profil[random.randrange(JUMLAH_PEMAIN)] = 'AI_Belajar'
        turnamen(profil, agen, koin_awal)
    return agen


@contextmanager
def mode_uji(agen):
    """AI tidak belajar, tidak eksplorasi, dan tidak bluff (sama seperti evaluasi_ai)."""
    lama = agen.exploration_rate, PELUANG_BLUFF['AI_Belajar']
    agen.exploration_rate = 0.0
    PELUANG_BLUFF['AI_Belajar'] = 0.0
    agen.beku = True
    try:
        yield
    finally:
        del agen.beku
        agen.exploration_rate, PELUANG_BLUFF['AI_Belajar'] = lama


def ukur(agen, jumlah, lawan=LAWAN, koin=KOIN_AWAL):
    """
    Uji per ronde dengan seed tetap. Mengembalikan rata-rata untung AI,
    margin 95%, dan distribusi aksi AI (semua kartu & saat Biru Joker/10).
    """
    laba = []
    aksi = {'semua': dict.fromkeys(AKSI_TERSEDIA, 0),
            'rawan': dict.fromkeys(AKSI_TERSEDIA, 0)}
    n = JUMLAH_PEMAIN
    with mode_uji(agen):
        for nomor in range(jumlah):
            random.seed(10_000_000 + nomor)
            profil = [random.choice(lawan) for _ in range(n)]
            kursi = random.randrange(n)
            profil[kursi] = 'AI_Belajar'
            merah = random.sample(DECK_DASAR, n)
            biru = random.sample(DECK_DASAR, n)
            r = mainkan_ronde(profil, [koin] * n, [True] * n, merah, biru,
                                agen, 10, 'neutral',
                                pertama_sebelumnya=random.randrange(n))
            laba.append(r['laba'][kursi])
            for a in r['aksi'][kursi]:
                aksi['semua'][a] += 1
                if biru[kursi] in ('Joker', 10):
                    aksi['rawan'][a] += 1
    for k, v in aksi.items():
        total = sum(v.values()) or 1
        aksi[k] = {a: 100 * x / total for a, x in v.items()}
    margin = 1.96 * np.std(laba, ddof=1) / len(laba) ** 0.5
    return float(np.mean(laba)), float(margin), aksi


def ukur_sesi(agen, sesi=2000, ronde=30, lawan=LAWAN, awal=0):
    """
    Uji dengan meja tetap selama `ronde` ronde, sehingga model lawan sempat
    mengamati. Koin direset tiap ronde. Selang 95% dihitung antarsesi.
    """
    n = JUMLAH_PEMAIN
    rata = []
    with mode_uji(agen):
        for nomor in range(awal, awal + sesi):
            acak = random.Random(nomor)
            profil = [acak.choice(lawan) for _ in range(n)]
            kursi = acak.randrange(n)
            profil[kursi] = 'AI_Belajar'
            agen.mulai_meja()
            total, trend, pertama = 0, 'neutral', acak.randrange(n)
            for r_ke in range(1, ronde + 1):
                random.seed(20_000_000 + nomor * 1000 + r_ke)
                r = mainkan_ronde(profil, [KOIN_AWAL] * n, [True] * n,
                                  random.sample(DECK_DASAR, n),
                                  random.sample(DECK_DASAR, n),
                                  agen, r_ke, trend, pertama_sebelumnya=pertama)
                trend, pertama = r['trend'], r['pertama']
                total += r['laba'][kursi]
            rata.append(total / ronde)
    margin = 1.96 * np.std(rata, ddof=1) / len(rata) ** 0.5
    return float(np.mean(rata)), float(margin)
