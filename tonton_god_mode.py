"""
Tonton God Mode: Menjalankan turnamen eksibisi dengan AI yang sudah dilatih
============================================================================

Fitur:
1. Load model AI (ai_model.pkl) yang sudah dilatih sebelumnya.
2. Jalankan 1 turnamen eksibisi dengan God Mode (bisa lihat semua kartu
   pemain, termasuk kartu Biru yang harusnya rahasia), sambil menampilkan
   log detail per ronde.
3. Log yang sama DITAMPILKAN ke layar sekaligus DISIMPAN ke file .txt
   di dalam folder 'hasil/simulasi/'.
4. Nama file dibuat unik berbasis timestamp: simulasi_YYYYMMDD_HH-MM-SS.txt
   supaya tidak saling menimpa / tertumpuk.
5. Ada fungsi untuk melihat daftar & membandingkan hasil-hasil simulasi
   yang sudah tersimpan sebelumnya.
6. Sebelum turnamen dijalankan, pengguna bisa mengatur:
   - Jumlah koin awal setiap pemain (default 25)
   - Jumlah pemain di meja, 4 s.d. 10 orang (default 8)
   - Batas maksimal jumlah ronde per turnamen (default 100)

PERBAIKAN (versi sebelumnya):
- Fixed: Logic penanganan "semua fold" yang salah
- Fixed: Determinasi pemenang saat ada tie score
- Fixed: Input validation di menu interaktif
- Fixed: Error handling untuk model loading
- Fixed: Return value yang lebih informatif
- Improved: Better logging untuk debugging

PERBAIKAN TAMBAHAN (revisi sinkronisasi dengan simulasi_turnamen.py):
- [FIX#1] Pesan error saat import/model gagal ditemukan sebelumnya masih
  menyebut nama file lama 'simulasi_turnamen_kartu_8pemain.py', padahal
  statement import yang sesungguhnya sudah benar mengarah ke
  'simulasi_turnamen'. Nama file di pesan error sekarang disamakan.
- [FIX#2] Saat terjadi "Seri Bom Joker" (semua pemain yang BERTAHAN sama-
  sama kena skor -inf), refund pot sebelumnya keliru dikembalikan ke
  SELURUH pemain di meja (termasuk yang sudah FOLD di ronde tsb & pemain
  yang sudah tereliminasi). Ini tidak konsisten dengan simulasi_turnamen.py,
  di mana pemain yang fold seharusnya tetap kehilangan ante-nya. Sekarang
  refund hanya diberikan ke pemain yang benar-benar bertahan (tidak fold).
- [FIX#3] Perhitungan trend untuk profil Copycat sebelumnya memakai
  if/elif (aggressive selalu menang jika kedua syarat terpenuhi bersamaan),
  berbeda prioritas dengan simulasi_turnamen.py yang memakai dua if terpisah
  (passive menang terakhir jika keduanya terpenuhi). Sekarang logikanya
  disamakan urutan prioritasnya, sementara ambang jumlah fold tetap dibuat
  proporsional (jumlah_pemain // 2) karena God Mode mendukung jumlah pemain
  variabel (4-10), berbeda dari mode training yang selalu 8 pemain.
"""

import os
import sys
import pickle
import random
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Import AgenML & fungsi pendukung dari skrip simulasi utama.
#
# Sama seperti pada analisis_hasil_simulasi.py: kita perlu mendaftarkan
# AgenML ke __main__ SEBELUM memanggil pickle.load(), karena model .pkl
# disimpan saat skrip training dijalankan sebagai '__main__'.
# ---------------------------------------------------------------------------
import __main__ as _main_module
try:
    from simulasi_turnamen import (
        AgenML, hitung_skor, nilai_biru,
        PILIHAN_PROFIL, tentukan_aksi_non_ai, NILAI_TARUHAN,
        hitung_taruhan, terapkan_bluff
    )
    _main_module.AgenML = AgenML
except ImportError:
    # [FIX#1] Nama file yang benar adalah 'simulasi_turnamen.py' (lihat
    # statement import di atas), bukan 'simulasi_turnamen_kartu_8pemain.py'
    # (nama versi lama yang sudah tidak dipakai lagi).
    print("⚠ Tidak bisa import dari 'simulasi_turnamen.py'.")
    print("  Pastikan file itu berada di folder yang sama dengan skrip ini.")
    raise

