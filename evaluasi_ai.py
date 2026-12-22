"""
Mengukur kekuatan AI: rata-rata untung/rugi koin per ronde, dibandingkan
dengan strategi acuan pada kartu dan lawan yang sama.
Exploration dan bluff acak milik AI dimatikan.

Pakai: python evaluasi_ai.py [--ronde 100000]
"""
import argparse
import random

import simulasi_turnamen as s

# model disimpan sebagai __main__.AgenML
import __main__
__main__.AgenML = s.AgenML


class Tetap(s.AgenML):
    """Acuan: selalu memilih aksi yang sama."""
    def __init__(self, aksi):
        super().__init__(aksi, exploration_rate=0)
        self.aksi = aksi

    def pilih_aksi(self, state, legal=s.AKSI_AI):
        return self.aksi

    def belajar(self, *args):
        pass


def uji(agen, jumlah_ronde):
    """Mengembalikan daftar untung/rugi AI per ronde."""
    lawan = [p for p in s.PILIHAN_PROFIL if p != 'AI_Belajar']
    hasil = []
    for nomor in range(jumlah_ronde):
        random.seed(nomor)                   # meja & kartu sama untuk semua agen
        profil = [random.choice(lawan) for _ in range(s.JUMLAH_PEMAIN)]
        kursi = random.randrange(s.JUMLAH_PEMAIN)
        profil[kursi] = 'AI_Belajar'
        merah = random.sample(s.DECK_DASAR, s.JUMLAH_PEMAIN)
        biru = random.sample(s.DECK_DASAR, s.JUMLAH_PEMAIN)
        r = s.mainkan_ronde(profil, [s.KOIN_AWAL] * s.JUMLAH_PEMAIN,
                            [True] * s.JUMLAH_PEMAIN, merah, biru, agen,
                            10, 'neutral')
        hasil.append(r['laba'][kursi])
    return hasil


def ringkas(x):
    n = len(x)
    rata = sum(x) / n
    var = sum((v - rata) ** 2 for v in x) / (n - 1)
    return rata, 1.96 * (var / n) ** 0.5


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ronde', type=s._bulat_positif, default=100000)
    n = max(2, parser.parse_args().ronde)

    agen = s.AgenML.muat_model()
    if agen is None:
        raise SystemExit(1)
    agen.exploration_rate = 0.0
    agen.belajar = lambda *a: None           # jangan belajar saat diuji
    s.PELUANG_BLUFF['AI_Belajar'] = 0.0

    dasar = uji(agen, n)
    print("AI           : {:+.2f} ± {:.2f} koin/ronde".format(*ringkas(dasar)))
    for aksi in ('call', 'fold'):
        acuan = uji(Tetap(aksi), n)
        print("Selalu {:<6}: {:+.2f} ± {:.2f} koin/ronde".format(aksi, *ringkas(acuan)))
        print("  AI - acuan : {:+.2f} ± {:.2f}".format(
            *ringkas([a - b for a, b in zip(dasar, acuan)])))
