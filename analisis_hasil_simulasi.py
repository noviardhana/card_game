"""
Utility Script: Advanced Analysis & Visualization of Tournament Results
=========================================================================

Analisis mendalam untuk hasil simulasi turnamen kartu "Merah-Biru"
- Load model AI yang sudah dilatih
- Analisis Q-values dan learning progression
- Perbandingan profil pemain
- Visualisasi advanced (heatmap, time-series, dll)

INSIGHT:
- Analisis agresivitas AI berdasarkan kekuatan kartu (apakah AI benar-benar
  belajar "kartu kuat -> agresif, kartu lemah -> fold" seperti prinsip poker?)
- Analisis efek tekanan bankroll (koin "Banyak" vs "Sedikit") terhadap gaya main AI
  di kartu yang SAMA -> apakah AI jadi lebih konservatif atau makin nekat
  saat koinnya menipis?
- Tingkat keyakinan keputusan (decision margin): state mana yang keputusannya
  "jelas" (Q terbaik jauh dari alternatif) vs "ambigu" (nyaris seri)
- Keandalan sampel per-state: state mana yang paling sering/jarang dikunjungi,
  sehingga Q-value-nya paling/kurang bisa dipercaya
- Kurva pembelajaran (learning curve): apakah reward rata-rata per aksi
  membaik seiring waktu (bukti nyata bahwa agen benar-benar belajar)
- Ringkasan insight otomatis dalam bahasa naratif + ekspor CSV pendukung

PENYESUAIAN (mengikuti revisi skrip simulasi 'simulasi_turnamen.py'):
- Skrip simulasi kini menyimpan seluruh CSV & PNG-nya ke folder 'hasil/'.
  Supaya semua output analisis (simulasi + analisis lanjutan) tetap
  terkumpul rapi di satu tempat, skrip ini menyimpan hasilnya ke
  sub-folder 'hasil/analisis/' alih-alih folder 'analisis/' terpisah
  di root proyek.
- Urutan pencarian nama modul skrip simulasi untuk keperluan unpickling
  model disesuaikan agar mencocokkan nama file yang benar-benar dipakai
  ('simulasi_turnamen.py') lebih dulu, baru nama versi lama sebagai
  fallback.
"""

import pickle
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# ---------------------------------------------------------------------------
# PERBAIKAN BUG: "Can't get attribute 'AgenML' on <module '__main__' ...>"
#
# Saat skrip simulasi dijalankan langsung, Python menganggap modulnya
# bernama '__main__', sehingga pickle menyimpan kelas AgenML sebagai
# referensi '__main__.AgenML'. Ketika file .pkl itu dibuka dari skrip lain
# (skrip ini), '__main__' sudah merujuk ke skrip analisis ini yang tidak
# punya definisi AgenML -> pickle.load() gagal.
#
# Solusinya: import AgenML dari file simulasi (aman, karena kode training
# di sana dibungkus 'if __name__ == "__main__":' sehingga tidak akan
# ter-eksekusi hanya dengan meng-import-nya), lalu daftarkan kelas tsb
# ke dalam module __main__ milik proses ini SEBELUM memanggil pickle.load().
#
# Dicoba beberapa nama file (menyesuaikan versi skrip simulasi yang dipakai),
# dengan nama file yang benar-benar dipakai saat ini ('simulasi_turnamen')
# dicoba lebih dulu.
# ---------------------------------------------------------------------------
import __main__ as _main_module

_agen_ml_ditemukan = False
for _modul_simulasi in ('simulasi_turnamen', 'simulasi_turnamen_kartu_8pemain'):
    try:
        _mod = __import__(_modul_simulasi, fromlist=['AgenML', 'AKSI_TERSEDIA'])
        AgenML = _mod.AgenML
        AKSI_TERSEDIA = _mod.AKSI_TERSEDIA
        _main_module.AgenML = AgenML
        _agen_ml_ditemukan = True
        break
    except ImportError:
        continue

