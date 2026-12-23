[← Kembali ke README](../README.md)

# Dokumen Teknis

## Model AI

AI menggunakan *tabular Q-Learning* dan hanya mengakses informasi yang sah, yaitu kartunya sendiri dan kartu Merah lawan.

### Representasi State (135 State)

Contoh state: `Kuat_Cukup_Murah_L23`

| Fitur | Kategori |
|---|---|
| Peluang menang | `SangatLemah` (<10%), `Lemah` (<25%), `Sedang` (<45%), `Kuat` (<70%), `SangatKuat` (sisanya) |
| Sisa koin | `Sedikit` (≤30), `Cukup` (≤80), `Banyak` (>80) |
| Pot odds: call / (pot + call) | `Murah` (≤0,2), `Wajar` (≤0,4), `Mahal` (sisanya) |
| Lawan bertahan | `L1`, `L23`, `L4` (4 atau lebih) |

### Ruang Aksi

| Aksi | Keterangan |
|---|---|
| `fold` | Mundur dari ronde |
| `call` | Menyamai taruhan |
| `raise_kecil` | Raise +10 |
| `raise_pot` | Raise sebesar pot |
| `all_in` | Mempertaruhkan seluruh koin, boleh melebihi pot |

Jika batas re-raise tercapai atau koin tidak cukup, hanya `fold` dan `call` yang tersedia.

### Proses Pembelajaran

- **Reward:** perubahan koin sejak titik keputusan, sehingga fold selalu bernilai 0.
- **Eksplorasi:** peluangnya dimulai dari 0,3 dan meluruh dengan faktor `0.999995` hingga minimal 0,05. Saat bereksplorasi, AI memilih aksi yang sampelnya paling sedikit.
- **Bluff acak:** tidak dipelajari karena bukan keputusan AI.

### Alur training

```mermaid
flowchart TD
    A[Siapkan agen] --> B[Turnamen baru: undi karakter 8 kursi]
    B --> C[Mainkan satu ronde]
    C --> D[AI memperbarui nilai aksinya]
    D -->|masih 2+ pemain| C
    D -->|tinggal juara| E[Catat statistik]
    E -->|belum selesai| B
    E --> F[Simpan model, laporan, grafik, CSV]
```

Beberapa kursi AI di satu meja memakai dan memperbarui Q-table yang sama.

### Agen lanjutan

| Agen | Cara kerja |
|---|---|
| DQN | Jaringan saraf NumPy (9-64-64-5) dengan replay buffer dan target network |
| Opponent modeling | Q-Learning dengan state tambahan berupa frekuensi raise lawan |
| Multi-agent RL | Beberapa agen Q independen belajar serentak di satu meja |



## Arsitektur

Dokumen ini menjelaskan susunan kode.

### Struktur folder

```
simulasi_turnamen_kartu/
├── main.py                  Semua perintah
├── streamlit_app.py         Dashboard Streamlit (Inggris)
├── ulang_latih.py           Latih berulang dan bandingkan
├── requirements.txt         Dependensi
├── merah_biru/
│   ├── konfigurasi.py       Konstanta, path, fungsi bantu
│   ├── kartu.py             Skor dan peluang menang
│   ├── profil.py            Raise, bluff, pemain berbasis aturan
│   ├── ronde.py             Satu ronde, side pot, putaran turnamen
│   ├── turnamen.py          latih
│   ├── latihan.py           Fungsi latih dan uji
│   ├── evaluasi.py          evaluasi
│   ├── lanjutan.py          agen, tala
│   ├── eksperimen.py        eksperimen
│   ├── analisis.py          analisis
│   ├── god_mode.py          tonton
│   ├── dashboard.py         dashboard
│   ├── laporan.py           Metrik, teks, grafik, CSV
│   ├── grafik_laporan.py    Grafik seragam dari CSV
│   ├── penyimpanan.py       Muat dan cadangkan model
│   └── agen/                q_learning, dqn, model_lawan
├── model/                   Model AI (.pkl)
├── docs/                    Dokumentasi
├── hasil/laporan/           Gambar untuk HASIL.md
└── tests/                   Uji otomatis
```

### Lapisan

```mermaid
flowchart TD
    M[main.py] --> A[Perintah: turnamen, evaluasi, lanjutan, eksperimen, god_mode]
    M --> O[Keluaran: analisis, dashboard]
    A --> R[ronde]
    R --> K[kartu, profil]
    R --> G[agen]
    A --> P[penyimpanan]
    K --> C[konfigurasi]
```

### Satu ronde

```mermaid
sequenceDiagram
    participant T as Alur
    participant R as ronde
    participant P as profil
    participant G as agen
    T->>R: mainkan_ronde(profil, koin, kartu, agen)
    loop tiap giliran
        alt kursi AI
            R->>G: dapatkan_state, pilih_aksi
        else pemain aturan
            R->>P: tentukan_aksi_non_ai
        end
        R->>G: amati(kursi, aksi)
    end
    R->>R: bagi_pot
    R->>G: akhiri_ronde(keputusan, reward)
    R-->>T: pot, pemenang, laba, tren
```

