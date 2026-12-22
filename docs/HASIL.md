[← Kembali ke README](../README.md)

# Hasil dan Temuan

Semua angka proyek dikumpulkan di sini. Bagian 1 berlaku untuk aturan **v5.0**. Bagian 2 adalah catatan **historis v4.0**, jadi jangan dibandingkan langsung.

# 1. Aturan v5.0

## Perbandingan agen

Pengaturan: 5.000 turnamen training, 3 seed, 1.000 sesi x 30 ronde.

| Agen | Koin per ronde (selang 95% antar-seed) |
|---|---:|
| DQN | +41,0 ± 0,3 |
| Q-Learning | +40,2 ± 0,1 |
| Multi-agent | +39,6 ± 3,1 |
| Opponent modeling | +36,0 ± 12,2 |

DQN unggul tipis atas Q-Learning. Opponent modeling sangat bervariasi antar-seed (30,3 sampai 38,9), sehingga belum bisa disimpulkan. Dengan 3 seed, perbandingan ini masih indikatif.

## Penyetelan DQN

Pengaturan: 6.000 turnamen training, 5 seed.

| Agen | Koin per ronde (selang 95% antar-seed) |
|---|---:|
| DQN `lr_kecil` (learning rate 0,0003) | +40,05 ± 0,32 |
| DQN bawaan | +38,93 ± 1,17 |
| Q-Learning | +38,75 ± 0,75 |

Selisih berpasangan per seed: `lr_kecil` unggul 1,12 ± 0,88 atas DQN bawaan dan 1,30 ± 0,52 atas Q-Learning. Bawaan DQN di kode belum diubah.

Kedua tabel memakai ukuran training dan jumlah seed berbeda, sehingga angkanya tidak sebanding antartabel. Keunggulan tipis DQN bawaan atas Q-Learning pada tabel pertama tidak terlihat jelas pada tabel kedua.

## Eksperimen

Satu seed, 8.000 turnamen training per kondisi, 30.000 ronde uji.

| Eksperimen | Temuan |
|---|---|
| Bom Joker | Saat memegang Joker atau 10, dengan Bom: fold 53%, call 20%, raise 28%. Tanpa Bom: fold 50%, call 4%, raise 46% |
| 1 lawan 1 | AI menang 73–90% melawan semua karakter |
| Lawan baru | +24,7 sampai +44,7 koin per ronde. Terendah: dilatih lawan agresif, diuji lawan pasif |
| Modal awal (25, 50, 100, 200) | Win rate 39%, 50%, 59%, 63% |
| `learning_rate` | 0,001–0,05: +38,8 sampai +40,8. Nilai 0,2: +34,4 |

# 2. Historis v4.0: training 80.000 turnamen

Sejak v5.0, pemain terakhir tidak bisa fold, fold bernilai 0, dan peluang menang dihitung tepat. Bagian ini berasal dari satu kali training pada aturan lama.

### Hasil turnamen

Peluang acak per kursi adalah 12,5%.

| Karakter | Win rate | Rata-rata ronde bertahan | Fold / Call / Raise |
|---|---:|---:|---|
| AI_Belajar | **35,13%** | 18,0 | 42 / 8 / 51 |
| Trapper | 16,70% | 31,4 | 34 / 25 / 41 |
| Kelly_like | 14,26% | 21,5 | 16 / 49 / 35 |
| Pressure_Sensitive | 14,21% | 112,8 | 32 / 51 / 17 |
| Copycat | 11,75% | 38,7 | 26 / 51 / 22 |
| Penakut_Bom | 9,17% | 42,9 | 48 / 22 / 30 |
| Calling_Station | 5,34% | 39,3 | 1 / 96 / 4 |
| Maniak | 4,68% | 11,8 | 18 / 19 / 63 |
| Batu | 1,43% | 76,0 | 67 / 30 / 3 |

**Maknanya:**
- AI menang hampir 3 kali peluang acak.
- Bertahan lama tidak sama dengan menang. `Batu` bertahan 76 ronde tetapi hampir tidak pernah juara.
- AI bertahan relatif singkat: ia bermain berisiko, sehingga cepat menang atau cepat habis.

### Membaca "Isi Otak AI"

Tiap baris berisi state, aksi bernilai tertinggi, dan nilai Q kelima aksi (perkiraan koin per ronde).

**Pola yang terlihat:**
- Kartu lemah dengan harga mahal: fold, dengan nilai sekitar −5 (kehilangan ante).
- Kartu sangat kuat: umumnya all-in atau call.
- `SangatKuat_Banyak_Mahal_L1` justru fold. Dugaan: satu lawan yang bertaruh besar cenderung memegang kartu kuat. Dugaan ini belum diuji.

**Hati-hati dengan nilai 0.0.** Itu umumnya aksi yang belum pernah dicoba. Contoh `Sedang_Cukup_Mahal_L4` tercetak `RAISE_KECIL` karena 0 lebih besar dari nilai negatif. Saat bermain tanpa eksplorasi, AI hanya memilih aksi yang pernah dicoba, sehingga di state itu ia sebenarnya fold.

Sebanyak 120 dari 135 state pernah dialami.

### Statistik AI