MODEL_AI_PATH = 'ai_model.pkl'
FOLDER_SIMULASI = 'simulasi'

# --- KONFIGURASI DEFAULT (bisa diubah lewat input interaktif) ---
DEFAULT_KOIN_AWAL = 25
DEFAULT_JUMLAH_PEMAIN = 8
JUMLAH_PEMAIN_MIN = 4
JUMLAH_PEMAIN_MAX = 10
DEFAULT_MAKS_RONDE = 100


# --- UTILITY: DUPLIKAT OUTPUT KE LAYAR + FILE SEKALIGUS ---
class TeeOutput:
    """
    Menulis setiap print() ke beberapa stream sekaligus (mis. console
    DAN file), supaya log tetap tampil di layar sambil tersimpan ke .txt.
    """

    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            s.write(data)
            s.flush()

    def flush(self):
        for s in self.streams:
            s.flush()


# --- FUNGSI: MEMINTA INPUT KONFIGURASI DARI PENGGUNA ---
def _minta_input_angka(prompt, default, minimal=None, maksimal=None):
    """
    Meminta input angka bulat dari pengguna lewat console.
    - Kalau input kosong -> pakai nilai default.
    - Kalau input tidak valid (bukan angka) -> pakai nilai default & beri peringatan.
    - Kalau di luar rentang [minimal, maksimal] -> pakai nilai default & beri peringatan.
    """
    teks = input(f"{prompt} [default: {default}]: ").strip()

    if teks == "":
        return default

    try:
        nilai = int(teks)
    except ValueError:
        print(f"   ⚠ Input tidak valid, memakai default: {default}")
        return default

    if minimal is not None and nilai < minimal:
        print(f"   ⚠ Nilai di bawah minimal ({minimal}), memakai default: {default}")
        return default
    if maksimal is not None and nilai > maksimal:
        print(f"   ⚠ Nilai di atas maksimal ({maksimal}), memakai default: {default}")
        return default

    return nilai


def minta_konfigurasi_turnamen():
    """
    Menanyakan ke pengguna 3 pengaturan turnamen sebelum God Mode dijalankan:
      1. Jumlah koin awal per pemain (default 25)
      2. Jumlah pemain di meja, 4-10 orang (default 8)
      3. Batas maksimal jumlah ronde (default 100)
    Mengembalikan tuple: (koin_awal, jumlah_pemain, maks_ronde)
    """
    print("\n" + "-"*60)
    print("⚙️  PENGATURAN TURNAMEN (tekan Enter untuk pakai nilai default)")
    print("-"*60)

    koin_awal = _minta_input_angka(
        "💰 Jumlah koin awal per pemain",
        DEFAULT_KOIN_AWAL,
        minimal=1
    )

    jumlah_pemain = _minta_input_angka(
        f"🪑 Jumlah pemain di meja ({JUMLAH_PEMAIN_MIN}-{JUMLAH_PEMAIN_MAX})",
        DEFAULT_JUMLAH_PEMAIN,
        minimal=JUMLAH_PEMAIN_MIN,
        maksimal=JUMLAH_PEMAIN_MAX
    )

    maks_ronde = _minta_input_angka(
        "🔁 Batas maksimal jumlah ronde",
        DEFAULT_MAKS_RONDE,
        minimal=1
    )

    print("-"*60)
    print(f"✔ Koin awal per pemain : {koin_awal}")
    print(f"✔ Jumlah pemain        : {jumlah_pemain}")
    print(f"✔ Batas maksimal ronde : {maks_ronde}")
    print("-"*60)

    return koin_awal, jumlah_pemain, maks_ronde


# --- FUNGSI: MEMBUAT KOMPOSISI PEMAIN SECARA ACAK ---
def buat_komposisi_pemain(jumlah_pemain=DEFAULT_JUMLAH_PEMAIN):
    """
    Membuat komposisi acak sejumlah `jumlah_pemain` dari 9 profil di
    PILIHAN_PROFIL (profil yang sama seperti simulasi utama), dengan aturan:
      - 'AI_Belajar' selalu disertakan tepat 1 kali.
      - Profil lain (non-AI) muncul maksimal 2 kali per meja.
    
    PERBAIKAN: Validasi bahwa jumlah_pemain tidak exceeds pool capacity
    """
    profil_non_ai = [p for p in PILIHAN_PROFIL if p != 'AI_Belajar']

    # Pool: setiap profil non-AI tersedia sebanyak 2 slot
    pool = []
    for p in profil_non_ai:
        pool.extend([p, p])

    sisa_slot = jumlah_pemain - 1  # selain 1 slot untuk AI_Belajar
    
    # PERBAIKAN: Cek kapasitas pool
    if sisa_slot > len(pool):
        print(f"⚠ Jumlah pemain {jumlah_pemain} melebihi kapasitas.")
        print(f"  Maksimal: {len(pool) + 1} pemain. Menyesuaikan...")
        jumlah_pemain = len(pool) + 1
        sisa_slot = jumlah_pemain - 1

    komposisi = ['AI_Belajar'] + random.sample(pool, sisa_slot)
    random.shuffle(komposisi)
    return komposisi


