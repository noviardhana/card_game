"""Uji dasar. Jalankan: python -m unittest discover tests"""
import random
import unittest

from merah_biru.agen import AgenDQN, AgenML, AgenModelLawan
from merah_biru.kartu import hitung_skor, peluang_menang
from merah_biru.latihan import turnamen
from merah_biru.ronde import bagi_pot, mainkan_ronde


class UjiAturan(unittest.TestCase):
    def test_skor(self):
        self.assertEqual(hitung_skor('Joker', 'Joker'), float('inf'))
        self.assertEqual(hitung_skor(10, 'Joker'), float('-inf'))
        self.assertEqual(hitung_skor('Joker', 4), 8)
        self.assertEqual(hitung_skor(3, 4), 7)

    def test_side_pot(self):
        bayar, _ = bagi_pot([10, 30, 30], {0: 20, 1: 9, 2: 5}, [9, 5, 3])
        self.assertEqual(bayar, [30, 40, 0])


class UjiPerbaikan(unittest.TestCase):
    def test_pemain_terakhir_tidak_bisa_fold(self):
        for nomor in range(300):
            random.seed(nomor)
            r = mainkan_ronde(['Batu'] * 4, [100] * 4, [True] * 4,
                              [1, 2, 3, 4], [5, 6, 7, 8], AgenML('x'), 10, 'neutral')
            self.assertTrue(r['skor'])

    def test_allin_kecil_tidak_membuka_taruhan(self):
        class Skrip(AgenML):
            def pilih_aksi(self, state, legal):
                self.legal.append(legal)
                return self.aksi.pop(0)
        a = Skrip('x')
        # kursi 0 raise, kursi 1 call, kursi 2 all-in 1 koin di atasnya
        a.aksi, a.legal = ['raise_kecil', 'call', 'all_in', 'call', 'call'], []
        mainkan_ronde(['AI_Belajar'] * 3, [100, 100, 16], [True] * 3,
                      [1, 2, 3], [4, 5, 6], a, 1, 'neutral')
        self.assertEqual([len(x) for x in a.legal[3:]], [2, 2])

    def test_reward_fold_nol(self):
        random.seed(0)
        a = AgenML('x')
        for nomor in range(300):
            mainkan_ronde(['AI_Belajar', 'Maniak', 'Batu', 'Trapper'], [100] * 4,
                          [True] * 4, [1, 2, 3, 4], [5, 6, 7, 8], a, nomor, 'neutral')
        self.assertTrue(all(q['fold'] == 0 for q in a.q_table.values()))

    def test_peluang_tanpa_pengembalian(self):
        # Biru 3, dua lawan Merah 1: Biru 1, 2, 4, 5, Joker kalah -> 5 x 4 cara
        self.assertAlmostEqual(peluang_menang(4, 3, [1, 1]), 20 / 90)


class UjiAgen(unittest.TestCase):
    def test_koin_tidak_hilang(self):
        random.seed(0)
        for kelas in (AgenML, AgenDQN, AgenModelLawan):
            agen = kelas('uji')
            for nomor in range(200):
                koin = [100] * 4
                mainkan_ronde(['AI_Belajar', 'Maniak', 'Batu', 'AI_Belajar'],
                              koin, [True] * 4, [1, 2, 3, 4], [5, 6, 7, 8],
                              agen, nomor, 'neutral')
                self.assertEqual(sum(koin), 400)

    def test_multi_agen(self):
        random.seed(0)
        agen = {0: AgenML('a'), 1: AgenML('b')}
        turnamen(['AI_Belajar', 'AI_Belajar', 'Maniak', 'Batu'], agen)
        self.assertTrue(all(a.total_keputusan for a in agen.values()))


if __name__ == '__main__':
    unittest.main()
