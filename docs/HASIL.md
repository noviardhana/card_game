[← Kembali ke README](../README.md) · [Analisis, temuan, dan keterbatasan →](ANALISIS.md)

# Hasil Pengujian v5.0

Angka di halaman ini berasal dari log `result_v5.txt` (`latih` 80.000 turnamen, `evaluasi`, `analisis`, `eksperimen`), run `agen banding --seed 5`, dan berkas di folder `hasil/`. Semua gambar ada di `hasil/laporan/` dan dibuat dengan `python -m merah_biru.grafik_laporan`. Tafsirannya ada di [ANALISIS.md](ANALISIS.md).

## 1. Ringkasan

Pengujian ini menjawab dua pertanyaan: seberapa kuat AI melawan delapan karakter berbasis aturan, dan bagaimana ia mengambil keputusan. Secara ringkas, AI paling sering juara saat training, mencetak laba di semua skenario evaluasi, dan unggul di semua duel.

| Ukuran | Nilai |
|---|---:|
| Win rate AI saat training | 33,26% (peluang acak per kursi 12,5%) |
| Koin per ronde, evaluasi 100 koin | +39,67 ± 2,05 |
| Menang duel 1 lawan 1 | 71,6–90,1% |
| Keputusan yang dipelajari | 983.660 |
| State yang pernah dialami | 120 dari 135 |
| Agen terbaik pada uji 5 seed (20.000 turnamen) | Q-Learning, +40,28 ± 0,32 (DQN tidak bisa dibedakan) |

Hasil AI utama berasal dari satu kali training. Variasi antar-training belum diukur.

## 2. Training 80.000 turnamen

Tiap turnamen diisi 8 pemain yang karakternya diundi. AI belajar sambil bermain.

![Win rate, ketahanan, dan proporsi aksi tiap karakter](../hasil/laporan/01_karakter.png)

*Gambar 1. Win rate, ketahanan, dan proporsi aksi tiap karakter.*

| Karakter | Win rate | Ronde bertahan | Fold / Call / Raise (%) |
|---|---:|---:|---|
| AI_Belajar | 33,26% | 16,20 | 54,4 / 7,4 / 38,1 |
| Trapper | 16,85% | 32,08 | 34,6 / 25,4 / 40,0 |
| Pressure_Sensitive | 14,60% | 116,29 | 33,5 / 49,8 / 16,7 |
| Kelly_like | 14,27% | 21,38 | 16,5 / 49,3 / 34,2 |
| Copycat | 11,91% | 39,04 | 26,4 / 52,1 / 21,4 |
| Penakut_Bom | 9,53% | 44,91 | 48,1 / 22,5 / 29,4 |
| Calling_Station | 5,45% | 39,35 | 0,9 / 95,6 / 3,5 |
| Maniak | 4,82% | 12,05 | 18,3 / 20,2 / 61,5 |
| Batu | 1,83% | 82,78 | 67,2 / 30,1 / 2,7 |

AI paling sering juara (33,26%, disusul `Trapper` 16,85%) walau rata-rata hanya bertahan 16,20 ronde. `Pressure_Sensitive` bertahan paling lama (116,29 ronde).

![Perkembangan win rate AI dan peluang eksplorasi](../hasil/laporan/02_training.png)

*Gambar 2. Perkembangan win rate AI dan peluang eksplorasi.*

Win rate AI naik dari 21,2% pada batch pertama menjadi rata-rata 36,4% pada 10 batch terakhir. Eksplorasi mencapai batas 0,05 sekitar turnamen ke-33.600. Bom Joker tercatat 474.836 kali dan Double Joker 237.375 kali.

Angka ini diukur selama training, saat eksplorasi dan bluff masih aktif.

## 3. Evaluasi enam skenario

Model diuji pada kondisi berbeda dan dibandingkan dengan dua strategi acuan: selalu call dan selalu fold.

