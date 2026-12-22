<div align="center">

# 🃏 Turnamen Kartu **Merah-Biru**

### *Gertak, hitung peluang, dan jangan sampai kena Bom Joker!*

![Versi](https://img.shields.io/badge/versi-3.0-blueviolet?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![AI](https://img.shields.io/badge/AI-Q--Learning-ff6f00?style=for-the-badge)
![Lisensi](https://img.shields.io/badge/lisensi-MIT--style-2ea44f?style=for-the-badge)

**8 Pemain** &nbsp;•&nbsp; **9 Karakter** &nbsp;•&nbsp; **135 State** &nbsp;•&nbsp; **Side Pot** &nbsp;•&nbsp; **God Mode**

[Mulai](#mulai) · [Aturan](#aturan) · [Pemain](#pemain) · [Otak AI](#ai) · [God Mode](#god) · [Output](#output) · [Riwayat](#riwayat)

</div>

---

> [!TIP]
> **Baru pertama kali?** Cukup tiga perintah: pasang, latih, lalu tonton AI-nya beraksi.

<a id="mulai"></a>

## 🚀 Mulai dalam 3 Langkah

```bash
# Pasang dependensi
pip install -r requirements.txt

# Latih AI
python simulasi_turnamen.py --turnamen 100000 --no-show

# Tonton dengan kartu terbuka
python tonton_god_mode.py
```

### Menu Perintah

| Mau apa? | Jalankan |
|---|---|
| Latih dari nol atau lanjutkan (ada menu) | `python simulasi_turnamen.py` |
| Lanjutkan training tanpa menu | `python simulasi_turnamen.py --turnamen 5000 --lanjut --no-show` |
| Uji kekuatan AI | `python evaluasi_ai.py --ronde 100000` |
| Bedah isi Q-table | `python analisis_hasil_simulasi.py` |
| Tonton turnamen eksibisi | `python tonton_god_mode.py` |

---

## Isi Proyek

```
simulasi_turnamen_kartu/
├── simulasi_turnamen.py         Mesin permainan + training AI
├── evaluasi_ai.py               Adu AI dengan pemain acuan
├── analisis_hasil_simulasi.py   Analisis Q-table
├── tonton_god_mode.py           Mode tonton
├── README.md                    Kamu di sini
├── requirements.txt             Dependensi
├── ai_model.pkl                 (dibuat otomatis)
├── hasil/                       (laporan, dibuat otomatis)
└── simulasi/                    (log God Mode, dibuat otomatis)
```

---

<a id="aturan"></a>

## 📜 Aturan Main

Dek berisi **11 kartu**: `1 2 3 4 5 6 7 8 9 10 Joker`. Tiap pemain mulai dengan **100 koin** dan menerima:

- **Kartu Merah**: terbuka, lawan bisa melihatnya.
- **Kartu Biru**: rahasia.

Pemain terakhir yang masih punya koin adalah **juara**.

### Menghitung Skor

| Kombinasi | Skor | Julukan |
|:---:|:---:|:---|
| Joker + Joker | **+∞** | **Double Joker**, menang mutlak |
| Joker + 10 | **−∞** | **Bom Joker**, kalah mutlak |
| Joker + kartu lain | kartu × 2 | Pengganda |
| Tanpa Joker | Merah + Biru | Skor biasa |

Jika skor sama, kartu Biru tertinggi menang (Joker = 11).

### Alur Satu Ronde

```mermaid
flowchart LR
    A[Bagi kartu] --> B[Ante 5]
    B --> C{Fold, Call,<br/>atau Raise?}
    C --> D[Respons:<br/>Call atau Fold]
    D --> E[Showdown]
    E --> F[Bagi pot]
    F --> G[Eliminasi]
    G -->|masih 2+ pemain| A
    G -->|tinggal 1| H[Juara]
```

| Aksi | Artinya |
|---|---|
| **Fold** | Mundur. Koin yang sudah dibayar hangus. |
| **Call** | Menyamai taruhan tertinggi (minimal 5), atau all-in jika koin kurang. |
| **Raise** | Minimal 10 di atas taruhan tertinggi, sampai all-in. |

- Pemain yang taruhannya tertinggal harus **call** atau **fold** (tidak bisa re-raise).
- **Side pot**: kamu hanya bisa memenangkan sebesar kontribusimu dari tiap lawan.
- Semua fold? Pot dikembalikan.
- Semua yang bertahan di sebuah pot kena Bom Joker? Tidak ada pemenang. Mereka menerima kembali bagiannya, tetapi koin pemain yang fold tidak kembali.

---

<a id="pemain"></a>

## 🎭 Kenalan dengan 9 Karakter

Tiap turnamen, setiap kursi diundi satu karakter. Pemain berbasis aturan memutuskan dari **kartu Biru** mereka.

| Karakter | Kepribadian | Gaya Raise | Bluff |
|---|---|:---:|:---:|
| **Batu** | Super selektif, lebih suka fold | Kecil | 4% |
| **Calling_Station** | Hampir selalu ikut | Kecil | 5% |
| **Maniak** | Raise dulu, pikir belakangan | Besar | 30% |
| **Penakut_Bom** | Kabur kalau melihat Joker atau 10 | Normal | 6% |
| **Trapper** | Pura-pura lemah di 5 ronde awal | Besar | 20% |
| **Pressure_Sensitive** | Ciut kalau ada yang raise | Normal | 10% |
| **Copycat** | Meniru suasana ronde sebelumnya | Normal | 10% |
| **Kelly_like** | Raise sebanding kekuatan kartu | Proporsional | 7% |
| **AI_Belajar** | Belajar dari pengalaman | Pilih sendiri | 15% |

> [!NOTE]
> **Bluff** adalah niat fold yang diubah menjadi raise secara acak, hanya jika koinnya cukup untuk raise. Besar raise bluff diacak, termasuk untuk AI.

---

<a id="ai"></a>

## 🧠 Di Dalam Otak AI

AI memakai **tabular Q-Learning** dan hanya melihat informasi yang sah: kartunya sendiri dan kartu Merah lawan.

### Apa yang Dilihat (135 State)

Contoh state: `Kuat_Cukup_Murah_L23`

| Sensor | Pilihan |
|---|---|
| Peluang menang | `SangatLemah` <10% · `Lemah` <25% · `Sedang` <45% · `Kuat` <70% · `SangatKuat` |
| Sisa koin | `Sedikit` ≤30 · `Cukup` ≤80 · `Banyak` >80 |
| Pot odds: call / (pot + call) | `Murah` ≤0,2 · `Wajar` ≤0,4 · `Mahal` |
| Lawan bertahan | `L1` · `L23` · `L4` (4+) |

### Apa yang Bisa Dilakukan

`fold` · `call` · `raise_kecil` (+10) · `raise_pot` · `all_in`

Saat merespons raise, atau koin tidak cukup, hanya `fold` dan `call` yang tersedia.

### Cara Belajarnya

- **Reward** = untung atau rugi bersih satu ronde, ante ikut dihitung.
- **Eksplorasi** mulai dari 0,3 lalu meluruh pelan (`0.999995`) hingga minimal 0,05.
- **Bluff acak** tidak ikut dipelajari, karena bukan pilihan AI.

### Rapor Pertandingan

| Pemain | Koin per ronde |
|---|---:|
| AI v3 | **+40,8** |
| AI v2 | +34,2 |
| Selalu fold | −5,0 |
| Selalu call | −18,1 |

<sub>Uji 100.000 ronde melawan pemain berbasis aturan, bluff dan eksplorasi AI dimatikan. AI v3 dilatih 120.000 turnamen, v2 60.000. Hasil Anda bisa berbeda.</sub>

> [!WARNING]
> Dalam uji A/B (jadi bluff vs tetap fold), bluff acak **merugikan semua karakter**. AI_Belajar paling parah, sekitar −55 koin per ronde dibanding fold.

---

<a id="god"></a>

## God Mode

Intip **semua kartu**, termasuk yang rahasia, dan ikuti drama ronde demi ronde. Lognya tersimpan otomatis, dan hasil antar-turnamen bisa dibandingkan.

| Pengaturan | Training | God Mode |
|---|:---:|:---:|
| Pemain | 8 | 4–10 (default 8) |
| Koin awal | 100 | bebas (default 25) |
| Batas ronde | tanpa batas | default 100 |
| Eksplorasi AI | aktif | mati |
| Aturan ronde | `mainkan_ronde()` | sama persis |

---

<a id="output"></a>

## Harta Karun Output

| File | Isinya |
|---|---|
| `ai_model.pkl` | Q-table dan statistik AI |
| `hasil/hasil_simulasi_turnamen.png` | Win rate, ketahanan, distribusi aksi |
| `hasil/hasil_analisis_bluffing.png` | Nilai bluff vs fold, porsi bluff, besar raise |
| `hasil/hasil_insight_tambahan.png` | Bom Joker, gaya raise, korelasi bluff |
| `hasil/laporan_profil.csv` | Statistik tiap karakter |
| `hasil/laporan_bluffing.csv` | Hasil uji A/B bluff |
| `hasil/analisis/` | Heatmap, distribusi Q, dan CSV analisis |
| `simulasi/simulasi_*.txt` | Log God Mode |

---

## Laboratorium Ide

<details>
<summary><b>Eksperimen yang bisa dicoba</b></summary>

| Hipotesis | Cara uji |
|---|---|
| Bom Joker mengubah strategi | Bandingkan dengan dan tanpa aturan ini |
| Ada karakter yang unggul satu lawan satu | Adu 1v1 |
| AI bisa menghadapi lawan baru | Latih dan uji di komposisi berbeda |
| Modal awal berpengaruh | Variasikan `KOIN_AWAL` |
| Laju belajar berpengaruh | Variasikan `learning_rate` |

</details>

<details>
<summary><b>Visualisasi yang layak ditambahkan</b></summary>

- Win-rate AI per batch training.
- Kurva peluruhan eksplorasi.
- Heatmap head-to-head antar karakter.
- Grafik naik-turun koin dalam satu turnamen God Mode.

</details>

<details>
<summary><b>Keterbatasan & rencana</b></summary>

- Baru satu meja per turnamen.
- Lawan AI belum belajar atau beradaptasi.
- Kursi 0 selalu bicara duluan.

**Rencana:**
- [ ] Giliran pertama berputar
- [ ] Batas raise dan re-raise
- [ ] Deep Q-Network
- [ ] Multi-agent RL
- [ ] Opponent modeling
- [ ] Dashboard web

</details>

<details>
<summary><b>Bacaan seru</b></summary>

- *Reinforcement Learning: An Introduction*, Sutton & Barto
- David Silver's RL Course (UCL) dan Stanford CS234
- *An Introduction to Game Theory*, Osborne & Rubinstein
- *The Theory of Poker*, David Sklansky

</details>

---

<a id="riwayat"></a>

## Riwayat Versi

### v3.0 (Desember 2026): AI naik kelas
- State baru: peluang menang, pot odds, jumlah lawan, dan koin (135 state).
- AI memilih sendiri ukuran raise (5 aksi).
- Bluff diukur dengan uji A/B dan selang kepercayaan 95%. Baseline peluang acak dihapus.
- Skrip baru `evaluasi_ai.py`.

### v2.0 (Desember 2026): Bersih-bersih bug

<details>
<summary>Lihat detail</summary>

**Perbaikan**
- Reward AI salah tanda pada ante.
- God Mode menghanguskan pot saat semua fold.
- Pemain tereliminasi ikut dihitung fold pada tren Copycat.
- `--lanjut` dan `--no-show` diabaikan tanpa `--turnamen`.
- Salah ketik di menu dianggap training baru.
- `--turnamen 0` atau input bukan angka menimbulkan traceback.
- Juara tidak terbaca jika turnamen berhenti di batas ronde.
- Ronde bertahan kelebihan 1.
- `matplotlib` minimal 3.6.

**Perubahan**
- Call menyamai taruhan tertinggi, ada fase respons dan side pot.
- State AI memakai kedua kartu.
- Training dan God Mode memakai satu fungsi ronde.
- Model lama dicadangkan (`.bak`).

</details>

### v1.0 (Mei 2026)
- Versi awal, 8 pemain.

> [!IMPORTANT]
> `ai_model.pkl` dari versi sebelum 3.0 **tidak kompatibel**. Latih ulang dari nol. Statistik v1 juga tidak bisa dibandingkan langsung dengan versi baru karena aturan taruhannya berubah.

---

<div align="center">

### Selamat bermain, semoga Jokernya tidak bertemu angka 10!

<sub>Proyek portofolio dan edukasi · Bebas dimodifikasi dan dibagikan (MIT-style) · Mohon cantumkan kredit <i>"Simulasi Turnamen Kartu"</i></sub>

</div>
