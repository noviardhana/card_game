# 🎰 Simulasi Turnamen Kartu "Merah-Biru" — Dokumentasi Proyek Lengkap

**Aturan Khusus: "Bom Joker"** · 8 Pemain × 9 Profil Strategi × Q-Learning AI

> Dokumen ini menggabungkan dokumentasi aturan permainan (README) dan
> ringkasan proyek (INDEX) menjadi satu referensi tunggal, sekaligus
> disinkronkan dengan kode aktual di `simulasi_turnamen.py` agar tidak ada
> informasi yang menyesatkan.

---

## 📋 Daftar Isi

1. [Ringkasan Proyek](#1-ringkasan-proyek)
2. [Struktur File Proyek](#2-struktur-file-proyek)
3. [Konsep Dasar Permainan](#3-konsep-dasar-permainan)
4. [Menghitung Skor — Aturan "Bom Joker"](#4-menghitung-skor--aturan-bom-joker)
5. [Alur Satu Ronde](#5-alur-satu-ronde)
6. [Sistem Raise & Bluffing](#6-sistem-raise--bluffing)
7. [9 Profil Pemain](#7-9-profil-pemain)
8. [AI_Belajar — Cara Kerja Q-Learning](#8-ai_belajar--cara-kerja-q-learning)
9. [God Mode Viewer (Mode Eksibisi)](#9-god-mode-viewer-mode-eksibisi)
10. [Cara Menjalankan](#10-cara-menjalankan)
11. [Output yang Dihasilkan](#11-output-yang-dihasilkan)
12. [Rekomendasi Visualisasi Tambahan](#12-rekomendasi-visualisasi-tambahan)
13. [Ide Eksperimen Lanjutan](#13-ide-eksperimen-lanjutan)
14. [Keterbatasan & Rencana Pengembangan](#14-keterbatasan--rencana-pengembangan)
15. [Referensi Belajar](#15-referensi-belajar)

---

## 1. Ringkasan Proyek

| Item | Detail |
|---|---|
| **Nama Proyek** | Simulasi Turnamen Kartu "Merah-Biru" dengan Aturan "Bom Joker" |
| **Versi** | 1.0 |
| **Python** | 3.8+ |
| **Tipe** | Portfolio / Proyek Edukasi Reinforcement Learning |
| **Terakhir diperbarui** | Juli 2026 |

**Fitur utama:**
- 8 slot pemain per meja, masing-masing diundi 1 dari 9 profil strategi setiap turnamen.
- Agen **Q-Learning** (epsilon-greedy) yang belajar dari pengalaman dan modelnya bisa disimpan/dimuat ulang.
- Aturan **"Bom Joker"**: kombinasi Joker + 10 = kalah mutlak.
- **Raise variatif** (10 koin s.d. all-in) dan **bluffing** untuk semua profil, termasuk AI.
- Analisis mendalam: pengaruh bluffing terhadap kemenangan, frekuensi Bom Joker, korelasi bluff vs win-rate.
- **God Mode Viewer**: alat terpisah untuk menonton 1 turnamen eksibisi secara detail dengan kartu semua pemain terbuka (untuk debugging/demo), lengkap dengan logging ke file, **kini benar-benar sinkron secara logika dengan skrip training** *(lihat §10.d–f)*.

---

## 2. Struktur File Proyek

```
simulasi_turnamen_kartu/
├── simulasi_turnamen.py             [MAIN] Program simulasi & training AI
├── analisis_hasil_simulasi.py       [UTILITY] Analisis Q-table lanjutan
├── tonton_god_mode.py               [UTILITY] Eksibisi 1 turnamen, God Mode
├── README_SIMULASI_TURNAMEN.md      [DOC] Dokumen ini
├── requirements.txt                 [DEPS] Python dependencies
│
├── ai_model.pkl                     [DATA] Model AI hasil training (generated)
│
├── hasil/                           [OUTPUT] Laporan simulasi training (generated)
│   ├── hasil_simulasi_turnamen.png
│   ├── hasil_analisis_bluffing.png
│   ├── hasil_insight_tambahan.png
│   ├── laporan_profil.csv
│   └── laporan_bluffing.csv
│
└── simulasi/                        [OUTPUT] Log turnamen eksibisi God Mode (generated)
    └── simulasi_YYYYMMDD_HH-MM-SS.txt
```

---

## 3. Konsep Dasar Permainan

- Satu turnamen dimainkan oleh **8 pemain** (default) duduk di satu meja.
- Setiap pemain diberi salah satu dari **9 profil strategi** secara acak di
  setiap turnamen — pemain #1 di turnamen A bisa jadi "Maniak", tapi di
  turnamen B bisa jadi "Trapper".
- Setiap pemain mulai dengan **100 koin** (mode training/simulasi utama).
- Deck dasar berisi **11 kartu unik**: `1, 2, 3, 4, 5, 6, 7, 8, 9, 10, Joker`.
- Setiap ronde, tiap pemain aktif menerima **2 kartu**: satu **kartu Merah**
  (terbuka ke lawan) dan satu **kartu Biru** (rahasia). Kedua tumpukan
  dibagikan terpisah tanpa pengembalian, sehingga tidak ada dua pemain yang
  memegang kartu Merah yang sama, begitu juga kartu Biru.
- Turnamen berlangsung ronde demi ronde sampai hanya tersisa **satu pemain**
  aktif — dialah pemenang turnamen.

---

## 4. Menghitung Skor — Aturan "Bom Joker"

Skor akhir tangan seorang pemain dihitung dari kombinasi kartu Merah & Biru
miliknya, dengan urutan pengecekan berikut:

| Kombinasi | Skor | Keterangan |
|---|---|---|
| Merah = Joker **dan** Biru = Joker | `+∞` | **Double Joker** — menang mutlak |
| (Merah = Joker & Biru = 10) **atau** (Biru = Joker & Merah = 10) | `−∞` | **Bom Joker** — kalah mutlak |
| Hanya salah satu Joker (pasangannya bukan 10) | kartu lain × 2 | Joker melipatgandakan pasangannya |
| Tidak ada Joker sama sekali | Merah + Biru | Skor biasa |

Pemain dengan skor tertinggi di antara yang masih bertahan (tidak fold)
memenangkan pot ronde tersebut. Jika ada lebih dari satu pemain dengan skor
sama, penentu seri (*tie-break*) adalah nilai kartu Biru (Joker = 11).

> **Kasus khusus "Seri Bom Joker":** jika *semua* pemain yang bertahan di
> ronde itu sama-sama mendapat skor `−∞`, maka **tidak ada pemenang yang
> sah** — pot dikembalikan (refund) ke masing-masing pemain **yang
> bertahan** (tidak fold) sesuai kontribusinya di ronde tersebut. Pemain
> yang sudah FOLD di ronde itu **tidak** ikut menerima refund (mereka tetap
> kehilangan ante-nya, sesuai aturan umum fold di [§5](#5-alur-satu-ronde)).
> Kejadian ini dicatat sebagai statistik `seri_bom_joker_total`.
> *(Lihat [§10](#10-riwayat-perbaikan-logika); untuk fix konsistensi
> `tonton_god_mode.py` lihat [§10.e](#10-riwayat-perbaikan-logika).)*

---

## 5. Alur Satu Ronde

1. **Cek eliminasi** — pemain dengan sisa koin ≤ 0 dinyatakan gugur di awal ronde.
2. **Ante** — setiap pemain aktif otomatis membayar 5 koin ke pot (atau seluruh sisa koinnya jika kurang dari 5).
3. **Fase Taruhan** — setiap pemain aktif memilih salah satu aksi:
   - **Fold** — mundur, kehilangan ante yang sudah dibayar.
   - **Call** — membayar tambahan 5 koin untuk tetap bertahan.
   - **Raise** — menaikkan taruhan dengan besar **acak** antara 10 koin (minimal) hingga *all-in*, tergantung gaya raise profilnya *(lihat §6)*.
   - Pengecualian: pemain dengan sisa koin tepat 0 setelah ante otomatis dianggap **call** tanpa membayar tambahan (tidak bisa fold), agar tetap punya peluang menang pot terakhir sebelum tereliminasi.
4. **Evaluasi pemenang** — di antara pemain yang tidak fold, skor tangan dibandingkan *(§4)* dan pemenang mengambil seluruh pot.
5. **Ulangi** sampai tersisa satu pemain aktif.

> Catatan desain: jika **semua** pemain fold di suatu ronde, pot dikembalikan penuh ke masing-masing pemain (ante tidak hangus). Ini pilihan desain, bukan bug.

---

## 6. Sistem Raise & Bluffing

- **Raise variatif** — besar kenaikan taruhan diambil acak dari rentang
  `[10 koin, seluruh sisa koin]`. Distribusinya condong ke arah tertentu
  ("gaya raise") tergantung profil:
  | Gaya | Kecenderungan |
  |---|---|
  | `kecil` | dekat nilai minimum (10 koin) |
  | `normal` | merata di seluruh rentang |
  | `besar` | dekat *all-in* |
  | `proporsional` (khusus Kelly_like) | sebanding dengan kekuatan kartu Biru relatif terhadap kartu tertinggi |

- **Bluffing** — setiap profil (termasuk AI) punya peluang tertentu untuk
  **membatalkan keputusan fold** dan menggantinya dengan **raise**, meski
  kartunya sebenarnya lemah. Setiap bluff dicatat, dan sistem melacak apakah
  bluff tersebut akhirnya membuat pemain menang ronde itu — data ini dipakai
  untuk laporan "Pengaruh Bluffing" (`hasil/laporan_bluffing.csv`).
  > ⚠️ **Prasyarat penting:** karena bluffing hanya bisa meng-override
  > keputusan yang **aslinya `fold`**, sebuah profil yang keputusan dasarnya
  > *tidak pernah* memilih fold otomatis tidak akan pernah bisa bluffing,
  > berapa pun `PELUANG_BLUFF` yang dikonfigurasi untuknya. Kasus nyata ini
  > pernah terjadi pada profil `Calling_Station` — lihat
  > [§10.f](#10-riwayat-perbaikan-logika).

---

## 7. 9 Profil Pemain

Tabel berikut menggambarkan **karakter strategi** tiap profil beserta
konfigurasi asli dari kode (`GAYA_RAISE_PROFIL` & `PELUANG_BLUFF`).
Angka **win-rate/fold%/call%/raise% aktual** tidak dicantumkan di sini
karena bergantung pada jumlah turnamen & keacakan tiap run — nilai
sebenarnya selalu bisa dicek di `hasil/laporan_profil.csv` setelah simulasi
dijalankan.

| Profil | Tipe | Gaya Raise | Peluang Bluff | Karakter |
|---|---|---|---|---|
| **Batu** | Tight-Passive | Kecil | 4% | Sangat selektif — call otomatis jika kartu Biru = Joker/10, 50% peluang call jika kartu Biru tinggi (≥8), sisanya fold. |
| **Calling_Station** | Loose-Passive | Kecil | 5% | Hampir selalu call apa pun kartunya, jarang raise (10% peluang jika kartu Biru ≥8), dan **kini** punya sedikit peluang fold (5%) saat kartu sangat lemah (≤2) — lihat [§10.f](#10-riwayat-perbaikan-logika). |
| **Maniak** | Loose-Aggressive | Besar | 30% | Sangat agresif — sering raise besar bahkan dengan kartu biasa. Peluang bluff tertinggi. |
| **Penakut_Bom** | Bomb-Aware | Normal | 6% | Langsung fold jika kartu Biru = Joker atau 10 (kombinasi paling berbahaya), tapi raise jika kartu tinggi & aman (≥7). |
| **Trapper** | Slow-Player | Besar | 20% | *Slow-play* di ronde-ronde awal (ronde ≤5), lalu menjadi agresif di ronde berikutnya. |
| **Pressure_Sensitive** | Reaktif | Normal | 10% | Jika sudah ada yang raise duluan, hanya bertahan dengan kartu sangat kuat; selain itu fold. |
| **Copycat** | Trend-Follower | Normal | 10% | Mengikuti tren ronde **sebelumnya** — makin agresif jika ronde lalu banyak raise, makin longgar jika ronde lalu banyak fold. |
| **Kelly_like** | Scientific Bankroll | Proporsional | 7% | Besar raise dihitung proporsional terhadap kekuatan kartu (mirip filosofi Kelly Criterion). |
| **AI_Belajar** | Q-Learning Agent | Normal | 15% | Agen RL yang belajar fold/call/raise dari pengalaman; perilaku berevolusi seiring jumlah turnamen; model bisa disimpan/dimuat (`ai_model.pkl`). |

---

## 8. AI_Belajar — Cara Kerja Q-Learning

### State Space (10 State)

State dibentuk dari kombinasi **kategori kartu Biru** × **status koin**.
Berikut string state **persis seperti yang muncul di log Q-table**
(hasil `AgenML.dapatkan_state()`):

| Kategori Kartu Biru | Kondisi Kartu | State jika Koin > 30 (`Aman`) | State jika Koin ≤ 30 (`Sekarat`) |
|---|---|---|---|
| Joker | `kartu_biru == 'Joker'` | `Joker_Aman` | `Joker_Sekarat` |
| Angka 10 (berisiko) | `kartu_biru == 10` | `Angka_10_Beresiko_Aman` | `Angka_10_Beresiko_Sekarat` |
| Tinggi | `kartu_biru >= 8` (8–9) | `Tinggi_Aman_Aman` | `Tinggi_Aman_Sekarat` |
| Sedang | `kartu_biru >= 5` (5–7) | `Sedang_Aman` | `Sedang_Sekarat` |
| Rendah | selain di atas (1–4) | `Rendah_Aman` | `Rendah_Sekarat` |

> Nama kategori "Tinggi_Aman" secara kebetulan sudah memuat kata "Aman"
> sebelum digabung dengan status koin, sehingga state gabungannya menjadi
> `Tinggi_Aman_Aman` / `Tinggi_Aman_Sekarat`. Ini bukan bug, hanya penamaan
> yang perlu diketahui agar tidak bingung saat membaca Q-table di konsol.

### Action Space (3 Aksi)

- `fold` — mundur dari ronde.
- `call` — bertahan dengan membayar 5 koin.
- `raise` — menaikkan taruhan; besarnya **variabel** (10 koin s.d. all-in), **bukan nilai tetap**.

### Reward

- Jika aksi = `fold` → reward = `−NILAI_ANTE` (−5).
- Jika aksi = `call`/`raise` → reward = `(koin akhir ronde − koin awal ronde) + NILAI_ANTE`.

### Dinamika Belajar

| Fase | Exploration Rate (ε) | Karakteristik |
|---|---|---|
| Awal (0–1000 turnamen) | ≈ 0.2 | Q-value masih *noisy*, AI sering mencoba semua aksi |
| Menengah (1000–5000 turnamen) | ≈ 0.1 | Q-value mulai stabil, preferensi aksi mulai terlihat |
| Lanjut (5000+ turnamen) | ≈ 0.01–0.05 | Q-value konvergen, strategi konsisten & mendekati optimal |

`exploration_rate` meluruh secara eksponensial (`exploration_decay = 0.99995`) menuju `exploration_min = 0.01` setiap kali agen belajar dari satu keputusan.

---

## 9. God Mode Viewer (Mode Eksibisi)

Skrip terpisah `tonton_god_mode.py` untuk **menonton 1 turnamen** secara
detail dengan seluruh kartu pemain terbuka (termasuk kartu Biru yang
harusnya rahasia) — berguna untuk demo, debugging, dan memahami
pengambilan keputusan AI langkah demi langkah.

**Perbedaan konfigurasi dari mode training utama:**

| Parameter | Mode Training (`simulasi_turnamen.py`) | Mode God Mode (`tonton_god_mode.py`) |
|---|---|---|
| Jumlah pemain | Tetap 8 | Bisa diatur, 4–10 pemain (default 8) |
| Koin awal | Tetap 100 | Bisa diatur (default **25**) |
| Batas ronde | Tidak dibatasi eksplisit | Dibatasi (default 100 ronde) |
| Exploration AI | Aktif sesuai training | Dimatikan (`exploration_rate = 0.0`) — AI selalu memilih aksi terbaik menurut Q-table |
| Ambang jumlah fold untuk trend Copycat "passive" | Tetap `4` (karena jumlah pemain tetap 8) | Proporsional: `jumlah_pemain // 2`, karena jumlah pemain bisa 4–10 *(deviasi yang disengaja, lihat §10.f — bukan bug)* |
| Output | CSV & PNG di `hasil/` | Log teks di `simulasi/simulasi_YYYYMMDD_HH-MM-SS.txt` |

Fitur tambahan: daftar & perbandingan hasil-hasil simulasi eksibisi yang
tersimpan sebelumnya (menu 2 & 3), dengan parsing otomatis waktu, jumlah
ronde, dan pemenang dari tiap file log.

---

## 10. Cara Menjalankan

### Skenario 1: Training Baru (Fresh Start)
```bash
python simulasi_turnamen.py
# Pilih: 1 (fresh start)
# Jumlah turnamen: 1000 (default)
```

### Skenario 2: Lanjutkan Training
```bash
python simulasi_turnamen.py
# Pilih: 2 (lanjut training)
# Model sebelumnya (ai_model.pkl) dimuat otomatis
```

### Skenario 3: Mode Non-Interaktif (CLI Args)
```bash
python simulasi_turnamen.py --turnamen 5000 --lanjut --no-show
```

### Skenario 4: Analisis Q-Table Lanjutan
```bash
python analisis_hasil_simulasi.py
# Menu interaktif dengan beberapa pilihan analisis
```

### Skenario 5: Tonton 1 Turnamen Eksibisi (God Mode)
```bash
python tonton_god_mode.py
# Pilih: 1 (jalankan turnamen baru & simpan log)
# Atur koin awal, jumlah pemain (4-10), batas ronde
```

---

## 11. Output yang Dihasilkan

### Dari `simulasi_turnamen.py` (mode training)

| File | Isi |
|---|---|
| `ai_model.pkl` | Model AI (Q-table, hyperparameter, statistik) — bisa dimuat ulang |
| `hasil/hasil_simulasi_turnamen.png` | Win rate, rata-rata ronde bertahan, distribusi aksi per profil |
| `hasil/hasil_analisis_bluffing.png` | Win-rate bluff vs umum, % raise yang bluff, rata-rata besar raise jujur vs bluff |
| `hasil/hasil_insight_tambahan.png` | Frekuensi Bom Joker/Double Joker, rata-rata raise per profil, korelasi frekuensi bluff vs win-rate |
| `hasil/laporan_profil.csv` | Ringkasan statistik lengkap per profil |
| `hasil/laporan_bluffing.csv` | Tabel bluffing vs performa umum + ringkasan global |

### Dari `analisis_hasil_simulasi.py` (opsional, analisis lanjutan)

| File | Isi |
|---|---|
| `q_value_heatmap.png` | Heatmap 10 state × 3 aksi |
| `q_distribution.png` | Histogram distribusi Q-value per aksi |
| `q_table_export.csv` | Q-table lengkap, siap dibuka di Excel/pandas |

### Dari `tonton_god_mode.py` (mode eksibisi)

| File | Isi |
|---|---|
| `simulasi/simulasi_YYYYMMDD_HH-MM-SS.txt` | Log lengkap 1 turnamen, kartu semua pemain terbuka per ronde |

---

## 12. Rekomendasi Visualisasi Tambahan

Grafik yang **sudah** dihasilkan kode (§12) sudah cukup kuat untuk
portofolio, tapi semuanya bersifat **snapshot akhir** (setelah training
selesai). Untuk melengkapi cerita "AI ini benar-benar belajar", berikut
visualisasi tambahan yang paling bernilai jika ingin ditambahkan:

1. **Kurva belajar AI dari waktu ke waktu (learning curve)** — plot
   rata-rata reward atau win-rate AI_Belajar per *batch* N turnamen
   (mis. tiap 100 turnamen) sepanjang training. Ini paling efektif untuk
   membuktikan Q-Learning bekerja, karena grafik yang ada sekarang hanya
   menunjukkan hasil akhir, bukan progresnya. Perlu sedikit modifikasi
   kode untuk mencatat statistik per-batch (belum ada di kode saat ini).

2. **Exploration rate decay curve** — plot `exploration_rate` terhadap
   jumlah keputusan/turnamen, untuk memvisualisasikan transisi AI dari
   *eksplorasi* ke *eksploitasi*. Datanya sederhana didapat (`agen.exploration_rate` tercatat tiap step) dan memperkuat narasi teknis Q-Learning.

3. **Head-to-head win-rate antar profil (confusion-matrix style heatmap)**
   — sesuai Hipotesis 2 di §14: siapa mengalahkan siapa. Berguna untuk
   insight strategi, tapi butuh eksperimen tambahan (isolasi pasangan profil).

4. **Grafik dinamika koin per ronde untuk 1 turnamen God Mode** — line
   chart `koin_pemain[i]` vs `ronde`, menunjukkan momen-momen dramatis
   (all-in, eliminasi, comeback). Datanya sudah ada di log `simulasi/`,
   tinggal diparsing dan diplot — cocok sebagai visual paling "bercerita"
   untuk demo/portofolio dibanding tabel statistik biasa.

5. **Q-value heatmap** (dari `analisis_hasil_simulasi.py`) sudah bagus,
   tapi bisa dilengkapi dengan **anotasi aksi terbaik per state** langsung
   di atas sel heatmap (bukan hanya warna) agar lebih mudah dibaca sekilas.

Prioritas jika waktu terbatas: **#1 (learning curve)** dan **#4 (dinamika
koin per ronde)** — keduanya paling menunjukkan "cerita" dibanding
statistik agregat yang sudah ada, dan relatif murah untuk diimplementasikan
karena datanya sudah tersedia atau mudah ditambahkan tanpa mengubah logika inti.

---

## 13. Ide Eksperimen Lanjutan

| # | Hipotesis | Cara Uji | Metrik |
|---|---|---|---|
| 1 | Aturan Bom Joker berpengaruh besar pada strategi | Bandingkan dengan/tanpa aturan Bom Joker | Perubahan win-rate, pergeseran Q-value |
| 2 | Ada profil yang secara konsisten unggul head-to-head | Simulasi matchup 1v1 (mis. Maniak vs Batu, AI vs Maniak) | Selisih win-rate, distribusi hasil per tangan |
| 3 | AI bisa generalisasi ke lawan yang berbeda | Latih di satu komposisi profil, uji di komposisi lain | Efektivitas transfer learning |
| 4 | Bankroll awal memengaruhi strategi optimal | Variasikan `KOIN_AWAL` (50, 100, 200, 500) | Stabilitas ranking profil |
| 5 | Learning rate memengaruhi kecepatan konvergensi | Variasikan `learning_rate` (0.05, 0.1, 0.2, 0.5) | Kecepatan konvergensi, distribusi Q-value akhir |

---

## 14. Keterbatasan & Rencana Pengembangan

**Keterbatasan saat ini:**
- Hanya 1 meja per turnamen (belum ada bracket multi-meja).
- Profil non-AI bersifat deterministik berbasis aturan (bukan RL), tanpa adaptasi.
- Menggunakan tabular Q-Learning (belum DQN atau policy gradient).
- Jumlah pemain dibatasi ukuran deck (maksimal 11 pemain di mode training; God Mode maksimal 10).

**Rencana pengembangan:**
- [ ] Deep Q-Network (DQN) untuk state space kontinu
- [ ] Multi-agent RL (semua pemain belajar)
- [ ] Strategi yang sadar posisi duduk (*position-aware*)
- [ ] Opponent modeling
- [ ] Dashboard interaktif berbasis web
- [ ] Learning curve & exploration decay plot otomatis *(lihat §13)*

---

## 15. Referensi Belajar

**Reinforcement Learning:**
- David Silver's RL Course (UCL)
- *Reinforcement Learning: An Introduction* — Sutton & Barto
- Stanford CS234

**Game Theory:**
- *An Introduction to Game Theory* — Osborne & Rubinstein

**Poker & Probabilitas:**
- *The Theory of Poker* — David Sklansky (pot odds, expected value)

---

## Riwayat Versi

| Versi | Tanggal | Perubahan |
|---|---|---|
| v1.0 | Mei 2026 | Versi awal, 8 pemain |

---

*Dokumen ini adalah proyek portofolio/edukasi. Bebas dimodifikasi dan
didistribusikan (MIT-style). Jika digunakan ulang, mohon cantumkan kredit
"Simulasi Turnamen Kartu — Juli 2026".*#   c a r d _ g a m e  
 