![AI dibandingkan dua strategi acuan](../hasil/laporan/03_evaluasi.png)

*Gambar 3. AI dibandingkan dua strategi acuan.*

| Skenario | AI | Selalu call | Selalu fold |
|---|---:|---:|---:|
| 100 koin, ronde 10, tren netral | +39,67 ± 2,05 | −16,83 ± 2,12 | −5,00 |
| 25 koin | +7,64 ± 0,57 | −3,85 ± 0,65 | −5,00 |
| 50 koin | +16,18 ± 0,99 | −9,29 ± 1,19 | −5,00 |
| Ronde 1–5 | +39,90 ± 2,06 | −15,09 ± 2,06 | −5,00 |
| Tren agresif | +39,34 ± 2,04 | −18,24 ± 2,24 | −5,00 |
| Tren pasif | +38,62 ± 2,02 | −18,63 ± 2,19 | −5,00 |

Satuan: koin per ronde.

AI untung di keenam skenario, sedangkan kedua acuan selalu rugi. Perubahan tren meja dan fase awal permainan hampir tidak berpengaruh (38,62 sampai 39,90). Yang paling berpengaruh adalah modal: laba turun menjadi 16,18 pada 50 koin dan 7,64 pada 25 koin, karena nilai yang bisa dipertaruhkan lebih kecil. Kerugian selalu fold tetap −5, sebesar ante.

## 4. Perbandingan strategi (20.000 ronde, 100 koin)

Bagian ini mengukur rata-rata koin yang didapat tiap karakter per ronde. AI memperoleh +40,29, sekitar tiga kali `Pressure_Sensitive` di peringkat kedua (+12,93). AI fold di 77,6% keputusan, call 3,0%, dan raise 19,4%. `Calling_Station` dan `Maniak` paling merugi, masing-masing −25,75 dan −25,11.

![Rata-rata koin per ronde tiap karakter](../hasil/laporan/04_koin_per_ronde.png)

*Gambar 4. Rata-rata koin per ronde tiap karakter.*

## 5. Isi Q-table

Q-table menyimpan perkiraan koin dari tiap aksi pada tiap situasi (state). Fold selalu bernilai 0.

![Aksi terbaik dan nilai Q per state](../hasil/laporan/05_q_table.png)

*Gambar 5. Aksi terbaik dan nilai Q per state.*

![Nilai Q menurut kekuatan kartu dan sisa koin](../hasil/laporan/06_kekuatan_kartu.png)

*Gambar 6. Nilai Q menurut kekuatan kartu dan sisa koin.*

| Kekuatan kartu | Q rata-rata call | Q rata-rata raise |
|---|---:|---:|
| SangatLemah | −61,5 | −38,2 |
| Lemah | −45,1 | −20,5 |
| Sedang | −23,7 | −4,9 |
| Kuat | +1,5 | +29,3 |
| SangatKuat | +80,2 | +99,4 |

Selisih Q raise dan fold naik seiring kekuatan kartu. Dengan koin sedikit nilainya lebih dekat ke nol, yang belum berarti AI lebih nekat (lihat [ANALISIS.md](ANALISIS.md)).

![Ketegasan keputusan dan jumlah data per state](../hasil/laporan/07_keandalan.png)

*Gambar 7. Ketegasan keputusan dan jumlah data per state.*

State tersering dikunjungi 158.323 kali, sedangkan 12 state kurang dari 30 kali sehingga nilainya kurang dapat diandalkan.

Dari 115 state pada ringkasan otomatis, aksi terbaiknya fold di 66 (57,4%), call di 14 (12,2%), dan raise di 35 (30,4%). Porsi raise lebih rendah saat harga mahal (24,0%, dibanding 31,1% saat murah) dan saat hanya ada satu lawan (25,6%, dibanding 33,3% pada empat lawan atau lebih).

## 6. Eksperimen

Eksperimen mengubah satu kondisi untuk melihat pengaruhnya terhadap hasil AI.

