"""
Simulasi Turnamen Kartu "Merah-Biru" - 8 Pemain, Aturan "Bom Joker"
8 SLOT PEMAIN + 9 PROFIL STRATEGI + PENYIMPANAN MODEL AI + RAISE VARIATIF & BLUFFING
+ ANALISIS PENGARUH BLUFFING & INSIGHT TAMBAHAN (CSV + PLOT)
=====================================================================

VERSI INI (hasil review & perbaikan):
- [FIX] Momentum "trend_ronde" untuk profil Copycat sebelumnya selalu direset
  menjadi 'neutral' di awal setiap ronde SEBELUM dipakai, sehingga efek
  "mengikuti tren" tidak pernah benar-benar aktif. Sekarang trend dihitung
  dari ronde sebelumnya dan dibawa (carry-over) ke ronde berikutnya.
- [FIX] Ronde di mana SEMUA pemain yang masih bertahan (tidak fold) sama-sama
  kena "Bom Joker" (skor -inf) sebelumnya tetap mengangkat satu "pemenang"
  secara acak/tie-break walau seharusnya tidak ada yang menang mutlak.
  Sekarang pot pada kasus ini dikembalikan (refund) ke pemain yang bertahan,
  bukan diberikan ke satu orang.
- [FIX v2.2] Profil 'Calling_Station' sebelumnya TIDAK PERNAH mengembalikan
  aksi 'fold' sama sekali (selalu call, kadang raise). Karena mekanisme
  bluffing (terapkan_bluff) hanya bisa aktif jika keputusan ASLI adalah
  'fold', PELUANG_BLUFF['Calling_Station'] (5%) menjadi konfigurasi yang
  tidak pernah bisa terpakai ("dead config") -- bertentangan dengan
  deskripsi profil ini di dokumentasi ("jarang fold"). Ditambahkan sedikit
  peluang fold saat kartu sangat lemah, supaya sesuai deskripsi & membuat
  bluffing profil ini benar-benar bisa terjadi.
- [BARU] Semua file laporan (CSV & PNG) sekarang disimpan di folder 'hasil/'.

Aturan dasar sama seperti versi sebelumnya, tapi dengan:
1. 8 slot pemain, masing-masing diundi salah satu dari 9 profil strategi:
   - Batu (Tight-Passive): Fold agresif, jarang bet
   - Calling Station (Loose-Passive): Call hampir semua, jarang bet
   - Maniak (Loose-Aggressive): Bet/Raise besar, ambil risiko tinggi
   - Penakut Bom: Aware terhadap risiko Bom Joker
   - Trapper: Slow-play kartu kuat, aggressive sudden
   - Pressure-Sensitive: Adjust terhadap tekanan taruhan lawan
   - Copycat: Mengikuti momentum tren ronde sebelumnya
   - Kelly-like: Manajer bankroll scientific
   - AI_Belajar: agen Q-Learning

2. Sistem penyimpanan model AI dengan pickle:
   - Model AI disimpan setelah training selesai
   - Model dapat dimuat kembali tanpa perlu training ulang
   - Opsi for training lanjutan or fresh start

3. Statistik pemain yang lebih detail:
   - Tracking aksi per profil
   - Aggregate statistics
   - Model performance metrics

4. RAISE VARIATIF & BLUFFING:
   - Besar taruhan saat 'raise' acak antara 10 koin (minimal) 
     s.d. seluruh sisa koin pemain (all-in).
   - Setiap profil punya "gaya" raise sendiri (kecil/normal/besar) yang
     menentukan seberapa condong raise-nya ke arah minimal atau all-in.
   - SEMUA profil -termasuk AI_Belajar- punya peluang BLUFFING: yaitu
     kadang tetap memilih 'raise' walau kartunya sebenarnya lemah.

5. ANALISIS PENGARUH BLUFFING:
   - Tracking setiap kali bluff terjadi (fold asli -> raise gertak).
   - Tracking apakah bluff tersebut berujung MENANG ronde or tidak.
   - Perbandingan win-rate "hasil bluff" vs win-rate umum tiap profil.
   - Perbandingan rata-rata besar raise saat bluffing vs raise asli/jujur.

6. INSIGHT TAMBAHAN:
   - Statistik kemunculan "Bom Joker" (kombinasi Joker-10) & "Double Joker".
   - Statistik ronde yang berakhir "seri Bom Joker" (semua yang bertahan
     sama-sama kalah mutlak -> pot dikembalikan, tidak ada pemenang).
   - Distribusi rata-rata besar raise per profil.
   - Korelasi sederhana antara frekuensi bluff & win-rate per profil.
   - Semua laporan disimpan ke CSV & grafik PNG di folder 'hasil/'.
"""

import argparse
import csv
import random
import pickle
import os
from collections import deque
import shutil
import sys
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime

# --- KONSTANTA GLOBAL ---
DECK_DASAR = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 'Joker')  # 11 kartu unik
JUMLAH_PEMAIN = 8
KOIN_AWAL = 100
NILAI_ANTE = 5
VERSI_MODEL = 3  # naikkan jika arti state/reward berubah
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

assert JUMLAH_PEMAIN <= len(DECK_DASAR), \
    "Jumlah pemain tidak boleh melebihi jumlah kartu unik di deck"

# Folder untuk menyimpan seluruh hasil laporan (CSV & PNG)
HASIL_DIR = 'hasil'
os.makedirs(HASIL_DIR, exist_ok=True)

# Path for menyimpan model AI (tetap di direktori kerja, bukan laporan)
MODEL_AI_PATH = 'ai_model.pkl'
MODEL_STATS_PATH = 'ai_stats.pkl'

# Path output laporan (semua disimpan di folder 'hasil/')
CSV_LAPORAN_PROFIL = os.path.join(HASIL_DIR, 'laporan_profil.csv')
CSV_LAPORAN_BLUFFING = os.path.join(HASIL_DIR, 'laporan_bluffing.csv')
PNG_PLOT_UTAMA = os.path.join(HASIL_DIR, 'hasil_simulasi_turnamen.png')
PNG_PLOT_BLUFFING = os.path.join(HASIL_DIR, 'hasil_analisis_bluffing.png')
PNG_PLOT_INSIGHT = os.path.join(HASIL_DIR, 'hasil_insight_tambahan.png')

# --- KONFIGURASI GAYA RAISE PER PROFIL ---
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

# --- KONFIGURASI PELUANG BLUFFING PER PROFIL ---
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


