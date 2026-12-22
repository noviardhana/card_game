"""Tonton turnamen eksibisi (God Mode)."""
import argparse

from merah_biru.god_mode import (bandingkan_hasil_simulasi, daftar_hasil_simulasi,
                                 jalankan_god_mode_dan_simpan, validasi_pilihan)
from merah_biru.konfigurasi import MODEL_AI_PATH


if __name__ == "__main__":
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