### Duel 1 lawan 1

Angka menunjukkan persentase menang karakter baris atas karakter kolom, dari 2.000 duel.

AI menang 71,6–90,1% di semua pertemuan. `Pressure_Sensitive` menjadi lawan tersulit. Di antara karakter berbasis aturan, `Kelly_like` mengungguli semua karakter aturan lain, sedangkan `Batu` hampir selalu kalah.

![Hasil duel 1 lawan 1](../hasil/laporan/08_duel.png)

*Gambar 8. Hasil duel 1 lawan 1.*

### Modal awal, learning rate, Bom Joker, dan lawan baru

![Ringkasan empat eksperimen](../hasil/laporan/09_eksperimen.png)

*Gambar 9. Ringkasan empat eksperimen.*

#### Modal awal dan learning rate

Win rate AI naik tajam dari 25 ke 100 koin, lalu hanya bertambah sedikit pada 200 koin. Laba per ronde terus naik kira-kira sebanding dengan modal. Untuk learning rate, 0,001 dan 0,01 memberi hasil setara, sedangkan nilai lebih besar menurunkan laba.

| Koin awal | Laba per ronde | Win rate turnamen |
|---:|---:|---:|
| 25 | 8,61 ± 0,38 | 34,1% |
| 50 | 18,79 ± 0,67 | 49,5% |
| 100 | 40,95 ± 1,34 | 59,4% |
| 200 | 81,98 ± 2,54 | 61,6% |

| Learning rate | Laba per ronde |
|---:|---:|
| 0,001 | 41,04 ± 1,35 |
| 0,01 | 40,95 ± 1,34 |
| 0,05 | 35,96 ± 1,23 |
| 0,2 | 27,55 ± 1,05 |

#### Bom Joker

Eksperimen ini membandingkan permainan dengan dan tanpa aturan Bom Joker. "Kartu rawan" berarti kartu Biru berupa Joker atau 10. Laba kedua kondisi hampir sama. Perbedaannya pada gaya bermain: pada kartu rawan, adanya Bom membuat AI lebih sering call (10,9% lawan 6,0%) dan lebih jarang raise (38,8% lawan 45,9%).

| Aturan | Laba semua ronde | Fold / Call / Raise, semua (%) | Fold / Call / Raise, kartu rawan (%) |
|---|---:|---|---|
| Dengan Bom | 40,95 ± 1,34 | 72,3 / 8,0 / 19,7 | 50,3 / 10,9 / 38,8 |
| Tanpa Bom | 41,07 ± 1,31 | 77,6 / 3,1 / 19,3 | 48,1 / 6,0 / 45,9 |

#### Lawan baru

AI dilatih melawan satu jenis lawan lalu diuji melawan jenis yang sama atau berbeda. Semua kombinasi tetap untung. Hasil terendah terjadi saat dilatih melawan lawan agresif dan diuji melawan lawan pasif (30,08).

| Dilatih melawan | Diuji melawan | Laba per ronde |
|---|---|---:|
| Pasif | Pasif | 35,09 ± 1,16 |
| Pasif | Agresif | 44,83 ± 1,45 |
| Agresif | Pasif | 30,08 ± 1,05 |
| Agresif | Agresif | 43,03 ± 1,40 |

## 7. Pengaruh bluff

Di simulasi ini, bluff adalah niat fold yang secara acak diubah menjadi raise. Nilainya diukur dengan membandingkan hasil bluff dan hasil tetap fold.

Semua karakter bernilai negatif, artinya fold lebih baik daripada bluff acak. Kerugian terkecil ada pada `Maniak` (−2,03) dan terbesar pada AI (−25,47). Persentase menang saat bluff yang tinggi tidak menjamin untung.

![Nilai bluff dan besar raise](../hasil/laporan/10_bluff.png)

*Gambar 10. Nilai bluff dan besar raise.*

