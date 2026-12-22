# Arsitektur

Dokumen ini menjelaskan susunan kode. Aturan permainan ada di [README](README.md), dan makna hasil ada di [ANALYSIS](ANALYSIS.md).

## Lapisan

```mermaid
flowchart TD
    S[Skrip di folder utama] --> A[Alur: turnamen, latihan, multi_agen, eksperimen, god_mode]
    S --> O[Keluaran: laporan, analisis, dashboard]
    A --> R[ronde: mesin satu ronde]
    R --> K[kartu, taruhan, profil]
    R --> G[agen]
    A --> P[penyimpanan]
    K --> C[konfigurasi]
    G --> K
```

Skrip di folder utama menerima argumen atau menu. Logika permainan berada di paket `merah_biru/`. `dashboard.py` berdiri sendiri dan hanya membaca berkas di `hasil/` dan `simulasi/`.

## Tanggung jawab modul

| Modul | Tanggung jawab |
|---|---|
| `konfigurasi` | Konstanta, path, gaya raise, peluang bluff |
| `kartu` | Skor dan peluang menang |
| `taruhan` | Besar raise dan bluff |
| `profil` | Keputusan pemain berbasis aturan |
| `ronde` | Ante, giliran, raise, side pot, reward |
| `turnamen` | Turnamen training beserta statistiknya |
| `latihan` | Turnamen ringan, latih, dan uji |
| `multi_agen` | Beberapa agen belajar serentak |
| `agen/` | Q-Learning, DQN, opponent modeling |
| `penyimpanan` | Muat dan cadangkan model |
| `laporan/` | Metrik, teks, grafik, CSV |

## Satu ronde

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

## Kontrak agen

Agen baru cukup mewarisi `AgenML` dan mengganti metode yang perlu.

| Metode | Dipanggil saat |
|---|---|
| `mulai_meja()` | Duduk di meja baru |
| `dapatkan_state(...)` | Giliran AI, sebelum memilih |
| `pilih_aksi(state, legal)` | Memilih di antara aksi legal |
| `amati(kursi, aksi)` | Ada aksi publik di meja |
| `akhiri_ronde(keputusan)` | Ronde selesai |

Atribut `beku = True` mematikan pembelajaran saat pengujian. Parameter `agen` pada `mainkan_ronde` boleh satu agen atau `{kursi: agen}`.

## Aliran data

| Penghasil | Berkas | Pembaca |
|---|---|---|
| `simulasi_turnamen.py` | `ai_model.pkl` | evaluasi, analisis, God Mode, eksperimen `duel` |
| `simulasi_turnamen.py` | `hasil/*.csv`, `hasil/*.png` | dashboard |
| `latih_lanjutan.py` | `ai_model_*.pkl`, `hasil/banding_agen.csv` | evaluasi, God Mode, dashboard |
| `tala_dqn.py` | `hasil/tuning_dqn.csv`, `hasil/banding_seed.csv` | dashboard |
| `tonton_god_mode.py` | `simulasi/*.txt`, `simulasi/*.png` | menu perbandingan, dashboard |

## Keputusan rancangan

- **Satu mesin ronde** dipakai training, evaluasi, dan God Mode, sehingga aturannya sama.
- **Hanya informasi sah** yang masuk ke state: kartu sendiri, kartu Merah lawan, dan aksi publik.
- **Model lama tetap terbaca:** `penyimpanan` mengarahkan kelas `AgenML` dari struktur lama ke lokasi baru.

## Hal yang perlu diperhatikan saat mengubah kode

- Ada tiga putaran turnamen terpisah (`turnamen`, `latihan`, `god_mode`). Perubahan eliminasi atau giliran harus diterapkan di ketiganya.
- Eksperimen `bom` dan mode uji mengubah nilai global sementara, sehingga jangan dijalankan paralel dalam satu proses.
- Jika arti state atau reward berubah, naikkan `VERSI_MODEL`.
- Setelah mengubah kode, jalankan `python -m unittest discover tests`.
