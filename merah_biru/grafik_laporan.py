"""
Grafik laporan yang seragam, digambar dari CSV di hasil/ ke hasil/laporan/.

    python -m merah_biru.grafik_laporan
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

BIRU, MERAH, ABU, HIJAU = '#2C6FBB', '#C0392B', '#A8B0B8', '#3C8D5A'
KARTU = ['SangatLemah', 'Lemah', 'Sedang', 'Kuat', 'SangatKuat']
GAYA = {'axes.spines.top': False, 'axes.spines.right': False, 'axes.titleweight': 'bold',
        'axes.titlesize': 11, 'font.size': 9.5, 'axes.axisbelow': True, 'savefig.dpi': 140}


def panel(baris=1, kolom=1, tinggi=4.2, **opsi):
    return plt.subplots(baris, kolom, figsize=(10, tinggi), layout='constrained', **opsi)


def batang(ax, nama, nilai, judul, warna=BIRU, fmt='{:.1f}', margin=None, label=''):
    """Batang mendatar dengan angka; urutan data dipertahankan dari atas ke bawah."""
    b = ax.barh([str(n) for n in nama], nilai, color=warna, xerr=margin,
                error_kw={'capsize': 3, 'lw': 1})
    ax.bar_label(b, labels=[fmt.format(v) for v in nilai], padding=4, fontsize=8.5)
    ax.invert_yaxis()
    ax.margins(x=0.2)
    ax.axvline(0, color='black', lw=0.8)
    ax.grid(axis='x', alpha=0.3)
    ax.set_title(judul)
    ax.set_xlabel(label)


def soroti(nama):
    return [MERAH if n == 'AI_Belajar' else ABU for n in nama]


def karakter(d):
    d = d['laporan_profil'].sort_values('win_rate_persen', ascending=False)
    fig, ax = panel(1, 3, 4, sharey=True)
    batang(ax[0], d.profil, d.win_rate_persen, 'Win rate (%)', soroti(d.profil))
    batang(ax[1], d.profil, d.rata_rata_ronde_bertahan, 'Ronde bertahan', soroti(d.profil))
    awal = np.zeros(len(d))
    for kolom, warna in (('fold_persen', ABU), ('call_persen', BIRU), ('raise_persen', MERAH)):
        ax[2].barh(d.profil, d[kolom], left=awal, color=warna, label=kolom.split('_')[0])
        awal += d[kolom].to_numpy()
    ax[2].set_title('Proporsi aksi (%)', pad=20)
    ax[2].legend(ncol=3, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 0.99), fontsize=8)
    return fig


def training(d):
    d = d['riwayat_training']
    fig, ax = panel(2, 1, 5.5, sharex=True, height_ratios=[2, 1])
    ax[0].plot(d.turnamen, d.win_rate_persen, color=MERAH, marker='o', ms=3)
    ax[0].axhline(12.5, color='black', ls='--', lw=1, label='Peluang acak (12,5%)')
    ax[0].set(title='Win rate AI per batch', ylabel='%', ylim=(0, None))
    ax[0].legend(frameon=False)
    ax[1].plot(d.turnamen, d.eksplorasi, color=BIRU)
    ax[1].set(title='Peluang eksplorasi', xlabel='Turnamen', ylim=(0, None))
    for a in ax:
        a.grid(alpha=0.3)
    return fig


def evaluasi(d):
    d = d['evaluasi']
    skenario = list(dict.fromkeys(d.skenario))
    fig, ax = panel(tinggi=5)
    y = np.arange(len(skenario))
    for k, (nama, warna) in enumerate((('AI', MERAH), ('Selalu call', BIRU), ('Selalu fold', ABU))):
        x = d[d.strategi == nama].set_index('skenario').loc[skenario]
        b = ax.barh(y + (k - 1) * 0.27, x.koin_per_ronde, 0.27, xerr=x.margin_95,
                    color=warna, label=nama, error_kw={'capsize': 2, 'lw': 1})
        ax.bar_label(b, fmt='%+.1f', padding=4, fontsize=8)
    ax.set(yticks=y, yticklabels=skenario, xlabel='koin per ronde')
    ax.set_title('Evaluasi enam skenario', pad=24)
    ax.invert_yaxis()
    ax.margins(x=0.12)
    ax.axvline(0, color='black', lw=0.8)
    ax.grid(axis='x', alpha=0.3)
    ax.legend(ncol=3, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 0.99))
    return fig


def koin_per_ronde(d):
    d = d['analisis/perbandingan_strategi']
    fig, ax = panel(tinggi=3.8)
    batang(ax, d.profil, d.koin_per_ronde, 'Koin per ronde (20.000 ronde)',
           soroti(d.profil), '{:+.1f}', label='koin per ronde')
    return fig


def bluff(d):
    d = d['laporan_bluffing'].sort_values('nilai_bluff_koin', ascending=False)
    p = BLUFF_PROFIL.set_index('profil').loc[d.profil]
    fig, ax = panel(1, 2, 4.2, sharey=True)
    batang(ax[0], d.profil, d.nilai_bluff_koin, 'Nilai bluff (koin, selang 95%)',
           soroti(d.profil), '{:.1f}', d.margin_95)
    y = np.arange(len(d))
    ax[1].barh(y - 0.2, p.avg_raise_jujur, 0.4, color=HIJAU, label='jujur')
    ax[1].barh(y + 0.2, p.avg_raise_bluff, 0.4, color=MERAH, label='bluff')
    ax[1].set_title('Besar raise rata-rata (koin)')
    ax[1].grid(axis='x', alpha=0.3)
    ax[1].legend(frameon=False)
    return fig


def q_table(d):
    q = d['analisis/q_table_export'].set_index('State')
    n = d['analisis/state_visit_confidence'].set_index('state').jumlah_kunjungan
    kolom = [(h, l) for h in ('Murah', 'Wajar', 'Mahal') for l in ('L1', 'L23', 'L4')]
    aksi = ['fold', 'call', 'raise']
    cmap = ListedColormap(['#E3E6E9', '#A9C8EC', '#F2AFA8'])
    cmap.set_bad('white')
    fig, axes = panel(3, 1, 8.5, sharex=True)
    for ax, koin in zip(axes, ('Banyak', 'Cukup', 'Sedikit')):
        grid = np.full((5, 9), np.nan)
        for i, kartu in enumerate(KARTU):
            for j, (harga, lawan) in enumerate(kolom):
                s = f'{kartu}_{koin}_{harga}_{lawan}'
                if s not in q.index:
                    ax.text(j, i, '–', ha='center', va='center', color='gray')
                    continue
                terbaik = q.Best_Action[s]
                grid[i, j] = aksi.index(terbaik)
                tanda = '*' if n.get(s, 0) < 30 else ''
                ax.text(j, i, f'{terbaik} {q.Max_Q[s]:.0f}{tanda}', ha='center', va='center', fontsize=8)
        ax.imshow(np.ma.masked_invalid(grid), cmap=cmap, vmin=0, vmax=2, aspect='auto')
        ax.set(title=f'Koin {koin}', yticks=range(5), yticklabels=KARTU)
        for batas in (2.5, 5.5):
            ax.axvline(batas, color='black', lw=1)
    axes[-1].set_xticks(range(9), [f'{h}\n{l}' for h, l in kolom])
    fig.supxlabel('– = data belum lengkap    * = kurang dari 30 kunjungan', fontsize=8.5)
    return fig


def kekuatan_kartu(d):
    a = d['analisis/analisis_agresivitas_kartu']
    b = d['analisis/analisis_efek_bankroll']
    fig, ax = panel(1, 2, 3.8)
    y = np.arange(len(a))
    ax[0].barh(y - 0.2, a.avg_q_call, 0.4, color=BIRU, label='call')
    ax[0].barh(y + 0.2, a.avg_q_raise, 0.4, color=MERAH, label='raise')
    ax[0].set(title='Nilai Q rata-rata (fold = 0)', yticks=y, yticklabels=a.kategori_kartu)
    yb = np.arange(len(b))  # b can have fewer rows than a when data is scarce
    ax[1].barh(yb - 0.2, b.agresi_aman, 0.4, color=HIJAU, label='koin banyak')
    ax[1].barh(yb + 0.2, b.agresi_sekarat, 0.4, color='#D98C2B', label='koin sedikit')
    ax[1].set(title='Q raise − Q fold menurut sisa koin', yticks=yb, yticklabels=b.kategori_kartu)
    for x in ax:
        x.invert_yaxis()
        x.axvline(0, color='black', lw=0.8)
        x.grid(axis='x', alpha=0.3)
        x.legend(frameon=False)
    return fig


def keandalan(d):
    m = d['analisis/decision_margin'].sort_values('margin_q', ascending=False).head(10)
    k = d['analisis/state_visit_confidence'].jumlah_kunjungan
    fig, ax = panel(1, 2, 3.8, width_ratios=[1.3, 1])
    batang(ax[0], m.state, m.margin_q, '10 keputusan paling tegas', BIRU, '{:.0f}', label='selisih Q')
    tepi = [0, 30, 100, 1000, 10000, np.inf]
    nama = ['<30', '30–99', '100–999', '1rb–10rb', '≥10rb']
    jumlah = pd.cut(k, tepi, right=False, labels=nama).value_counts().loc[nama]
    b = ax[1].bar(nama, jumlah, color=[MERAH] + [BIRU] * 4)
    ax[1].bar_label(b)
    ax[1].set(title='Jumlah state per tingkat kunjungan', ylabel='state')
    return fig


def duel(d):
    t = d['eksperimen/duel'].set_index('profil').apply(pd.to_numeric, errors='coerce')
    fig, ax = panel(tinggi=6.5)
    gambar = ax.imshow(t, cmap='RdYlGn', vmin=0, vmax=100, aspect='auto')
    ax.set(title='Win rate baris melawan kolom (%)', yticks=range(len(t)), yticklabels=t.index)
    ax.set_xticks(range(len(t)), t.columns, rotation=35, ha='right')
    for (i, j), v in np.ndenumerate(t.to_numpy()):
        if not np.isnan(v):
            ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=8.5)
    fig.colorbar(gambar, ax=ax, shrink=0.8)
    return fig


def eksperimen(d):
    m, l = d['eksperimen/modal_awal'], d['eksperimen/learning_rate']
    g, b = d['eksperimen/lawan_baru'], d['eksperimen/bom_joker']
    fig, ax = panel(2, 2, 6.5)
    batang(ax[0, 0], m.koin_awal, m['win_rate_turnamen_%'], 'Modal awal: win rate (%)')
    batang(ax[0, 1], l.learning_rate, l.laba, 'Learning rate: koin per ronde', margin=l.margin_95)
    batang(ax[1, 0], g.latih_lawan + ' → ' + g.uji_lawan, g.laba,
           'Lawan baru (latih → uji): koin per ronde', margin=g.margin_95)
    r = b[b.kartu_biru == 'rawan']
    y = np.arange(3)
    for k, (_, baris) in enumerate(r.iterrows()):
        bar = ax[1, 1].barh(y + (k - 0.5) * 0.4, baris[['fold_%', 'call_%', 'raise_%']].astype(float),
                            0.4, label=baris.aturan, color=[MERAH, ABU][k])
        ax[1, 1].bar_label(bar, fmt='%.0f', padding=3, fontsize=8)
    ax[1, 1].set(title='Bom Joker: aksi saat kartu rawan (%)', yticks=y, yticklabels=['fold', 'call', 'raise'])
    ax[1, 1].invert_yaxis()
    ax[1, 1].margins(x=0.15)
    ax[1, 1].legend(frameon=False, fontsize=8)
    return fig


def dqn(d):
    t = d['tuning_dqn'].sort_values('laba_validasi', ascending=False)
    s = d['banding_seed'].sort_values('laba', ascending=False)
    fig, ax = panel(1, 2, 3.6)
    batang(ax[0], t.konfigurasi, t.laba_validasi, 'Penyetelan: laba validasi', fmt='{:.2f}')
    batang(ax[1], s.agen, s.laba, 'Uji 5 seed (selang 95%)', fmt='{:.2f}', margin=s.margin_95)
    return fig


def agen(d):
    a = d['banding_agen'].sort_values('laba', ascending=False)
    nama = a.agen.replace({'q': 'Q-Learning', 'lawan': 'Opponent modeling',
                           'dqn': 'DQN', 'marl': 'Multi-agent'})
    fig, ax = panel(tinggi=2.8)
    batang(ax, nama, a.laba, 'Perbandingan agen (selang 95% antar-seed)',
           fmt='{:.2f}', margin=a.margin_95, label='koin per ronde')
    return fig


GRAFIK = [
    ('01_karakter', karakter, ['laporan_profil']),
    ('02_training', training, ['riwayat_training']),
    ('03_evaluasi', evaluasi, ['evaluasi']),
    ('04_koin_per_ronde', koin_per_ronde, ['analisis/perbandingan_strategi']),
    ('05_q_table', q_table, ['analisis/q_table_export', 'analisis/state_visit_confidence']),
    ('06_kekuatan_kartu', kekuatan_kartu,
     ['analisis/analisis_agresivitas_kartu', 'analisis/analisis_efek_bankroll']),
    ('07_keandalan', keandalan, ['analisis/decision_margin', 'analisis/state_visit_confidence']),
    ('08_duel', duel, ['eksperimen/duel']),
    ('09_eksperimen', eksperimen, ['eksperimen/' + n for n in
                                   ('modal_awal', 'learning_rate', 'lawan_baru', 'bom_joker')]),
    ('10_bluff', bluff, ['laporan_bluffing', 'laporan_profil']),
    ('11_dqn', dqn, ['tuning_dqn', 'banding_seed']),
    ('12_agen', agen, ['banding_agen']),
]
BLUFF_PROFIL = None


def baca(path):
    """CSV sampai baris kosong pertama (laporan bluff punya ringkasan di bawahnya)."""
    teks = path.read_text(encoding='utf-8', errors='replace').replace('\r\n', '\n')
    return pd.read_csv(__import__('io').StringIO(teks.split('\n\n')[0]))


def buat(folder='hasil'):
    """Membuat semua grafik yang datanya tersedia; sisanya dilewati."""
    global BLUFF_PROFIL
    folder = Path(folder)
    keluar = folder / 'laporan'
    keluar.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(GAYA):
        for nama, fungsi, sumber in GRAFIK:
            kurang = [s for s in sumber if not (folder / f'{s}.csv').exists()]
            if kurang:
                print(f"- {nama} dilewati, belum ada: {', '.join(kurang)}")
                continue
            data = {s: baca(folder / f'{s}.csv') for s in sumber}
            BLUFF_PROFIL = data.get('laporan_profil')
            fig = fungsi(data)
            fig.savefig(keluar / f'{nama}.png')
            plt.close(fig)
            print(f"✓ {keluar / f'{nama}.png'}")


if __name__ == '__main__':
    buat()