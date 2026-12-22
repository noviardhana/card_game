"""
Melatih agen lanjutan.

  python latih_lanjutan.py dqn        Deep Q-Network        -> ai_model_dqn.pkl
  python latih_lanjutan.py lawan      Opponent modeling     -> ai_model_lawan.pkl
  python latih_lanjutan.py marl       Multi-agent RL        -> ai_model_marl_N.pkl
  python latih_lanjutan.py banding    Latih semua & bandingkan (tabel CSV)
"""
import argparse
import csv
import os

from merah_biru.agen import AgenDQN, AgenML, AgenModelLawan
from merah_biru.konfigurasi import HASIL_DIR
from merah_biru.latihan import latih, ukur_sesi
from merah_biru.multi_agen import latih_multi_agen
from merah_biru.penyimpanan import cadangkan_model
from merah_biru.util import bulat_positif

KELAS = {'q': AgenML, 'dqn': AgenDQN, 'lawan': AgenModelLawan}


def simpan(agen, path):
    cadangkan_model(path)
    agen.simpan_model(path)


def latih_satu(jenis, args):
    if jenis == 'marl':
        daftar, juara = latih_multi_agen(args.turnamen, args.agen)
        for i, agen in enumerate(daftar):
            simpan(agen, f'ai_model_marl_{i}.pkl')
            print(f"  {agen.nama}: juara {100 * juara[i] / args.turnamen:.1f}% turnamen")
        return daftar[max(range(len(daftar)), key=juara.__getitem__)]
    agen = latih(args.turnamen, buat=KELAS[jenis])
    if jenis != 'q':        # ai_model.pkl utama tidak diubah
        simpan(agen, f'ai_model_{jenis}.pkl')
    return agen


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('jenis', choices=['dqn', 'lawan', 'marl', 'banding'])
    parser.add_argument('--turnamen', type=bulat_positif, default=20000)
    parser.add_argument('--agen', type=int, default=4, choices=range(2, 9),
                        help='jumlah agen untuk marl')
    parser.add_argument('--sesi', type=bulat_positif, default=2000,
                        help='sesi uji (30 ronde per sesi)')
    args = parser.parse_args()

    baris = []
    for jenis in ['q', 'lawan', 'dqn', 'marl'] if args.jenis == 'banding' else [args.jenis]:
        print(f"\n=== {jenis.upper()}: {args.turnamen:,} turnamen ===", flush=True)
        rata, margin = ukur_sesi(latih_satu(jenis, args), max(2, args.sesi))
        print(f"  Untung lawan pemain aturan: {rata:+.2f} ± {margin:.2f} koin/ronde")
        baris.append([jenis, args.turnamen, round(rata, 2), round(margin, 2)])

    if args.jenis == 'banding':
        path = os.path.join(HASIL_DIR, 'banding_agen.csv')
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['agen', 'turnamen_latih', 'laba', 'margin_95'])
            w.writerows(baris)
        print(f"\n✓ {path}")
