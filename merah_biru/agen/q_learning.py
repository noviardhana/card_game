"""Agen tabular Q-Learning."""
import os
import pickle
import random
from collections import deque

import numpy as np

from ..kartu import peluang_menang
from ..konfigurasi import *
from ..penyimpanan import muat_model

class AgenML:
    """
    Agen Q-Learning epsilon-greedy for memutuskan fold/call/raise.
    Dengan fitur penyimpanan model and tracking statistics.
    """

    beku = False      # True saat diuji: tidak belajar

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
                       harga_call, sisa_koin, id_lawan=None):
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
        jumlah = self.keputusan_per_state.get(state, {})
        if random.random() < self.exploration_rate:
            # Eksplorasi diarahkan ke aksi yang sampelnya paling sedikit
            return min(legal, key=lambda a: (jumlah.get(a, 0), random.random()))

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

    # --- Kait yang dipanggil mesin permainan ---
    def mulai_meja(self):
        """Dipanggil saat duduk di meja baru."""

    def amati(self, kursi, aksi):
        """Dipanggil untuk setiap aksi publik di meja."""

    def akhiri_ronde(self, keputusan):
        """keputusan: daftar (kursi, state, aksi, legal, reward)."""
        if self.beku:
            return
        for _, state, aksi, _, reward in keputusan:
            self.belajar(state, aksi, reward)
            self.kurangi_eksplorasi()

    def kurangi_eksplorasi(self):
        """Meluruhkan exploration_rate menuju exploration_min."""
        if self.exploration_rate > self.exploration_min:
            self.exploration_rate *= self.exploration_decay

    def simpan_model(self, path=MODEL_AI_PATH):
        """Menyimpan model AI ke file pickle."""
        path = path_model(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump(self, f)
        print(f"✓ Model AI disimpan ke: {path}")

    @staticmethod
    def muat_model(path=MODEL_AI_PATH):
        """Memuat model AI (termasuk model v4 dari struktur lama)."""
        return muat_model(path)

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