# --- FUNGSI TAMBAHAN: MENONTON 1 TURNAMEN SECARA DETAIL (DENGAN GOD MODE) ---
def tonton_satu_turnamen(agen_terlatih, profil_pemain=None,
                          jumlah_pemain=DEFAULT_JUMLAH_PEMAIN,
                          koin_awal=DEFAULT_KOIN_AWAL,
                          maks_ronde=DEFAULT_MAKS_RONDE):
    """
    Menjalankan 1 turnamen lengkap dengan God Mode logging.
    
    Return: dict dengan informasi hasil turnamen
    """
    print("\n" + "="*60)
    print("🎬 MEMULAI TURNAMEN EKSIBISI (MODE LOG DETAIL & GOD MODE) 🎬")
    print("="*60)

    deck_dasar = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 'Joker']

    # Komposisi Meja: acak dari 9 profil simulasi utama.
    if profil_pemain is None:
        profil_pemain = buat_komposisi_pemain(jumlah_pemain)
    else:
        jumlah_pemain = len(profil_pemain)

    print(f"\n🪑 KOMPOSISI MEJA ({jumlah_pemain} pemain, acak, AI maks 1x, profil lain maks 2x):")
    for i, p in enumerate(profil_pemain):
        print(f"   Kursi {i}: {p}")
    print(f"💰 Koin awal per pemain : {koin_awal}")
    print(f"🔁 Batas maksimal ronde : {maks_ronde}")

    koin_pemain = [koin_awal] * jumlah_pemain
    pemain_aktif = [True] * jumlah_pemain

    # Matikan sifat coba-coba AI (Exploration = 0)
    agen_terlatih.exploration_rate = 0.0

    ronde = 0
    trend_ronde = 'neutral'  # dipakai oleh profil Copycat

    # PERBAIKAN: Track untuk output ringkas di akhir
    hasil = {
        'total_ronde': 0,
        'pemenang_id': None,
        'pemenang_profil': None,
        'koin_akhir': koin_pemain.copy(),
    }

    while sum(pemain_aktif) > 1 and ronde < maks_ronde:
        ronde += 1
        hasil['total_ronde'] = ronde
        print(f"\n" + "-"*40)
        print(f"🏁 RONDE {ronde} DIMULAI 🏁")
        print("-"*40)

        # Cek eliminasi (PERBAIKAN: sebelum phase ante)
        untuk_eliminasi = []
        for i in range(jumlah_pemain):
            if pemain_aktif[i] and koin_pemain[i] <= 0:
                pemain_aktif[i] = False
                untuk_eliminasi.append(i)
                print(f"💀 Pemain {i} ({profil_pemain[i]}) TERELIMINASI (Bangkrut).")

        if sum(pemain_aktif) <= 1:
            break

        deck_merah = deck_dasar.copy()
        deck_biru = deck_dasar.copy()
        random.shuffle(deck_merah)
        random.shuffle(deck_biru)

        pot = 0
        taruhan_sementara = [-1] * jumlah_pemain
        kontribusi_ronde = [0] * jumlah_pemain

        # 1. Fase Ante
        print("💸 Menarik uang Ante (Taruhan Wajib 5 koin)...")
        for i in range(jumlah_pemain):
            if pemain_aktif[i]:
                ante = min(5, koin_pemain[i])
                koin_pemain[i] -= ante
                kontribusi_ronde[i] += ante
                pot += ante
                taruhan_sementara[i] = 0

        # --- FITUR: GOD MODE (MENGINTIP SEMUA KARTU) ---
        print("\n👁️  [GOD MODE] KARTU PEMAIN DI RONDE INI:")
        for i in range(jumlah_pemain):
            if pemain_aktif[i]:
                merah = deck_merah[i]
                biru = deck_biru[i]
                print(f"   👀 Pemain {i} ({profil_pemain[i]:<19}) -> Merah (Terbuka ke lawan): [{merah:<5}] | Biru (Rahasia): [{biru:<5}]")
        print("-" * 40)

        # 2. Fase Taruhan & Observasi
        print("\n🗣️  MEMASUKI FASE TARUHAN (PENGAMBILAN KEPUTUSAN):")
        raise_count = 0
        for i in range(jumlah_pemain):
            if not pemain_aktif[i] or taruhan_sementara[i] == -1:
                continue

            merah = deck_merah[i]
            biru = deck_biru[i]
            profil = profil_pemain[i]
            aksi = 'fold'
            bayar = 0

            if koin_pemain[i] == 0:
                # All-in: otomatis dianggap call tanpa bayar tambahan
                aksi, bayar = 'call', 0
                print(f"   👤 Pemain {i} ({profil}) ALL-IN, otomatis CALL (koin sudah habis).")

            elif profil == 'AI_Belajar':
                state_ai_sekarang = agen_terlatih.dapatkan_state(biru, koin_pemain[i])
                aksi = agen_terlatih.pilih_aksi(state_ai_sekarang)

                print(f"   🤖 [AI_Belajar] (Sisa Koin: {koin_pemain[i]}) membaca state: '{state_ai_sekarang}'")

                # AI juga bisa BLUFFING
                # PERBAIKAN: terapkan_bluff() sekarang mengembalikan tuple
                # (aksi_final, is_bluff), bukan aksi tunggal seperti versi lama.
                aksi_sebelum_bluff = aksi
                aksi, is_bluff = terapkan_bluff(aksi, 'AI_Belajar', koin_pemain[i])
                if is_bluff:
                    print(f"   🎭 AI MENGGERTAK (BLUFF)! Niat awal '{aksi_sebelum_bluff.upper()}' -> jadi '{aksi.upper()}'")

                bayar = hitung_taruhan(aksi, 'AI_Belajar', biru, koin_pemain[i])

                if aksi == 'raise':
                    print(f"   ➡️  AI MEMUTUSKAN: {aksi.upper()} sebesar {bayar} koin")
                else:
                    print(f"   ➡️  AI MEMUTUSKAN: {aksi.upper()}")

            else:
                # Profil non-AI
                # PERBAIKAN: tentukan_aksi_non_ai() sekarang mengembalikan
                # 3-tuple (aksi, nilai_taruhan, is_bluff) — versi lama di
                # simulasi_turnamen.py hanya 2-tuple (aksi, nilai_taruhan).
                # Ini akar penyebab error "too many values to unpack".
                ada_raise = raise_count > 0
                aksi, nilai_taruhan, is_bluff = tentukan_aksi_non_ai(
                    profil, biru, koin_pemain[i], ronde, ada_raise, trend_ronde
                )
                bayar = min(nilai_taruhan, koin_pemain[i])
                keterangan_raise = f" ({bayar} koin)" if aksi == 'raise' else ""
                keterangan_bluff = " 🎭[BLUFF]" if is_bluff else ""
                print(f"   👤 Pemain {i} ({profil}) memilih: {aksi.upper():<5}{keterangan_raise}{keterangan_bluff} (Biru: {biru})")

            if aksi == 'raise':
                raise_count += 1

            if aksi == 'fold':
                taruhan_sementara[i] = -1
            else:
                koin_pemain[i] -= bayar
                kontribusi_ronde[i] += bayar
                pot += bayar
                taruhan_sementara[i] = bayar

        # [FIX#3] Tentukan trend untuk ronde berikutnya (dipakai profil
        # Copycat). Sebelumnya struktur if/elif membuat 'aggressive' selalu
        # menang duluan jika kedua syarat (banyak raise & banyak fold)
        # sama-sama terpenuhi di ronde yang sama. Sekarang disamakan dengan
        # simulasi_turnamen.py: dua pengecekan terpisah, di mana 'passive'
        # menjadi penentu akhir jika keduanya terpenuhi bersamaan. Ambang
        # jumlah fold tetap proporsional (jumlah_pemain // 2), bukan angka
        # tetap 4 seperti di mode training, karena God Mode mendukung
        # jumlah pemain variabel (4-10 orang).
        trend_baru = 'neutral'
        if raise_count >= 3:
            trend_baru = 'aggressive'
        if sum(1 for x in taruhan_sementara if x == -1) >= (jumlah_pemain // 2):
            trend_baru = 'passive'
        trend_ronde = trend_baru

        # 3. Fase Showdown & Penentuan Pemenang
        pemain_bertahan = [i for i in range(jumlah_pemain) if taruhan_sementara[i] != -1]
        print(f"\n⚔️ FASE SHOWDOWN! Total Pot: {pot} koin. Pemain tersisa: {len(pemain_bertahan)} orang.")

        # PERBAIKAN: Logic yang benar untuk penanganan fold
        if len(pemain_bertahan) == 0:
            # Tidak mungkin terjadi, tapi safety check
            print("   ⚠ ERROR: Tidak ada pemain bertahan setelah fase taruhan.")
            continue
        elif len(pemain_bertahan) == 1:
            pemenang_id = pemain_bertahan[0]
            print(f"🏆 Pemain {pemenang_id} ({profil_pemain[pemenang_id]}) menang karena semua lawan FOLD!")
            koin_pemain[pemenang_id] += pot
        else:
            # Showdown antara multiple pemain
            skor_akhir = []
            print("   Kalkulasi Skor:")
            for i in pemain_bertahan:
                merah, biru = deck_merah[i], deck_biru[i]
                skor = hitung_skor(merah, biru)
                skor_akhir.append((skor, nilai_biru(biru), i))

                # Deteksi Bom atau Kemenangan Mutlak
                if skor == float('-inf'):
                    info = "💣 TERKENA BOM JOKER! (Skor Minus Tak Terhingga)"
                elif skor == float('inf'):
                    info = "🌟 DUA JOKER! MENANG MUTLAK!"
                else:
                    info = f"Skor: {skor}"

                print(f"   - Pemain {i} ({profil_pemain[i]}): Merah [{merah}] + Biru [{biru}] -> {info}")

            # PERBAIKAN: Handle tie dengan tertiary sort (nilai_biru)
            skor_akhir.sort(reverse=True)
            pemenang_skor = skor_akhir[0][0]

            # PERBAIKAN (sinkron dengan simulasi_turnamen.py): jika skor
            # tertinggi di antara pemain bertahan adalah -inf, artinya SEMUA
            # pemain yang tidak fold sama-sama kena Bom Joker. Tidak ada
            # pemenang yang sah -> pot direfund ke masing-masing kontributor,
            # bukan diberikan ke satu orang lewat tie-break.
            if pemenang_skor == float('-inf'):
                print("   💣 SEMUA PEMAIN BERTAHAN KENA BOM JOKER! Pot dikembalikan ke masing-masing kontributor (tidak ada pemenang).")
                # [FIX#2] Refund HANYA ke pemain_bertahan (yang tidak fold
                # ronde ini), bukan ke range(jumlah_pemain). Versi sebelumnya
                # keliru ikut me-refund pemain yang sudah FOLD di ronde ini
                # (padahal fold seharusnya tetap kehilangan ante-nya, sesuai
                # aturan §5 di dokumentasi) serta pemain yang sudah
                # tereliminasi (kontribusi_ronde-nya 0 sehingga tidak
                # berdampak, tapi tetap salah secara logika).
                for i in pemain_bertahan:
                    koin_pemain[i] += kontribusi_ronde[i]
            else:
                pemenang_id = skor_akhir[0][2]

                # Check jika ada tie di posisi pertama
                tied_players = [x[2] for x in skor_akhir if x[0] == pemenang_skor]
                if len(tied_players) > 1:
                    print(f"   🤝 Ada TIE antara Pemain {tied_players} dengan skor {pemenang_skor}.")
                    print(f"   🏆 Pemenang dipilih berdasarkan nilai kartu Biru (tertiary tiebreaker).")

                print(f"🏆 Pemenang Ronde: Pemain {pemenang_id} ({profil_pemain[pemenang_id]}) meraup {pot} koin!")
                koin_pemain[pemenang_id] += pot

    # --- AKHIR TURNAMEN ---
    print("\n" + "="*60)
    
    # PERBAIKAN: Penentuan juara yang benar
    pemain_tersisa = [i for i in range(jumlah_pemain) if pemain_aktif[i]]
    
    if len(pemain_tersisa) == 1:
        hasil['pemenang_id'] = pemain_tersisa[0]
        hasil['pemenang_profil'] = profil_pemain[pemain_tersisa[0]]
        print(f"🎉 TURNAMEN SELESAI! JUARANYA ADALAH PEMAIN {hasil['pemenang_id']} ({hasil['pemenang_profil']}) 🎉")
    else:
        print("🎉 TURNAMEN SELESAI!")
        if pemain_tersisa:
            print(f"   Pemain tersisa: {pemain_tersisa}")
            koin_maksimal = max([koin_pemain[i] for i in pemain_tersisa])
            pemenang_kandidat = [i for i in pemain_tersisa if koin_pemain[i] == koin_maksimal]
            if len(pemenang_kandidat) == 1:
                hasil['pemenang_id'] = pemenang_kandidat[0]
                hasil['pemenang_profil'] = profil_pemain[pemenang_kandidat[0]]
                print(f"   Pemain dengan koin terbanyak: {hasil['pemenang_id']} ({hasil['pemenang_profil']}) dengan {koin_maksimal} koin")
    
    print("="*60)
    
    hasil['koin_akhir'] = koin_pemain.copy()
    return hasil


# --- FUNGSI UTAMA: JALANKAN GOD MODE + SIMPAN LOG KE FILE ---
def jalankan_god_mode_dan_simpan():
    """
    Meminta konfigurasi turnamen (koin awal, jumlah pemain, batas ronde),
    load model AI, jalankan 1 turnamen eksibisi God Mode, tampilkan ke
    layar, DAN simpan log lengkapnya ke file .txt di folder 'simulasi/'
    dengan nama unik berbasis timestamp.
    
    PERBAIKAN: Error handling yang lebih baik
    """
    # 1. Pastikan folder 'simulasi/' ada
    Path(FOLDER_SIMULASI).mkdir(exist_ok=True)

    # 2. Load model AI yang sudah dilatih (PERBAIKAN: error handling)
    if not os.path.exists(MODEL_AI_PATH):
        print(f"✗ Model '{MODEL_AI_PATH}' tidak ditemukan.")
        # [FIX#1] Nama file skrip training yang benar: 'simulasi_turnamen.py'.
        print("  Jalankan simulasi_turnamen.py dulu untuk melatih & menyimpan model.")
        print("  Lokasi file dicari di: ", os.path.abspath(MODEL_AI_PATH))
        return None

    try:
        agen = AgenML.muat_model(MODEL_AI_PATH)
        if agen is None:
            print(f"✗ Gagal memuat model dari '{MODEL_AI_PATH}'.")
            return None
    except Exception as e:
        print(f"✗ Error saat memuat model: {e}")
        return None

    # 3. Tanyakan konfigurasi turnamen ke pengguna
    koin_awal, jumlah_pemain, maks_ronde = minta_konfigurasi_turnamen()

    # 4. Buat nama file unik berbasis timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H-%M-%S')
    nama_file = f"simulasi_{timestamp}.txt"
    path_file = os.path.join(FOLDER_SIMULASI, nama_file)

    # 5. Jalankan turnamen sambil menyalin semua print() ke layar + file
    stdout_asli = sys.stdout
    hasil_turnamen = None
    try:
        with open(path_file, 'w', encoding='utf-8') as f:
            sys.stdout = TeeOutput(stdout_asli, f)
            try:
                print("Log Simulasi God Mode")
                print(f"Waktu   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"Model   : {MODEL_AI_PATH}")
                print(f"File Log: {path_file}")
                print(f"Konfigurasi: koin_awal={koin_awal}, jumlah_pemain={jumlah_pemain}, maks_ronde={maks_ronde}")
                print()
                hasil_turnamen = tonton_satu_turnamen(
                    agen,
                    jumlah_pemain=jumlah_pemain,
                    koin_awal=koin_awal,
                    maks_ronde=maks_ronde
                )
            finally:
                sys.stdout = stdout_asli
    except Exception as e:
        sys.stdout = stdout_asli
        print(f"✗ Error saat menjalankan turnamen: {e}")
        return None

    print(f"\n✓ Log turnamen tersimpan di: {path_file}")
    return path_file


# --- FUNGSI PEMBANTU: LIHAT & BANDINGKAN HASIL SIMULASI TERSIMPAN ---
def daftar_hasil_simulasi():
    """Menampilkan daftar semua file log simulasi yang tersimpan (terbaru dulu)."""
    Path(FOLDER_SIMULASI).mkdir(exist_ok=True)
    files = sorted(Path(FOLDER_SIMULASI).glob('simulasi_*.txt'), reverse=True)

    if not files:
        print("Belum ada hasil simulasi tersimpan di folder 'simulasi/'.")
        return []

    print(f"\n{'='*60}")
    print(f"DAFTAR HASIL SIMULASI ({len(files)} file)")
    print(f"{'='*60}")
    for idx, f in enumerate(files, 1):
        print(f"  {idx}. {f.name}")
    print(f"{'='*60}\n")
    return files


def _ekstrak_ringkasan(path_file):
    """
    Mengambil info ringkas dari satu file log: waktu, juara, jumlah ronde.
    PERBAIKAN: More robust parsing
    """
    ringkasan = {
        'file': Path(path_file).name,
        'waktu': '-',
        'juara_id': '-',
        'juara_profil': '-',
        'jumlah_ronde': 0,
    }

    try:
        with open(path_file, 'r', encoding='utf-8') as f:
            isi = f.read()
    except Exception as e:
        ringkasan['waktu'] = f"[Error: {str(e)[:20]}]"
        return ringkasan

    for baris in isi.splitlines():
        # Extract waktu
        if baris.startswith('Waktu'):
            parts = baris.split(':', 1)
            if len(parts) > 1:
                ringkasan['waktu'] = parts[1].strip()[:19]

        # Extract jumlah ronde
        if '🏁 RONDE' in baris and 'DIMULAI' in baris:
            try:
                ronde_str = baris.split('RONDE')[1].split()[0]
                ringkasan['jumlah_ronde'] = int(ronde_str)
            except (IndexError, ValueError):
                pass

        # Extract pemenang
        if 'JUARANYA ADALAH PEMAIN' in baris:
            try:
                bagian = baris.split('JUARANYA ADALAH PEMAIN')[1]
                ringkasan['juara_id'] = bagian.split('(')[0].strip()
                ringkasan['juara_profil'] = bagian.split('(')[1].split(')')[0]
            except IndexError:
                pass

    return ringkasan


def bandingkan_hasil_simulasi():
    """Menampilkan tabel perbandingan ringkas dari semua log simulasi tersimpan."""
    files = daftar_hasil_simulasi()
    if not files:
        return

    print(f"\n{'='*95}")
    print(f"{'File':<28} {'Waktu':<21} {'Jml Ronde':<11} {'ID Juara':<10} {'Profil Juara'}")
    print(f"{'-'*95}")
    for f in files:
        r = _ekstrak_ringkasan(f)
        print(f"{r['file']:<28} {r['waktu']:<21} {r['jumlah_ronde']:<11} "
              f"{r['juara_id']:<10} {r['juara_profil']}")
    print(f"{'='*95}\n")


# --- MENU INTERAKTIF (PERBAIKAN: input validation) ---
def validasi_pilihan(pilihan, rentang):
    """Validasi input pilihan dari pengguna."""
    try:
        nilai = int(pilihan)
        return 0 <= nilai <= rentang
    except ValueError:
        return False


if __name__ == "__main__":
    print("\n" + "="*60)
    print("GOD MODE VIEWER - Simulasi Turnamen dengan AI Terlatih")
    print("="*60)
    print("  1. Jalankan turnamen baru (God Mode) & simpan log")
    print("  2. Lihat daftar hasil simulasi tersimpan")
    print("  3. Bandingkan semua hasil simulasi tersimpan")
    print("  0. Keluar")

    # PERBAIKAN: Input validation
    while True:
        pilihan = input("\nPilih (0-3): ").strip()
        if validasi_pilihan(pilihan, 3):
            pilihan = int(pilihan)
            break
        print("⚠ Input tidak valid. Pilih angka 0-3.")

    if pilihan == 1:
        while True:
            jalankan_god_mode_dan_simpan()

            print("\n" + "-"*60)
            print("  1. Jalankan simulasi lagi")
            print("  0. Keluar")
            
            while True:
                lanjut = input("Pilih (0-1): ").strip()
                if validasi_pilihan(lanjut, 1):
                    lanjut = int(lanjut)
                    break
                print("⚠ Input tidak valid. Pilih angka 0-1.")

            if lanjut != 1:
                print("Keluar.")
                break
    elif pilihan == 2:
        daftar_hasil_simulasi()
    elif pilihan == 3:
        bandingkan_hasil_simulasi()
    else:
        print("Keluar.")