# --- 1. KELAS AGEN MACHINE LEARNING (Q-LEARNING) ---
class AgenML:
    """
    Agen Q-Learning epsilon-greedy for memutuskan fold/call/raise.
    Dengan fitur penyimpanan model and tracking statistics.
    """

    def __init__(self, nama, learning_rate=0.01, exploration_rate=0.3,
                 exploration_decay=0.999995, exploration_min=0.05):
        self.nama = nama
        self.versi = VERSI_MODEL
        self.q_table = {}
        self.learning_rate = learning_rate
        self.exploration_rate = exploration_rate
        self.exploration_decay = exploration_decay
        self.exploration_min = exploration_min

        # Tracking for statistik
        self.total_keputusan = 0
        self.total_reward = 0
        self.keputusan_per_state = {}
        self.reward_per_aksi = {a: deque(maxlen=20000) for a in AKSI_AI}

    def _pastikan_state_ada(self, state):
        """Menginisialisasi entri Q-table untuk state baru."""
        if state not in self.q_table:
            self.q_table[state] = {aksi: 0.0 for aksi in AKSI_AI}
            self.keputusan_per_state[state] = {aksi: 0 for aksi in AKSI_AI}

    def dapatkan_state(self, kartu_merah, kartu_biru, merah_lawan, pot,
                       harga_call, sisa_koin):
        """
        State: PeluangMenang_Koin_PotOdds_JumlahLawan.
        Hanya memakai informasi yang sah: kartu sendiri & Merah lawan.
        """
        peluang = peluang_menang(kartu_merah, kartu_biru, merah_lawan)
        nama = ('SangatLemah', 'Lemah', 'Sedang', 'Kuat', 'SangatKuat')
        kategori = nama[sum(peluang >= b for b in (0.1, 0.25, 0.45, 0.7))]
        koin = 'Sedikit' if sisa_koin <= 30 else 'Cukup' if sisa_koin <= 80 else 'Banyak'
        odds = harga_call / (pot + harga_call) if harga_call > 0 else 0
        harga = 'Murah' if odds <= 0.2 else 'Wajar' if odds <= 0.4 else 'Mahal'
        n = len(merah_lawan)
        lawan = 'L1' if n <= 1 else 'L23' if n <= 3 else 'L4'
        return f"{kategori}_{koin}_{harga}_{lawan}"

    def pilih_aksi(self, state, legal=AKSI_AI):
        """Epsilon-greedy di antara aksi yang legal."""
        if random.random() < self.exploration_rate:
            return random.choice(legal)

        jumlah = self.keputusan_per_state.get(state, {})
        dicoba = [a for a in legal if jumlah.get(a, 0) > 0]
        if self.exploration_rate > 0:
            belum = [a for a in legal if a not in dicoba]
            if belum:
                return random.choice(belum)
        if not dicoba:
            return 'fold'      # state belum pernah dilatih
        return max(dicoba, key=self.q_table[state].get)

    def belajar(self, state, aksi, reward):
        """Update Q: rata-rata sampel, lalu laju tetap minimal learning_rate."""
        self._pastikan_state_ada(state)
        self.keputusan_per_state[state][aksi] += 1
        laju = max(self.learning_rate, 1 / self.keputusan_per_state[state][aksi])
        self.q_table[state][aksi] += laju * (reward - self.q_table[state][aksi])

        self.total_keputusan += 1
        self.total_reward += reward
        self.reward_per_aksi[aksi].append(reward)

    def kurangi_eksplorasi(self):
        """Meluruhkan exploration_rate menuju exploration_min."""
        if self.exploration_rate > self.exploration_min:
            self.exploration_rate *= self.exploration_decay

    def simpan_model(self, path=MODEL_AI_PATH):
        """Menyimpan model AI ke file pickle."""
        with open(path, 'wb') as f:
            pickle.dump(self, f)
        print(f"✓ Model AI disimpan ke: {path}")

    @staticmethod
    def muat_model(path=MODEL_AI_PATH):
        """Memuat model AI dari file pickle."""
        if os.path.exists(path):
            with open(path, 'rb') as f:
                agen = pickle.load(f)
            if getattr(agen, 'versi', 1) != VERSI_MODEL:
                print(f"⚠ Model '{path}' dari versi lama (state & reward berbeda), "
                      "tidak bisa dipakai. Latih ulang dari nol.")
                return None
            print(f"✓ Model AI dimuat dari: {path}")
            return agen
        else:
            print(f"⚠ File model tidak ditemukan: {path}")
            return None

    def dapatkan_statistik(self):
        """Mengembalikan statistik pembelajaran agen."""
        avg_reward = self.total_reward / self.total_keputusan \
                    if self.total_keputusan > 0 else 0

        avg_reward_per_aksi = {}
        for aksi in AKSI_AI:
            rewards = self.reward_per_aksi[aksi]
            avg_reward_per_aksi[aksi] = np.mean(rewards) if rewards else 0

        return {
            'total_keputusan': self.total_keputusan,
            'total_reward': self.total_reward,
            'avg_reward': avg_reward,
            'exploration_rate': self.exploration_rate,
            'avg_reward_per_aksi': avg_reward_per_aksi,
            'num_states': len(self.q_table)
        }


# --- 2. FUNGSI LOGIKA KARTU (ATURAN BOM JOKER) ---
def nilai_biru(kartu):
    """Nilai numerik kartu Biru for tie-break (Joker dianggap 11)."""
    return 11 if kartu == 'Joker' else kartu


def hitung_skor(merah, biru):
    """
    Menghitung skor akhir tangan seorang pemain dari kartu Merah & Birunya.

    Urutan aturan:
    1. Merah=Joker DAN Biru=Joker -> +inf (menang mutlak)
    2. (Merah=Joker DAN Biru=10) ATAU (Biru=Joker DAN Merah=10)
       -> -inf ("Bom Joker": kalah mutlak)
    3. Hanya salah satu Joker -> kartu lain x 2
    4. Tidak ada Joker -> Merah + Biru
    """
    if merah == 'Joker' and biru == 'Joker':
        return float('inf')
    elif (merah == 'Joker' and biru == 10) or (biru == 'Joker' and merah == 10):
        return float('-inf')
    elif merah == 'Joker':
        return biru * 2
    elif biru == 'Joker':
        return merah * 2
    else:
        return merah + biru


def peluang_menang(merah, biru, merah_lawan):
    """
    Perkiraan peluang tangan ini mengalahkan semua lawan yang masih bertahan.
    Kartu Biru lawan dianggap acak dari kartu selain Biru milik sendiri
    (antar lawan dianggap independen).
    """
    saya = (hitung_skor(merah, biru), nilai_biru(biru))
    if saya[0] == float('-inf'):
        return 0.0
    mungkin = [b for b in DECK_DASAR if b != biru]
    peluang = 1.0
    for m in merah_lawan:
        kalah = sum((hitung_skor(m, b), nilai_biru(b)) < saya for b in mungkin)
        peluang *= kalah / len(mungkin)
    return peluang


# --- 2b. SISTEM RAISE VARIATIF & BLUFFING ---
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


# --- 3. FUNGSI KEPUTUSAN PEMAIN NON-AI ---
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


