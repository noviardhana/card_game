"""Konstanta, path, konfigurasi profil, dan fungsi bantu."""
import os
import argparse

DECK_DASAR = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 'Joker')  # 11 kartu unik
JUMLAH_PEMAIN = 8
KOIN_AWAL = 100
NILAI_ANTE = 5
MAKS_RERAISE = 2       # 1 raise pembuka + maksimal 2 re-raise per ronde
VERSI_MODEL = 5  # naikkan jika arti state/reward berubah
AKSI_TERSEDIA = ('fold', 'call', 'raise')            # aksi pemain non-AI
AKSI_RAISE_AI = ('raise_kecil', 'raise_pot', 'all_in')
AKSI_AI = ('fold', 'call') + AKSI_RAISE_AI             # aksi yang dipelajari AI
NILAI_TARUHAN = {'raise': 10, 'call': 5, 'fold': 0}  # 'raise' = batas MINIMAL saja
# Profil pemain yang diperluas
PILIHAN_PROFIL = (
    'Batu',                    # Tight-Passive: fold > call > raise
    'Calling_Station',         # Loose-Passive: call > fold, rare raise
    'Maniak',                  # Loose-Aggressive: raise aggressif
    'Penakut_Bom',            # Bomb-Aware: sensitive terhadap Joker/10
    'Trapper',                # Slow-player: tricky strategy
    'Pressure_Sensitive',      # Adjust terhadap taruhan
    'Copycat',                # Follow momentum/trend
    'Kelly_like',             # Scientific bankroll manager
    'AI_Belajar'              # Machine learning agent
)
# Folder untuk menyimpan seluruh hasil laporan (CSV & PNG)
HASIL_DIR = 'hasil'
# Path for menyimpan model AI (tetap di direktori kerja, bukan laporan)
# Semua model disimpan dan dibaca dari folder model/ di root proyek.
# Variabel lingkungan hanya dipakai uji otomatis agar model asli tidak tersentuh.
AKAR_PROYEK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.environ.get('MERAH_BIRU_MODEL_DIR') or os.path.join(AKAR_PROYEK, 'model')
MODEL_AI_PATH = os.path.join(MODEL_DIR, 'ai_model.pkl')
# Path output laporan (semua disimpan di folder 'hasil/')
CSV_LAPORAN_PROFIL = os.path.join(HASIL_DIR, 'laporan_profil.csv')
CSV_LAPORAN_BLUFFING = os.path.join(HASIL_DIR, 'laporan_bluffing.csv')
PNG_PLOT_UTAMA = os.path.join(HASIL_DIR, 'hasil_simulasi_turnamen.png')
PNG_PLOT_BLUFFING = os.path.join(HASIL_DIR, 'hasil_analisis_bluffing.png')
PNG_PLOT_INSIGHT = os.path.join(HASIL_DIR, 'hasil_insight_tambahan.png')
PNG_PLOT_TRAINING = os.path.join(HASIL_DIR, 'hasil_kurva_training.png')
GAYA_RAISE_PROFIL = {
    'Batu':                'kecil',
    'Calling_Station':     'kecil',
    'Maniak':               'besar',
    'Penakut_Bom':         'normal',
    'Trapper':              'besar',
    'Pressure_Sensitive':  'normal',
    'Copycat':             'normal',
    'Kelly_like':          'normal',
    'AI_Belajar':          'normal',
}
PELUANG_BLUFF = {
    'Batu':                0.04,
    'Calling_Station':     0.05,
    'Maniak':               0.30,
    'Penakut_Bom':         0.06,
    'Trapper':              0.20,
    'Pressure_Sensitive':  0.10,
    'Copycat':             0.10,
    'Kelly_like':          0.07,
    'AI_Belajar':          0.15,
}
os.makedirs(HASIL_DIR, exist_ok=True)


def path_model(nama):
    """Nama berkas tanpa folder dianggap berada di folder model/."""
    nama = str(nama)
    return nama if os.path.dirname(nama) else os.path.join(MODEL_DIR, nama)


def bulat_positif(teks):
    try:
        nilai = int(teks)
    except ValueError:
        nilai = 0
    if nilai <= 0:
        raise argparse.ArgumentTypeError("harus bilangan bulat positif")
    return nilai
