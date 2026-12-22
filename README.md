# Turnamen Kartu Merah-Biru

Simulasi turnamen kartu berbasis gertakan dan peluang, dengan agen AI yang belajar melalui *tabular Q-Learning*.

![Versi](https://img.shields.io/badge/versi-4.0-blue)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![Lisensi](https://img.shields.io/badge/lisensi-MIT--style-green)

**Fitur utama:** 8 pemain per turnamen, 9 karakter, 135 state AI, side pot, dan God Mode.

Dokumen lain: [Arsitektur](ARCHITECTURE.md), [Analisis proses dan hasil](ANALYSIS.md), dan [Panduan pelengkap](PANDUAN.md).

## Daftar Isi

- [Memulai](#memulai)
- [Struktur Proyek](#struktur-proyek)
- [Aturan Permainan](#aturan-permainan)
- [Karakter Pemain](#karakter-pemain)
- [Model AI](#model-ai)
- [Agen Lanjutan](#agen-lanjutan)
- [Dashboard Web](#dashboard-web)
- [God Mode](#god-mode)
- [Berkas Output](#berkas-output)
- [Keterbatasan dan Rencana](#keterbatasan-dan-rencana)
- [Temuan yang Perlu Ditinjau](#temuan-yang-perlu-ditinjau)
- [Riwayat Versi](#riwayat-versi)
- [Referensi](#referensi)
- [Lisensi](#lisensi)

---

## Memulai

```bash
# 1. Pasang dependensi
pip install -r requirements.txt

# 2. Latih AI
python simulasi_turnamen.py --turnamen 80000 --no-show

# 3. Tonton turnamen dengan kartu terbuka
python tonton_god_mode.py
```

### Daftar Perintah

| Kebutuhan | Perintah |
|---|---|
| Melatih dari nol atau melanjutkan (dengan menu) | `python simulasi_turnamen.py` |
| Melanjutkan training tanpa menu | `python simulasi_turnamen.py --turnamen 5000 --lanjut --no-show` |
| Menguji kekuatan AI | `python evaluasi_ai.py --ronde 100000` |
| Menganalisis Q-table | `python analisis_hasil_simulasi.py` |
| Menonton turnamen eksibisi | `python tonton_god_mode.py` |
| Menjalankan eksperimen | `python eksperimen.py` |

## Struktur Proyek

```
simulasi_turnamen_kartu/
├── simulasi_turnamen.py         Skrip: training dan laporan
├── latih_lanjutan.py            Skrip: DQN, opponent modeling, multi-agent
├── evaluasi_ai.py               Skrip: uji AI melawan pemain acuan
├── analisis_hasil_simulasi.py   Skrip: menu analisis Q-table
├── tonton_god_mode.py           Skrip: mode tonton
├── eksperimen.py                Skrip: eksperimen
├── tala_dqn.py                  Skrip: penyetelan DQN multi-seed
├── dashboard.py                 Skrip: dashboard web
├── streamlit_app.py             Dashboard Streamlit (Inggris)
├── merah_biru/                  Paket utama
│   ├── konfigurasi.py           Konstanta dan path
│   ├── kartu.py                 Skor dan peluang menang
│   ├── taruhan.py               Raise dan bluff
│   ├── profil.py                Pemain berbasis aturan
│   ├── ronde.py                 Mesin satu ronde dan side pot
│   ├── turnamen.py              Turnamen dan statistik
│   ├── agen/
│   │   ├── q_learning.py        Tabular Q-Learning
│   │   ├── dqn.py               Deep Q-Network
│   │   └── model_lawan.py       Opponent modeling
│   ├── multi_agen.py            Multi-agent RL
│   ├── latihan.py               Fungsi latih dan uji
│   ├── penyimpanan.py           Muat dan cadangkan model
│   ├── laporan/                 Metrik, teks, grafik, CSV
│   ├── analisis.py              Analisis Q-table
│   ├── eksperimen.py            Isi eksperimen
│   ├── god_mode.py              Isi mode tonton
│   └── util.py                  Fungsi bantu
├── tests/                       Uji dasar
└── requirements.txt             Dependensi
```

Uji dasar: `python -m unittest discover tests`

---

## Aturan Permainan

Dek berisi 11 kartu: angka `1`–`10` dan satu `Joker`. Setiap pemain memulai dengan **100 koin** dan menerima dua kartu:

- **Kartu Merah:** terbuka dan dapat dilihat lawan.
- **Kartu Biru:** tertutup dan bersifat rahasia.

Pemain terakhir yang masih memiliki koin menjadi **juara**.

### Perhitungan Skor

| Kombinasi | Skor | Keterangan |
|---|---|---|
| Joker + Joker | +∞ | **Double Joker:** menang mutlak |
| Joker + 10 | −∞ | **Bom Joker:** kalah mutlak |
| Joker + kartu lain | Kartu × 2 | Pengganda |
| Tanpa Joker | Merah + Biru | Skor biasa |

Jika skor sama, pemenang ditentukan oleh kartu Biru tertinggi (Joker bernilai 11).

### Alur Satu Ronde

```mermaid
flowchart LR
    A[Pembagian kartu] --> B[Ante 5]
    B --> C{Fold, Call,<br/>atau Raise}
    C --> D[Fase respons<br/>jika ada raise]
    D --> E[Showdown]
    E --> F[Pembagian pot]
    F --> G[Eliminasi]
    G -->|2 pemain atau lebih| A
    G -->|1 pemain tersisa| H[Juara]
```

### Aksi Pemain

| Aksi | Ketentuan |
|---|---|
| **Fold** | Mundur dari ronde. Koin yang sudah dibayar hangus. |
| **Call** | Menyamai taruhan tertinggi (minimal 5), atau all-in jika koin tidak cukup. |
| **Raise** | Minimal 10 di atas taruhan tertinggi, maksimal sebesar pot. |

### Ketentuan Taruhan

- **Giliran berputar:** pemain pertama berpindah ke kursi aktif berikutnya setiap ronde.
- **Re-raise:** setelah raise pembuka, hanya diperbolehkan 2 re-raise. Selanjutnya pemain hanya dapat call atau fold.
- **All-in:** boleh melebihi pot jika dipilih secara sengaja (aksi `all_in` milik AI).
- **Side pot:** pemain hanya dapat memenangkan sebesar kontribusinya dari tiap lawan.
- **Semua pemain fold:** pot dikembalikan.
- **Semua pemain yang bertahan di suatu pot terkena Bom Joker:** tidak ada pemenang. Mereka menerima kembali bagiannya, tetapi koin pemain yang fold tidak dikembalikan.

---

## Karakter Pemain

Pada setiap turnamen, tiap kursi diundi satu karakter. Pemain berbasis aturan mengambil keputusan berdasarkan **kartu Biru** mereka.

| Karakter | Perilaku | Gaya Raise | Peluang Bluff |
|---|---|:---:|:---:|
| `Batu` | Sangat selektif, cenderung fold | Kecil | 4% |
| `Calling_Station` | Hampir selalu ikut | Kecil | 5% |
| `Maniak` | Agresif, sering raise | Besar | 30% |
| `Penakut_Bom` | Menghindar saat melihat Joker atau 10 | Normal | 6% |
| `Trapper` | Berpura-pura lemah pada 5 ronde awal | Besar | 20% |
| `Pressure_Sensitive` | Mudah mundur saat ada raise | Normal | 10% |
| `Copycat` | Meniru suasana ronde sebelumnya | Normal | 10% |
| `Kelly_like` | Raise sebanding dengan kekuatan kartu | Proporsional | 7% |
| `AI_Belajar` | Belajar dari pengalaman | Dipilih sendiri | 15% |

> [!NOTE]
> **Bluff** adalah niat fold yang secara acak diubah menjadi raise, hanya jika koin cukup untuk raise. Besar raise saat bluff ditentukan secara acak, termasuk untuk AI.

---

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

- **Reward:** keuntungan atau kerugian bersih per ronde, termasuk ante.
- **Eksplorasi:** dimulai dari 0,3, meluruh dengan faktor `0.999995` hingga minimal 0,05.
- **Bluff acak:** tidak dipelajari karena bukan keputusan AI.

### Hasil Evaluasi

| Pemain | Koin per ronde |
|---|---:|
| AI v4 | **+39,3** |
| Selalu fold | −5,0 |
| Selalu call | −16,8 |

*Kondisi uji: 100.000 ronde melawan pemain berbasis aturan, dengan bluff dan eksplorasi AI dinonaktifkan. AI dilatih selama 80.000 turnamen. Hasil Anda dapat berbeda. Angka ini tidak sebanding dengan hasil v3 karena aturan permainan telah berubah.*

> [!WARNING]
> Dalam uji A/B (bluff dibandingkan tetap fold), bluff acak **merugikan semua karakter**. Dampak terbesar terjadi pada `AI_Belajar`, sekitar −33 koin per ronde dibandingkan fold.

---

## Agen Lanjutan

```bash
python latih_lanjutan.py dqn       # Deep Q-Network
python latih_lanjutan.py lawan     # opponent modeling
python latih_lanjutan.py marl      # multi-agent RL (--agen 2-8)
python latih_lanjutan.py banding   # latih semua dan bandingkan
```

| Agen | Cara kerja |
|---|---|
| DQN | Jaringan saraf NumPy (9-64-64-5), replay buffer, target network |
| Opponent modeling | Q-Learning dengan state tambahan berupa frekuensi raise lawan |
| Multi-agent RL | Beberapa agen Q independen belajar serentak di satu meja |

Hasil uji (20.000 turnamen training, 2.000 sesi x 30 ronde, satu seed):

| Agen | Koin per ronde (selang 95%) |
|---|---:|
| Q-Learning dasar | +41,4 ± 1,3 |
| DQN | +40,8 ± 1,3 |
| Opponent modeling | +40,2 ± 1,2 |
| Multi-agent (agen dengan juara terbanyak) | +35,6 ± 1,1 |

Pada pengaturan ini belum ada agen lanjutan yang mengungguli Q-Learning dasar.

### Penyetelan DQN

```bash
python tala_dqn.py                # 8 konfigurasi, lalu uji 5 seed (bisa berjam-jam)
python tala_dqn.py --cepat        # uji coba
```

Hasil sementara disimpan di `hasil/tala_cache.csv` sehingga bisa dilanjutkan. Hapus file itu jika kode diubah.

Hasil uji 5 seed (6.000 turnamen training per seed):

| Agen | Koin per ronde (selang 95% antar-seed) |
|---|---:|
| DQN bawaan | +39,62 ± 0,65 |
| DQN `batch_256` | +39,21 ± 0,99 |
| Q-Learning | +39,10 ± 0,55 |

Penyetelan tidak memberi peningkatan, sehingga pengaturan bawaan dipertahankan.

## Dashboard Web

```bash
python dashboard.py               # membuat hasil/dashboard.html
python dashboard.py --serve       # server lokal di http://127.0.0.1:8000
```

Dashboard menampilkan kurva training, tabel, dan grafik yang sudah ada di `hasil/`.

### Dashboard Streamlit (bahasa Inggris)

```bash
pip install -r requirements-dashboard.txt
streamlit run streamlit_app.py
```

Berisi ringkasan, kurva training, bluff, agen, eksperimen, penjelajah Q-table, dan log God Mode.

Model lain dapat diuji atau ditonton dengan `--model`, misalnya `python tonton_god_mode.py --model ai_model_dqn.pkl`.

---

## God Mode

God Mode menampilkan **seluruh kartu**, termasuk kartu rahasia, dan menyajikan jalannya permainan ronde demi ronde. Log disimpan otomatis, dan hasil antarturnamen dapat dibandingkan.

| Pengaturan | Training | God Mode |
|---|:---:|:---:|
| Jumlah pemain | 8 | 4–10 (default 8) |
| Koin awal | 100 | Bebas (default 25) |
| Batas ronde | Tanpa batas | Default 100 |
| Eksplorasi AI | Aktif | Nonaktif |
| Fungsi ronde | `mainkan_ronde()` | `mainkan_ronde()` |

## Berkas Output

| Berkas | Isi |
|---|---|
| `ai_model.pkl` | Q-table dan statistik AI |
| `hasil/hasil_simulasi_turnamen.png` | Win rate, ketahanan, dan distribusi aksi |
| `hasil/hasil_analisis_bluffing.png` | Nilai bluff dibandingkan fold, porsi bluff, dan besar raise |
| `hasil/hasil_insight_tambahan.png` | Bom Joker, gaya raise, dan korelasi bluff |
| `hasil/laporan_profil.csv` | Statistik tiap karakter |
| `hasil/laporan_bluffing.csv` | Hasil uji A/B bluff |
| `hasil/analisis/` | Heatmap, distribusi Q, dan CSV analisis |
| `hasil/hasil_kurva_training.png` | Win rate AI per batch dan eksplorasi |
| `hasil/eksperimen/` | CSV dan grafik eksperimen |
| `simulasi/simulasi_*.txt` | Log God Mode |
| `simulasi/simulasi_*.png` | Grafik koin God Mode |

---

## Keterbatasan dan Rencana

**Keterbatasan saat ini**

- Hanya satu meja per turnamen.
- Pemain berbasis aturan tidak belajar; adaptasi lawan hanya ada di mode multi-agent.

**Rencana lanjutan**

- [x] Deep Q-Network
- [x] Multi-agent reinforcement learning
- [x] Opponent modeling
- [x] Penyetelan DQN dan pengujian dengan beberapa seed
- [x] Dashboard web

---

## Temuan yang Perlu Ditinjau

Hasil penelusuran kode. Belum ada yang diperbaiki. Memperbaiki temuan 1–3 mengubah permainan atau pembelajaran, sehingga model perlu dilatih ulang dan angka hasil di dokumen ini diukur ulang.

### Prioritas tinggi: aturan dan pembelajaran

| No. | Temuan | Bukti | Saran tinjauan |
|:---:|---|---|---|
| 1 | Pemain terakhir yang tersisa masih diberi giliran dan bisa fold, sehingga pot dikembalikan alih-alih dimenangkannya | Uji 1.500 turnamen: 32.049 dari 260.874 ronde (12,3%) berakhir semua fold | Akhiri ronde saat tinggal satu pemain |
| 2 | All-in di bawah kenaikan minimal tetap dihitung raise: membuka giliran lagi dan memakai jatah re-raise | Uji yang sama: 1.305 dari 126.257 raise (1,0%) | Tentukan aturannya untuk raise tidak penuh |
| 3 | State AI tidak memuat koin yang sudah dipertaruhkan di ronde itu, padahal reward mencakupnya | `dapatkan_state()` | Tambahkan ke state, atau hitung reward sejak titik keputusan |

### Prioritas sedang: keakuratan hasil

| No. | Temuan | Dampak |
|:---:|---|---|
| 4 | Cetakan "Isi Otak AI" memilih nilai tertinggi termasuk aksi yang belum pernah dicoba (nilai 0.0) | Aksi yang tercetak bisa berbeda dari yang dimainkan |
| 5 | Banyak pasangan state dan aksi bersampel sedikit (pada latihan 2.000 turnamen: 398 dari 520 di bawah 30 sampel) | Nilai Q di state langka tidak andal |
| 6 | `evaluasi_ai.py` selalu menguji dengan 100 koin, ronde ke-10, dan tren netral | Koin sedikit dan 5 ronde awal (perilaku `Trapper`) tidak teruji |
| 7 | AI tetap belajar saat ditonton di God Mode (tidak disimpan ke berkas) | Perilaku yang ditonton bisa sedikit berbeda dari model tersimpan |
| 8 | Peluang menang menganggap kartu Biru antarlawan independen, padahal kartunya unik | Perkiraan peluang hanya pendekatan |
| 9 | Tabel agen lanjutan memakai satu seed, dan hasil eksperimen awal memakai training kecil | Selisih kecil belum bisa disimpulkan |

### Prioritas rendah: struktur dan kerapian

| No. | Temuan | Lokasi |
|:---:|---|---|
| 10 | Ada tiga putaran turnamen terpisah, sehingga perubahan eliminasi atau giliran harus diterapkan di tiga tempat | `turnamen.py`, `latihan.py`, `god_mode.py` |
| 11 | `bluff_laba` dijumlahkan dan diteruskan, tetapi tidak pernah diisi | `turnamen.py` |
| 12 | `plt.style.use` dipanggil setelah figur dibuat, sehingga gaya grafik pertama bisa berbeda | `laporan/grafik.py` |
| 13 | Analisis hanya mengelompokkan berdasarkan kekuatan kartu dan koin di beberapa grafik, mengabaikan harga, jumlah lawan, dan gaya lawan | `analisis.py` (`_pecah_state`) |
| 14 | "Strategy comparison: AI vs Rule-Based" hanya membaca Q-table AI, tanpa data pemain aturan | `analisis.py` |
| 15 | Model DQN menyimpan replay buffer, sehingga berkasnya jauh lebih besar (sekitar 2 MB dibanding 50 KB setelah 1.000 turnamen) | `agen/dqn.py` |
| 16 | Uji otomatis baru 4 buah; alur laporan, God Mode, dan dashboard belum tercakup | `tests/` |
| 17 | Tampilan dashboard belum diperiksa secara visual | `dashboard.py` |

---

## Riwayat Versi

> [!IMPORTANT]
> `ai_model.pkl` dari versi sebelum 4.0 **tidak kompatibel**, sehingga AI harus dilatih ulang dari nol. Statistik v1 juga tidak dapat dibandingkan langsung dengan versi baru karena aturan taruhan telah berubah.

### v4.0 (Desember 2026): Aturan taruhan baru

- Giliran pertama berputar setiap ronde.
- Raise dibatasi sebesar pot, kecuali all-in yang dipilih secara sengaja.
- Maksimal 2 re-raise per ronde.

### v3.0 (Desember 2026): Peningkatan AI

- State baru berdasarkan peluang menang, pot odds, jumlah lawan, dan koin (135 state).
- AI memilih sendiri ukuran raise (5 aksi).
- Bluff diukur dengan uji A/B dan selang kepercayaan 95%. Baseline peluang acak dihapus.
- Penambahan skrip `evaluasi_ai.py`.

### v2.0 (Desember 2026): Perbaikan bug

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

### v1.0 (Mei 2026)

- Versi awal dengan 8 pemain.

---

## Referensi

- Sutton & Barto, *Reinforcement Learning: An Introduction*
- David Silver, *RL Course* (UCL)
- Stanford CS234
- Osborne & Rubinstein, *An Introduction to Game Theory*
- David Sklansky, *The Theory of Poker*

## Lisensi

Proyek portofolio dan edukasi yang bebas dimodifikasi dan dibagikan (MIT-style). Mohon cantumkan kredit *"Simulasi Turnamen Kartu"*.
