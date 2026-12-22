"""Perintah `tonton`: turnamen dengan semua kartu terbuka."""
import argparse
from .ronde import putar_meja
import os
import random
import sys
from datetime import datetime
from pathlib import Path
from .agen import AgenML
from .konfigurasi import MODEL_AI_PATH, PILIHAN_PROFIL, path_model

FOLDER_SIMULASI = 'simulasi'


DEFAULT_KOIN_AWAL = 25


DEFAULT_JUMLAH_PEMAIN = 8


JUMLAH_PEMAIN_MIN = 4


JUMLAH_PEMAIN_MAX = 10


DEFAULT_MAKS_RONDE = 100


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
    riwayat_koin = [koin_pemain.copy()]
    pemain_aktif = [True] * jumlah_pemain

    # Matikan sifat coba-coba AI (Exploration = 0)
    agen_terlatih.exploration_rate = 0.0
    agen_terlatih.beku = True          # tonton model apa adanya

    ronde = 0

    # PERBAIKAN: Track untuk output ringkas di akhir
    hasil = {
        'total_ronde': 0,
        'pemenang_id': None,
        'pemenang_profil': None,
        'koin_akhir': koin_pemain.copy(),
    }

    def tampilkan_kartu(ke, merah, biru):
        print(f"\n" + "-"*40)
        print(f"🏁 RONDE {ke} DIMULAI 🏁")
        print("-"*40)
        print("\n👁️  [GOD MODE] KARTU PEMAIN DI RONDE INI:")
        for i in range(jumlah_pemain):
            if pemain_aktif[i]:
                print(f"   👀 Pemain {i} ({profil_pemain[i]:<19}) -> Merah: [{merah[i]:<5}] "
                      f"| Biru (Rahasia): [{biru[i]:<5}]")
        print("\n🗣️  FASE TARUHAN (ante 5 koin):")

    meja = putar_meja(profil_pemain, koin_pemain, pemain_aktif, agen_terlatih,
                      maks_ronde=maks_ronde, log=print, sebelum=tampilkan_kartu)

    for ronde, deck_merah, deck_biru, r, tersingkir in meja:
        hasil['total_ronde'] = ronde
        riwayat_koin.append(koin_pemain.copy())

        print(f"\n⚔️ SHOWDOWN! Total Pot: {r['pot']} koin.")
        if not r['skor']:
            print("   Semua pemain fold, pot dikembalikan.")
        for i, skor in r['skor'].items():
            if skor == float('-inf'):
                info = "💣 BOM JOKER"
            elif skor == float('inf'):
                info = "🌟 DUA JOKER"
            else:
                info = f"Skor: {skor}"
            print(f"   - Pemain {i} ({profil_pemain[i]}): Merah [{deck_merah[i]}] "
                  f"+ Biru [{deck_biru[i]}] -> {info}")
        for nomor, (jumlah, pemenang) in enumerate(r['daftar_pot']):
            nama = 'Pot utama' if nomor == 0 else f'Side pot {nomor}'
            if pemenang is None:
                print(f"   💣 {nama} ({jumlah}): seri Bom Joker, dikembalikan.")
            else:
                print(f"🏆 {nama} ({jumlah}): Pemain {pemenang} ({profil_pemain[pemenang]})")

        for i in tersingkir:
            print(f"💀 Pemain {i} ({profil_pemain[i]}) TERELIMINASI (Bangkrut).")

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
                print(f"   JUARA (koin terbanyak): PEMAIN {hasil['pemenang_id']} ({hasil['pemenang_profil']}) dengan {koin_maksimal} koin")
            else:
                print(f"   HASIL SERI antara pemain {pemenang_kandidat} ({koin_maksimal} koin)")
    
    print("="*60)
    
    hasil['koin_akhir'] = koin_pemain.copy()
    hasil['profil_pemain'] = profil_pemain
    hasil['riwayat_koin'] = riwayat_koin
    return hasil


def simpan_grafik_koin(hasil, path):
    """Menyimpan grafik naik-turun koin tiap pemain sebagai PNG."""
    # Figure tanpa pyplot: tidak membuka jendela
    from matplotlib.figure import Figure
    fig = Figure(figsize=(12, 6))
    ax = fig.subplots()
    for i, profil in enumerate(hasil['profil_pemain']):
        ax.plot([k[i] for k in hasil['riwayat_koin']], label=f'{i}: {profil}')
    ax.set(title='Perubahan Koin per Ronde', xlabel='Ronde', ylabel='Koin')
    ax.grid(alpha=0.3)
    ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1))
    fig.savefig(path, dpi=150, bbox_inches='tight')


def jalankan_god_mode_dan_simpan(model_path=MODEL_AI_PATH):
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
    model_path = path_model(model_path)
    if not os.path.exists(model_path):
        print(f"✗ Model '{model_path}' tidak ditemukan.")
        # [FIX#1] Nama file skrip training yang benar: 'simulasi_turnamen.py'.
        print("  Jalankan main.py latih dulu untuk melatih & menyimpan model.")
        print("  Lokasi file dicari di: ", os.path.abspath(model_path))
        return None

    try:
        agen = AgenML.muat_model(model_path)
        if agen is None:
            print(f"✗ Gagal memuat model dari '{model_path}'.")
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
                print(f"Model   : {model_path}")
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
    path_grafik = os.path.splitext(path_file)[0] + '.png'
    simpan_grafik_koin(hasil_turnamen, path_grafik)
    print(f"✓ Grafik koin tersimpan di: {path_grafik}")
    return path_file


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

        if 'JUARA (koin terbanyak): PEMAIN' in baris:
            bagian = baris.split(': PEMAIN')[1]
            ringkasan['juara_id'] = bagian.split('(')[0].strip()
            ringkasan['juara_profil'] = bagian.split('(')[1].split(')')[0]
        if 'HASIL SERI' in baris:
            ringkasan['juara_profil'] = 'SERI'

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


def validasi_pilihan(pilihan, rentang):
    """Validasi input pilihan dari pengguna."""
    try:
        nilai = int(pilihan)
        return 0 <= nilai <= rentang
    except ValueError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default=MODEL_AI_PATH, help='file model yang ditonton')
    model = parser.parse_args().model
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
            jalankan_god_mode_dan_simpan(model)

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