| Angka | Arti |
|---|---|
| Total keputusan 1.304.991 | Jumlah keputusan AI yang dipelajari |
| Rata-rata reward 11,3 | Rata-rata per **keputusan**, bukan per ronde |
| Reward per aksi (`all_in` +44,1) | Rata-rata dari maksimal 20.000 kejadian terakhir tiap aksi |

Reward per aksi **tidak berarti all-in selalu terbaik**. AI memilih all-in terutama saat situasinya menguntungkan.

### Pengaruh bluff

Bluff adalah niat fold yang diundi program menjadi raise. **Nilai bluff** membandingkan rata-rata hasil "jadi bluff" dengan "tetap fold".

| Karakter | Nilai bluff (koin, selang 95%) |
|---|---:|
| Maniak | −1,77 ± 0,55 |
| Batu | −4,31 ± 0,16 |
| Penakut_Bom | −4,64 ± 0,20 |
| Copycat | −9,31 ± 0,19 |
| Trapper | −9,75 ± 0,15 |
| Kelly_like | −9,87 ± 0,39 |
| Pressure_Sensitive | −16,01 ± 0,15 |
| Calling_Station | −17,25 ± 2,58 |
| AI_Belajar | **−31,61 ± 0,49** |

**Maknanya:** bluff acak merugikan semua karakter. Ini tidak membuktikan bahwa semua bentuk bluff buruk, karena yang diuji hanya bluff tanpa pertimbangan situasi.

- **WinRate Bluff** yang tinggi (Batu 51%) belum berarti untung. Kemenangan kecil bisa kalah oleh kerugian besar.
- `Batu` punya rata-rata raise jujur 0, artinya semua raise-nya adalah bluff.
- Raise jujur AI rata-rata 225,7 koin, sedangkan raise bluff 51,3. Perbedaan ini mungkin terbaca sebagai pola, tetapi lawan berbasis aturan tidak membaca besar raise secara khusus.

### Bom Joker

Tercatat 148.519 ronde dengan minimal satu pot tanpa pemenang, karena semua yang berhak atas pot itu terkena Bom Joker. Bagian pot tersebut dikembalikan.

### Batasan kesimpulan

- Win rate di atas diukur **selama training**, saat AI masih bereksplorasi dan bluff aktif.
- Lawan berbasis aturan tidak belajar. AI kuat melawan mereka, belum tentu melawan manusia atau lawan adaptif.
- Untuk mengukur kekuatan AI tanpa eksplorasi dan bluff, jalankan `python main.py evaluasi`.

# 3. Temuan dan Keterbatasan

| No. | Temuan | Status | Tindakan |
|:---:|---|---|---|
| 1 | Pemain terakhir bisa fold | Selesai | Ronde berakhir saat tinggal satu pemain |
| 2 | All-in kecil membuka taruhan lagi | Selesai | Pemain yang sudah beraksi hanya call atau fold |
| 3 | Reward memuat koin yang sudah dipertaruhkan | Selesai | Reward dihitung sejak titik keputusan |
| 4 | Cetakan aksi memakai nilai yang belum dicoba | Selesai | Hanya aksi yang dicoba, disertai jumlah sampel |
| 5 | State dan aksi bersampel sedikit | Ditinjau | Saat bermain hanya 0,6% keputusan (training 5.000) dan 0,0% (20.000) memakai pasangan di bawah 30 sampel. Penggabungan state serumpun dicoba, tidak memberi perbaikan, lalu dibatalkan |
| 6 | Evaluasi hanya satu kondisi | Selesai | Enam skenario |
| 7 | AI belajar saat ditonton | Selesai | Model dibekukan di God Mode |
| 8 | Peluang menang hanya pendekatan | Selesai | Dihitung tepat tanpa pengembalian kartu |
| 9 | Satu seed dan training kecil | Selesai | Agen, eksperimen, dan penyetelan DQN diulang di v5.0. Eksperimen tetap satu seed |
| 10 | Tiga putaran turnamen terpisah | Selesai | Disatukan di `ronde.py` |
| 11 | `bluff_laba` tidak pernah diisi | Selesai | Dihapus |
| 12 | Gaya grafik dipasang setelah figur dibuat | Selesai | Urutan dibetulkan |
| 13 | Analisis mengabaikan harga dan lawan | Selesai | Grafik `harga_dan_lawan.png` |
| 14 | Perbandingan strategi tanpa data pemain aturan | Selesai | Memakai simulasi ronde nyata |
| 15 | Berkas model DQN besar | Selesai | Replay buffer tidak disimpan |
| 16 | Uji otomatis sedikit | Selesai | 14 uji, termasuk alur laporan, God Mode, analisis, dan dashboard |
| 17 | Dashboard belum diperiksa visual | **Sebagian** | `dashboard.py` diperiksa di desktop dan ponsel. Dashboard Streamlit belum diperiksa |

### Keterbatasan saat ini

- Hanya satu meja per turnamen.
- Pemain berbasis aturan tidak belajar.
- Eksperimen baru diuji dengan satu seed.
- Uji A/B bluff belum diulang pada aturan v5.0.

### Rencana berikutnya

- [ ] Periksa dashboard Streamlit secara visual.
- [ ] Pertimbangkan learning rate DQN 0,0003 sebagai bawaan.