# --- 3b. MESIN SATU RONDE (dipakai training DAN God Mode) ---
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
                  kartu_biru, agen, ronde_ke, trend, log=None):
    """
    Menjalankan satu ronde lengkap. koin_pemain diubah langsung.

    Fase 1: tiap pemain memilih fold/call/raise.
    Fase 2: pemain yang taruhannya di bawah taruhan tertinggi harus
            menyamai (call) atau fold.
    """
    catat = log or (lambda pesan: None)
    n = len(profil_pemain)
    aktif = [i for i in range(n) if pemain_aktif[i]]
    koin_awal = list(koin_pemain)
    kontribusi = [0] * n
    taruhan = [0] * n              # di luar ante
    masih_main = set(aktif)
    aksi_ronde = [[] for _ in range(n)]
    raise_info = {}                # id -> (besar, is_bluff)
    keputusan_ai = []              # (id, state, aksi)
    niat_fold = {}                 # id -> True jika diundi jadi bluff
    taruhan_tertinggi = 0
    raise_count = 0

    def bayar(i, jumlah):
        koin_pemain[i] -= jumlah
        kontribusi[i] += jumlah

    for i in aktif:
        bayar(i, min(NILAI_ANTE, koin_pemain[i]))

    def putuskan(i, respons):
        nonlocal taruhan_tertinggi, raise_count
        profil = profil_pemain[i]
        if respons:
            harga = taruhan_tertinggi - taruhan[i]
        else:
            harga = max(NILAI_TARUHAN['call'], taruhan_tertinggi)
        is_bluff = False
        pilihan_ai = None
        koin = koin_pemain[i]
        bisa_raise = not respons and koin > taruhan_tertinggi

        if profil == 'AI_Belajar':
            lawan = [kartu_merah[j] for j in sorted(masih_main) if j != i]
            harga_nyata = min(taruhan_tertinggi - taruhan[i] if respons else harga, koin)
            state = agen.dapatkan_state(kartu_merah[i], kartu_biru[i], lawan,
                                        sum(kontribusi), harga_nyata, koin)
            legal = ('fold', 'call') + (AKSI_RAISE_AI if bisa_raise else ())
            aksi = pilihan_ai = agen.pilih_aksi(state, legal)
        else:
            aksi, _, _ = tentukan_aksi_non_ai(
                profil, kartu_biru[i], koin, ronde_ke,
                raise_count > 0, trend, boleh_bluff=False)
            if respons and aksi != 'fold':
                aksi = 'call'

        # Bluff diundi hanya saat niat fold DAN raise memungkinkan, sehingga
        # kelompok "jadi bluff" dan "tetap fold" sebanding (uji A/B).
        if aksi == 'fold' and bisa_raise:
            aksi, is_bluff = terapkan_bluff(aksi, profil, koin)
            niat_fold[i] = is_bluff
            if is_bluff:
                pilihan_ai = None      # hasil acak, tidak dipelajari AI

        total = 0
        if aksi == 'raise' or aksi in AKSI_RAISE_AI:
            minimal = taruhan_tertinggi + NILAI_TARUHAN['raise']
            if aksi == 'raise_kecil':
                total = minimal
            elif aksi == 'raise_pot':
                total = max(minimal, taruhan_tertinggi + sum(kontribusi) + harga)
            elif aksi == 'all_in':
                total = koin
            else:
                total = max(minimal, hitung_taruhan('raise', profil, kartu_biru[i], koin))
            total = min(total, koin)
            if total <= taruhan_tertinggi:
                aksi, is_bluff = 'call', False
            else:
                aksi = 'raise'

        if aksi == 'fold':
            masih_main.discard(i)
            dibayar = 0
        elif aksi == 'call':
            dibayar = min(harga, koin_pemain[i])
        else:
            dibayar = total
            raise_info[i] = (total, is_bluff)
            raise_count += 1

        bayar(i, dibayar)
        taruhan[i] += dibayar
        taruhan_tertinggi = max(taruhan_tertinggi, taruhan[i])
        aksi_ronde[i].append(aksi)
        if pilihan_ai is not None:
            keputusan_ai.append((i, state, pilihan_ai))

        tanda = ' 🎭[BLUFF]' if is_bluff else ''
        catat(f"   Pemain {i} ({profil}): {aksi.upper():<5} bayar {dibayar} koin, "
              f"sisa {koin_pemain[i]}{tanda}")

    for i in aktif:
        if koin_pemain[i] == 0:
            aksi_ronde[i].append('call')
            catat(f"   Pemain {i} ({profil_pemain[i]}): ALL-IN dari ante")
        else:
            putuskan(i, respons=False)

    for i in aktif:
        if i in masih_main and koin_pemain[i] > 0 and taruhan[i] < taruhan_tertinggi:
            putuskan(i, respons=True)

    # Tren ronde ini dipakai Copycat di ronde berikutnya. Yang dihitung
    # hanya pemain aktif, bukan pemain yang sudah tereliminasi.
    jumlah_fold = len(aktif) - len(masih_main)
    trend_baru = 'neutral'
    if raise_count >= 3:
        trend_baru = 'aggressive'
    if jumlah_fold * 2 >= len(aktif):
        trend_baru = 'passive'

    pot = sum(kontribusi)
    skor = {i: hitung_skor(kartu_merah[i], kartu_biru[i])
            for i in sorted(masih_main)}
    if skor:
        pembayaran, daftar_pot = bagi_pot(kontribusi, skor, kartu_biru)
    else:
        pembayaran, daftar_pot = list(kontribusi), []   # semua fold: refund

    for i in range(n):
        koin_pemain[i] += pembayaran[i]

    # Reward AI = untung/rugi bersih satu ronde (ante ikut dihitung)
    for i, state, aksi in keputusan_ai:
        agen.belajar(state, aksi, koin_pemain[i] - koin_awal[i])
        agen.kurangi_eksplorasi()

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
    }


