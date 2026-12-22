"""
Eksperimen: bom, duel, lawan, modal, laju.

Pakai: python eksperimen.py [nama ...] [--cepat]
"""
import argparse
import os

from merah_biru.eksperimen import FOLDER, SEMUA
from merah_biru.util import bulat_positif


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('nama', nargs='*', help=' / '.join(SEMUA) + ' (kosong = semua)')
    parser.add_argument('--latih', type=bulat_positif, default=20000,
                        help='turnamen training per kondisi')
    parser.add_argument('--uji', type=bulat_positif, default=50000,
                        help='ronde uji per kondisi')
    parser.add_argument('--duel', type=bulat_positif, default=2000,
                        help='turnamen per pasangan (duel) / per modal')
    parser.add_argument('--cepat', action='store_true', help='ukuran kecil untuk uji coba')
    args = parser.parse_args()
    salah = [x for x in args.nama if x not in SEMUA]
    if salah:
        parser.error(f"eksperimen tidak dikenal: {', '.join(salah)}")
    if args.cepat:
        args.latih, args.uji, args.duel = 1000, 5000, 200
    args.uji = max(2, args.uji)

    os.makedirs(FOLDER, exist_ok=True)
    for nama in args.nama or SEMUA:
        print(f"\n=== {nama.upper()} ===", flush=True)
        SEMUA[nama](args)
