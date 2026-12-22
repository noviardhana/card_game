"""Grafik simulasi (PNG)."""
import matplotlib.pyplot as plt
import numpy as np

from ..konfigurasi import *
from .metrik import hitung_metrik_bluffing

def tampilkan_plot(statistik, tampilkan=True):
    """Menampilkan tiga grafik ringkasan per profil pemain."""
    profil_kunci = list(PILIHAN_PROFIL)
    total_turnamen = statistik['total_turnamen']

    win_rate_per_entry = []
    rata_ronde = []

    for p in profil_kunci:
        muncul = statistik['jumlah_kemunculan'][p]
        menang = statistik['kemenangan_profil'][p]
        ronde = statistik['total_ronde_bertahan'][p]

        rate = (menang / muncul * 100) if muncul > 0 else 0
        rata_r = (ronde / muncul) if muncul > 0 else 0

        win_rate_per_entry.append(rate)
        rata_ronde.append(rata_r)

    fold_rate, call_rate, raise_rate = [], [], []
    for p in profil_kunci:
        aksi = statistik['total_aksi'][p]
        total_aksi = aksi['fold'] + aksi['call'] + aksi['raise']
        total_aksi = total_aksi if total_aksi != 0 else 1

        fold_rate.append((aksi['fold'] / total_aksi) * 100)
        call_rate.append((aksi['call'] / total_aksi) * 100)
        raise_rate.append((aksi['raise'] / total_aksi) * 100)

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    plt.style.use('seaborn-v0_8-darkgrid')

    warna_profil = {
        'Batu': '#2E86C1',
        'Calling_Station': '#28B463',
        'Maniak': '#E74C3C',
        'Penakut_Bom': '#F39C12',
        'Trapper': '#9B59B6',
        'Pressure_Sensitive': '#1ABC9C',
        'Copycat': '#E67E22',
        'Kelly_like': '#34495E',
        'AI_Belajar': '#C0392B'
    }
    warna_bar = [warna_profil.get(p, '#95A5A6') for p in profil_kunci]

    peluang_dasar = 100 / JUMLAH_PEMAIN

    axes[0].bar(range(len(profil_kunci)), win_rate_per_entry, color=warna_bar,
                edgecolor='black', linewidth=1.2)
    axes[0].set_title(f'Win Rate per Profil ({JUMLAH_PEMAIN} Pemain)',
                      fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Win Rate (%)', fontsize=11)
    axes[0].set_xticks(range(len(profil_kunci)))
    axes[0].set_xticklabels(profil_kunci, rotation=45, ha='right')
    axes[0].set_ylim(0, max(win_rate_per_entry + [peluang_dasar]) + 10)
    axes[0].axhline(peluang_dasar, color='black', linestyle='--', linewidth=2,
                     label=f'Baseline ({peluang_dasar:.1f}%)')
    axes[0].legend(fontsize=10)
    for i, v in enumerate(win_rate_per_entry):
        axes[0].text(i, v + 1, f"{v:.1f}%", ha='center', fontweight='bold', fontsize=9)

    axes[1].bar(range(len(profil_kunci)), rata_ronde, color=warna_bar,
                edgecolor='black', linewidth=1.2)
    axes[1].set_title('Rata-rata Ronde Bertahan', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Ronde', fontsize=11)
    axes[1].set_xticks(range(len(profil_kunci)))
    axes[1].set_xticklabels(profil_kunci, rotation=45, ha='right')
    for i, v in enumerate(rata_ronde):
        axes[1].text(i, v + 0.3, f"{v:.1f}", ha='center', fontweight='bold', fontsize=9)

    bar_width = 0.7
    axes[2].bar(range(len(profil_kunci)), fold_rate, width=bar_width,
                color='#95A5A6', label='Fold', edgecolor='black', linewidth=0.5)
    axes[2].bar(range(len(profil_kunci)), call_rate, width=bar_width,
                bottom=fold_rate, color='#3498DB', label='Call',
                edgecolor='black', linewidth=0.5)
    axes[2].bar(range(len(profil_kunci)), raise_rate, width=bar_width,
                bottom=np.array(fold_rate) + np.array(call_rate),
                color='#E74C3C', label='Raise', edgecolor='black', linewidth=0.5)
    axes[2].set_title('Distribusi Aksi (Fold/Call/Raise)', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Persentase (%)', fontsize=11)
    axes[2].set_xticks(range(len(profil_kunci)))
    axes[2].set_xticklabels(profil_kunci, rotation=45, ha='right')
    axes[2].legend(loc='upper right', fontsize=10)
    axes[2].set_ylim(0, 105)

    plt.suptitle(
        f'Simulasi Turnamen Kartu "Merah-Biru" dengan Aturan "Bom Joker"\n'
        f'{JUMLAH_PEMAIN} Pemain, {total_turnamen:,} Turnamen, 9 Profil Bermain',
        fontsize=14, fontweight='bold', y=0.98
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_UTAMA, dpi=150, bbox_inches='tight')
    print(f"✓ Grafik disimpan ke: {PNG_PLOT_UTAMA}")
    if tampilkan:
        plt.show()
    plt.close(fig)


def tampilkan_plot_bluffing(statistik, tampilkan=True):
    """
    Grafik khusus pengaruh bluffing:
    1. Win-rate hasil bluff vs win-rate turnamen umum (perbandingan langsung).
    2. Frekuensi bluff (dari total raise) per profil.
    3. Rata-rata besar raise: jujur vs bluff.
    """
    metrik = hitung_metrik_bluffing(statistik)
    profil_kunci = list(PILIHAN_PROFIL)

    persen_bluff = [metrik[p]['persentase_bluff_dari_raise'] for p in profil_kunci]
    avg_raise_asli = [metrik[p]['avg_raise_asli'] for p in profil_kunci]
    avg_raise_bluff = [metrik[p]['avg_raise_bluff'] for p in profil_kunci]

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    plt.style.use('seaborn-v0_8-darkgrid')

    x = np.arange(len(profil_kunci))
    lebar = 0.35

    nilai = [metrik[p]['nilai_bluff'] or 0 for p in profil_kunci]
    margin = [metrik[p]['margin_bluff'] or 0 for p in profil_kunci]
    axes[0].bar(x, nilai, yerr=margin, capsize=4, edgecolor='black',
                color=['#28B463' if v > 0 else '#C0392B' for v in nilai])
    axes[0].axhline(0, color='black', linewidth=1)
    axes[0].set_title('Nilai Bluff dibanding Fold (selang 95%)', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Koin per ronde')
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(profil_kunci, rotation=45, ha='right')

    axes[1].bar(x, persen_bluff, color='#9B59B6', edgecolor='black')
    axes[1].set_title('Persentase Raise yang Merupakan Bluff', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('% dari Total Raise')
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(profil_kunci, rotation=45, ha='right')
    for i, v in enumerate(persen_bluff):
        axes[1].text(i, v + 0.5, f"{v:.1f}%", ha='center', fontsize=8, fontweight='bold')

    axes[2].bar(x - lebar/2, avg_raise_asli, width=lebar, label='Raise Jujur',
                color='#28B463', edgecolor='black')
    axes[2].bar(x + lebar/2, avg_raise_bluff, width=lebar, label='Raise Bluff',
                color='#E74C3C', edgecolor='black')
    axes[2].set_title('Rata-rata Besar Raise: Jujur vs Bluff', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Koin')
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(profil_kunci, rotation=45, ha='right')
    axes[2].legend(fontsize=9)

    plt.suptitle('Analisis Pengaruh Bluffing terhadap Hasil Kemenangan',
                 fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_BLUFFING, dpi=150, bbox_inches='tight')
    print(f"✓ Grafik pengaruh bluffing disimpan ke: {PNG_PLOT_BLUFFING}")
    if tampilkan:
        plt.show()
    plt.close(fig)


def tampilkan_plot_insight_tambahan(statistik, tampilkan=True):
    """
    Grafik insight tambahan di luar bluffing:
    1. Frekuensi kemunculan 'Bom Joker' (kalah mutlak) vs 'Double Joker' (menang mutlak).
    2. Rata-rata besar raise keseluruhan (gabungan jujur+bluff) per profil,
       untuk melihat gaya agresi taruhan tiap profil.
    3. Scatter: frekuensi bluff (%) vs win-rate turnamen, untuk melihat apakah
       profil yang lebih sering bluffing benar-benar menang lebih banyak.
    """
    metrik = hitung_metrik_bluffing(statistik)
    profil_kunci = list(PILIHAN_PROFIL)

    warna_profil = {
        'Batu': '#2E86C1', 'Calling_Station': '#28B463', 'Maniak': '#E74C3C',
        'Penakut_Bom': '#F39C12', 'Trapper': '#9B59B6', 'Pressure_Sensitive': '#1ABC9C',
        'Copycat': '#E67E22', 'Kelly_like': '#34495E', 'AI_Belajar': '#C0392B'
    }
    warna_bar = [warna_profil.get(p, '#95A5A6') for p in profil_kunci]

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    plt.style.use('seaborn-v0_8-darkgrid')

    label_bom = ['Bom Joker\n(Kalah Mutlak)', 'Double Joker\n(Menang Mutlak)']
    nilai_bom = [statistik['bom_negatif_total'], statistik['bom_positif_total']]
    axes[0].bar(label_bom, nilai_bom, color=['#C0392B', '#F1C40F'], edgecolor='black')
    axes[0].set_title('Frekuensi Kejadian Kombinasi Joker', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Jumlah Kejadian')
    for i, v in enumerate(nilai_bom):
        axes[0].text(i, v + max(nilai_bom) * 0.01, f"{v:,}", ha='center', fontweight='bold')

    avg_raise_gabungan = []
    for p in profil_kunci:
        total_sum = statistik['raise_asli_sum'][p] + statistik['raise_bluff_sum'][p]
        total_count = statistik['raise_asli_count'][p] + statistik['raise_bluff_count'][p]
        avg_raise_gabungan.append(total_sum / total_count if total_count > 0 else 0)

    axes[1].bar(range(len(profil_kunci)), avg_raise_gabungan, color=warna_bar, edgecolor='black')
    axes[1].set_title('Rata-rata Besar Raise Keseluruhan per Profil', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Koin')
    axes[1].set_xticks(range(len(profil_kunci)))
    axes[1].set_xticklabels(profil_kunci, rotation=45, ha='right')
    for i, v in enumerate(avg_raise_gabungan):
        axes[1].text(i, v + 0.5, f"{v:.1f}", ha='center', fontsize=8, fontweight='bold')

    freq_bluff_pct = []
    win_rate_list = []
    for p in profil_kunci:
        muncul = statistik['jumlah_kemunculan'][p]
        attempt = statistik['bluff_attempt'][p]
        freq = (attempt / muncul * 100) if muncul > 0 else 0
        freq_bluff_pct.append(freq)
        win_rate_list.append(metrik[p]['win_rate_turnamen'])

    for i, p in enumerate(profil_kunci):
        axes[2].scatter(freq_bluff_pct[i], win_rate_list[i], s=140,
                         color=warna_bar[i], edgecolor='black', label=p, zorder=3)
        axes[2].annotate(p, (freq_bluff_pct[i], win_rate_list[i]),
                          textcoords="offset points", xytext=(6, 4), fontsize=8)

    if len(profil_kunci) > 1:
        koef = np.corrcoef(freq_bluff_pct, win_rate_list)[0, 1]
    else:
        koef = 0.0

    axes[2].set_title(f'Frekuensi Bluff vs Win-Rate Turnamen\n(korelasi r = {koef:.2f})',
                      fontsize=12, fontweight='bold')
    axes[2].set_xlabel('Frekuensi Bluff (% dari kemunculan)')
    axes[2].set_ylabel('Win-Rate Turnamen (%)')

    plt.suptitle('Insight Tambahan: Bom Joker, Gaya Agresi Raise, & Korelasi Bluffing',
                 fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_INSIGHT, dpi=150, bbox_inches='tight')
    print(f"✓ Grafik insight tambahan disimpan ke: {PNG_PLOT_INSIGHT}")
    if tampilkan:
        plt.show()
    plt.close(fig)

    return koef


def tampilkan_plot_training(statistik, tampilkan=True):
    """Win rate AI per batch dan peluruhan eksplorasi."""
    nomor, rate, eksplorasi = zip(*statistik['riwayat_training'])
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].plot(nomor, rate, marker='o', markersize=3)
    axes[0].axhline(100 / JUMLAH_PEMAIN, color='black', linestyle='--',
                    label='Peluang acak per kursi')
    axes[0].set(title='Win Rate AI per Batch Training', ylabel='Win rate (%)')
    axes[0].legend()
    axes[1].plot(nomor, eksplorasi, color='#E67E22')
    axes[1].set(title='Peluruhan Eksplorasi', ylabel='exploration_rate', ylim=(0, None))
    for ax in axes:
        ax.set_xlabel('Turnamen (pada sesi ini)')
        ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(PNG_PLOT_TRAINING, dpi=150)
    print(f"✓ Kurva training disimpan ke: {PNG_PLOT_TRAINING}")
    if tampilkan:
        plt.show()
    plt.close(fig)