# --- 4. FUNGSI SIMULASI SATU TURNAMEN ---
def jalankan_satu_turnamen(agen_cerdas):
    """
    Menjalankan satu turnamen 8 pemain hingga tersisa satu pemain.
    Sekaligus mencatat statistik bluffing & kemunculan Bom Joker.
    """
    koin_pemain = [KOIN_AWAL] * JUMLAH_PEMAIN
    pemain_aktif = [True] * JUMLAH_PEMAIN
    profil_pemain = [random.choice(PILIHAN_PROFIL) for _ in range(JUMLAH_PEMAIN)]
    ronde_bertahan = [0] * JUMLAH_PEMAIN
    aksi_pemain = [{'fold': 0, 'call': 0, 'raise': 0} for _ in range(JUMLAH_PEMAIN)]

    # --- Tracking: Bluffing & Bom Joker ---
    bluff_attempt = [0] * JUMLAH_PEMAIN        # jumlah kali profil ini bluff
    bluff_menang = [0] * JUMLAH_PEMAIN         # jumlah kali bluff berujung menang ronde
    raise_asli_sum = [0] * JUMLAH_PEMAIN       # total nilai raise JUJUR (bukan bluff)
    raise_asli_count = [0] * JUMLAH_PEMAIN
    raise_bluff_sum = [0] * JUMLAH_PEMAIN      # total nilai raise saat BLUFF
    raise_bluff_count = [0] * JUMLAH_PEMAIN
    bom_negatif_total = 0                      # jumlah tangan kena "Bom Joker" (-inf)
    bom_positif_total = 0                      # jumlah tangan "Double Joker" (+inf)
    seri_bom_joker_total = 0                   # jumlah ronde "seri" (semua bertahan = -inf, pot direfund)

    bluff_laba = [0] * JUMLAH_PEMAIN           # total untung/rugi ronde bluff
    # per kursi, kelompok [bluff, tetap fold]: [n, jumlah, jumlah kuadrat]
    uji_bluff = [[[0, 0, 0], [0, 0, 0]] for _ in range(JUMLAH_PEMAIN)]

    ronde_ke = 0
    trend_ronde = 'neutral'

    while sum(pemain_aktif) > 1:
        ronde_ke += 1
        kartu_merah = random.sample(DECK_DASAR, JUMLAH_PEMAIN)
        kartu_biru = random.sample(DECK_DASAR, JUMLAH_PEMAIN)

        for i in range(JUMLAH_PEMAIN):
            if pemain_aktif[i]:
                skor_i = hitung_skor(kartu_merah[i], kartu_biru[i])
                if skor_i == float('-inf'):
                    bom_negatif_total += 1
                elif skor_i == float('inf'):
                    bom_positif_total += 1

        r = mainkan_ronde(profil_pemain, koin_pemain, pemain_aktif,
                          kartu_merah, kartu_biru, agen_cerdas,
                          ronde_ke, trend_ronde)
        trend_ronde = r['trend']
        if any(w is None for _, w in r['daftar_pot']):
            seri_bom_joker_total += 1

        for i in range(JUMLAH_PEMAIN):
            if i in r['niat_fold']:
                g = uji_bluff[i][0 if r['niat_fold'][i] else 1]
                g[0] += 1
                g[1] += r['laba'][i]
                g[2] += r['laba'][i] ** 2
            for aksi in r['aksi'][i]:
                aksi_pemain[i][aksi] += 1
            if i in r['raise_info']:
                besar, is_bluff = r['raise_info'][i]
                if is_bluff:
                    bluff_attempt[i] += 1
                    raise_bluff_sum[i] += besar
                    raise_bluff_count[i] += 1
                    bluff_laba[i] += r['laba'][i]
                    if r['pemenang'] == i:
                        bluff_menang[i] += 1
                else:
                    raise_asli_sum[i] += besar
                    raise_asli_count[i] += 1

            # eliminasi di akhir ronde supaya hitungan ronde bertahan tepat
            if pemain_aktif[i] and koin_pemain[i] <= 0:
                pemain_aktif[i] = False
                ronde_bertahan[i] = ronde_ke

    if sum(pemain_aktif) == 1:
        pemenang = pemain_aktif.index(True)
    else:
        pemenang = koin_pemain.index(max(koin_pemain))

    ronde_bertahan[pemenang] = ronde_ke

    return {
        'profil_pemain': profil_pemain,
        'pemenang': pemenang,
        'ronde_per_pemain': ronde_bertahan,
        'aksi_per_pemain': aksi_pemain,
        'bluff_attempt': bluff_attempt,
        'bluff_menang': bluff_menang,
        'raise_asli_sum': raise_asli_sum,
        'raise_asli_count': raise_asli_count,
        'raise_bluff_sum': raise_bluff_sum,
        'raise_bluff_count': raise_bluff_count,
        'bom_negatif_total': bom_negatif_total,
        'bom_positif_total': bom_positif_total,
        'seri_bom_joker_total': seri_bom_joker_total,
        'bluff_laba': bluff_laba,
        'uji_bluff': uji_bluff,
    }


# --- 5. FUNGSI SIMULASI BANYAK TURNAMEN ---
def jalankan_simulasi_turnamen(jumlah_turnamen, agen_cerdas=None, lanjut_training=False):
    """
    Menjalankan `jumlah_turnamen` turnamen dengan opsi lanjut/fresh training,
    sekaligus mengagregasi statistik bluffing & insight tambahan.
    """
    if not isinstance(jumlah_turnamen, int) or jumlah_turnamen <= 0:
        raise ValueError("jumlah_turnamen harus berupa bilangan bulat positif")

    if agen_cerdas is None:
        if lanjut_training:
            agen_cerdas = AgenML.muat_model(MODEL_AI_PATH)
            if agen_cerdas is None:
                print("⚠ Model tidak ditemukan, membuat agen baru...")
                agen_cerdas = AgenML("AlphaBot")
        else:
            agen_cerdas = AgenML("AlphaBot")

    statistik = {
        'total_turnamen': jumlah_turnamen,
        'jumlah_kemunculan': {p: 0 for p in PILIHAN_PROFIL},
        'kemenangan_profil': {p: 0 for p in PILIHAN_PROFIL},
        'total_aksi': {p: {'fold': 0, 'call': 0, 'raise': 0}
                      for p in PILIHAN_PROFIL},
        'total_ronde_bertahan': {p: 0 for p in PILIHAN_PROFIL},

        # --- Statistik Bluffing ---
        'bluff_attempt': {p: 0 for p in PILIHAN_PROFIL},
        'bluff_menang': {p: 0 for p in PILIHAN_PROFIL},
        'bluff_laba': {p: 0 for p in PILIHAN_PROFIL},
        'uji_bluff': {p: [[0, 0, 0], [0, 0, 0]] for p in PILIHAN_PROFIL},
        'raise_asli_sum': {p: 0 for p in PILIHAN_PROFIL},
        'raise_asli_count': {p: 0 for p in PILIHAN_PROFIL},
        'raise_bluff_sum': {p: 0 for p in PILIHAN_PROFIL},
        'raise_bluff_count': {p: 0 for p in PILIHAN_PROFIL},

        # --- Statistik Bom Joker ---
        'bom_negatif_total': 0,
        'bom_positif_total': 0,
        'seri_bom_joker_total': 0,
    }

    print(f"\n{'='*70}")
    print(f"Memulai simulasi {jumlah_turnamen:,} turnamen ({JUMLAH_PEMAIN} Pemain/Meja)")
    print(f"Model AI: {agen_cerdas.nama}")
    print(f"Exploration Rate: {agen_cerdas.exploration_rate:.4f}")
    print(f"{'='*70}\n")

    for _ in range(jumlah_turnamen):
        hasil = jalankan_satu_turnamen(agen_cerdas)
        profil_pemain = hasil['profil_pemain']

        for i in range(JUMLAH_PEMAIN):
            profil = profil_pemain[i]
            statistik['jumlah_kemunculan'][profil] += 1
            statistik['total_ronde_bertahan'][profil] += hasil['ronde_per_pemain'][i]
            for aksi in AKSI_TERSEDIA:
                statistik['total_aksi'][profil][aksi] += \
                    hasil['aksi_per_pemain'][i][aksi]

            statistik['bluff_attempt'][profil] += hasil['bluff_attempt'][i]
            statistik['bluff_menang'][profil] += hasil['bluff_menang'][i]
            statistik['bluff_laba'][profil] += hasil['bluff_laba'][i]
            for k in range(2):
                for m in range(3):
                    statistik['uji_bluff'][profil][k][m] += hasil['uji_bluff'][i][k][m]
            statistik['raise_asli_sum'][profil] += hasil['raise_asli_sum'][i]
            statistik['raise_asli_count'][profil] += hasil['raise_asli_count'][i]
            statistik['raise_bluff_sum'][profil] += hasil['raise_bluff_sum'][i]
            statistik['raise_bluff_count'][profil] += hasil['raise_bluff_count'][i]

        statistik['kemenangan_profil'][profil_pemain[hasil['pemenang']]] += 1
        statistik['bom_negatif_total'] += hasil['bom_negatif_total']
        statistik['bom_positif_total'] += hasil['bom_positif_total']
        statistik['seri_bom_joker_total'] += hasil['seri_bom_joker_total']

    print(f"\n{'='*70}")
    print(f"ISI OTAK AI (ATURAN BOM JOKER)")
    print(f"Setelah {jumlah_turnamen:,} Turnamen")
    print(f"{'='*70}\n")

    for state, q_values in sorted(agen_cerdas.q_table.items()):
        aksi_terbaik = max(q_values, key=q_values.get)
        q_ringkas = {k: round(v, 3) for k, v in q_values.items()}
        print(f"  [{state:<22}] → {aksi_terbaik.upper():5} | {q_ringkas}")

    print(f"\n{'='*70}")
    stats_ai = agen_cerdas.dapatkan_statistik()
    print(f"STATISTIK AI:")
    print(f"  Total Keputusan: {stats_ai['total_keputusan']:,}")
    print(f"  Total Reward: {stats_ai['total_reward']:.1f}")
    print(f"  Rata-rata Reward: {stats_ai['avg_reward']:.3f}")
    print(f"  Exploration Rate: {stats_ai['exploration_rate']:.4f}")
    print(f"  Jumlah State Belajar: {stats_ai['num_states']}")
    print(f"  Avg Reward per Aksi: {stats_ai['avg_reward_per_aksi']}")
    print(f"{'='*70}\n")

    statistik['agen_cerdas'] = agen_cerdas
    return statistik


