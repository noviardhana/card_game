[← Kembali ke README](../README.md)

# Panduan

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
- **Tinggal satu pemain:** ronde selesai dan ia memenangkan pot tanpa perlu beraksi.
- **All-in di bawah kenaikan minimal:** pemain yang sudah beraksi hanya dapat call atau fold, dan jatah re-raise tidak berkurang.
- **Semua pemain yang bertahan di suatu pot terkena Bom Joker:** tidak ada pemenang. Mereka menerima kembali bagiannya, tetapi koin pemain yang fold tidak dikembalikan.

### Karakter Pemain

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

## Penggunaan

## Urutan kerja

| Langkah | Perintah |
|---|---|
| Uji kode | `python -m unittest discover tests` |
| Latih dari nol atau lanjutkan (dengan menu) | `python main.py latih` |
| Lanjutkan training tanpa menu | `python main.py latih --turnamen 5000 --lanjut --no-show` |
| Uji kekuatan AI pada enam skenario | `python main.py evaluasi` |
| Analisis Q-table | `python main.py analisis` |
| Tonton turnamen | `python main.py tonton` |
| Gambar ulang grafik laporan dari CSV | `python -m merah_biru.grafik_laporan` |
| Latih berulang dan bandingkan | `python ulang_latih.py --kali 3` |

Tidak ada jendela grafik yang muncul. Semua grafik disimpan sebagai PNG.

## Perintah lanjutan

Perintah berikut memakan waktu lama.

```bash
python main.py agen dqn             # atau: lawan, marl (--agen 2-8)
python main.py agen banding         # latih semua agen dan bandingkan (--seed 3)
python main.py eksperimen           # bom, duel, lawan, modal, laju (--cepat untuk uji coba)
python main.py tala                 # penyetelan DQN (--cepat untuk uji coba)
```

`main.py tala` menyimpan hasil sementara di `hasil/tala_cache.csv`, sehingga bisa dilanjutkan jika terhenti. Hapus berkas itu jika kode diubah.

| `tala` | Normal | `--cepat` |
|---|---:|---:|
| Turnamen per latihan | 20.000 | 500 |
| Seed tahap uji | 5 | 2 |
| Sesi uji | 1.000 | 50 |

Ukuran normal diperkirakan sekitar 2 jam pada satu core. `--cepat` hanya untuk memastikan program berjalan, dan **menimpa** `hasil/tuning_dqn.csv` serta `hasil/banding_seed.csv`. Salin dulu kedua berkas itu.

## Latih berulang

```bash
python ulang_latih.py --kali 3                               # 3 x 80.000 turnamen
python ulang_latih.py --kali 3 --turnamen 200 --ronde 300    # uji coba
```

Tiap ulangan melatih dari nol, lalu dievaluasi. Hasilnya ada di `ulangan/<tanggal_jam>/`: `perbandingan.csv`, folder `run_N/` (model, `hasil/`, log), dan `_asli/` (cadangan). `hasil/` dan `model/ai_model.pkl` dikembalikan seperti semula setelah selesai atau saat dihentikan dengan Ctrl+C. Selama berjalan, jangan jalankan perintah lain di proyek ini.

## Dashboard

```bash
python main.py dashboard                # membuat hasil/dashboard.html
python main.py dashboard --serve        # http://127.0.0.1:8000

pip install -r requirements.txt
streamlit run streamlit_app.py          # versi Inggris
```

## Folder model

Semua model dan cadangan `.bak` berada di `model/` pada root proyek. Nama tanpa folder pada `--model` dicari di sana, misalnya `--model ai_model_dqn.pkl`.

- `main.py latih` mencadangkan model lama sebelum menimpanya.
- Hanya muat berkas `.pkl` yang Anda percaya, karena pickle dapat menjalankan kode.

## Berkas hasil

| Berkas | Isi |
|---|---|
| `model/ai_model*.pkl` | Model AI |
| `hasil/*.png`, `hasil/*.csv` | Grafik dan laporan training |
| `hasil/analisis/` | Hasil analisis Q-table |
| `hasil/eksperimen/` | Hasil eksperimen |
| `hasil/laporan/` | Grafik seragam untuk [HASIL.md](HASIL.md) |
| `ulangan/` | Hasil latih berulang |
| `simulasi/simulasi_*` | Log dan grafik koin God Mode |

## God Mode

God Mode menampilkan **seluruh kartu**, termasuk kartu rahasia, dan menyajikan jalannya permainan ronde demi ronde. Log disimpan otomatis, dan hasil antarturnamen dapat dibandingkan.

| Pengaturan | Training | God Mode |
|---|:---:|:---:|
| Jumlah pemain | 8 | 4–10 (default 8) |
| Koin awal | 100 | Bebas (default 25) |
| Batas ronde | Tanpa batas | Default 100 |
| Eksplorasi AI | Aktif | Nonaktif |


## Masalah umum

| Gejala | Solusi |
|---|---|
| `File model tidak ditemukan` | Latih dulu, atau pindahkan model ke `model/` |
| `Model dari versi lama` | Model sebelum v5 harus dilatih ulang |
| `No module named merah_biru` | Jalankan skrip dari folder utama proyek |
| Dashboard kosong | Jalankan training lebih dulu agar `hasil/` terisi |
| Gambar di `HASIL.md` rusak | Jalankan `python -m merah_biru.grafik_laporan` dari root proyek |
| Muncul `... dilewati, belum ada` | CSV sumber grafik itu belum dibuat. Jalankan perintah penghasilnya |

## Istilah

| Istilah | Arti |
|---|---|
| Ante | Taruhan wajib di awal ronde |
| Side pot | Pot tambahan saat ada pemain all-in dengan koin lebih sedikit |
| State | Ringkasan situasi yang dilihat AI |
| Q-table | Tabel nilai tiap aksi pada tiap state |
| Selang 95% | Rentang ketidakpastian suatu rata-rata |
