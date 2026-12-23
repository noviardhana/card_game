"""Perintah `analisis`: analisis Q-table."""
import csv
import random
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
from . import grafik_laporan
from .konfigurasi import *
from .latihan import mode_uji
from .penyimpanan import muat_model
from .ronde import mainkan_ronde

# Urutan peluang menang dari lemah -> kuat.
URUTAN_KATEGORI_KARTU = ['SangatLemah', 'Lemah', 'Sedang', 'Kuat', 'SangatKuat']
# Warna dan gaya yang sama untuk semua grafik.
WARNA_AKSI = {'fold': '#A8B0B8', 'call': '#2C6FBB', 'raise': '#C0392B'}
plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.titleweight': 'bold', 'font.size': 10})
# Semua file hasil (PNG & CSV) dari skrip analisis ini disimpan ke dalam
# sub-folder 'analisis/' di DALAM folder 'hasil/' — folder yang sama yang
# dipakai skrip simulasi untuk menyimpan laporan & grafiknya. Dengan begitu
# seluruh output (simulasi maupun analisis lanjutan) tetap terkumpul dalam
# satu folder 'hasil/', bukan berserakan di beberapa folder berbeda.
FOLDER_OUTPUT_DEFAULT = str(Path('hasil') / 'analisis')


class AnalisatorHasil:
    """Utility class untuk analisis hasil simulasi."""

    def __init__(self, model_path=MODEL_AI_PATH, folder_output=FOLDER_OUTPUT_DEFAULT):
        """
        Load model AI dari file.

        Parameters
        ----------
        model_path : str
            Path ke file model AI (.pkl) yang akan dianalisis.
        folder_output : str
            Nama folder tempat semua PNG & CSV hasil analisis disimpan.
            Default: 'hasil/analisis' (folder dibuat otomatis jika belum ada,
            termasuk folder induk 'hasil/' jika belum ada).
        """
        self.model_path = path_model(model_path)
        self.agen = None

        self.folder_output = Path(folder_output)
        self.folder_output.mkdir(parents=True, exist_ok=True)
        print(f"✓ Folder output disiapkan: {self.folder_output.resolve()}")

        self.load_model()

    def _p(self, nama_file):
        """Helper: gabungkan nama file dengan folder output yang sudah ditentukan."""
        return str(self.folder_output / nama_file)

    def load_model(self):
        """Load AI model dari pickle file."""
        if not Path(self.model_path).exists():
            print(f"⚠ Model file not found: {self.model_path}")
            return False

        try:
            agen = muat_model(self.model_path)
            if agen is None:
                return False
            if not hasattr(agen, 'q_table') or not agen.q_table:
                print("✗ Analisis ini hanya untuk model berbasis Q-table.")
                return False
            self.agen = agen
            print(f"✓ Model loaded: {self.model_path}")
            return True
        except Exception as e:
            print(f"✗ Error loading model: {e}")
            return False

    # State: "Peluang_Koin_PotOdds_Lawan", mis. "Kuat_Cukup_Murah_L23".
    @staticmethod
    def _pecah_state(state):
        kategori, koin = state.split('_')[:2]
        return kategori, koin

    def _tabel_ringkas(self):
        """
        Q-table diringkas ke fold/call/raise (raise = ukuran terbaik).
        Aksi yang belum pernah dicoba tidak ikut dihitung.
        """
        hasil = {}
        for state, q in self.agen.q_table.items():
            n = self.agen.keputusan_per_state[state]
            r = [q[a] for a in ('raise_kecil', 'raise_pot', 'all_in') if n[a]]
            if n['fold'] and n['call'] and r:
                hasil[state] = {'fold': q['fold'], 'call': q['call'], 'raise': max(r)}
        return hasil

    def print_q_table(self, sort_by='state', verbose=True):
        """
        Print Q-table dalam format terstruktur.

        Parameters
        ----------
        sort_by : str
            'state' (default) atau 'max_q' (sorted by highest Q-value)
        verbose : bool
            Jika True, tampilkan juga Q-value range
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return

        print(f"\n{'='*80}")
        print(f"Q-TABLE ANALYSIS ({len(self.agen.q_table)} states)")
        print(f"{'='*80}\n")

        states_data = []
        for state, q_values in self._tabel_ringkas().items():
            best_action = max(q_values, key=q_values.get)
            max_q = max(q_values.values())
            min_q = min(q_values.values())
            states_data.append((state, best_action, max_q, min_q, q_values))

        if sort_by == 'max_q':
            states_data.sort(key=lambda x: x[2], reverse=True)
        else:
            states_data.sort(key=lambda x: x[0])

        for state, best_action, max_q, min_q, q_vals in states_data:
            q_rounded = {k: round(v, 3) for k, v in q_vals.items()}
            print(f"[{state:25}] → {best_action.upper():5} | Q: {q_rounded}")

            if verbose:
                print(f"  {'Q-Range':25}   {min_q:+7.3f} to {max_q:+7.3f} | Spread: {max_q-min_q:7.3f}")

        print(f"\n{'='*80}\n")

    def print_agent_stats(self):
        """Print statistik pembelajaran agen."""
        if self.agen is None:
            print("⚠ No model loaded")
            return

        stats = self.agen.dapatkan_statistik()

        print(f"\n{'='*80}")
        print(f"AGENT STATISTICS")
        print(f"{'='*80}\n")

        print(f"Total Decisions        : {stats['total_keputusan']:,}")
        print(f"Total Cumulative Reward: {stats['total_reward']:+.2f}")
        print(f"Average Reward/Decision: {stats['avg_reward']:+.4f}")
        print(f"Current Exploration Rate: {stats['exploration_rate']:.4f}")
        print(f"Unique States Learned : {stats['num_states']}")

        print(f"\n--- Average Reward per Action ---")
        for aksi, avg_reward in stats['avg_reward_per_aksi'].items():
            print(f"  {aksi.upper():5} : {avg_reward:+7.3f}")

        print(f"\n{'='*80}\n")

    def plot_q_value_heatmap(self):
        """Visualisasi Q-values sebagai heatmap per state & action."""
        if self.agen is None:
            print("⚠ No model loaded")
            return

        tabel = self._tabel_ringkas()
        kunjungan = {s: sum(n.values()) for s, n in self.agen.keputusan_per_state.items()}
        harga, lawan = ['Murah', 'Wajar', 'Mahal'], ['L1', 'L23', 'L4']
        kolom = [(h, l) for h in harga for l in lawan]
        aksi = list(WARNA_AKSI)
        cmap = ListedColormap(['#E3E6E9', '#A9C8EC', '#F2AFA8'])
        cmap.set_bad('white')

        fig, axes = plt.subplots(3, 1, figsize=(11, 9.5), sharex=True)
        for ax, koin in zip(axes, ['Banyak', 'Cukup', 'Sedikit']):
            grid = np.full((len(URUTAN_KATEGORI_KARTU), len(kolom)), np.nan)
            for i, kartu in enumerate(URUTAN_KATEGORI_KARTU):
                for j, (h, l) in enumerate(kolom):
                    state = f'{kartu}_{koin}_{h}_{l}'
                    if state not in tabel:
                        ax.text(j, i, '–', ha='center', va='center', color='#888888')
                        continue
                    terbaik = max(tabel[state], key=tabel[state].get)
                    grid[i, j] = aksi.index(terbaik)
                    tanda = '*' if kunjungan.get(state, 0) < 30 else ''
                    ax.text(j, i, f'{terbaik} {tabel[state][terbaik]:.0f}{tanda}',
                            ha='center', va='center', fontsize=8.5)
            ax.imshow(np.ma.masked_invalid(grid), cmap=cmap, vmin=0, vmax=2, aspect='auto')
            ax.set_title(f'Koin {koin}')
            ax.set_yticks(range(len(URUTAN_KATEGORI_KARTU)))
            ax.set_yticklabels(URUTAN_KATEGORI_KARTU)
            for batas in (2.5, 5.5):
                ax.axvline(batas, color='black', linewidth=1)
        axes[-1].set_xticks(range(len(kolom)))
        axes[-1].set_xticklabels([f'{h}\n{l}' for h, l in kolom])
        fig.suptitle('Aksi Terbaik dan Nilai Q per State', fontsize=13, fontweight='bold')
        fig.text(0.5, 0.005, '– = data belum lengkap   * = kurang dari 30 kunjungan',
                 ha='center', fontsize=9)
        plt.tight_layout(rect=[0, 0.02, 1, 0.98])
        plt.savefig(self._p('q_value_heatmap.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Heatmap saved to: {self._p('q_value_heatmap.png')}")
        plt.close(fig)

    def plot_q_value_distribution(self):
        """Visualisasi distribusi Q-values (histogram)."""
        if self.agen is None:
            print("⚠ No model loaded")
            return

        tabel = self._tabel_ringkas().values()
        nilai = {a: [q[a] for q in tabel] for a in ('call', 'raise')}
        batas = np.histogram_bin_edges(nilai['call'] + nilai['raise'], bins=24)
        fig, axes = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True, sharey=True)
        for ax, (aksi, q) in zip(axes, nilai.items()):
            ax.hist(q, bins=batas, color=WARNA_AKSI[aksi], edgecolor='white')
            ax.axvline(0, color='black', linewidth=0.8)
            ax.axvline(np.mean(q), color='black', linestyle='--', label=f'rata-rata {np.mean(q):.1f}')
            ax.set(title=aksi.upper(), ylabel='jumlah state')
            ax.legend(frameon=False)
        axes[-1].set_xlabel('Nilai Q (koin), fold = 0')
        plt.tight_layout()
        plt.savefig(self._p('q_distribution.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Distribution plot saved to: {self._p('q_distribution.png')}")
        plt.close(fig)

    def compare_profile_strategies(self, ronde=20000):
        """Mensimulasikan ronde nyata: aksi dan hasil AI vs pemain berbasis aturan."""
        if self.agen is None:
            print("⚠ No model loaded")
            return

        profil_semua = list(PILIHAN_PROFIL)
        hitung = {p: {'fold': 0, 'call': 0, 'raise': 0, 'laba': 0, 'n': 0} for p in profil_semua}
        acak = random.getstate()
        random.seed(0)
        with mode_uji(self.agen):
            for _ in range(ronde):
                meja = random.sample(profil_semua, JUMLAH_PEMAIN)
                self.agen.mulai_meja()
                r = mainkan_ronde(meja, [KOIN_AWAL] * JUMLAH_PEMAIN, [True] * JUMLAH_PEMAIN,
                                  random.sample(DECK_DASAR, JUMLAH_PEMAIN),
                                  random.sample(DECK_DASAR, JUMLAH_PEMAIN),
                                  self.agen, 10, 'neutral',
                                  pertama_sebelumnya=random.randrange(JUMLAH_PEMAIN))
                for i, p in enumerate(meja):
                    hitung[p]['n'] += 1
                    hitung[p]['laba'] += r['laba'][i]
                    for a in r['aksi'][i]:
                        hitung[p][a] += 1
        random.setstate(acak)

        print(f"\nPERBANDINGAN STRATEGI ({ronde:,} ronde, 100 koin)\n")
        print(f"{'Profil':<20}{'Fold %':>8}{'Call %':>8}{'Raise %':>9}{'Koin/ronde':>12}")
        baris = []
        for p, h in sorted(hitung.items(), key=lambda x: -x[1]['laba'] / max(1, x[1]['n'])):
            total = max(1, h['fold'] + h['call'] + h['raise'])
            data = [p] + [round(100 * h[a] / total, 1) for a in ('fold', 'call', 'raise')]
            data.append(round(h['laba'] / max(1, h['n']), 2))
            baris.append(data)
            print(f"{data[0]:<20}{data[1]:>8}{data[2]:>8}{data[3]:>9}{data[4]:>+12}")
        with open(self._p('perbandingan_strategi.csv'), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['profil', 'fold_%', 'call_%', 'raise_%', 'koin_per_ronde'])
            w.writerows(baris)

        # Grafik koin per ronde tiap profil.
        nama = [b[0] for b in baris]
        nilai = [b[4] for b in baris]
        fig, ax = plt.subplots(figsize=(8, 4.5))
        batang = ax.barh(nama, nilai,
                         color=['#C0392B' if n == 'AI_Belajar' else '#A8B0B8' for n in nama])
        ax.bar_label(batang, labels=[f'{v:+.1f}' for v in nilai], padding=4)
        ax.invert_yaxis()
        ax.axvline(0, color='black', linewidth=0.8)
        ax.margins(x=0.15)
        ax.set(title=f'Koin per Ronde ({ronde:,} ronde)', xlabel='koin/ronde')
        plt.tight_layout()
        plt.savefig(self._p('koin_per_ronde.png'), dpi=150)
        print(f"✓ Grafik disimpan ke: {self._p('koin_per_ronde.png')}")
        plt.close(fig)

    def analyze_price_and_opponents(self):
        """Porsi state yang aksi terbaiknya raise, menurut harga, lawan, dan gaya lawan."""
        if self.agen is None:
            print("⚠ No model loaded")
            return
        dimensi = {'Harga': (2, ['Murah', 'Wajar', 'Mahal']),
                   'Jumlah lawan': (3, ['L1', 'L23', 'L4'])}
        if any(len(s.split('_')) > 4 for s in self.agen.q_table):
            dimensi['Gaya lawan'] = (4, ['Asing', 'Pasif', 'Normal', 'Agresif'])
        fig, axes = plt.subplots(1, len(dimensi), figsize=(5 * len(dimensi), 4), squeeze=False)
        for ax, (judul, (indeks, label)) in zip(axes[0], dimensi.items()):
            porsi = []
            for nilai in label:
                terbaik = [max(q, key=q.get) for s, q in self._tabel_ringkas().items()
                           if s.split('_')[indeks] == nilai]
                porsi.append(100 * terbaik.count('raise') / len(terbaik) if terbaik else 0)
                print(f"  {judul:<14}{nilai:<9} raise terbaik di {porsi[-1]:5.1f}% "
                      f"dari {len(terbaik)} state")
            ax.bar(label, porsi)
            ax.bar_label(ax.containers[0], fmt='%.1f%%', padding=3)
            ax.set(title=judul, ylim=(0, 50 if max(porsi) < 45 else 110),
                   ylabel='State dengan raise terbaik (%)')
        plt.tight_layout()
        plt.savefig(self._p('harga_dan_lawan.png'), dpi=150)
        plt.close(fig)

    def export_q_table_csv(self, filename='q_table_export.csv'):
        """Export Q-table ke CSV untuk analisis di Excel/pandas."""
        if self.agen is None:
            print("⚠ No model loaded")
            return

        import csv

        filepath = self._p(filename)
        with open(filepath, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['State', 'Fold_Q', 'Call_Q', 'Raise_Q', 'Best_Action', 'Max_Q'])

            for state, q_values in sorted(self._tabel_ringkas().items()):
                best_action = max(q_values, key=q_values.get)
                max_q = max(q_values.values())
                writer.writerow([
                    state,
                    round(q_values['fold'], 4),
                    round(q_values['call'], 4),
                    round(q_values['raise'], 4),
                    best_action,
                    round(max_q, 4)
                ])

        print(f"✓ Q-table exported to: {filepath}")

    # =====================================================================
    # INSIGHT #1: Agresivitas AI berdasarkan kekuatan kartu
    # =====================================================================
    def analyze_card_strength_vs_aggression(self, simpan_csv=True):
        """
        Menganalisis apakah AI benar-benar belajar prinsip dasar poker:
        "kartu lemah -> fold, kartu kuat -> agresif (call/raise)".

        Untuk setiap kategori kartu (SangatLemah, Lemah, Sedang,
        Angka_10_Beresiko, Joker), dihitung 'indeks agresivitas' =
        rata-rata Q(raise) - rata-rata Q(fold) digabung dari kedua status
        bankroll. Semakin positif -> AI makin condong raise ketimbang fold
        pada kategori kartu tersebut.
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return None

        data_per_kategori = {}
        for state, q_values in self._tabel_ringkas().items():
            kategori, status = self._pecah_state(state)
            data_per_kategori.setdefault(kategori, {'fold': [], 'call': [], 'raise': []})
            for aksi in ('fold', 'call', 'raise'):
                data_per_kategori[kategori][aksi].append(q_values[aksi])

        kategori_hadir = [k for k in URUTAN_KATEGORI_KARTU if k in data_per_kategori]
        kategori_hadir += [k for k in data_per_kategori if k not in kategori_hadir]

        hasil = {}
        print(f"\n{'='*80}")
        print("INSIGHT: AGRESIVITAS AI BERDASARKAN KEKUATAN KARTU")
        print(f"{'='*80}\n")
        header = f"{'Kategori Kartu':<20}{'Avg Q(fold)':>13}{'Avg Q(call)':>13}{'Avg Q(raise)':>14}{'Indeks Agresi':>16}"
        print(header)
        print('-' * len(header))

        for kategori in kategori_hadir:
            d = data_per_kategori[kategori]
            avg_fold = np.mean(d['fold'])
            avg_call = np.mean(d['call'])
            avg_raise = np.mean(d['raise'])
            indeks_agresi = avg_raise - avg_fold
            hasil[kategori] = {
                'avg_fold': avg_fold, 'avg_call': avg_call,
                'avg_raise': avg_raise, 'indeks_agresi': indeks_agresi
            }
            print(f"{kategori:<20}{avg_fold:>13.3f}{avg_call:>13.3f}{avg_raise:>14.3f}{indeks_agresi:>16.3f}")

        # Cek apakah tren monoton naik (kartu makin kuat -> makin agresif)
        nilai_indeks = [hasil[k]['indeks_agresi'] for k in kategori_hadir]
        tren_monoton = all(nilai_indeks[i] <= nilai_indeks[i+1] + 1e-9
                            for i in range(len(nilai_indeks)-1))

        print(f"\nApakah tren agresi naik monoton sesuai kekuatan kartu? "
              f"{'YA ✓ (sesuai intuisi poker)' if tren_monoton else 'TIDAK ✗ (ada anomali)'}")
        print(f"{'='*80}\n")

        # Plot
        fig, ax = plt.subplots(figsize=(9, 4.5))
        warna = [WARNA_AKSI['fold'] if v < 0 else WARNA_AKSI['raise'] for v in nilai_indeks]
        batang = ax.bar(kategori_hadir, nilai_indeks, color=warna)
        ax.bar_label(batang, fmt='%+.1f', padding=3)
        ax.axhline(0, color='black', linewidth=0.8)
        ax.margins(y=0.12)
        ax.set(title='Indeks Agresivitas per Kekuatan Kartu', ylabel='Q raise − Q fold (koin)')
        plt.tight_layout()
        plt.savefig(self._p('analisis_agresivitas_kartu.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('analisis_agresivitas_kartu.png')}")
        plt.close(fig)

        if simpan_csv:
            import csv
            path_csv = self._p('analisis_agresivitas_kartu.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['kategori_kartu', 'avg_q_fold', 'avg_q_call', 'avg_q_raise', 'indeks_agresivitas'])
                for k in kategori_hadir:
                    v = hasil[k]
                    writer.writerow([k, round(v['avg_fold'], 4), round(v['avg_call'], 4),
                                      round(v['avg_raise'], 4), round(v['indeks_agresi'], 4)])
            print(f"✓ CSV disimpan ke: {path_csv}")

        return hasil

    # =====================================================================
    # INSIGHT #2: Efek tekanan bankroll (Banyak vs Sedikit)
    # =====================================================================
    def analyze_bankroll_effect(self, simpan_csv=True):
        """
        Membandingkan gaya main AI pada kartu yang SAMA, tapi kondisi
        bankroll berbeda ('Banyak' > 30 koin vs 'Sedikit' <= 30 koin).

        Insight yang dicari: apakah AI menjadi lebih KONSERVATIF (disiplin,
        menghindari risiko) atau justru lebih NEKAT/GAMBLING (mengejar
        comeback) ketika koinnya menipis?
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return None

        per_kategori_status = {}
        for state, q_values in self._tabel_ringkas().items():
            kategori, status = self._pecah_state(state)
            per_kategori_status.setdefault(kategori, {}).setdefault(status, []).append(q_values)

        # rata-ratakan harga Murah & Mahal
        for per_status in per_kategori_status.values():
            for status, daftar in per_status.items():
                per_status[status] = {a: np.mean([q[a] for q in daftar])
                                      for a in ('fold', 'call', 'raise')}

        kategori_hadir = [k for k in URUTAN_KATEGORI_KARTU
                          if k in per_kategori_status and
                          'Banyak' in per_kategori_status[k] and 'Sedikit' in per_kategori_status[k]]

        if not kategori_hadir:
            print("⚠ Data belum cukup lengkap (butuh kedua status 'Banyak' & 'Sedikit' "
                  "untuk kategori kartu yang sama) untuk analisis ini.")
            return None

        print(f"\n{'='*80}")
        print("INSIGHT: EFEK TEKANAN BANKROLL (KOIN 'AMAN' vs 'SEKARAT')")
        print(f"{'='*80}\n")
        header = f"{'Kategori Kartu':<20}{'Agresi(Banyak)':>14}{'Agresi(Sedikit)':>17}{'Delta':>10}{'Interpretasi':>28}"
        print(header)
        print('-' * len(header))

        hasil = {}
        delta_list = []
        for kategori in kategori_hadir:
            q_aman = per_kategori_status[kategori]['Banyak']
            q_sekarat = per_kategori_status[kategori]['Sedikit']

            agresi_aman = q_aman['raise'] - q_aman['fold']
            agresi_sekarat = q_sekarat['raise'] - q_sekarat['fold']
            delta = agresi_sekarat - agresi_aman
            delta_list.append(delta)

            if delta > 0.15:
                interpretasi = "Lebih NEKAT saat sekarat"
            elif delta < -0.15:
                interpretasi = "Lebih KONSERVATIF saat sekarat"
            else:
                interpretasi = "Relatif konsisten"

            hasil[kategori] = {
                'agresi_aman': agresi_aman, 'agresi_sekarat': agresi_sekarat,
                'delta': delta, 'interpretasi': interpretasi
            }
            print(f"{kategori:<20}{agresi_aman:>14.3f}{agresi_sekarat:>17.3f}{delta:>10.3f}{interpretasi:>28}")

        delta_rata = np.mean(delta_list)
        print(f"\nRata-rata delta (Sedikit - Banyak) di semua kategori: {delta_rata:+.3f}")
        if delta_rata > 0.1:
            print("-> Secara umum, AI menunjukkan pola 'gambler's desperation':")
            print("   makin sedikit koin, makin nekat mengejar comeback dengan raise.")
        elif delta_rata < -0.1:
            print("-> Secara umum, AI menunjukkan pola 'disiplin bertahan hidup':")
            print("   makin sedikit koin, makin berhati-hati agar tidak bangkrut.")
        else:
            print("-> AI relatif konsisten, kondisi bankroll tidak banyak mengubah gaya mainnya.")
        print(f"{'='*80}\n")

        # Plot grouped bar
        fig, ax = plt.subplots(figsize=(9, 4.5))
        x = np.arange(len(kategori_hadir))
        for geser, kunci, label, w in ((-0.2, 'agresi_aman', 'Koin Banyak', WARNA_AKSI['call']),
                                       (0.2, 'agresi_sekarat', 'Koin Sedikit', WARNA_AKSI['raise'])):
            batang = ax.bar(x + geser, [hasil[k][kunci] for k in kategori_hadir], 0.4,
                            label=label, color=w)
            ax.bar_label(batang, fmt='%+.0f', padding=3, fontsize=9)
        ax.axhline(0, color='black', linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(kategori_hadir)
        ax.margins(y=0.12)
        ax.set(title='Indeks Agresivitas menurut Sisa Koin', ylabel='Q raise − Q fold (koin)')
        ax.legend(frameon=False)
        plt.tight_layout()
        plt.savefig(self._p('analisis_efek_bankroll.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('analisis_efek_bankroll.png')}")
        plt.close(fig)

        if simpan_csv:
            import csv
            path_csv = self._p('analisis_efek_bankroll.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['kategori_kartu', 'agresi_aman', 'agresi_sekarat', 'delta', 'interpretasi'])
                for k in kategori_hadir:
                    v = hasil[k]
                    writer.writerow([k, round(v['agresi_aman'], 4), round(v['agresi_sekarat'], 4),
                                      round(v['delta'], 4), v['interpretasi']])
            print(f"✓ CSV disimpan ke: {path_csv}")

        return hasil

    # =====================================================================
    # INSIGHT #3: Tingkat keyakinan keputusan (decision margin)
    # =====================================================================
    def plot_decision_margin(self, top_n=10, simpan_csv=True):
        """
        Mengukur seberapa 'yakin' AI pada tiap state: margin = Q(aksi terbaik)
        - Q(aksi kedua terbaik). Margin besar -> keputusan jelas/tegas.
        Margin kecil (mendekati 0) -> keputusan ambigu, hampir seri antar aksi.
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return None

        data = []
        for state, q_values in self._tabel_ringkas().items():
            terurut = sorted(q_values.values(), reverse=True)
            margin = terurut[0] - terurut[1]
            best_action = max(q_values, key=q_values.get)
            data.append((state, best_action, margin))

        data.sort(key=lambda x: x[2])  # ascending: paling ambigu duluan

        print(f"\n{'='*80}")
        print("INSIGHT: TINGKAT KEYAKINAN KEPUTUSAN (DECISION MARGIN)")
        print(f"{'='*80}\n")
        print(f"State PALING AMBIGU (margin Q kecil, keputusan belum 'yakin'):")
        for state, aksi, margin in data[:top_n]:
            print(f"  {state:25} → {aksi.upper():5} (margin={margin:.3f})")

        print(f"\nState PALING TEGAS/YAKIN (margin Q besar):")
        for state, aksi, margin in data[-top_n:][::-1]:
            print(f"  {state:25} → {aksi.upper():5} (margin={margin:.3f})")
        print(f"\n{'='*80}\n")

        # Hanya state di kedua ujung agar label terbaca; data lengkap ada di CSV.
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        for ax, judul, pilih in ((axes[0], 'Paling Ambigu', data[:top_n]),
                                 (axes[1], 'Paling Tegas', data[-top_n:][::-1])):
            batang = ax.barh([d[0] for d in pilih], [d[2] for d in pilih],
                             color=[WARNA_AKSI[d[1]] for d in pilih])
            ax.bar_label(batang, labels=[f'{d[1]} {d[2]:.2f}' for d in pilih], padding=3, fontsize=8)
            ax.invert_yaxis()
            ax.margins(x=0.25)
            ax.set(title=judul, xlabel='margin Q (terbaik − kedua)')
        fig.suptitle('Keyakinan Keputusan AI', fontsize=13, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self._p('decision_margin.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('decision_margin.png')}")
        plt.close(fig)

        if simpan_csv:
            import csv
            path_csv = self._p('decision_margin.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['state', 'best_action', 'margin_q'])
                for state, aksi, margin in data:
                    writer.writerow([state, aksi, round(margin, 4)])
            print(f"✓ CSV disimpan ke: {path_csv}")

        return data

    # =====================================================================
    # INSIGHT #4: Keandalan sampel per-state (jumlah kunjungan)
    # =====================================================================
    def plot_state_visit_confidence(self, ambang_jarang=30, simpan_csv=True):
        """
        Menghitung berapa kali tiap state benar-benar 'dikunjungi' (dijadikan
        keputusan) sepanjang training. State dengan kunjungan sangat sedikit
        artinya Q-value-nya dibentuk dari sedikit sampel -> kurang bisa
        dipercaya sepenuhnya, meski terlihat 'meyakinkan' di angka.
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return None

        if not hasattr(self.agen, 'keputusan_per_state') or not self.agen.keputusan_per_state:
            print("⚠ Data 'keputusan_per_state' tidak tersedia pada model ini.")
            return None

        data = []
        for state, aksi_count in self.agen.keputusan_per_state.items():
            total_kunjungan = sum(aksi_count.values())
            data.append((state, total_kunjungan))

        data.sort(key=lambda x: x[1])

        print(f"\n{'='*80}")
        print("INSIGHT: KEANDALAN SAMPEL PER-STATE (JUMLAH KUNJUNGAN)")
        print(f"{'='*80}\n")

        state_jarang = [d for d in data if d[1] < ambang_jarang]
        print(f"State yang PALING JARANG dikunjungi (< {ambang_jarang} kali, Q-value kurang reliable):")
        if state_jarang:
            for state, n in state_jarang:
                print(f"  {state:25} → hanya {n} kali dikunjungi")
        else:
            print("  (tidak ada, semua state sudah cukup sering dikunjungi)")

        print(f"\nState yang PALING SERING dikunjungi (Q-value paling reliable):")
        for state, n in data[-5:][::-1]:
            print(f"  {state:25} → {n:,} kali dikunjungi")

        total_semua = sum(n for _, n in data)
        print(f"\nTotal keputusan tercatat di seluruh state: {total_semua:,}")
        print(f"{'='*80}\n")

        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        for ax, judul, pilih in ((axes[0], 'Paling Jarang', data[:10]),
                                 (axes[1], 'Paling Sering', data[-10:][::-1])):
            batang = ax.barh([d[0] for d in pilih], [d[1] for d in pilih],
                             color=['#C0392B' if d[1] < ambang_jarang else '#2C6FBB' for d in pilih])
            ax.bar_label(batang, labels=[f'{d[1]:,}' for d in pilih], padding=3, fontsize=8)
            ax.invert_yaxis()
            ax.margins(x=0.18)
            ax.set(title=judul, xlabel='jumlah kunjungan')
        fig.suptitle(f'Kunjungan per State (merah: kurang dari {ambang_jarang})',
                     fontsize=13, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self._p('state_visit_confidence.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('state_visit_confidence.png')}")
        plt.close(fig)

        if simpan_csv:
            import csv
            path_csv = self._p('state_visit_confidence.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['state', 'jumlah_kunjungan', 'kategori_keandalan'])
                for state, n in data:
                    kategori = 'JARANG (kurang reliable)' if n < ambang_jarang else 'CUKUP/SERING'
                    writer.writerow([state, n, kategori])
            print(f"✓ CSV disimpan ke: {path_csv}")

        return data

    # =====================================================================
    # INSIGHT #5: Kurva pembelajaran (learning curve)
    # =====================================================================
    def plot_learning_curve(self, window=200):
        """
        Memvisualisasikan rata-rata bergerak (rolling average) reward untuk
        tiap aksi, berurutan sesuai urutan kemunculannya selama training.
        Jika kurva 'fold' relatif datar mendekati 0, 'call'/'raise' cenderung
        naik seiring waktu -> itu bukti nyata agen belajar membuat keputusan
        yang makin menguntungkan.
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return

        if not hasattr(self.agen, 'reward_per_aksi'):
            print("⚠ Data 'reward_per_aksi' tidak tersedia pada model ini.")
            return

        fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
        warna = {'fold': '#9E9E9E', 'call': '#4CAF50', 'raise': '#F44336'}

        ada_data = False
        gaya = {'fold': '#9E9E9E', 'call': '#4CAF50', 'raise_kecil': '#FF9800',
                'raise_pot': '#F44336', 'all_in': '#7B1FA2'}
        for idx, aksi in enumerate(['fold', 'call', 'raise']):
            kunci = ('raise_kecil', 'raise_pot', 'all_in') if aksi == 'raise' else (aksi,)
            ax = axes[idx]
            jendela = []

            # Tiap aksi digambar sendiri agar urutannya tidak tercampur.
            for k in kunci:
                rewards = list(self.agen.reward_per_aksi.get(k, []))
                if len(rewards) < 2:
                    continue
                w = min(window, max(2, len(rewards) // 5))
                rolling = np.convolve(rewards, np.ones(w) / w, mode='valid')
                n = max(1, len(rewards) // 10)
                label = f"{k}: awal {np.mean(rewards[:n]):.1f}, akhir {np.mean(rewards[-n:]):.1f}"
                ax.plot(rolling, color=gaya[k], linewidth=1.2, label=label)
                jendela.append(w)

            if not jendela:
                ax.set_title(f'{aksi.upper()} (data tidak cukup)', fontweight='bold')
                continue

            ada_data = True
            ax.axhline(0, color='black', linewidth=1, linestyle='--', alpha=0.6)
            ax.set_title(f'Rolling Avg Reward: {aksi.upper()}\n(window={max(jendela)})', fontweight='bold')
            ax.set_xlabel('Urutan Kemunculan Aksi Ini')
            ax.set_ylabel('Reward Rata-rata Bergerak')
            ax.grid(True, alpha=0.3)
            ax.legend(fontsize=8, loc='upper left')

        if not ada_data:
            print("⚠ Belum cukup data reward untuk membuat learning curve.")
            plt.close(fig)
            return

        plt.suptitle('Reward per Aksi (Rata-rata Bergerak)',
                     fontsize=14, fontweight='bold')
        plt.tight_layout(rect=[0, 0, 1, 0.94])
        plt.savefig(self._p('learning_curve.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('learning_curve.png')}")
        plt.close(fig)

    # =====================================================================
    # INSIGHT #6: Ringkasan naratif otomatis
    # =====================================================================
    def generate_insight_summary(self):
        """
        Menggabungkan semua analisis di atas menjadi ringkasan naratif
        singkat yang mudah dibaca, seolah 'kesimpulan analis data'.
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return

        print(f"\n{'='*80}")
        print("RINGKASAN INSIGHT OTOMATIS")
        print(f"{'='*80}\n")

        # 1. Distribusi aksi terbaik di seluruh state
        aksi_terbaik_count = {'fold': 0, 'call': 0, 'raise': 0}
        for q_values in self._tabel_ringkas().values():
            aksi_terbaik_count[max(q_values, key=q_values.get)] += 1
        total_state = sum(aksi_terbaik_count.values())
        print("1) Distribusi aksi favorit AI di seluruh state yang dipelajari:")
        for aksi, n in aksi_terbaik_count.items():
            pct = (n / total_state * 100) if total_state > 0 else 0
            print(f"   - {aksi.upper():5} adalah aksi terbaik di {n}/{total_state} state ({pct:.1f}%)")

        # 2. State dengan Q tertinggi & terendah
        semua_max_q = [(s, max(q.values()), max(q, key=q.get)) for s, q in self._tabel_ringkas().items()]
        state_terbaik = max(semua_max_q, key=lambda x: x[1])
        state_terburuk = min(semua_max_q, key=lambda x: x[1])
        print(f"\n2) State paling menguntungkan bagi AI: '{state_terbaik[0]}' "
              f"dengan aksi {state_terbaik[2].upper()} (Q={state_terbaik[1]:.2f})")
        print(f"   State paling merugikan bagi AI  : '{state_terburuk[0]}' "
              f"dengan aksi terbaik {state_terburuk[2].upper()} (Q={state_terburuk[1]:.2f})")

        # 3. Agresivitas berdasar kartu (tanpa plot, hitung ulang ringkas)
        data_per_kategori = {}
        for state, q_values in self._tabel_ringkas().items():
            kategori, _ = self._pecah_state(state)
            data_per_kategori.setdefault(kategori, []).append(q_values['raise'] - q_values['fold'])
        if data_per_kategori:
            paling_agresif = max(data_per_kategori.items(), key=lambda x: np.mean(x[1]))
            paling_pasif = min(data_per_kategori.items(), key=lambda x: np.mean(x[1]))
            print(f"\n3) Kategori kartu paling membuat AI AGRESIF : {paling_agresif[0]} "
                  f"(indeks agresi rata-rata {np.mean(paling_agresif[1]):.2f})")
            print(f"   Kategori kartu paling membuat AI PASIF   : {paling_pasif[0]} "
                  f"(indeks agresi rata-rata {np.mean(paling_pasif[1]):.2f})")

        # 4. Reliabilitas state (jika data tersedia)
        if hasattr(self.agen, 'keputusan_per_state') and self.agen.keputusan_per_state:
            kunjungan = [(s, sum(v.values())) for s, v in self.agen.keputusan_per_state.items()]
            kunjungan.sort(key=lambda x: x[1])
            print(f"\n4) State paling jarang dikunjungi (Q kurang reliable): "
                  f"'{kunjungan[0][0]}' (hanya {kunjungan[0][1]} kali)")
            print(f"   State paling sering dikunjungi (Q paling reliable) : "
                  f"'{kunjungan[-1][0]}' ({kunjungan[-1][1]:,} kali)")

        # 5. Reward per aksi -> aksi paling profitable secara rata-rata
        stats = self.agen.dapatkan_statistik()
        aksi_paling_profit = max(stats['avg_reward_per_aksi'], key=stats['avg_reward_per_aksi'].get)
        print(f"\n5) Secara rata-rata historis, aksi paling PROFITABLE untuk AI adalah "
              f"'{aksi_paling_profit.upper()}' "
              f"(avg reward {stats['avg_reward_per_aksi'][aksi_paling_profit]:+.3f} per keputusan).")

        print(f"\n{'='*80}\n")

    def generate_report(self):
        """Generate lengkap report, termasuk semua insight tambahan."""
        print("\n" + "="*80)
        print("GENERATING COMPREHENSIVE ANALYSIS REPORT")
        print("="*80 + "\n")

        # 1. Agent stats
        self.print_agent_stats()

        # 2. Q-table
        self.print_q_table(verbose=True)

        # 3. Strategy comparison
        self.compare_profile_strategies()

        # 4. Visualizations dasar
        print("Generating basic visualizations...\n")
        self.plot_q_value_heatmap()
        self.plot_q_value_distribution()

        # 5. Insight tambahan
        print("Generating advanced insight visualizations...\n")
        self.analyze_card_strength_vs_aggression()
        self.analyze_bankroll_effect()
        self.analyze_price_and_opponents()
        self.plot_decision_margin()
        self.plot_state_visit_confidence()
        self.plot_learning_curve()

        # 6. Ringkasan naratif
        self.generate_insight_summary()

        # 7. Export CSV
        self.export_q_table_csv()

        # 8. Grafik laporan dari semua CSV yang sudah ada
        grafik_laporan.buat()

        print("\n" + "="*80)
        print("✓ ANALYSIS COMPLETE")
        print("="*80 + "\n")


def main():
    print("\n" + "="*80)
    print("SIMULASI TURNAMEN KARTU - ADVANCED ANALYSIS TOOL")
    print("="*80 + "\n")

    if not Path(MODEL_AI_PATH).exists():
        print(f"⚠ Model file '{MODEL_AI_PATH}' not found!")
        print("Run the simulation script first to generate the model.\n")
        exit(1)

    print(f"Semua hasil (PNG & CSV) akan disimpan ke folder: '{FOLDER_OUTPUT_DEFAULT}/'\n")
    analyzer = AnalisatorHasil(MODEL_AI_PATH)

    while True:
        print("\nAnalysis Menu:")
        print("  1.  Print Q-table (detailed)")
        print("  2.  Print Agent Statistics")
        print("  3.  Plot Q-Value Heatmap")
        print("  4.  Plot Q-Value Distribution")
        print("  5.  Compare Strategies")
        print("  6.  Export Q-table to CSV")
        print("  7.  Analisis Agresivitas vs Kekuatan Kartu")
        print("  8.  Analisis Efek Tekanan Bankroll (Banyak vs Sedikit)")
        print("  9.  Tingkat Keyakinan Keputusan (Decision Margin)")
        print("  10. Keandalan Sampel per-State (Jumlah Kunjungan)")
        print("  11. Kurva Pembelajaran (Learning Curve)")
        print("  12. Ringkasan Insight Otomatis (naratif)")
        print("  13. Generate Full Report (semua di atas)")
        print("  0.  Exit")

        choice = input("\nSelect option (0-13): ").strip()

        if choice == '1':
            verbose = input("Verbose mode? (y/n): ").strip().lower() == 'y'
            analyzer.print_q_table(verbose=verbose)
        elif choice == '2':
            analyzer.print_agent_stats()
        elif choice == '3':
            analyzer.plot_q_value_heatmap()
        elif choice == '4':
            analyzer.plot_q_value_distribution()
        elif choice == '5':
            analyzer.compare_profile_strategies()
        elif choice == '6':
            filename = input("Filename (default: q_table_export.csv): ").strip()
            if not filename:
                filename = 'q_table_export.csv'
            analyzer.export_q_table_csv(filename)
        elif choice == '7':
            analyzer.analyze_card_strength_vs_aggression()
        elif choice == '8':
            analyzer.analyze_bankroll_effect()
        elif choice == '9':
            analyzer.plot_decision_margin()
        elif choice == '10':
            analyzer.plot_state_visit_confidence()
        elif choice == '11':
            analyzer.plot_learning_curve()
        elif choice == '12':
            analyzer.generate_insight_summary()
        elif choice == '13':
            analyzer.generate_report()
        elif choice == '0':
            print("\n✓ Goodbye!\n")
            break
        else:
            print("⚠ Invalid option")