| Karakter | Jumlah bluff | Menang saat bluff | Raise jujur / bluff (koin) | Nilai bluff |
|---|---:|---:|---|---:|
| Maniak | 55.930 | 51,70% | 40,6 / 39,4 | −2,03 ± 0,62 |
| Batu | 137.444 | 43,76% | 0,0 / 22,3 | −4,36 ± 0,18 |
| Penakut_Bom | 87.358 | 47,43% | 33,6 / 25,8 | −5,13 ± 0,22 |
| Copycat | 78.070 | 37,93% | 33,9 / 26,2 | −10,20 ± 0,21 |
| Kelly_like | 17.173 | 36,85% | 42,2 / 25,5 | −10,73 ± 0,42 |
| Trapper | 173.266 | 41,25% | 37,7 / 29,3 | −10,92 ± 0,16 |
| Pressure_Sensitive | 282.091 | 32,09% | 18,9 / 38,3 | −17,53 ± 0,16 |
| Calling_Station | 1.271 | 31,16% | 26,2 / 26,7 | −20,94 ± 2,69 |
| AI_Belajar | 87.911 | 26,90% | 267,3 / 45,3 | −25,47 ± 0,43 |

Nilai bluff = rata-rata hasil "jadi bluff" dikurangi "tetap fold" (selang 95%). Ada 167.229 ronde "seri Bom Joker" yang potnya dikembalikan.

## 8. Penyetelan DQN

DQN adalah versi AI yang memakai jaringan saraf sebagai pengganti tabel. Penyetelan dilakukan dua tahap: memilih konfigurasi lewat laba validasi, lalu membandingkan yang terpilih pada 5 seed.

![Penyetelan dan uji multi-seed DQN](../hasil/laporan/11_dqn.png)

*Gambar 11. Penyetelan dan uji multi-seed DQN.*

Dari `hasil/tuning_dqn.csv` (laba validasi per konfigurasi):

| Konfigurasi | Laba validasi |
|---|---:|
| lr_kecil | 40,12 |
| neuron_32 | 40,08 |
| bawaan | 39,72 |
| sering_latih | 39,69 |
| neuron_128 | 39,20 |
| eksplorasi_cepat_turun | 38,65 |
| batch_256 | 38,40 |
| lr_besar | 38,02 |

Dari `hasil/banding_seed.csv` (5 seed, selang 95%):

| Agen | Koin per ronde |
|---|---:|
| DQN lr_kecil | +40,05 ± 0,32 |
| DQN bawaan | +38,93 ± 1,17 |
| Q-Learning | +38,75 ± 0,75 |

Pada tahap validasi, `lr_kecil` tertinggi, hampir sama dengan `neuron_32`. Pada 5 seed, `lr_kecil` tetap tertinggi dan paling stabil (selang ±0,32), tetapi selangnya masih bersinggungan dengan DQN bawaan.

## 9. Perbandingan agen

Empat jenis agen dilatih masing-masing 20.000 turnamen dengan 5 seed, lalu diuji melawan pemain berbasis aturan (`python main.py agen banding --seed 5`).

![Perbandingan agen](../hasil/laporan/12_agen.png)

*Gambar 12. Koin per ronde tiap jenis agen.*

| Agen | Koin per ronde | Selisih berpasangan terhadap Q-Learning |
|---|---:|---:|
| Q-Learning | +40,28 ± 0,32 | (acuan) |
| DQN | +39,84 ± 1,22 | −0,44 ± 1,24 |
| Opponent modeling | +38,78 ± 0,66 | −1,50 ± 0,60 |
| Multi-agent | +38,09 ± 2,11 | −2,19 ± 2,12 |

Selang 95% dihitung antar-seed. Untuk multi-agent, yang diuji adalah agen dengan juara terbanyak di tiap seed. Training di sini 20.000 turnamen, jadi angkanya tidak sebanding langsung dengan AI 80.000 turnamen di bagian lain.
