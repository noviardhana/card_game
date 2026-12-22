# Analisis: Proses Training dan Maknanya

Dokumen ini menjelaskan apa yang terjadi saat `python simulasi_turnamen.py --turnamen 80000 --no-show` dijalankan, dan cara membaca hasilnya. Angka berasal dari **satu kali training**, sehingga hasil Anda berikutnya bisa berbeda.

## 1. Proses yang berjalan

```mermaid
flowchart TD
    A[Siapkan agen AI] --> B[Turnamen baru: undi karakter 8 kursi]
    B --> C[Ronde: bagi kartu, ante, taruhan]
    C --> D[Showdown dan bagi pot]
    D --> E[AI memperbarui Q-table]
    E -->|masih 2+ pemain| C
    E -->|tinggal juara| F[Catat statistik]
    F -->|belum 80.000| B
    F --> G[Simpan model, cetak laporan, buat grafik dan CSV]
```

Satu kursi bisa mendapat karakter yang sama dengan kursi lain. Jika ada beberapa kursi AI di satu meja, semuanya memakai dan memperbarui Q-table yang sama.

### Cara AI belajar

1. AI merangkum situasi menjadi **state**, misalnya `Kuat_Cukup_Murah_L23` (peluang menang, koin, harga ikut, jumlah lawan).
2. AI memilih aksi. Sesekali acak (eksplorasi), selebihnya aksi dengan nilai tertinggi yang sudah pernah dicoba.
3. Setelah ronde selesai, untung atau rugi bersih menjadi **reward**.
4. Nilai Q untuk pasangan state dan aksi digeser mendekati reward itu.

Eksplorasi turun dari 0,30 ke batas 0,05.

## 2. Hasil turnamen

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

## 3. Membaca "Isi Otak AI"

Tiap baris berisi state, aksi bernilai tertinggi, dan nilai Q kelima aksi (perkiraan koin per ronde).

**Pola yang terlihat:**
- Kartu lemah dengan harga mahal: fold, dengan nilai sekitar −5 (kehilangan ante).
- Kartu sangat kuat: umumnya all-in atau call.
- `SangatKuat_Banyak_Mahal_L1` justru fold. Dugaan: satu lawan yang bertaruh besar cenderung memegang kartu kuat. Dugaan ini belum diuji.

**Hati-hati dengan nilai 0.0.** Itu umumnya aksi yang belum pernah dicoba. Contoh `Sedang_Cukup_Mahal_L4` tercetak `RAISE_KECIL` karena 0 lebih besar dari nilai negatif. Saat bermain tanpa eksplorasi, AI hanya memilih aksi yang pernah dicoba, sehingga di state itu ia sebenarnya fold.

Sebanyak 120 dari 135 state pernah dialami.

## 4. Statistik AI

| Angka | Arti |
|---|---|
| Total keputusan 1.304.991 | Jumlah keputusan AI yang dipelajari |
| Rata-rata reward 11,3 | Rata-rata per **keputusan**, bukan per ronde |
| Reward per aksi (`all_in` +44,1) | Rata-rata dari maksimal 20.000 kejadian terakhir tiap aksi |

Reward per aksi **tidak berarti all-in selalu terbaik**. AI memilih all-in terutama saat situasinya menguntungkan.

## 5. Pengaruh bluff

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

## 6. Bom Joker

Tercatat 148.519 ronde dengan minimal satu pot tanpa pemenang, karena semua yang berhak atas pot itu terkena Bom Joker. Bagian pot tersebut dikembalikan.

## 7. Batasan kesimpulan

- Win rate di atas diukur **selama training**, saat AI masih bereksplorasi dan bluff aktif.
- Lawan berbasis aturan tidak belajar. AI kuat melawan mereka, belum tentu melawan manusia atau lawan adaptif.
- Untuk mengukur kekuatan AI tanpa eksplorasi dan bluff, jalankan `python evaluasi_ai.py`.
