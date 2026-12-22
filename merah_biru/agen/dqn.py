"""Deep Q-Network kecil berbasis NumPy (tanpa dependensi tambahan)."""
import random

import numpy as np

from ..kartu import nilai_biru, peluang_menang
from ..konfigurasi import AKSI_AI
from .q_learning import AgenML

N_FITUR = 9
SKALA_REWARD = 100.0


class AgenDQN(AgenML):
    """
    Jaringan 9-64-64-5 dengan replay buffer dan target network.

    Di dalam satu ronde, keputusan yang berurutan dihubungkan dengan bootstrap
    dari target network; keputusan terakhir menerima untung/rugi ronde.
    Loss memakai MSE (bukan Huber) karena yang dicari adalah nilai harapan
    dari reward yang ekornya panjang.
    """

    def __init__(self, nama, learning_rate=0.001, ukuran_memori=50000,
                 batch=64, latih_tiap=4, sinkron_tiap=500, seed=0, neuron=64,
                 **opsi):
        super().__init__(nama, learning_rate=learning_rate, **opsi)
        self.rng = np.random.default_rng(seed)
        ukuran = (N_FITUR, neuron, neuron, len(AKSI_AI))
        self.bobot = []
        for masuk, keluar in zip(ukuran, ukuran[1:]):
            self.bobot += [self.rng.normal(0, (2 / masuk) ** 0.5, (masuk, keluar)),
                           np.zeros(keluar)]
        self.bobot[-2] *= 0.1
        self.target = [w.copy() for w in self.bobot]
        self.adam_m = [np.zeros_like(w) for w in self.bobot]
        self.adam_v = [np.zeros_like(w) for w in self.bobot]
        self.langkah = 0
        self.memori, self.ukuran_memori, self.posisi = [], ukuran_memori, 0
        self.batch, self.latih_tiap, self.sinkron_tiap = batch, latih_tiap, sinkron_tiap

    def __getstate__(self):
        # Replay buffer hanya untuk training; tidak ikut disimpan
        return {**self.__dict__, 'memori': [], 'posisi': 0}

    def dapatkan_state(self, kartu_merah, kartu_biru, merah_lawan, pot,
                       harga_call, sisa_koin, id_lawan=None):
        return np.array([
            peluang_menang(kartu_merah, kartu_biru, merah_lawan),
            nilai_biru(kartu_merah) / 11, nilai_biru(kartu_biru) / 11,
            kartu_merah == 'Joker', kartu_biru == 'Joker',
            min(sisa_koin / 200, 4), min(pot / 400, 4),
            harga_call / (pot + harga_call) if harga_call > 0 else 0,
            len(merah_lawan) / 7,
        ], dtype=float)

    @staticmethod
    def _maju(bobot, x):
        lapisan = [x]
        for k in range(0, len(bobot) - 2, 2):
            lapisan.append(np.maximum(lapisan[-1] @ bobot[k] + bobot[k + 1], 0))
        return lapisan, lapisan[-1] @ bobot[-2] + bobot[-1]

    def pilih_aksi(self, state, legal=AKSI_AI):
        if random.random() < self.exploration_rate:
            return random.choice(legal)
        q = self._maju(self.bobot, state)[1]
        return max(legal, key=lambda a: q[AKSI_AI.index(a)])

    def akhiri_ronde(self, keputusan):
        if self.beku:
            return
        per_kursi = {}
        for kursi, *data in keputusan:
            per_kursi.setdefault(kursi, []).append(data)
        for urutan in per_kursi.values():
            for k, (state, aksi, _, reward) in enumerate(urutan):
                akhir = k == len(urutan) - 1
                lanjut = np.zeros(N_FITUR) if akhir else urutan[k + 1][0]
                topeng = np.array([not akhir and a in urutan[k + 1][2] for a in AKSI_AI])
                self._ingat((state, AKSI_AI.index(aksi),
                             (reward - (0 if akhir else urutan[k + 1][3])) / SKALA_REWARD, lanjut, topeng))
                self.total_keputusan += 1
                self.total_reward += reward
                self.reward_per_aksi[aksi].append(reward)
                self.kurangi_eksplorasi()
                if self.total_keputusan % self.latih_tiap == 0:
                    self._latih_batch()

    def _ingat(self, transisi):
        if len(self.memori) < self.ukuran_memori:
            self.memori.append(transisi)
        else:
            self.memori[self.posisi] = transisi
        self.posisi = (self.posisi + 1) % self.ukuran_memori

    def _latih_batch(self):
        if len(self.memori) < 1000:
            return
        pilih = self.rng.integers(len(self.memori), size=self.batch)
        s, a, r, s2, topeng = map(np.array, zip(*(self.memori[i] for i in pilih)))
        q2 = np.where(topeng, self._maju(self.target, s2)[1], -np.inf).max(axis=1)
        sasaran = r + np.where(topeng.any(axis=1), q2, 0)

        lapisan, q = self._maju(self.bobot, s)
        baris = np.arange(self.batch)
        delta = np.zeros_like(q)
        delta[baris, a] = (q[baris, a] - sasaran) / self.batch
        gradien = [None] * len(self.bobot)
        for k in range(len(self.bobot) - 2, -1, -2):
            masukan = lapisan[k // 2]
            gradien[k], gradien[k + 1] = masukan.T @ delta, delta.sum(axis=0)
            if k:
                delta = (delta @ self.bobot[k].T) * (masukan > 0)

        norma = sum(float((g * g).sum()) for g in gradien) ** 0.5
        skala = min(1.0, 5.0 / (norma + 1e-8))
        self.langkah += 1
        for w, g, m, v in zip(self.bobot, gradien, self.adam_m, self.adam_v):
            g = g * skala
            m += 0.1 * (g - m)
            v += 0.001 * (g * g - v)
            w -= (self.learning_rate * (m / (1 - 0.9 ** self.langkah))
                  / (np.sqrt(v / (1 - 0.999 ** self.langkah)) + 1e-8))
        if self.langkah % self.sinkron_tiap == 0:
            self.target = [w.copy() for w in self.bobot]
