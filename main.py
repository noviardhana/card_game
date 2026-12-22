"""
Pintu masuk tunggal. Pakai: python main.py <perintah> [opsi]

  latih        training AI dan laporan (--turnamen, --lanjut, --no-show)
  evaluasi     kekuatan AI pada enam skenario
  analisis     menu analisis Q-table
  tonton       turnamen dengan semua kartu terbuka
  eksperimen   bom, duel, lawan, modal, laju
  agen         DQN, opponent modeling, multi-agent, banding
  tala         penyetelan DQN
  dashboard    dashboard web (--serve)

Bantuan tiap perintah: python main.py <perintah> --help
"""
import importlib
import sys

PERINTAH = {
    'latih': ('turnamen', 'main'), 'evaluasi': ('evaluasi', 'main'),
    'analisis': ('analisis', 'main'), 'tonton': ('god_mode', 'main'),
    'eksperimen': ('eksperimen', 'main'), 'agen': ('lanjutan', 'main_agen'),
    'tala': ('lanjutan', 'main_tala'), 'dashboard': ('dashboard', 'main'),
}

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in PERINTAH:
        print(__doc__)
        sys.exit(0 if sys.argv[1:] in ([], ['-h'], ['--help']) else 2)
    modul, fungsi = PERINTAH[sys.argv[1]]
    sys.argv = [f'main.py {sys.argv[1]}'] + sys.argv[2:]
    getattr(importlib.import_module(f'merah_biru.{modul}'), fungsi)()