# --- 6. FUNGSI VISUALISASI PLOT UTAMA ---
def tampilkan_plot(statistik, tampilkan=True):
    """Menampilkan tiga grafik ringkasan per profil pemain."""
    profil_kunci = list(PILIHAN_PROFIL)
    total_turnamen = statistik['total_turnamen']

    win_rate_per_entry = []
    rata_ronde = []

    for p in profil_kunci:
        muncul = statistik['jumlah_kemunculan'][p]
        menang = statistik['kemenangan_profil'][p]
        ronde = statistik['total_ronde_bertahan'][p]

        rate = (menang / muncul * 100) if muncul > 0 else 0
        rata_r = (ronde / muncul) if muncul > 0 else 0

        win_rate_per_entry.append(rate)
        rata_ronde.append(rata_r)

    fold_rate, call_rate, raise_rate = [], [], []
    for p in profil_kunci:
        aksi = statistik['total_aksi'][p]
        total_aksi = aksi['fold'] + aksi['call'] + aksi['raise']
        total_aksi = total_aksi if total_aksi != 0 else 1

        fold_rate.append((aksi['fold'] / total_aksi) * 100)
        call_rate.append((aksi['call'] / total_aksi) * 100)
        raise_rate.append((aksi['raise'] / total_aksi) * 100)

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    plt.style.use('seaborn-v0_8-darkgrid')

    warna_profil = {
        'Batu': '#2E86C1',
        'Calling_Station': '#28B463',
        'Maniak': '#E74C3C',
        'Penakut_Bom': '#F39C12',
        'Trapper': '#9B59B6',
        'Pressure_Sensitive': '#1ABC9C',
        'Copycat': '#E67E22',
        'Kelly_like': '#34495E',
        'AI_Belajar': '#C0392B'
    }
    warna_bar = [warna_profil.get(p, '#95A5A6') for p in profil_kunci]

    peluang_dasar = 100 / JUMLAH_PEMAIN

    axes[0].bar(range(len(profil_kunci)), win_rate_per_entry, color=warna_bar,
                edgecolor='black', linewidth=1.2)
    axes[0].set_title(f'Win Rate per Profil ({JUMLAH_PEMAIN} Pemain)',
                      fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Win Rate (%)', fontsize=11)
    axes[0].set_xticks(range(len(profil_kunci)))
    axes[0].set_xticklabels(profil_kunci, rotation=45, ha='right')
    axes[0].set_ylim(0, max(win_rate_per_entry + [peluang_dasar]) + 10)
    axes[0].axhline(peluang_dasar, color='black', linestyle='--', linewidth=2,
                     label=f'Baseline ({peluang_dasar:.1f}%)')
    axes[0].legend(fontsize=10)
    for i, v in enumerate(win_rate_per_entry):
        axes[0].text(i, v + 1, f"{v:.1f}%", ha='center', fontweight='bold', fontsize=9)

    axes[1].bar(range(len(profil_kunci)), rata_ronde, color=warna_bar,
                edgecolor='black', linewidth=1.2)
    axes[1].set_title('Rata-rata Ronde Bertahan', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Ronde', fontsize=11)
    axes[1].set_xticks(range(len(profil_kunci)))
    axes[1].set_xticklabels(profil_kunci, rotation=45, ha='right')
    for i, v in enumerate(rata_ronde):
        axes[1].text(i, v + 0.3, f"{v:.1f}", ha='center', fontweight='bold', fontsize=9)

    bar_width = 0.7
    axes[2].bar(range(len(profil_kunci)), fold_rate, width=bar_width,
                color='#95A5A6', label='Fold', edgecolor='black', linewidth=0.5)
    axes[2].bar(range(len(profil_kunci)), call_rate, width=bar_width,
                bottom=fold_rate, color='#3498DB', label='Call',
                edgecolor='black', linewidth=0.5)
    axes[2].bar(range(len(profil_kunci)), raise_rate, width=bar_width,
                bottom=np.array(fold_rate) + np.array(call_rate),
                color='#E74C3C', label='Raise', edgecolor='black', linewidth=0.5)
    axes[2].set_title('Distribusi Aksi (Fold/Call/Raise)', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Persentase (%)', fontsize=11)
    axes[2].set_xticks(range(len(profil_kunci)))
    axes[2].set_xticklabels(profil_kunci, rotation=45, ha='right')
    axes[2].legend(loc='upper right', fontsize=10)
    axes[2].set_ylim(0, 105)

    plt.suptitle(
        f'Simulasi Turnamen Kartu "Merah-Biru" dengan Aturan "Bom Joker"\n'
        f'{JUMLAH_PEMAIN} Pemain, {total_turnamen:,} Turnamen, 9 Profil Bermain',
        fontsize=14, fontweight='bold', y=0.98
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_UTAMA, dpi=150, bbox_inches='tight')
    print(f"✓ Grafik disimpan ke: {PNG_PLOT_UTAMA}")
    if tampilkan:
        plt.show()
    plt.close(fig)


# --- 6b. FUNGSI VISUALISASI PENGARUH BLUFFING ---
def nilai_bluff(kelompok):
    """
    Selisih rata-rata koin (jadi bluff - tetap fold) dan setengah lebar
    selang kepercayaan 95% (perkiraan). None jika sampel kurang.
    """
    if min(g[0] for g in kelompok) < 2:
        return None, None
    rata, var = [], []
    for n, s, s2 in kelompok:
        rata.append(s / n)
        var.append(max(0, s2 - s * s / n) / (n - 1) / n)
    return rata[0] - rata[1], 1.96 * (var[0] + var[1]) ** 0.5


def hitung_metrik_bluffing(statistik):
    """
    Menghitung metrik pengaruh bluffing per profil:
    - jumlah percobaan bluff
    - jumlah bluff yang berujung menang ronde
    - win-rate bluff (persentase bluff yang sukses menang ronde)
    - rata-rata besar raise saat bluff vs raise jujur
    - win-rate turnamen keseluruhan (pembanding baseline)

    Mengembalikan dict per profil, siap dipakai untuk plot & CSV.
    """
    hasil = {}
    for p in PILIHAN_PROFIL:
        attempt = statistik['bluff_attempt'][p]
        menang = statistik['bluff_menang'][p]
        muncul = statistik['jumlah_kemunculan'][p]
        menang_turnamen = statistik['kemenangan_profil'][p]

        win_rate_bluff = (menang / attempt * 100) if attempt > 0 else 0
        win_rate_turnamen = (menang_turnamen / muncul * 100) if muncul > 0 else 0

        raise_asli_sum = statistik['raise_asli_sum'][p]
        raise_asli_count = statistik['raise_asli_count'][p]
        raise_bluff_sum = statistik['raise_bluff_sum'][p]
        raise_bluff_count = statistik['raise_bluff_count'][p]

        avg_raise_asli = (raise_asli_sum / raise_asli_count) if raise_asli_count > 0 else 0
        avg_raise_bluff = (raise_bluff_sum / raise_bluff_count) if raise_bluff_count > 0 else 0

        total_raise = raise_asli_count + raise_bluff_count
        persentase_bluff_dari_raise = (raise_bluff_count / total_raise * 100) if total_raise > 0 else 0

        selisih, margin = nilai_bluff(statistik['uji_bluff'][p])
        hasil[p] = {
            'nilai_bluff': selisih,
            'margin_bluff': margin,
            'bluff_attempt': attempt,
            'bluff_menang': menang,
            'win_rate_bluff': win_rate_bluff,
            'win_rate_turnamen': win_rate_turnamen,
            'avg_raise_asli': avg_raise_asli,
            'avg_raise_bluff': avg_raise_bluff,
            'persentase_bluff_dari_raise': persentase_bluff_dari_raise,
        }
    return hasil


def cetak_laporan_bluffing(statistik):
    """Mencetak laporan pengaruh bluffing terhadap kemenangan per profil."""
    metrik = hitung_metrik_bluffing(statistik)

    print(f"\n{'='*90}")
    print(f"PENGARUH BLUFFING TERHADAP HASIL KEMENANGAN")
    print(f"{'='*90}\n")
    header = (f"{'Profil':<20}{'Bluff':>8}{'Menang':>9}{'WinRate Bluff':>16}"
              f"{'WinRate Turnamen':>18}{'Avg Raise Asli':>17}{'Avg Raise Bluff':>18}")
    print(header)
    print('-' * len(header))
    for p in PILIHAN_PROFIL:
        m = metrik[p]
        print(f"{p:<20}{m['bluff_attempt']:>8}{m['bluff_menang']:>9}"
              f"{m['win_rate_bluff']:>15.2f}%{m['win_rate_turnamen']:>17.2f}%"
              f"{m['avg_raise_asli']:>17.1f}{m['avg_raise_bluff']:>18.1f}")

    print(f"\nCatatan:")
    print(f"  - 'WinRate Bluff'     : dari semua percobaan bluff profil ini, berapa % yang")
    print(f"                          berhasil memenangkan pot ronde tersebut.")
    print(f"  - 'WinRate Turnamen'  : win-rate keseluruhan profil ini di semua turnamen")
    print(f"                          (dipakai sebagai pembanding/baseline).")
    print(f"  - 'Avg Raise Asli'    : rata-rata besar taruhan saat raise JUJUR (bukan bluff).")
    print(f"  - 'Avg Raise Bluff'   : rata-rata besar taruhan saat raise hasil BLUFF.")

    print("\nNILAI BLUFF = rata-rata koin (jadi bluff) - (tetap fold), selang 95%:")
    for p in PILIHAN_PROFIL:
        v, m = metrik[p]['nilai_bluff'], metrik[p]['margin_bluff']
        if v is None:
            print(f"  {p:<20} data kurang")
            continue
        arti = ('menguntungkan' if v - m > 0 else
                'merugikan' if v + m < 0 else 'belum jelas')
        print(f"  {p:<20}{v:>+8.2f} ± {m:.2f}  ({arti})")
    print(f"\n  Total ronde 'seri Bom Joker' (semua bertahan kalah mutlak, pot direfund):")
    print(f"    {statistik['seri_bom_joker_total']:,}")
    print(f"{'='*90}\n")

    return metrik


def tampilkan_plot_bluffing(statistik, tampilkan=True):
    """
    Grafik khusus pengaruh bluffing:
    1. Win-rate hasil bluff vs win-rate turnamen umum (perbandingan langsung).
    2. Frekuensi bluff (dari total raise) per profil.
    3. Rata-rata besar raise: jujur vs bluff.
    """
    metrik = hitung_metrik_bluffing(statistik)
    profil_kunci = list(PILIHAN_PROFIL)

    persen_bluff = [metrik[p]['persentase_bluff_dari_raise'] for p in profil_kunci]
    avg_raise_asli = [metrik[p]['avg_raise_asli'] for p in profil_kunci]
    avg_raise_bluff = [metrik[p]['avg_raise_bluff'] for p in profil_kunci]

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    plt.style.use('seaborn-v0_8-darkgrid')

    x = np.arange(len(profil_kunci))
    lebar = 0.35

    nilai = [metrik[p]['nilai_bluff'] or 0 for p in profil_kunci]
    margin = [metrik[p]['margin_bluff'] or 0 for p in profil_kunci]
    axes[0].bar(x, nilai, yerr=margin, capsize=4, edgecolor='black',
                color=['#28B463' if v > 0 else '#C0392B' for v in nilai])
    axes[0].axhline(0, color='black', linewidth=1)
    axes[0].set_title('Nilai Bluff dibanding Fold (selang 95%)', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Koin per ronde')
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(profil_kunci, rotation=45, ha='right')

    axes[1].bar(x, persen_bluff, color='#9B59B6', edgecolor='black')
    axes[1].set_title('Persentase Raise yang Merupakan Bluff', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('% dari Total Raise')
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(profil_kunci, rotation=45, ha='right')
    for i, v in enumerate(persen_bluff):
        axes[1].text(i, v + 0.5, f"{v:.1f}%", ha='center', fontsize=8, fontweight='bold')

    axes[2].bar(x - lebar/2, avg_raise_asli, width=lebar, label='Raise Jujur',
                color='#28B463', edgecolor='black')
    axes[2].bar(x + lebar/2, avg_raise_bluff, width=lebar, label='Raise Bluff',
                color='#E74C3C', edgecolor='black')
    axes[2].set_title('Rata-rata Besar Raise: Jujur vs Bluff', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Koin')
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(profil_kunci, rotation=45, ha='right')
    axes[2].legend(fontsize=9)

    plt.suptitle('Analisis Pengaruh Bluffing terhadap Hasil Kemenangan',
                 fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_BLUFFING, dpi=150, bbox_inches='tight')
    print(f"✓ Grafik pengaruh bluffing disimpan ke: {PNG_PLOT_BLUFFING}")
    if tampilkan:
        plt.show()
    plt.close(fig)


# --- 6c. FUNGSI VISUALISASI INSIGHT TAMBAHAN ---
def tampilkan_plot_insight_tambahan(statistik, tampilkan=True):
    """
    Grafik insight tambahan di luar bluffing:
    1. Frekuensi kemunculan 'Bom Joker' (kalah mutlak) vs 'Double Joker' (menang mutlak).
    2. Rata-rata besar raise keseluruhan (gabungan jujur+bluff) per profil,
       untuk melihat gaya agresi taruhan tiap profil.
    3. Scatter: frekuensi bluff (%) vs win-rate turnamen, untuk melihat apakah
       profil yang lebih sering bluffing benar-benar menang lebih banyak.
    """
    metrik = hitung_metrik_bluffing(statistik)
    profil_kunci = list(PILIHAN_PROFIL)

    warna_profil = {
        'Batu': '#2E86C1', 'Calling_Station': '#28B463', 'Maniak': '#E74C3C',
        'Penakut_Bom': '#F39C12', 'Trapper': '#9B59B6', 'Pressure_Sensitive': '#1ABC9C',
        'Copycat': '#E67E22', 'Kelly_like': '#34495E', 'AI_Belajar': '#C0392B'
    }
    warna_bar = [warna_profil.get(p, '#95A5A6') for p in profil_kunci]

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    plt.style.use('seaborn-v0_8-darkgrid')

    label_bom = ['Bom Joker\n(Kalah Mutlak)', 'Double Joker\n(Menang Mutlak)']
    nilai_bom = [statistik['bom_negatif_total'], statistik['bom_positif_total']]
    axes[0].bar(label_bom, nilai_bom, color=['#C0392B', '#F1C40F'], edgecolor='black')
    axes[0].set_title('Frekuensi Kejadian Kombinasi Joker', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Jumlah Kejadian')
    for i, v in enumerate(nilai_bom):
        axes[0].text(i, v + max(nilai_bom) * 0.01, f"{v:,}", ha='center', fontweight='bold')

    avg_raise_gabungan = []
    for p in profil_kunci:
        total_sum = statistik['raise_asli_sum'][p] + statistik['raise_bluff_sum'][p]
        total_count = statistik['raise_asli_count'][p] + statistik['raise_bluff_count'][p]
        avg_raise_gabungan.append(total_sum / total_count if total_count > 0 else 0)

    axes[1].bar(range(len(profil_kunci)), avg_raise_gabungan, color=warna_bar, edgecolor='black')
    axes[1].set_title('Rata-rata Besar Raise Keseluruhan per Profil', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Koin')
    axes[1].set_xticks(range(len(profil_kunci)))
    axes[1].set_xticklabels(profil_kunci, rotation=45, ha='right')
    for i, v in enumerate(avg_raise_gabungan):
        axes[1].text(i, v + 0.5, f"{v:.1f}", ha='center', fontsize=8, fontweight='bold')

    freq_bluff_pct = []
    win_rate_list = []
    for p in profil_kunci:
        muncul = statistik['jumlah_kemunculan'][p]
        attempt = statistik['bluff_attempt'][p]
        freq = (attempt / muncul * 100) if muncul > 0 else 0
        freq_bluff_pct.append(freq)
        win_rate_list.append(metrik[p]['win_rate_turnamen'])

    for i, p in enumerate(profil_kunci):
        axes[2].scatter(freq_bluff_pct[i], win_rate_list[i], s=140,
                         color=warna_bar[i], edgecolor='black', label=p, zorder=3)
        axes[2].annotate(p, (freq_bluff_pct[i], win_rate_list[i]),
                          textcoords="offset points", xytext=(6, 4), fontsize=8)

    if len(profil_kunci) > 1:
        koef = np.corrcoef(freq_bluff_pct, win_rate_list)[0, 1]
    else:
        koef = 0.0

    axes[2].set_title(f'Frekuensi Bluff vs Win-Rate Turnamen\n(korelasi r = {koef:.2f})',
                      fontsize=12, fontweight='bold')
    axes[2].set_xlabel('Frekuensi Bluff (% dari kemunculan)')
    axes[2].set_ylabel('Win-Rate Turnamen (%)')

    plt.suptitle('Insight Tambahan: Bom Joker, Gaya Agresi Raise, & Korelasi Bluffing',
                 fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_INSIGHT, dpi=150, bbox_inches='tight')
    print(f"✓ Grafik insight tambahan disimpan ke: {PNG_PLOT_INSIGHT}")
    if tampilkan:
        plt.show()
    plt.close(fig)

    return koef


# --- 7. FUNGSI CETAK LAPORAN DETAIL ---
def cetak_laporan_detail(statistik):
    """Cetak laporan statistik lengkap per profil."""
    print(f"\n{'='*80}")
    print(f"LAPORAN DETAIL SIMULASI TURNAMEN")
    print(f"{'='*80}\n")

    for profil in PILIHAN_PROFIL:
        muncul = statistik['jumlah_kemunculan'].get(profil, 0)
        if muncul == 0:
            continue

        menang = statistik['kemenangan_profil'].get(profil, 0)
        ronde = statistik['total_ronde_bertahan'].get(profil, 0)
        aksi = statistik['total_aksi'].get(profil, {'fold': 0, 'call': 0, 'raise': 0})

        win_rate = (menang / muncul * 100) if muncul > 0 else 0
        rata_ronde = (ronde / muncul) if muncul > 0 else 0

        total_aksi = aksi['fold'] + aksi['call'] + aksi['raise']
        fold_pct = (aksi['fold'] / total_aksi * 100) if total_aksi > 0 else 0
        call_pct = (aksi['call'] / total_aksi * 100) if total_aksi > 0 else 0
        raise_pct = (aksi['raise'] / total_aksi * 100) if total_aksi > 0 else 0

        print(f"PROFIL: {profil}")
        print(f"  Kemunculan: {muncul:4d}  |  Kemenangan: {menang:3d}  |  Win Rate: {win_rate:6.2f}%")
        print(f"  Rata-rata Ronde Bertahan: {rata_ronde:.2f}")
        print(f"  Aksi - Fold: {fold_pct:5.1f}%  |  Call: {call_pct:5.1f}%  |  Raise: {raise_pct:5.1f}%")
        print(f"  Total Aksi: {total_aksi:5d}  (Fold: {aksi['fold']:4d}, Call: {aksi['call']:4d}, Raise: {aksi['raise']:4d})")
        print()

    print(f"{'='*80}\n")


# --- 8. FUNGSI EKSPOR CSV ---
def simpan_csv_laporan_profil(statistik, path=CSV_LAPORAN_PROFIL):
    """
    Menyimpan ringkasan lengkap per profil (win rate, ronde bertahan,
    distribusi aksi, & metrik bluffing) ke file CSV di folder 'hasil/'.
    """
    metrik = hitung_metrik_bluffing(statistik)

    kolom = [
        'profil', 'jumlah_kemunculan', 'jumlah_kemenangan', 'win_rate_persen',
        'rata_rata_ronde_bertahan',
        'fold_persen', 'call_persen', 'raise_persen',
        'bluff_attempt', 'bluff_menang', 'win_rate_bluff_persen',
        'persentase_raise_yang_bluff', 'avg_raise_jujur', 'avg_raise_bluff',
    ]

    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(kolom)

        for p in PILIHAN_PROFIL:
            muncul = statistik['jumlah_kemunculan'][p]
            menang = statistik['kemenangan_profil'][p]
            ronde = statistik['total_ronde_bertahan'][p]
            aksi = statistik['total_aksi'][p]

            win_rate = (menang / muncul * 100) if muncul > 0 else 0
            rata_ronde = (ronde / muncul) if muncul > 0 else 0
            total_aksi = aksi['fold'] + aksi['call'] + aksi['raise']
            fold_pct = (aksi['fold'] / total_aksi * 100) if total_aksi > 0 else 0
            call_pct = (aksi['call'] / total_aksi * 100) if total_aksi > 0 else 0
            raise_pct = (aksi['raise'] / total_aksi * 100) if total_aksi > 0 else 0

            m = metrik[p]

            writer.writerow([
                p, muncul, menang, round(win_rate, 2),
                round(rata_ronde, 2),
                round(fold_pct, 2), round(call_pct, 2), round(raise_pct, 2),
                m['bluff_attempt'], m['bluff_menang'], round(m['win_rate_bluff'], 2),
                round(m['persentase_bluff_dari_raise'], 2),
                round(m['avg_raise_asli'], 2), round(m['avg_raise_bluff'], 2),
            ])

    print(f"✓ Laporan profil (CSV) disimpan ke: {path}")


def simpan_csv_laporan_bluffing(statistik, path=CSV_LAPORAN_BLUFFING):
    """
    Menyimpan tabel khusus perbandingan bluffing vs performa umum,
    plus ringkasan global, ke file CSV di folder 'hasil/'.
    """
    metrik = hitung_metrik_bluffing(statistik)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'profil', 'bluff_attempt', 'bluff_menang', 'win_rate_bluff_persen',
            'win_rate_turnamen_persen', 'nilai_bluff_koin', 'margin_95'
        ])

        for p in PILIHAN_PROFIL:
            m = metrik[p]
            v = m['nilai_bluff']
            writer.writerow([
                p, m['bluff_attempt'], m['bluff_menang'],
                round(m['win_rate_bluff'], 2), round(m['win_rate_turnamen'], 2),
                '' if v is None else round(v, 2),
                '' if v is None else round(m['margin_bluff'], 2),
            ])

        total_bluff = sum(statistik['bluff_attempt'].values())
        total_bluff_menang = sum(statistik['bluff_menang'].values())
        win_rate_global = (total_bluff_menang / total_bluff * 100) if total_bluff > 0 else 0

        writer.writerow([])
        writer.writerow(['RINGKASAN_GLOBAL', '', '', '', '', ''])
        writer.writerow(['total_bluff_attempt', total_bluff])
        writer.writerow(['total_bluff_menang', total_bluff_menang])
        writer.writerow(['win_rate_bluff_global_persen', round(win_rate_global, 2)])
        writer.writerow(['bom_joker_negatif_total', statistik['bom_negatif_total']])
        writer.writerow(['bom_joker_positif_total (double joker)', statistik['bom_positif_total']])
        writer.writerow(['seri_bom_joker_total (pot direfund, tanpa pemenang)', statistik['seri_bom_joker_total']])

    print(f"✓ Laporan bluffing (CSV) disimpan ke: {path}")


# --- 9. MAIN PROGRAM ---
def _bulat_positif(teks):
    try:
        nilai = int(teks)
    except ValueError:
        nilai = 0
    if nilai <= 0:
        raise argparse.ArgumentTypeError("harus bilangan bulat positif")
    return nilai


def _cadangkan_model(path=MODEL_AI_PATH):
    """Menyalin model lama sebelum ditimpa."""
    if os.path.exists(path):
        cadangan = f"{path}.{datetime.now():%Y%m%d_%H%M%S}.bak"
        shutil.copy2(path, cadangan)
        print(f"✓ Model lama dicadangkan ke: {cadangan}")


def _parse_argumen():
    parser = argparse.ArgumentParser(
        description="Simulasi Turnamen Kartu Merah-Biru dengan Aturan Bom Joker"
    )
    parser.add_argument('--turnamen', type=_bulat_positif, default=None,
                         help='Jumlah turnamen yang dijalankan (default: 1000)')
    parser.add_argument('--lanjut', action='store_true',
                         help='Lanjutkan training model AI sebelumnya jika ada')
    parser.add_argument('--no-show', action='store_true',
                         help='Jangan tampilkan jendela plot (hanya simpan PNG)')
    return parser.parse_args()


if __name__ == "__main__":
    print("\n" + "="*70)
    print("SIMULASI TURNAMEN KARTU 'MERAH-BIRU' DENGAN ATURAN 'BOM JOKER'")
    print("8 Pemain x 9 Profil x Q-Learning AI dengan Model Persistence")
    print("Raise Variatif (10-AllIn), Bluffing, & Analisis Pengaruhnya")
    print(f"Output CSV & PNG akan disimpan di folder: '{HASIL_DIR}/'")
    print("="*70 + "\n")

    args = _parse_argumen()

    if args.turnamen is not None or args.lanjut or args.no_show:
        lanjut = args.lanjut
        jumlah_turnamen = args.turnamen or 1000
        tampilkan_plot_flag = not args.no_show
    else:
        print("Pilihan:")
        print("  1. Training AI baru (fresh start)")
        print("  2. Lanjut training AI sebelumnya")
        pilihan = ''
        while pilihan not in ('1', '2'):
            pilihan = input("Pilih (1 or 2): ").strip()
        lanjut = (pilihan == '2')

        jumlah_turnamen = None
        while jumlah_turnamen is None:
            teks = input("Jumlah turnamen (default 1000): ").strip() or '1000'
            try:
                jumlah_turnamen = _bulat_positif(teks)
            except argparse.ArgumentTypeError as e:
                print(f"⚠ Jumlah turnamen {e}.")
        tampilkan_plot_flag = True

    _cadangkan_model()

    statistik = jalankan_simulasi_turnamen(jumlah_turnamen, lanjut_training=lanjut)

    agen = statistik['agen_cerdas']
    agen.simpan_model(MODEL_AI_PATH)

    cetak_laporan_detail(statistik)
    tampilkan_plot(statistik, tampilkan=tampilkan_plot_flag)

    cetak_laporan_bluffing(statistik)
    tampilkan_plot_bluffing(statistik, tampilkan=tampilkan_plot_flag)

    tampilkan_plot_insight_tambahan(statistik, tampilkan=tampilkan_plot_flag)

    simpan_csv_laporan_profil(statistik)
    simpan_csv_laporan_bluffing(statistik)

    print("\n✓ Simulasi selesai!")
    print(f"  - Model AI tersimpan di      : {MODEL_AI_PATH}")
    print(f"  - Grafik utama               : {PNG_PLOT_UTAMA}")
    print(f"  - Grafik pengaruh bluffing   : {PNG_PLOT_BLUFFING}")
    print(f"  - Grafik insight tambahan    : {PNG_PLOT_INSIGHT}")
    print(f"  - CSV laporan per profil     : {CSV_LAPORAN_PROFIL}")
    print(f"  - CSV laporan bluffing       : {CSV_LAPORAN_BLUFFING}")
    print(f"  - Total simulasi AI: {agen.dapatkan_statistik()['total_keputusan']:,} keputusan")