### Grafik laporan

`grafik_laporan.buat()` hanya membaca CSV di `hasil/`, sehingga bisa dijalankan tanpa model atau training ulang. Menu laporan penuh pada `analisis` memanggilnya secara otomatis. `merah_biru/__init__.py` memakai backend `Agg`, sehingga tidak ada jendela grafik.

`ulang_latih.py` berada di luar paket. Ia memanggil `main.py latih` dan `main.py evaluasi` sebagai proses terpisah.

### Kontrak agen

Agen baru cukup mewarisi `AgenML` dan mengganti metode yang perlu.

| Metode | Dipanggil saat |
|---|---|
| `mulai_meja()` | Duduk di meja baru |
| `dapatkan_state(...)` | Giliran AI, sebelum memilih |
| `pilih_aksi(state, legal)` | Memilih di antara aksi legal |
| `amati(kursi, aksi)` | Ada aksi publik di meja |
| `akhiri_ronde(keputusan)` | Ronde selesai |

Atribut `beku = True` mematikan pembelajaran saat pengujian. Parameter `agen` pada `mainkan_ronde` boleh satu agen atau `{kursi: agen}`.

### Keputusan rancangan

- **Satu mesin ronde** dipakai training, evaluasi, dan God Mode, sehingga aturannya sama.
- **Hanya informasi sah** yang masuk ke state: kartu sendiri, kartu Merah lawan, dan aksi publik.
- **Model lama tetap terbaca:** `penyimpanan` mengarahkan kelas `AgenML` dari struktur lama ke lokasi baru.

### Hal yang perlu diperhatikan saat mengubah kode

- Eliminasi dan putaran turnamen hanya ada di `ronde.putar_meja`, dipakai training, latihan, dan God Mode.
- Eksperimen `bom` dan mode uji mengubah nilai global sementara, sehingga jangan dijalankan paralel dalam satu proses.
- Jika arti state atau reward berubah, naikkan `VERSI_MODEL`.
- Setelah mengubah kode, jalankan `python -m unittest discover tests`.

## Changelog

#### v5.0 (Desember 2026)

> `ai_model*.pkl` versi sebelumnya **tidak kompatibel**. Latih ulang dari nol.

- Aturan: pemain terakhir langsung menang, dan all-in kecil tidak membuka taruhan lagi.
- AI: reward dihitung sejak titik keputusan, dan peluang menang dihitung tepat.
- Fitur: DQN, opponent modeling, multi-agent, eksperimen, penyetelan DQN, dan dashboard.
- Struktur: paket `merah_biru/`, folder `model/`, dan uji otomatis.
- Laporan: grafik seragam di `hasil/laporan/`, tanpa jendela grafik.
- Alat: `ulang_latih.py` untuk mengukur variasi antar-training.

#### v4.0 (Desember 2026): Aturan taruhan baru

- Giliran pertama berputar setiap ronde.
- Raise dibatasi sebesar pot, kecuali all-in yang dipilih secara sengaja.
- Maksimal 2 re-raise per ronde.

#### v3.0 (Desember 2026): Peningkatan AI

- State baru berdasarkan peluang menang, pot odds, jumlah lawan, dan koin (135 state).
- AI memilih sendiri ukuran raise (5 aksi).
- Bluff diukur dengan uji A/B dan selang kepercayaan 95%. Baseline peluang acak dihapus.
- Penambahan skrip `evaluasi_ai.py`.

#### v2.0 (Desember 2026): Perbaikan bug

<details>
<summary>Lihat detail</summary>

**Perbaikan**

- Tanda reward AI pada ante yang terbalik.
- Pot hangus di God Mode saat semua pemain fold.
- Pemain tereliminasi ikut dihitung fold pada tren `Copycat`.
- `--lanjut` dan `--no-show` diabaikan jika tanpa `--turnamen`.
- Salah ketik di menu dianggap sebagai training baru.
- `--turnamen 0` atau input bukan angka menimbulkan traceback.
- Juara tidak terbaca jika turnamen berhenti di batas ronde.
- Jumlah ronde bertahan kelebihan 1.
- Versi minimal `matplotlib` menjadi 3.6.

**Perubahan**

- Call menyamai taruhan tertinggi, disertai fase respons dan side pot.
- State AI menggunakan kedua kartu.
- Training dan God Mode menggunakan satu fungsi ronde.
- Model lama dicadangkan (`.bak`).

</details>

#### v1.0 (Mei 2026)

- Versi awal dengan 8 pemain.

## Referensi

- Sutton & Barto, *Reinforcement Learning: An Introduction*
- David Silver, *RL Course* (UCL)
- Stanford CS234
- Osborne & Rubinstein, *An Introduction to Game Theory*
- David Sklansky, *The Theory of Poker*
