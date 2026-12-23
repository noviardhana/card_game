[← Kembali ke README](../README.md) · [Angka dan grafik →](HASIL.md)

# Analisis, Temuan, dan Keterbatasan

## 1. Temuan utama

**AI jelas lebih kuat daripada lawan berbasis aturan.** Win rate training sekitar 2,7 kali peluang acak, laba per ronde sekitar 3 kali peringkat kedua (+40,3 lawan +12,9), dan AI unggul di semua duel.

**Win rate turnamen dan koin per ronde mengukur hal berbeda.** `Kelly_like` juara 14,27% tetapi rata-rata rugi 4,5 koin per ronde. `Batu` untung 7,7 koin per ronde tetapi hanya juara 1,83%. Keduanya berasal dari pengujian dengan kondisi berbeda, jadi ini indikasi, bukan bukti sebab-akibat.

**Bertahan lama bukan berarti menang.** AI rata-rata bertahan 16 ronde, sedangkan `Batu` 83 ronde.

**Keputusan AI mengikuti kekuatan kartu.** Nilai Q call dan raise naik terus dari SangatLemah ke SangatKuat.

**Harga mahal melawan satu lawan cenderung dihindari.** Pada koin Banyak, AI fold di `Mahal_L1` untuk semua kekuatan kartu, termasuk SangatKuat. Dugaan: taruhan besar dari satu lawan menandakan kartu kuat. Dugaan ini belum diuji.

**Bluff acak merugikan semua karakter.** Persentase menang saat bluff bisa tinggi (Maniak 51,7%), tetapi nilainya tetap negatif. Kesimpulan ini hanya berlaku untuk bluff yang diundi tanpa melihat situasi.

- Semua raise `Batu` adalah bluff (137.444 raise, 137.444 bluff).
- Sekitar 21% raise AI saat training adalah bluff acak.
- Raise jujur AI jauh lebih besar daripada bluff-nya (267,3 lawan 45,3 koin). Lawan adaptif bisa membaca pola ini.

## 2. Hasil eksperimen

| Eksperimen | Bacaan |
|---|---|
| Modal awal | Win rate naik dari 34,1% ke 59,4% antara 25 dan 100 koin, lalu hampir mendatar di 200 koin |
| Learning rate | 0,001 dan 0,01 setara. Nilai 0,05 dan 0,2 jelas lebih buruk |
| Lawan baru | Laba lebih dipengaruhi lawan saat uji (agresif lebih menguntungkan) daripada lawan saat latih |
| Bom Joker | Laba hampir sama. Dengan Bom, AI lebih sering call dan, pada kartu rawan, lebih jarang raise |
| Duel | Lawan tersulit bagi AI: `Pressure_Sensitive` (AI menang 71,6%), lalu `Batu` (77,9%) |

**DQN `lr_kecil` menjanjikan, tetapi selisihnya kecil.** Rata-ratanya tertinggi (+40,05), namun selangnya masih bersinggungan dengan DQN bawaan. Pada tahap validasi, `neuron_32` hampir sama baiknya (40,08 lawan 40,12).

**Agen lanjutan belum mengungguli Q-Learning.** Pada 5 seed, DQN tidak bisa dibedakan dari Q-Learning. Opponent modeling lebih rendah di kelima seed (rata-rata −1,50). Multi-agent juga lebih rendah rata-ratanya (−2,19), tetapi buktinya lemah karena hasilnya bervariasi antar-seed. Penyebabnya belum diuji. Angka lengkap ada di [HASIL.md](HASIL.md).

**Training mulai mendatar.** Setelah sekitar 50.000 turnamen, win rate per batch tidak lagi naik jelas.

## 3. Peringatan saat membaca keluaran `analisis`

**Klaim "gambler's desperation" tidak didukung datanya.** Rata-rata delta +1,3 didapat dari angka yang saling berlawanan: +56,7 pada SangatLemah dan −95,9 pada SangatKuat. Selain itu, indeks agresi adalah nilai Q dalam koin, bukan frekuensi raise. Dengan koin sedikit, kerugian dan keuntungan maksimal otomatis mengecil, sehingga nilai mendekati nol belum berarti AI makin nekat.

**"State paling merugikan" tidak bermakna.** Nilai terbaiknya 0, yaitu fold, dan banyak state lain juga bernilai 0.

**"ALL_IN paling profitable" bukan berarti all-in selalu terbaik.** AI memilih all-in terutama saat situasinya sudah menguntungkan.

**Jumlah state 115, bukan 120.** Lima state tidak punya data raise, sehingga tampaknya tidak ikut dihitung di ringkasan.

**Sebagian state bersampel sedikit.** Ada 12 state di bawah 30 kunjungan, semuanya `Cukup_Mahal`. Totalnya 130 kunjungan atau sekitar 0,013% keputusan training. Contoh: `Sedang_Cukup_Mahal_L4` hanya pernah mencoba call (−75, 1 sampel).

## 4. Keterbatasan

- Lawan berbasis aturan tidak belajar. Hasil ini belum menunjukkan kekuatan melawan manusia atau lawan adaptif.
- Log hanya memuat satu kali training, tanpa variasi seed. Selang ± tidak mencakup perbedaan antar-training. `ulang_latih.py` sudah tersedia untuk mengukurnya, tetapi hasil run penuhnya belum ada.
- Log eksperimen tidak mencetak jumlah turnamen training maupun seed.
- Berkas penyetelan DQN dibuat sebelum training 80.000 (pukul 06.02 lawan 08.35) dan tidak mencatat ukuran training.
- Hanya satu meja per turnamen.
- Dashboard Streamlit belum diperiksa visual (menurut dokumen sebelumnya).

## 5. Status perbaikan

Bagian ini dirangkum dari dokumen sebelumnya, bukan dari log.

| Status | Isi |
|---|---|
| Selesai | Aturan pemain terakhir dan all-in kecil, perhitungan reward, peluang menang dihitung tepat, model dibekukan di God Mode, evaluasi enam skenario, mesin ronde disatukan, perbaikan grafik dan analisis, ukuran berkas DQN, 14 uji otomatis |
| Ditinjau | State bersampel sedikit. Penggabungan state serumpun pernah dicoba, tidak memberi perbaikan, lalu dibatalkan |
| Sebagian | Pemeriksaan visual dashboard |

Sesudah itu ditambahkan grafik laporan seragam (termasuk perbaikan label grafik bluff), mode tanpa jendela grafik, dan `ulang_latih.py`.

Uji A/B bluff, yang sebelumnya belum diulang untuk v5.0, sekarang sudah ada di log training.

## 6. Data tambahan untuk dijalankan berikutnya

Perbandingan agen (`agen banding --seed 5`) sudah dijalankan. Sisanya, urut dari yang paling penting:

| Perintah | Kegunaan |
|---|---|
| `python ulang_latih.py --kali 3` | Mengukur variasi antar-training AI utama. Hasilnya di `ulangan/<tanggal_jam>/perbandingan.csv` |
| `python main.py tala` | Menguji learning rate 0,0003 pada training 20.000 turnamen (penyetelan sebelumnya 6.000). Perkiraan sekitar 2 jam pada satu core |
| `python -m unittest discover tests` | Memastikan jumlah dan status uji |

- [x] Bandingkan Q-Learning, opponent modeling, DQN, dan multi-agent.
- [ ] Pertimbangkan learning rate DQN 0,0003 sebagai bawaan, setelah diuji ulang.
- [ ] Periksa dashboard Streamlit secara visual.
- [ ] Ulangi eksperimen dengan beberapa seed (perintah `eksperimen` di versi yang saya pegang belum punya opsi seed).
