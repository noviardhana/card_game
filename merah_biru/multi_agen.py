"""Multi-agent RL: beberapa agen independen belajar serentak di satu meja."""
import random

from .agen import AgenML
from .konfigurasi import JUMLAH_PEMAIN
from .latihan import LAWAN, turnamen


def latih_multi_agen(jumlah, n_agen=4, buat=AgenML, seed=1):
    """
    Independent learners: tiap agen punya model sendiri dan menghadapi agen
    lain yang juga terus berubah. Kursi sisanya diisi pemain berbasis aturan.

    Mengembalikan (daftar_agen, jumlah_juara_per_agen).
    """
    if not 2 <= n_agen <= JUMLAH_PEMAIN:
        raise ValueError(f"n_agen harus 2 sampai {JUMLAH_PEMAIN}")
    random.seed(seed)
    daftar = [buat(f'Agen{i}') for i in range(n_agen)]
    juara = [0.0] * n_agen
    for _ in range(jumlah):
        kursi = random.sample(range(JUMLAH_PEMAIN), n_agen)
        profil = [random.choice(LAWAN) for _ in range(JUMLAH_PEMAIN)]
        for k in kursi:
            profil[k] = 'AI_Belajar'
        pemenang = turnamen(profil, dict(zip(kursi, daftar)))
        for i, k in enumerate(kursi):
            if k in pemenang:
                juara[i] += 1 / len(pemenang)
    return daftar, juara
