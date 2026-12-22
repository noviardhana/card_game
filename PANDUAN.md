# Panduan Pelengkap

Pelengkap [README](README.md): urutan kerja, berkas hasil, istilah, dan masalah umum.

## Urutan kerja yang disarankan

| Langkah | Perintah | Tujuan |
|:---:|---|---|
| 1 | `python -m unittest discover tests` | Memastikan kode berjalan |
| 2 | `python simulasi_turnamen.py --turnamen 80000 --no-show` | Melatih AI |
| 3 | `python evaluasi_ai.py` | Mengukur kekuatan AI |
| 4 | `python dashboard.py --serve` | Melihat hasil |
| 5 | `python tonton_god_mode.py` | Menonton AI bermain |

Opsional: `eksperimen.py`, `latih_lanjutan.py banding`, dan `tala_dqn.py`. Ketiganya memakan waktu lama; coba `--cepat` pada `eksperimen.py` dan `tala_dqn.py` lebih dulu.

## Berkas yang perlu dijaga

- `ai_model.pkl` adalah hasil training. `simulasi_turnamen.py` mencadangkan model lama menjadi `.bak` sebelum menimpanya.
- Tanpa `--lanjut`, training mulai dari nol.
- Hanya muat berkas `.pkl` yang Anda percaya, karena pickle dapat menjalankan kode saat dibuka.

## Istilah

| Istilah | Arti |
|---|---|
| Ante | Taruhan wajib di awal ronde |
| All-in | Mempertaruhkan seluruh koin |
| Side pot | Pot tambahan saat ada pemain all-in dengan koin lebih sedikit |
| State | Ringkasan situasi yang dilihat AI |
| Q-table | Tabel nilai tiap aksi pada tiap state |
| Eksplorasi | AI mencoba aksi acak untuk belajar |
| Selang 95% | Perkiraan rentang ketidakpastian suatu rata-rata |

## Masalah umum

| Gejala | Penyebab dan solusi |
|---|---|
| `File model tidak ditemukan` | Latih dulu, dan jalankan perintah dari folder utama proyek |
| `Model dari versi lama` | Model sebelum v4 harus dilatih ulang |
| `No module named merah_biru` | Jalankan skrip dari folder utama proyek |
| Dashboard kosong | Jalankan training lebih dulu agar `hasil/` terisi |
