"""Uji alur penuh: laporan, God Mode, analisis, dan dashboard."""
import os
import pickle
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]


class UjiAlur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.jalankan(str(AKAR / 'main.py'), 'latih', '--turnamen', '30', '--no-show')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def jalankan(cls, *argumen, masukan=''):
        env = {**os.environ, 'PYTHONPATH': str(AKAR), 'MPLBACKEND': 'Agg',
               'PYTHONIOENCODING': 'utf-8',
               'MERAH_BIRU_MODEL_DIR': str(cls.dir / 'model')}
        p = subprocess.run([sys.executable, *argumen], cwd=cls.dir, env=env, input=masukan,
                           capture_output=True, text=True, encoding='utf-8', timeout=240)
        assert p.returncode == 0, p.stderr[-2000:]
        return p.stdout

    def test_laporan(self):
        for nama in ('laporan_profil.csv', 'laporan_bluffing.csv', 'riwayat_training.csv',
                     'hasil_simulasi_turnamen.png', 'hasil_kurva_training.png'):
            self.assertTrue((self.dir / 'hasil' / nama).exists(), nama)

    def test_model_di_folder_model(self):
        self.assertTrue((self.dir / 'model' / 'ai_model.pkl').exists())
        self.assertFalse((self.dir / 'ai_model.pkl').exists())

    def test_god_mode(self):
        self.jalankan(str(AKAR / 'main.py'), 'tonton', masukan='1\n\n\n\n0\n')
        self.assertTrue(list((self.dir / 'simulasi').glob('*.txt')))
        self.assertTrue(list((self.dir / 'simulasi').glob('*.png')))

    def test_analisis(self):
        kode = ("from merah_biru.analisis import AnalisatorHasil as A\n"
                "a = A(); assert a.load_model(); a.generate_report()")
        keluaran = self.jalankan('-c', kode)
        self.assertIn('PERBANDINGAN STRATEGI', keluaran)

    def test_dashboard(self):
        self.jalankan(str(AKAR / 'main.py'), 'dashboard')
        isi = (self.dir / 'hasil' / 'dashboard.html').read_text(encoding='utf-8')
        self.assertIn('Profil pemain', isi)


class UjiModel(unittest.TestCase):
    def test_dqn_tidak_menyimpan_replay_buffer(self):
        from merah_biru.agen import AgenDQN
        from merah_biru.latihan import latih
        agen = latih(20, buat=AgenDQN)
        self.assertTrue(agen.memori)
        self.assertEqual(pickle.loads(pickle.dumps(agen)).memori, [])


if __name__ == '__main__':
    unittest.main()
