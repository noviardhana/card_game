"""Uji dasar. Jalankan: python -m unittest discover tests"""
import random
import unittest

from merah_biru.agen import AgenDQN, AgenML, AgenModelLawan
from merah_biru.kartu import hitung_skor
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