if not _agen_ml_ditemukan:
    print("⚠ Tidak bisa menemukan skrip simulasi (simulasi_turnamen.py")
    print("  atau simulasi_turnamen_kartu_8pemain.py). Pastikan salah satunya berada di")
    print("  folder yang sama dengan skrip ini, agar kelas AgenML bisa di-import untuk")
    print("  keperluan unpickling model.\n")


# Urutan peluang menang dari lemah -> kuat.
URUTAN_KATEGORI_KARTU = ['SangatLemah', 'Lemah', 'Sedang', 'Kuat', 'SangatKuat']

# Semua file hasil (PNG & CSV) dari skrip analisis ini disimpan ke dalam
# sub-folder 'analisis/' di DALAM folder 'hasil/' — folder yang sama yang
# dipakai skrip simulasi untuk menyimpan laporan & grafiknya. Dengan begitu
# seluruh output (simulasi maupun analisis lanjutan) tetap terkumpul dalam
# satu folder 'hasil/', bukan berserakan di beberapa folder berbeda.
FOLDER_OUTPUT_DEFAULT = str(Path('hasil') / 'analisis')


class AnalisatorHasil:
    """Utility class untuk analisis hasil simulasi."""

    def __init__(self, model_path='ai_model.pkl', folder_output=FOLDER_OUTPUT_DEFAULT):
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
        self.model_path = model_path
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
            with open(self.model_path, 'rb') as f:
                agen = pickle.load(f)
            if getattr(agen, 'versi', 1) != 3:
                print("✗ Model versi lama. Latih ulang dengan simulasi_turnamen.py.")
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
        states = sorted(tabel)
        actions = ['fold', 'call', 'raise']

        q_matrix = np.zeros((len(states), len(actions)))
        for i, state in enumerate(states):
            for j, action in enumerate(actions):
                q_matrix[i, j] = tabel[state][action]

        fig, ax = plt.subplots(figsize=(10, max(8, len(states) * 0.25)))
        im = ax.imshow(q_matrix, cmap='RdYlGn', aspect='auto', vmin=-5, vmax=5)

        ax.set_xticks(range(len(actions)))
        ax.set_yticks(range(len(states)))
        ax.set_xticklabels(actions, fontsize=11, fontweight='bold')
        ax.set_yticklabels(states, fontsize=10)

        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Q-Value', fontsize=11, fontweight='bold')

        for i in range(len(states)):
            for j in range(len(actions)):
                ax.text(j, i, f'{q_matrix[i, j]:.2f}',
                        ha="center", va="center", color="black", fontsize=9)

        ax.set_title('Q-Value Heatmap: State × Action', fontsize=13, fontweight='bold')
        ax.set_xlabel('Action', fontsize=12, fontweight='bold')
        ax.set_ylabel('State (Card × Bankroll)', fontsize=12, fontweight='bold')

        plt.tight_layout()
        plt.savefig(self._p('q_value_heatmap.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Heatmap saved to: {self._p('q_value_heatmap.png')}")
        plt.show()
        plt.close(fig)

    def plot_q_value_distribution(self):
        """Visualisasi distribusi Q-values (histogram)."""
        if self.agen is None:
            print("⚠ No model loaded")
            return

        fig, axes = plt.subplots(1, 3, figsize=(15, 4))
        colors = ['#9E9E9E', '#4CAF50', '#F44336']
        actions = ['fold', 'call', 'raise']

        for idx, action in enumerate(actions):
            q_by_action = [qs[action] for qs in self._tabel_ringkas().values()]

            axes[idx].hist(q_by_action, bins=20, color=colors[idx], alpha=0.7, edgecolor='black')
            axes[idx].set_title(f'{action.upper()} Distribution', fontweight='bold')
            axes[idx].set_xlabel('Q-Value', fontweight='bold')
            axes[idx].set_ylabel('Frequency', fontweight='bold')
            axes[idx].grid(True, alpha=0.3)

            mean_q = np.mean(q_by_action)
            axes[idx].axvline(mean_q, color='red', linestyle='--', linewidth=2, label=f'μ={mean_q:.2f}')
            axes[idx].legend()

        plt.suptitle('Q-Value Distribution by Action', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self._p('q_distribution.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Distribution plot saved to: {self._p('q_distribution.png')}")
        plt.show()
        plt.close(fig)

    def compare_profile_strategies(self):
        """
        Perbandingan strategi: AI vs rule-based profiles.
        (Conceptual - memerlukan data history dari simulasi)
        """
        if self.agen is None:
            print("⚠ No model loaded")
            return

        print(f"\n{'='*80}")
        print("STRATEGY COMPARISON: AI vs Rule-Based Profiles")
        print(f"{'='*80}\n")

        print("Based on learned Q-values, AI strategy summary:\n")

        strong_states = []
        weak_states = []

        for state, q_values in self._tabel_ringkas().items():
            max_q = max(q_values.values())
            best_action = max(q_values, key=q_values.get)

            if max_q > 2:
                strong_states.append((state, best_action, max_q))
            elif max_q < -1:
                weak_states.append((state, best_action, max_q))

        print("STRONG STATES (max Q > 2):")
        for state, action, q in sorted(strong_states, key=lambda x: x[2], reverse=True):
            print(f"  {state:25} → {action.upper():5} (Q={q:.2f})")

        print("\nWEAK STATES (max Q < -1):")
        for state, action, q in sorted(weak_states, key=lambda x: x[2]):
            print(f"  {state:25} → {action.upper():5} (Q={q:.2f})")

        print("\n" + "="*80 + "\n")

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
        fig, ax = plt.subplots(figsize=(9, 5.5))
        warna = ['#C0392B' if v < 0 else '#28B463' for v in nilai_indeks]
        ax.bar(kategori_hadir, nilai_indeks, color=warna, edgecolor='black')
        ax.axhline(0, color='black', linewidth=1)
        ax.set_title('Indeks Agresivitas AI per Kekuatan Kartu\n(Avg Q-Raise − Avg Q-Fold)',
                     fontsize=13, fontweight='bold')
        ax.set_ylabel('Indeks Agresivitas')
        ax.set_xlabel('Kategori Kartu (lemah → kuat)')
        for i, v in enumerate(nilai_indeks):
            ax.text(i, v + (0.05 if v >= 0 else -0.15), f"{v:.2f}", ha='center', fontweight='bold')
        plt.xticks(rotation=20, ha='right')
        plt.tight_layout()
        plt.savefig(self._p('analisis_agresivitas_kartu.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('analisis_agresivitas_kartu.png')}")
        plt.show()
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
        fig, ax = plt.subplots(figsize=(9.5, 5.5))
        x = np.arange(len(kategori_hadir))
        lebar = 0.35
        agresi_aman_list = [hasil[k]['agresi_aman'] for k in kategori_hadir]
        agresi_sekarat_list = [hasil[k]['agresi_sekarat'] for k in kategori_hadir]

        ax.bar(x - lebar/2, agresi_aman_list, width=lebar, label='Koin Banyak', color='#2E86C1', edgecolor='black')
        ax.bar(x + lebar/2, agresi_sekarat_list, width=lebar, label='Koin Sedikit', color='#E74C3C', edgecolor='black')
        ax.axhline(0, color='black', linewidth=1)
        ax.set_xticks(x)
        ax.set_xticklabels(kategori_hadir, rotation=20, ha='right')
        ax.set_ylabel('Indeks Agresivitas (Q-Raise − Q-Fold)')
        ax.set_title('Efek Tekanan Bankroll terhadap Gaya Main AI', fontsize=13, fontweight='bold')
        ax.legend()
        plt.tight_layout()
        plt.savefig(self._p('analisis_efek_bankroll.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('analisis_efek_bankroll.png')}")
        plt.show()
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

        # Plot horizontal bar semua state, diurutkan dari margin terkecil
        fig, ax = plt.subplots(figsize=(9, max(4, len(data) * 0.35)))
        states_sorted = [d[0] for d in data]
        margins_sorted = [d[2] for d in data]
        warna = ['#C0392B' if m < np.percentile(margins_sorted, 25) else '#2E86C1' for m in margins_sorted]

        ax.barh(states_sorted, margins_sorted, color=warna, edgecolor='black')
        ax.set_xlabel('Margin Q-Value (Aksi Terbaik − Aksi Kedua Terbaik)')
        ax.set_title('Tingkat Keyakinan Keputusan AI per State\n(merah = 25% paling ambigu)',
                     fontsize=12, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self._p('decision_margin.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('decision_margin.png')}")
        plt.show()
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

        fig, ax = plt.subplots(figsize=(9, max(4, len(data) * 0.35)))
        states_sorted = [d[0] for d in data]
        kunjungan_sorted = [d[1] for d in data]
        warna = ['#C0392B' if n < ambang_jarang else '#28B463' for n in kunjungan_sorted]

        ax.barh(states_sorted, kunjungan_sorted, color=warna, edgecolor='black')
        ax.axvline(ambang_jarang, color='black', linestyle='--', linewidth=1.5,
                   label=f'Ambang jarang (<{ambang_jarang}x)')
        ax.set_xlabel('Jumlah Kunjungan (Total Keputusan)')
        ax.set_title('Keandalan Sampel per State\n(merah = jarang dikunjungi, kurang reliable)',
                     fontsize=12, fontweight='bold')
        ax.legend()
        plt.tight_layout()
        plt.savefig(self._p('state_visit_confidence.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('state_visit_confidence.png')}")
        plt.show()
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
        for idx, aksi in enumerate(['fold', 'call', 'raise']):
            kunci = ('raise_kecil', 'raise_pot', 'all_in') if aksi == 'raise' else (aksi,)
            rewards = [x for k in kunci for x in self.agen.reward_per_aksi.get(k, [])]
            ax = axes[idx]

            if len(rewards) < 2:
                ax.set_title(f'{aksi.upper()} (data tidak cukup)', fontweight='bold')
                continue

            ada_data = True
            w = min(window, max(2, len(rewards) // 5))
            rolling = np.convolve(rewards, np.ones(w) / w, mode='valid')

            ax.plot(rolling, color=warna[aksi], linewidth=1.8)
            ax.axhline(0, color='black', linewidth=1, linestyle='--', alpha=0.6)
            ax.set_title(f'Rolling Avg Reward: {aksi.upper()}\n(window={w})', fontweight='bold')
            ax.set_xlabel('Urutan Kemunculan Aksi Ini')
            ax.set_ylabel('Reward Rata-rata Bergerak')
            ax.grid(True, alpha=0.3)

            awal = np.mean(rewards[:max(1, len(rewards)//10)])
            akhir = np.mean(rewards[-max(1, len(rewards)//10):])
            ax.text(0.02, 0.95, f"Awal: {awal:.2f}\nAkhir: {akhir:.2f}",
                    transform=ax.transAxes, va='top', fontsize=9,
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        if not ada_data:
            print("⚠ Belum cukup data reward untuk membuat learning curve.")
            plt.close(fig)
            return

        plt.suptitle('Kurva Pembelajaran AI (Bukti Konvergensi Q-Learning)',
                     fontsize=14, fontweight='bold')
        plt.tight_layout(rect=[0, 0, 1, 0.94])
        plt.savefig(self._p('learning_curve.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Grafik disimpan ke: {self._p('learning_curve.png')}")
        plt.show()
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
        self.plot_decision_margin()
        self.plot_state_visit_confidence()
        self.plot_learning_curve()

        # 6. Ringkasan naratif
        self.generate_insight_summary()

        # 7. Export CSV
        self.export_q_table_csv()

        print("\n" + "="*80)
        print("✓ ANALYSIS COMPLETE")
        print("="*80 + "\n")


# --- MAIN: Interactive Analysis Menu ---
if __name__ == "__main__":
    print("\n" + "="*80)
    print("SIMULASI TURNAMEN KARTU - ADVANCED ANALYSIS TOOL")
    print("="*80 + "\n")

    if not Path('ai_model.pkl').exists():
        print("⚠ Model file 'ai_model.pkl' not found!")
        print("Run the simulation script first to generate the model.\n")
        exit(1)

    print(f"Semua hasil (PNG & CSV) akan disimpan ke folder: '{FOLDER_OUTPUT_DEFAULT}/'\n")
    analyzer = AnalisatorHasil('ai_model.pkl')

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