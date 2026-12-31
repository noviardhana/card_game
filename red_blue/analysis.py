"""The `analyse` command: Q-table analysis."""
import argparse
import csv
import random
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
from . import report_charts
from .config import *
from .training import test_mode
from .storage import load_model_file
from .engine import play_round

# Win-chance order from weak to strong.
CARD_CATEGORY_ORDER = ['VeryWeak', 'Weak', 'Medium', 'Strong', 'VeryStrong']
# The same colours and style for every chart.
ACTION_COLOURS = {'fold': '#A8B0B8', 'call': '#2C6FBB', 'raise': '#C0392B'}
plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.titleweight': 'bold', 'font.size': 10})
# All result files (PNG and CSV) from this analysis are saved in the
# 'analysis/' sub-folder INSIDE 'results/', the same folder that
# the simulation uses for its reports and charts. All output (simulation
# and further analysis) therefore stays together in one 'results/'
# folder rather than being scattered.
FOLDER_OUTPUT_DEFAULT = str(Path('results') / 'analysis')


class ResultAnalyser:
    """Utility class for analysing simulation results."""

    def __init__(self, model_path=AI_MODEL_PATH, folder_output=FOLDER_OUTPUT_DEFAULT):
        """
        Loads the AI model from a file.

        Parameters
        ----------
        model_path : str
            Path to the AI model file (.pkl) to analyse.
        folder_output : str
            Folder where all analysis PNG and CSV files are saved.
            Default: 'results/analysis' (created automatically if missing,
            including the parent 'results/').
        """
        self.model_path = path_model(model_path)
        self.agent = None

        self.folder_output = Path(folder_output)
        self.folder_output.mkdir(parents=True, exist_ok=True)
        print(f"✓ Output folder ready: {self.folder_output.resolve()}")

        self.load_model()

    def _p(self, file_name):
        """Helper: joins a file name to the chosen output folder."""
        return str(self.folder_output / file_name)

    def load_model(self):
        """Loads the AI model from a pickle file."""
        if not Path(self.model_path).exists():
            print(f"⚠ Model file not found: {self.model_path}")
            return False

        try:
            agent = load_model_file(self.model_path)
            if agent is None:
                return False
            if not hasattr(agent, 'q_table') or not agent.q_table:
                print("✗ This analysis supports Q-table models only.")
                return False
            self.agent = agent
            print(f"✓ Model loaded: {self.model_path}")
            return True
        except Exception as e:
            print(f"✗ Error loading model: {e}")
            return False

    # State: "Chance_Coins_PotOdds_Opponents", e.g. "Strong_Moderate_Cheap_L23".
    @staticmethod
    def _split_state(state):
        category, coins = state.split('_')[:2]
        return category, coins

    def _summary_table(self):
        """
        The Q-table reduced to fold/call/raise (raise = best size).
        Actions never tried are left out.
        """
        result = {}
        for state, q in self.agent.q_table.items():
            n = self.agent.decisions_per_state[state]
            r = [q[a] for a in ('small_raise', 'pot_raise', 'all_in') if n[a]]
            if n['fold'] and n['call'] and r:
                result[state] = {'fold': q['fold'], 'call': q['call'], 'raise': max(r)}
        return result

    def print_q_table(self, sort_by='state', verbose=True):
        """
        Prints the Q-table in a structured format.

        Parameters
        ----------
        sort_by : str
            'state' (default) or 'max_q' (sorted by highest Q-value)
        verbose : bool
            If True, also shows the Q-value range
        """
        if self.agent is None:
            print("⚠ No model loaded")
            return

        print(f"\n{'='*80}")
        print(f"Q-TABLE ANALYSIS ({len(self.agent.q_table)} states)")
        print(f"{'='*80}\n")

        states_data = []
        for state, q_values in self._summary_table().items():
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
        """Prints the agent's learning statistics."""
        if self.agent is None:
            print("⚠ No model loaded")
            return

        stats = self.agent.get_statistics()

        print(f"\n{'='*80}")
        print(f"AGENT STATISTICS")
        print(f"{'='*80}\n")

        print(f"Total Decisions        : {stats['total_decisions']:,}")
        print(f"Total Cumulative Reward: {stats['total_reward']:+.2f}")
        print(f"Average Reward/Decision: {stats['avg_reward']:+.4f}")
        print(f"Current Exploration Rate: {stats['exploration_rate']:.4f}")
        print(f"Unique States Learned : {stats['num_states']}")

        print(f"\n--- Average Reward per Action ---")
        for action, avg_reward in stats['avg_reward_per_action'].items():
            print(f"  {action.upper():5} : {avg_reward:+7.3f}")

        print(f"\n{'='*80}\n")

    def plot_q_value_heatmap(self):
        """Shows Q-values as a heatmap by state and action."""
        if self.agent is None:
            print("⚠ No model loaded")
            return

        render_table = self._summary_table()
        visits = {s: sum(n.values()) for s, n in self.agent.decisions_per_state.items()}
        price, opponents = ['Cheap', 'Fair', 'Expensive'], ['L1', 'L23', 'L4']
        column = [(h, l) for h in price for l in opponents]
        action = list(ACTION_COLOURS)
        cmap = ListedColormap(['#E3E6E9', '#A9C8EC', '#F2AFA8'])
        cmap.set_bad('white')

        fig, axes = plt.subplots(3, 1, figsize=(11, 9.5), sharex=True)
        for ax, coins in zip(axes, ['High', 'Moderate', 'Low']):
            grid = np.full((len(CARD_CATEGORY_ORDER), len(column)), np.nan)
            for i, cards in enumerate(CARD_CATEGORY_ORDER):
                for j, (h, l) in enumerate(column):
                    state = f'{cards}_{coins}_{h}_{l}'
                    if state not in render_table:
                        ax.text(j, i, '–', ha='center', va='center', color='#888888')
                        continue
                    best = max(render_table[state], key=render_table[state].get)
                    grid[i, j] = action.index(best)
                    marker_text = '*' if visits.get(state, 0) < 30 else ''
                    ax.text(j, i, f'{best} {render_table[state][best]:.0f}{marker_text}',
                            ha='center', va='center', fontsize=8.5)
            ax.imshow(np.ma.masked_invalid(grid), cmap=cmap, vmin=0, vmax=2, aspect='auto')
            ax.set_title(f'Coins {coins}')
            ax.set_yticks(range(len(CARD_CATEGORY_ORDER)))
            ax.set_yticklabels(CARD_CATEGORY_ORDER)
            for limits in (2.5, 5.5):
                ax.axvline(limits, color='black', linewidth=1)
        axes[-1].set_xticks(range(len(column)))
        axes[-1].set_xticklabels([f'{h}\n{l}' for h, l in column])
        fig.suptitle('Best Action and Q-value per State', fontsize=13, fontweight='bold')
        fig.text(0.5, 0.005, '– = incomplete data   * = fewer than 30 visits',
                 ha='center', fontsize=9)
        plt.tight_layout(rect=[0, 0.02, 1, 0.98])
        plt.savefig(self._p('q_value_heatmap.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Heatmap saved to: {self._p('q_value_heatmap.png')}")
        plt.close(fig)

    def plot_q_value_distribution(self):
        """Shows the distribution of Q-values (histogram)."""
        if self.agent is None:
            print("⚠ No model loaded")
            return

        render_table = self._summary_table().values()
        value = {a: [q[a] for q in render_table] for a in ('call', 'raise')}
        limits = np.histogram_bin_edges(value['call'] + value['raise'], bins=24)
        fig, axes = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True, sharey=True)
        for ax, (action, q) in zip(axes, value.items()):
            ax.hist(q, bins=limits, color=ACTION_COLOURS[action], edgecolor='white')
            ax.axvline(0, color='black', linewidth=0.8)
            ax.axvline(np.mean(q), color='black', linestyle='--', label=f'mean {np.mean(q):.1f}')
            ax.set(title=action.upper(), ylabel='number of states')
            ax.legend(frameon=False)
        axes[-1].set_xlabel('Q-value (coins), fold = 0')
        plt.tight_layout()
        plt.savefig(self._p('q_distribution.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Distribution plot saved to: {self._p('q_distribution.png')}")
        plt.close(fig)

    def compare_profile_strategies(self, round_no=20000):
        """Simulates real rounds: actions and results of the AI and rule-based players."""
        if self.agent is None:
            print("⚠ No model loaded")
            return

        all_profiles = list(PROFILE_CHOICES)
        tally = {p: {'fold': 0, 'call': 0, 'raise': 0, 'profit': 0, 'n': 0} for p in all_profiles}
        rng_state = random.getstate()
        random.seed(0)
        with test_mode(self.agent):
            for _ in range(round_no):
                table_seats = random.sample(all_profiles, PLAYER_COUNT)
                self.agent.start_table()
                r = play_round(table_seats, [STARTING_COINS] * PLAYER_COUNT, [True] * PLAYER_COUNT,
                                  random.sample(BASE_DECK, PLAYER_COUNT),
                                  random.sample(BASE_DECK, PLAYER_COUNT),
                                  self.agent, 10, 'neutral',
                                  previous_first=random.randrange(PLAYER_COUNT))
                for i, p in enumerate(table_seats):
                    tally[p]['n'] += 1
                    tally[p]['profit'] += r['profit'][i]
                    for a in r['action'][i]:
                        tally[p][a] += 1
        random.setstate(rng_state)

        print(f"\nSTRATEGY COMPARISON ({round_no:,} rounds, 100 coins)\n")
        print(f"{'Profile':<20}{'Fold %':>8}{'Call %':>8}{'Raise %':>9}{'Coins/round':>12}")
        rows = []
        for p, h in sorted(tally.items(), key=lambda x: -x[1]['profit'] / max(1, x[1]['n'])):
            total = max(1, h['fold'] + h['call'] + h['raise'])
            data = [p] + [round(100 * h[a] / total, 1) for a in ('fold', 'call', 'raise')]
            data.append(round(h['profit'] / max(1, h['n']), 2))
            rows.append(data)
            print(f"{data[0]:<20}{data[1]:>8}{data[2]:>8}{data[3]:>9}{data[4]:>+12}")
        with open(self._p('strategy_comparison.csv'), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['profile', 'fold_%', 'call_%', 'raise_%', 'coins_per_round'])
            w.writerows(rows)

        # Chart of coins per round for each profile.
        name = [b[0] for b in rows]
        value = [b[4] for b in rows]
        fig, ax = plt.subplots(figsize=(8, 4.5))
        bar_chart = ax.barh(name, value,
                         color=['#C0392B' if n == 'Learning_AI' else '#A8B0B8' for n in name])
        ax.bar_label(bar_chart, labels=[f'{v:+.1f}' for v in value], padding=4)
        ax.invert_yaxis()
        ax.axvline(0, color='black', linewidth=0.8)
        ax.margins(x=0.15)
        ax.set(title=f'Coins per Round ({round_no:,} rounds)', xlabel='coins/round')
        plt.tight_layout()
        plt.savefig(self._p('coins_per_round.png'), dpi=150)
        print(f"✓ Chart saved to: {self._p('coins_per_round.png')}")
        plt.close(fig)

    def analyze_price_and_opponents(self):
        """Share of states whose best action is raise, by price, opponents and opponent style."""
        if self.agent is None:
            print("⚠ No model loaded")
            return
        dimensions = {'Price': (2, ['Cheap', 'Fair', 'Expensive']),
                   'Number of opponents': (3, ['L1', 'L23', 'L4'])}
        if any(len(s.split('_')) > 4 for s in self.agent.q_table):
            dimensions['Opponent style'] = (4, ['Unknown', 'Passive', 'Normal', 'Aggressive'])
        fig, axes = plt.subplots(1, len(dimensions), figsize=(5 * len(dimensions), 4), squeeze=False)
        for ax, (heading, (position, label)) in zip(axes[0], dimensions.items()):
            share = []
            for value in label:
                best = [max(q, key=q.get) for s, q in self._summary_table().items()
                           if s.split('_')[position] == value]
                share.append(100 * best.count('raise') / len(best) if best else 0)
                print(f"  {heading:<14}{value:<9} raise is best in {share[-1]:5.1f}% "
                      f"of {len(best)} states")
            ax.bar(label, share)
            ax.bar_label(ax.containers[0], fmt='%.1f%%', padding=3)
            ax.set(title=heading, ylim=(0, 50 if max(share) < 45 else 110),
                   ylabel='States where raise is best (%)')
        plt.tight_layout()
        plt.savefig(self._p('price_and_opponents.png'), dpi=150)
        plt.close(fig)

    def export_q_table_csv(self, filename='q_table_export.csv'):
        """Exports the Q-table to CSV for Excel or pandas."""
        if self.agent is None:
            print("⚠ No model loaded")
            return

        import csv

        filepath = self._p(filename)
        with open(filepath, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['State', 'Fold_Q', 'Call_Q', 'Raise_Q', 'Best_Action', 'Max_Q'])

            for state, q_values in sorted(self._summary_table().items()):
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
    # INSIGHT #1: AI aggression by card strength
    # =====================================================================
    def analyze_card_strength_vs_aggression(self, save_csv=True):
        """
        Checks whether the AI has learnt the basic poker principle:
        "weak cards -> fold, strong cards -> aggression (call/raise)".

        For each card category, an 'aggression index' is calculated as
        mean Q(raise) - mean Q(fold), combined over both bankroll states.
        The more positive it is, the more the AI favours raising over folding
        for that category.
        """
        if self.agent is None:
            print("⚠ No model loaded")
            return None

        data_by_category = {}
        for state, q_values in self._summary_table().items():
            category, status = self._split_state(state)
            data_by_category.setdefault(category, {'fold': [], 'call': [], 'raise': []})
            for action in ('fold', 'call', 'raise'):
                data_by_category[category][action].append(q_values[action])

        categories_present = [k for k in CARD_CATEGORY_ORDER if k in data_by_category]
        categories_present += [k for k in data_by_category if k not in categories_present]

        result = {}
        print(f"\n{'='*80}")
        print("INSIGHT: AI AGGRESSION BY CARD STRENGTH")
        print(f"{'='*80}\n")
        header = f"{'Card Category':<20}{'Avg Q(fold)':>13}{'Avg Q(call)':>13}{'Avg Q(raise)':>14}{'Aggression Index':>16}"
        print(header)
        print('-' * len(header))

        for category in categories_present:
            d = data_by_category[category]
            avg_fold = np.mean(d['fold'])
            avg_call = np.mean(d['call'])
            avg_raise = np.mean(d['raise'])
            aggression_index = avg_raise - avg_fold
            result[category] = {
                'avg_fold': avg_fold, 'avg_call': avg_call,
                'avg_raise': avg_raise, 'aggression_index': aggression_index
            }
            print(f"{category:<20}{avg_fold:>13.3f}{avg_call:>13.3f}{avg_raise:>14.3f}{aggression_index:>16.3f}")

        # Check whether the trend rises monotonically (stronger card -> more aggressive)
        index_values = [result[k]['aggression_index'] for k in categories_present]
        monotonic_trend = all(index_values[i] <= index_values[i+1] + 1e-9
                            for i in range(len(index_values)-1))

        print(f"\nDoes aggression rise steadily with card strength? "
              f"{'YES ✓ (matches poker intuition)' if monotonic_trend else 'NO ✗ (there is an anomaly)'}")
        print(f"{'='*80}\n")

        # Plot
        fig, ax = plt.subplots(figsize=(9, 4.5))
        colour = [ACTION_COLOURS['fold'] if v < 0 else ACTION_COLOURS['raise'] for v in index_values]
        bar_chart = ax.bar(categories_present, index_values, color=colour)
        ax.bar_label(bar_chart, fmt='%+.1f', padding=3)
        ax.axhline(0, color='black', linewidth=0.8)
        ax.margins(y=0.12)
        ax.set(title='Aggression Index by Card Strength', ylabel='Q raise − Q fold (coins)')
        plt.tight_layout()
        plt.savefig(self._p('card_aggression.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Chart saved to: {self._p('card_aggression.png')}")
        plt.close(fig)

        if save_csv:
            import csv
            path_csv = self._p('card_aggression.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['card_category', 'avg_q_fold', 'avg_q_call', 'avg_q_raise', 'aggression_index'])
                for k in categories_present:
                    v = result[k]
                    writer.writerow([k, round(v['avg_fold'], 4), round(v['avg_call'], 4),
                                      round(v['avg_raise'], 4), round(v['aggression_index'], 4)])
            print(f"✓ CSV saved to: {path_csv}")

        return result

    # =====================================================================
    # INSIGHT #2: Effect of bankroll pressure (High vs Low)
    # =====================================================================
    def analyze_bankroll_effect(self, save_csv=True):
        """
        Compares how the AI plays the SAME cards with a different bankroll
        ('High' > 30 coins vs 'Low' <= 30 coins).

        The question: does the AI become more CONSERVATIVE (disciplined,
        avoiding risk) or more RECKLESS (chasing a comeback) as its coins run
        low?
        """
        if self.agent is None:
            print("⚠ No model loaded")
            return None

        by_category_status = {}
        for state, q_values in self._summary_table().items():
            category, status = self._split_state(state)
            by_category_status.setdefault(category, {}).setdefault(status, []).append(q_values)

        # average the Cheap and Expensive prices
        for by_status in by_category_status.values():
            for status, items in by_status.items():
                by_status[status] = {a: np.mean([q[a] for q in items])
                                      for a in ('fold', 'call', 'raise')}

        categories_present = [k for k in CARD_CATEGORY_ORDER
                          if k in by_category_status and
                          'High' in by_category_status[k] and 'Low' in by_category_status[k]]

        if not categories_present:
            print("⚠ Not enough data (both 'High' and 'Low' states are needed "
                  "for the same card category) for this analysis.")
            return None

        print(f"\n{'='*80}")
        print("INSIGHT: EFFECT OF BANKROLL PRESSURE ('SAFE' vs 'NEARLY BROKE')")
        print(f"{'='*80}\n")
        header = f"{'Card Category':<20}{'Aggression(High)':>14}{'Aggression(Low)':>17}{'Delta':>10}{'Interpretation':>28}"
        print(header)
        print('-' * len(header))

        result = {}
        deltas = []
        for category in categories_present:
            safe_q = by_category_status[category]['High']
            low_q = by_category_status[category]['Low']

            safe_aggression = safe_q['raise'] - safe_q['fold']
            low_aggression = low_q['raise'] - low_q['fold']
            delta = low_aggression - safe_aggression
            deltas.append(delta)

            if delta > 0.15:
                interpretation = "More RECKLESS when nearly broke"
            elif delta < -0.15:
                interpretation = "More CONSERVATIVE when nearly broke"
            else:
                interpretation = "Fairly consistent"

            result[category] = {
                'safe_aggression': safe_aggression, 'low_aggression': low_aggression,
                'delta': delta, 'interpretation': interpretation
            }
            print(f"{category:<20}{safe_aggression:>14.3f}{low_aggression:>17.3f}{delta:>10.3f}{interpretation:>28}")

        mean_delta = np.mean(deltas)
        print(f"\nMean delta (Low - High) across all categories: {mean_delta:+.3f}")
        if mean_delta > 0.1:
            print("-> Overall, the AI shows 'gambler's desperation':")
            print("   the fewer its coins, the more it raises to chase a comeback.")
        elif mean_delta < -0.1:
            print("-> Overall, the AI shows 'survival discipline':")
            print("   the fewer its coins, the more careful it is to avoid going broke.")
        else:
            print("-> The AI is fairly consistent; bankroll barely changes its style.")
        print(f"{'='*80}\n")

        # Plot grouped bar
        fig, ax = plt.subplots(figsize=(9, 4.5))
        x = np.arange(len(categories_present))
        for offset, key_of, label, w in ((-0.2, 'safe_aggression', 'High Coins', ACTION_COLOURS['call']),
                                       (0.2, 'low_aggression', 'Low Coins', ACTION_COLOURS['raise'])):
            bar_chart = ax.bar(x + offset, [result[k][key_of] for k in categories_present], 0.4,
                            label=label, color=w)
            ax.bar_label(bar_chart, fmt='%+.0f', padding=3, fontsize=9)
        ax.axhline(0, color='black', linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(categories_present)
        ax.margins(y=0.12)
        ax.set(title='Aggression Index by Remaining Coins', ylabel='Q raise − Q fold (coins)')
        ax.legend(frameon=False)
        plt.tight_layout()
        plt.savefig(self._p('bankroll_effect.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Chart saved to: {self._p('bankroll_effect.png')}")
        plt.close(fig)

        if save_csv:
            import csv
            path_csv = self._p('bankroll_effect.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['card_category', 'safe_aggression', 'low_aggression', 'delta', 'interpretation'])
                for k in categories_present:
                    v = result[k]
                    writer.writerow([k, round(v['safe_aggression'], 4), round(v['low_aggression'], 4),
                                      round(v['delta'], 4), v['interpretation']])
            print(f"✓ CSV saved to: {path_csv}")

        return result

    # =====================================================================
    # INSIGHT #3: Decision confidence (decision margin)
    # =====================================================================
    def plot_decision_margin(self, top_n=10, save_csv=True):
        """
        Measures how 'sure' the AI is in each state: margin = Q(best action)
        - Q(second-best action). A large margin means a clear decision; a
        margin near 0 means an ambiguous one.
        """
        if self.agent is None:
            print("⚠ No model loaded")
            return None

        data = []
        for state, q_values in self._summary_table().items():
            ordered = sorted(q_values.values(), reverse=True)
            margin = ordered[0] - ordered[1]
            best_action = max(q_values, key=q_values.get)
            data.append((state, best_action, margin))

        data.sort(key=lambda x: x[2])  # ascending: most ambiguous first

        print(f"\n{'='*80}")
        print("INSIGHT: DECISION CONFIDENCE (DECISION MARGIN)")
        print(f"{'='*80}\n")
        print(f"MOST AMBIGUOUS states (small Q margin, not yet 'sure'):")
        for state, action, margin in data[:top_n]:
            print(f"  {state:25} → {action.upper():5} (margin={margin:.3f})")

        print(f"\nMOST DECISIVE states (large Q margin):")
        for state, action, margin in data[-top_n:][::-1]:
            print(f"  {state:25} → {action.upper():5} (margin={margin:.3f})")
        print(f"\n{'='*80}\n")

        # Only the states at both ends so labels stay legible; full data is in the CSV.
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        for ax, heading, chosen_idx in ((axes[0], 'Most Ambiguous', data[:top_n]),
                                 (axes[1], 'Most Decisive', data[-top_n:][::-1])):
            bar_chart = ax.barh([d[0] for d in chosen_idx], [d[2] for d in chosen_idx],
                             color=[ACTION_COLOURS[d[1]] for d in chosen_idx])
            ax.bar_label(bar_chart, labels=[f'{d[1]} {d[2]:.2f}' for d in chosen_idx], padding=3, fontsize=8)
            ax.invert_yaxis()
            ax.margins(x=0.25)
            ax.set(title=heading, xlabel='Q margin (best − second)')
        fig.suptitle('AI Decision Confidence', fontsize=13, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self._p('decision_margin.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Chart saved to: {self._p('decision_margin.png')}")
        plt.close(fig)

        if save_csv:
            import csv
            path_csv = self._p('decision_margin.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['state', 'best_action', 'q_margin'])
                for state, action, margin in data:
                    writer.writerow([state, action, round(margin, 4)])
            print(f"✓ CSV saved to: {path_csv}")

        return data

    # =====================================================================
    # INSIGHT #4: Sample reliability per state (visit count)
    # =====================================================================
    def plot_state_visit_confidence(self, rare_threshold=30, save_csv=True):
        """
        Counts how often each state was 'visited' (used for a decision) during
        training. A rarely visited state has a Q-value built from few samples,
        so it should not be fully trusted, however convincing it looks.
        """
        if self.agent is None:
            print("⚠ No model loaded")
            return None

        if not hasattr(self.agent, 'decisions_per_state') or not self.agent.decisions_per_state:
            print("⚠ 'decisions_per_state' is not available in this model.")
            return None

        data = []
        for state, action_count in self.agent.decisions_per_state.items():
            total_visits = sum(action_count.values())
            data.append((state, total_visits))

        data.sort(key=lambda x: x[1])

        print(f"\n{'='*80}")
        print("INSIGHT: SAMPLE RELIABILITY PER STATE (VISIT COUNT)")
        print(f"{'='*80}\n")

        rare_states = [d for d in data if d[1] < rare_threshold]
        print(f"RAREST states (< {rare_threshold} visits, Q-value less reliable):")
        if rare_states:
            for state, n in rare_states:
                print(f"  {state:25} → only {n} visits")
        else:
            print("  (none; every state has been visited often enough)")

        print(f"\nMOST VISITED states (most reliable Q-values):")
        for state, n in data[-5:][::-1]:
            print(f"  {state:25} → {n:,} visits")

        grand_total = sum(n for _, n in data)
        print(f"\nTotal decisions recorded across all states: {grand_total:,}")
        print(f"{'='*80}\n")

        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        for ax, heading, chosen_idx in ((axes[0], 'Least Visited', data[:10]),
                                 (axes[1], 'Most Visited', data[-10:][::-1])):
            bar_chart = ax.barh([d[0] for d in chosen_idx], [d[1] for d in chosen_idx],
                             color=['#C0392B' if d[1] < rare_threshold else '#2C6FBB' for d in chosen_idx])
            ax.bar_label(bar_chart, labels=[f'{d[1]:,}' for d in chosen_idx], padding=3, fontsize=8)
            ax.invert_yaxis()
            ax.margins(x=0.18)
            ax.set(title=heading, xlabel='visit count')
        fig.suptitle(f'Visits per State (red: fewer than {rare_threshold})',
                     fontsize=13, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self._p('state_visit_confidence.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Chart saved to: {self._p('state_visit_confidence.png')}")
        plt.close(fig)

        if save_csv:
            import csv
            path_csv = self._p('state_visit_confidence.csv')
            with open(path_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['state', 'visit_count', 'reliability_category'])
                for state, n in data:
                    category = 'RARE (less reliable)' if n < rare_threshold else 'CUKUP/SERING'
                    writer.writerow([state, n, category])
            print(f"✓ CSV saved to: {path_csv}")

        return data

    # =====================================================================
    # INSIGHT #5: Learning curve
    # =====================================================================
    def plot_learning_curve(self, window=200):
        """
        Shows the rolling average reward for each action, in the order it
        occurred during training. If 'fold' stays near 0 while 'call'/'raise'
        rise over time, the agent is learning to make more profitable decisions.
        """
        if self.agent is None:
            print("⚠ No model loaded")
            return

        if not hasattr(self.agent, 'reward_per_action'):
            print("⚠ 'reward_per_action' is not available in this model.")
            return

        fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
        colour = {'fold': '#9E9E9E', 'call': '#4CAF50', 'raise': '#F44336'}

        has_data = False
        style_name = {'fold': '#9E9E9E', 'call': '#4CAF50', 'small_raise': '#FF9800',
                'pot_raise': '#F44336', 'all_in': '#7B1FA2'}
        for idx, action in enumerate(['fold', 'call', 'raise']):
            key_of = ('small_raise', 'pot_raise', 'all_in') if action == 'raise' else (action,)
            ax = axes[idx]
            window_size = []

            # Each action is plotted separately so the order is not mixed.
            for k in key_of:
                rewards = list(self.agent.reward_per_action.get(k, []))
                if len(rewards) < 2:
                    continue
                w = min(window, max(2, len(rewards) // 5))
                rolling = np.convolve(rewards, np.ones(w) / w, mode='valid')
                n = max(1, len(rewards) // 10)
                label = f"{k}: start {np.mean(rewards[:n]):.1f}, end {np.mean(rewards[-n:]):.1f}"
                ax.plot(rolling, color=style_name[k], linewidth=1.2, label=label)
                window_size.append(w)

            if not window_size:
                ax.set_title(f'{action.upper()} (not enough data)', fontweight='bold')
                continue

            has_data = True
            ax.axhline(0, color='black', linewidth=1, linestyle='--', alpha=0.6)
            ax.set_title(f'Rolling Avg Reward: {action.upper()}\n(window={max(window_size)})', fontweight='bold')
            ax.set_xlabel('Order of Occurrence of This Action')
            ax.set_ylabel('Rolling Average Reward')
            ax.grid(True, alpha=0.3)
            ax.legend(fontsize=8, loc='upper left')

        if not has_data:
            print("⚠ Not enough reward data for a learning curve yet.")
            plt.close(fig)
            return

        plt.suptitle('Reward per Action (Rolling Average)',
                     fontsize=14, fontweight='bold')
        plt.tight_layout(rect=[0, 0, 1, 0.94])
        plt.savefig(self._p('learning_curve.png'), dpi=150, bbox_inches='tight')
        print(f"✓ Chart saved to: {self._p('learning_curve.png')}")
        plt.close(fig)

    # =====================================================================
    # INSIGHT #6: Automatic narrative summary
    # =====================================================================
    def generate_insight_summary(self):
        """
        Combines all the analyses above into a short, readable narrative, like a
        'data analyst's conclusion'.
        """
        if self.agent is None:
            print("⚠ No model loaded")
            return

        print(f"\n{'='*80}")
        print("AUTOMATIC INSIGHT SUMMARY")
        print(f"{'='*80}\n")

        # 1. Distribution of best actions across all states
        best_action_count = {'fold': 0, 'call': 0, 'raise': 0}
        for q_values in self._summary_table().values():
            best_action_count[max(q_values, key=q_values.get)] += 1
        total_state = sum(best_action_count.values())
        print("1) Distribution of the AI's favourite action across all learnt states:")
        for action, n in best_action_count.items():
            pct = (n / total_state * 100) if total_state > 0 else 0
            print(f"   - {action.upper():5} is the best action in {n}/{total_state} states ({pct:.1f}%)")

        # 2. States with the highest and lowest Q
        all_max_q = [(s, max(q.values()), max(q, key=q.get)) for s, q in self._summary_table().items()]
        best_state = max(all_max_q, key=lambda x: x[1])
        worst_state = min(all_max_q, key=lambda x: x[1])
        print(f"\n2) Most profitable state for the AI: '{best_state[0]}' "
              f"with action {best_state[2].upper()} (Q={best_state[1]:.2f})")
        print(f"   Most costly state for the AI  : '{worst_state[0]}' "
              f"with best action {worst_state[2].upper()} (Q={worst_state[1]:.2f})")

        # 3. Aggression by card (no plot, brief recalculation)
        data_by_category = {}
        for state, q_values in self._summary_table().items():
            category, _ = self._split_state(state)
            data_by_category.setdefault(category, []).append(q_values['raise'] - q_values['fold'])
        if data_by_category:
            most_aggressive = max(data_by_category.items(), key=lambda x: np.mean(x[1]))
            most_passive = min(data_by_category.items(), key=lambda x: np.mean(x[1]))
            print(f"\n3) Card category making the AI most AGGRESSIVE: {most_aggressive[0]} "
                  f"(mean aggression index {np.mean(most_aggressive[1]):.2f})")
            print(f"   Card category making the AI most PASSIVE   : {most_passive[0]} "
                  f"(mean aggression index {np.mean(most_passive[1]):.2f})")

        # 4. State reliability (if data is available)
        if hasattr(self.agent, 'decisions_per_state') and self.agent.decisions_per_state:
            visits = [(s, sum(v.values())) for s, v in self.agent.decisions_per_state.items()]
            visits.sort(key=lambda x: x[1])
            print(f"\n4) Least visited state (less reliable Q): "
                  f"'{visits[0][0]}' (only {visits[0][1]} times)")
            print(f"   Most visited state (most reliable Q) : "
                  f"'{visits[-1][0]}' ({visits[-1][1]:,} times)")

        # 5. Reward per action -> most profitable action on average
        stats = self.agent.get_statistics()
        most_profitable_action = max(stats['avg_reward_per_action'], key=stats['avg_reward_per_action'].get)
        print(f"\n5) Historically, the most PROFITABLE action for the AI on average is "
              f"'{most_profitable_action.upper()}' "
              f"(avg reward {stats['avg_reward_per_action'][most_profitable_action]:+.3f} per decision).")

        print(f"\n{'='*80}\n")

    def generate_report(self):
        """Generates the full report, including all extra insights."""
        print("\n" + "="*80)
        print("GENERATING COMPREHENSIVE ANALYSIS REPORT")
        print("="*80 + "\n")

        # 1. Agent stats
        self.print_agent_stats()

        # 2. Q-table
        self.print_q_table(verbose=True)

        # 3. Strategy comparison
        self.compare_profile_strategies()

        # 4. Basic visualisations
        print("Generating basic visualisations...\n")
        self.plot_q_value_heatmap()
        self.plot_q_value_distribution()

        # 5. Further insights
        print("Generating advanced insight visualisations...\n")
        self.analyze_card_strength_vs_aggression()
        self.analyze_bankroll_effect()
        self.analyze_price_and_opponents()
        self.plot_decision_margin()
        self.plot_state_visit_confidence()
        self.plot_learning_curve()

        # 6. Narrative summary
        self.generate_insight_summary()

        # 7. Export CSV
        self.export_q_table_csv()

        # 8. Report charts from all existing CSV files
        report_charts.build_charts()

        print("\n" + "="*80)
        print("✓ ANALYSIS COMPLETE")
        print("="*80 + "\n")


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print("\n" + "="*80)
    print("CARD TOURNAMENT SIMULATION - ADVANCED ANALYSIS TOOL")
    print("="*80 + "\n")

    if not Path(AI_MODEL_PATH).exists():
        print(f"⚠ Model file '{AI_MODEL_PATH}' not found!")
        print("Run the simulation script first to generate the model.\n")
        exit(1)

    print(f"All results (PNG and CSV) will be saved to the folder: '{FOLDER_OUTPUT_DEFAULT}/'\n")
    analyzer = ResultAnalyser(AI_MODEL_PATH)

    while True:
        print("\nAnalysis Menu:")
        print("  1.  Print Q-table (detailed)")
        print("  2.  Print Agent Statistics")
        print("  3.  Plot Q-Value Heatmap")
        print("  4.  Plot Q-Value Distribution")
        print("  5.  Compare Strategies")
        print("  6.  Export Q-table to CSV")
        print("  7.  Aggression vs Card Strength")
        print("  8.  Effect of Bankroll Pressure (High vs Low)")
        print("  9.  Decision Confidence (Decision Margin)")
        print("  10. Sample Reliability per State (Visit Count)")
        print("  11. Learning Curve")
        print("  12. Automatic Insight Summary (narrative)")
        print("  13. Generate Full Report (all of the above)")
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
