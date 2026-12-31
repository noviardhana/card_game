"""Metrics, text reports, charts and CSV export."""
from .config import *
import matplotlib.pyplot as plt
import numpy as np
import csv

def bluff_value(group):
    """
    Difference in mean coins (bluffed - folded) and half the width of the 95%
    confidence interval (approximate). None if there are too few samples.
    """
    if min(g[0] for g in group) < 2:
        return None, None
    mean_value, var = [], []
    for n, s, s2 in group:
        mean_value.append(s / n)
        var.append(max(0, s2 - s * s / n) / (n - 1) / n)
    return mean_value[0] - mean_value[1], 1.96 * (var[0] + var[1]) ** 0.5


def bluff_metrics(statistics_data):
    """
    Calculates bluffing metrics per profile:
    - number of bluff attempts
    - number of bluffs that won the round
    - bluff win rate (share of bluffs that won the round)
    - average raise size when bluffing vs raising honestly
    - overall tournament win rate (baseline)

    Returns a dict per profile, ready for plots and CSV.
    """
    result = {}
    for p in PROFILE_CHOICES:
        attempt = statistics_data['bluff_attempt'][p]
        wins = statistics_data['bluffs_won'][p]
        appearances = statistics_data['appearances'][p]
        tournament_wins = statistics_data['profile_wins'][p]

        bluff_win_rate = (wins / attempt * 100) if attempt > 0 else 0
        tournament_win_rate = (tournament_wins / appearances * 100) if appearances > 0 else 0

        honest_raise_sum = statistics_data['honest_raise_sum'][p]
        honest_raise_count = statistics_data['honest_raise_count'][p]
        raise_bluff_sum = statistics_data['raise_bluff_sum'][p]
        raise_bluff_count = statistics_data['raise_bluff_count'][p]

        avg_honest_raise_value = (honest_raise_sum / honest_raise_count) if honest_raise_count > 0 else 0
        avg_raise_bluff = (raise_bluff_sum / raise_bluff_count) if raise_bluff_count > 0 else 0

        total_raise = honest_raise_count + raise_bluff_count
        bluff_share_of_raises = (raise_bluff_count / total_raise * 100) if total_raise > 0 else 0

        difference, margin = bluff_value(statistics_data['bluff_test'][p])
        result[p] = {
            'bluff_value': difference,
            'bluff_margin': margin,
            'bluff_attempt': attempt,
            'bluffs_won': wins,
            'bluff_win_rate': bluff_win_rate,
            'tournament_win_rate': tournament_win_rate,
            'avg_honest_raise_value': avg_honest_raise_value,
            'avg_raise_bluff': avg_raise_bluff,
            'bluff_share_of_raises': bluff_share_of_raises,
        }
    return result


def print_bluff_report(statistics_data):
    """Prints how bluffing affects winning, per profile."""
    metrics = bluff_metrics(statistics_data)

    print(f"\n{'='*90}")
    print(f"EFFECT OF BLUFFING ON WINNING")
    print(f"{'='*90}\n")
    header = (f"{'Profile':<20}{'Bluff':>8}{'Won':>9}{'Bluff WinRate':>16}"
              f"{'Tourn. WinRate':>18}{'Avg Honest Raise':>17}{'Avg Bluff Raise':>18}")
    print(header)
    print('-' * len(header))
    for p in PROFILE_CHOICES:
        m = metrics[p]
        print(f"{p:<20}{m['bluff_attempt']:>8}{m['bluffs_won']:>9}"
              f"{m['bluff_win_rate']:>15.2f}%{m['tournament_win_rate']:>17.2f}%"
              f"{m['avg_honest_raise_value']:>17.1f}{m['avg_raise_bluff']:>18.1f}")

    print(f"\nNotes:")
    print(f"  - 'Bluff WinRate'     : of all this profile's bluff attempts, the % that")
    print(f"                          won that round's pot.")
    print(f"  - 'Tourn. WinRate'    : this profile's overall win rate across all tournaments")
    print(f"                          (used as the baseline).")
    print(f"  - 'Avg Honest Raise'  : average bet size for HONEST raises (not bluffs).")
    print(f"  - 'Avg Bluff Raise'   : average bet size for BLUFF raises.")

    print("\nBLUFF VALUE = mean coins (bluffed) - (folded), 95% interval:")
    for p in PROFILE_CHOICES:
        v, m = metrics[p]['bluff_value'], metrics[p]['bluff_margin']
        if v is None:
            print(f"  {p:<20} not enough data")
            continue
        meaning = ('beneficial' if v - m > 0 else
                'harmful' if v + m < 0 else 'unclear')
        print(f"  {p:<20}{v:>+8.2f} ± {m:.2f}  ({meaning})")
    print(f"\n  Total 'Joker Bomb tie' rounds (everyone left loses outright, pot refunded):")
    print(f"    {statistics_data['bomb_tie_total']:,}")
    print(f"{'='*90}\n")

    return metrics


def print_detail_report(statistics_data):
    """Prints the full statistics report per profile."""
    print(f"\n{'='*80}")
    print(f"DETAILED TOURNAMENT SIMULATION REPORT")
    print(f"{'='*80}\n")

    for profile in PROFILE_CHOICES:
        appearances = statistics_data['appearances'].get(profile, 0)
        if appearances == 0:
            continue

        wins = statistics_data['profile_wins'].get(profile, 0)
        round_no = statistics_data['total_rounds_survived'].get(profile, 0)
        action = statistics_data['total_actions'].get(profile, {'fold': 0, 'call': 0, 'raise': 0})

        win_rate = (wins / appearances * 100) if appearances > 0 else 0
        mean_rounds = (round_no / appearances) if appearances > 0 else 0

        total_actions = action['fold'] + action['call'] + action['raise']
        fold_pct = (action['fold'] / total_actions * 100) if total_actions > 0 else 0
        call_pct = (action['call'] / total_actions * 100) if total_actions > 0 else 0
        raise_pct = (action['raise'] / total_actions * 100) if total_actions > 0 else 0

        print(f"PROFILE: {profile}")
        print(f"  Appearances: {appearances:4d}  |  Wins: {wins:3d}  |  Win Rate: {win_rate:6.2f}%")
        print(f"  Average Rounds Survived: {mean_rounds:.2f}")
        print(f"  Actions - Fold: {fold_pct:5.1f}%  |  Call: {call_pct:5.1f}%  |  Raise: {raise_pct:5.1f}%")
        print(f"  Total Actions: {total_actions:5d}  (Fold: {action['fold']:4d}, Call: {action['call']:4d}, Raise: {action['raise']:4d})")
        print()

    print(f"{'='*80}\n")


def show_plot(statistics_data, display=True):
    """Shows three summary charts per player profile."""
    profile_keys = list(PROFILE_CHOICES)
    total_tournaments = statistics_data['total_tournaments']

    win_rate_per_entry = []
    mean_rounds = []

    for p in profile_keys:
        appearances = statistics_data['appearances'][p]
        wins = statistics_data['profile_wins'][p]
        round_no = statistics_data['total_rounds_survived'][p]

        rate = (wins / appearances * 100) if appearances > 0 else 0
        mean_r = (round_no / appearances) if appearances > 0 else 0

        win_rate_per_entry.append(rate)
        mean_rounds.append(mean_r)

    fold_rate, call_rate, raise_rate = [], [], []
    for p in profile_keys:
        action = statistics_data['total_actions'][p]
        total_actions = action['fold'] + action['call'] + action['raise']
        total_actions = total_actions if total_actions != 0 else 1

        fold_rate.append((action['fold'] / total_actions) * 100)
        call_rate.append((action['call'] / total_actions) * 100)
        raise_rate.append((action['raise'] / total_actions) * 100)

    plt.style.use('seaborn-v0_8-darkgrid')
    fig, axes = plt.subplots(1, 3, figsize=(20, 6))

    profile_colours = {
        'Rock': '#2E86C1',
        'Calling_Station': '#28B463',
        'Maniac': '#E74C3C',
        'Bomb_Fearer': '#F39C12',
        'Trapper': '#9B59B6',
        'Pressure_Sensitive': '#1ABC9C',
        'Copycat': '#E67E22',
        'Kelly_like': '#34495E',
        'Learning_AI': '#C0392B'
    }
    bar_colours = [profile_colours.get(p, '#95A5A6') for p in profile_keys]

    base_chance = 100 / PLAYER_COUNT

    axes[0].bar(range(len(profile_keys)), win_rate_per_entry, color=bar_colours,
                edgecolor='black', linewidth=1.2)
    axes[0].set_title(f'Win Rate per Profile ({PLAYER_COUNT} Players)',
                      fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Win Rate (%)', fontsize=11)
    axes[0].set_xticks(range(len(profile_keys)))
    axes[0].set_xticklabels(profile_keys, rotation=45, ha='right')
    axes[0].set_ylim(0, max(win_rate_per_entry + [base_chance]) + 10)
    axes[0].axhline(base_chance, color='black', linestyle='--', linewidth=2,
                     label=f'Baseline ({base_chance:.1f}%)')
    axes[0].legend(fontsize=10)
    for i, v in enumerate(win_rate_per_entry):
        axes[0].text(i, v + 1, f"{v:.1f}%", ha='center', fontweight='bold', fontsize=9)

    axes[1].bar(range(len(profile_keys)), mean_rounds, color=bar_colours,
                edgecolor='black', linewidth=1.2)
    axes[1].set_title('Average Rounds Survived', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Round', fontsize=11)
    axes[1].set_xticks(range(len(profile_keys)))
    axes[1].set_xticklabels(profile_keys, rotation=45, ha='right')
    for i, v in enumerate(mean_rounds):
        axes[1].text(i, v + 0.3, f"{v:.1f}", ha='center', fontweight='bold', fontsize=9)

    bar_width = 0.7
    axes[2].bar(range(len(profile_keys)), fold_rate, width=bar_width,
                color='#95A5A6', label='Fold', edgecolor='black', linewidth=0.5)
    axes[2].bar(range(len(profile_keys)), call_rate, width=bar_width,
                bottom=fold_rate, color='#3498DB', label='Call',
                edgecolor='black', linewidth=0.5)
    axes[2].bar(range(len(profile_keys)), raise_rate, width=bar_width,
                bottom=np.array(fold_rate) + np.array(call_rate),
                color='#E74C3C', label='Raise', edgecolor='black', linewidth=0.5)
    axes[2].set_title('Action Distribution (Fold/Call/Raise)', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Percentage (%)', fontsize=11)
    axes[2].set_xticks(range(len(profile_keys)))
    axes[2].set_xticklabels(profile_keys, rotation=45, ha='right')
    axes[2].legend(loc='upper right', fontsize=10)
    axes[2].set_ylim(0, 105)

    plt.suptitle(
        f'"Red-Blue" Card Tournament Simulation with the "Joker Bomb" Rule\n'
        f'{PLAYER_COUNT} Players, {total_tournaments:,} Tournaments, 9 Playing Profiles',
        fontsize=14, fontweight='bold', y=0.98
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_MAIN, dpi=150, bbox_inches='tight')
    print(f"✓ Chart saved to: {PNG_PLOT_MAIN}")
    if display:
        plt.show()
    plt.close(fig)


def show_bluff_plot(statistics_data, display=True):
    """
    Charts on the effect of bluffing:
    1. Win rate of bluffs vs overall tournament win rate.
    2. Bluff frequency (share of raises) per profile.
    3. Average raise size: honest vs bluff.
    """
    metrics = bluff_metrics(statistics_data)
    profile_keys = list(PROFILE_CHOICES)

    bluff_percent = [metrics[p]['bluff_share_of_raises'] for p in profile_keys]
    avg_honest_raise_value = [metrics[p]['avg_honest_raise_value'] for p in profile_keys]
    avg_raise_bluff = [metrics[p]['avg_raise_bluff'] for p in profile_keys]

    plt.style.use('seaborn-v0_8-darkgrid')
    fig, axes = plt.subplots(1, 3, figsize=(20, 6))

    x = np.arange(len(profile_keys))
    bar_size = 0.35

    value = [metrics[p]['bluff_value'] or 0 for p in profile_keys]
    margin = [metrics[p]['bluff_margin'] or 0 for p in profile_keys]
    axes[0].bar(x, value, yerr=margin, capsize=4, edgecolor='black',
                color=['#28B463' if v > 0 else '#C0392B' for v in value])
    axes[0].axhline(0, color='black', linewidth=1)
    axes[0].set_title('Bluff Value compared with Folding (95% interval)', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Coins per round')
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(profile_keys, rotation=45, ha='right')

    axes[1].bar(x, bluff_percent, color='#9B59B6', edgecolor='black')
    axes[1].set_title('Share of Raises that are Bluffs', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('% of Total Raises')
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(profile_keys, rotation=45, ha='right')
    for i, v in enumerate(bluff_percent):
        axes[1].text(i, v + 0.5, f"{v:.1f}%", ha='center', fontsize=8, fontweight='bold')

    axes[2].bar(x - bar_size/2, avg_honest_raise_value, width=bar_size, label='Honest Raise',
                color='#28B463', edgecolor='black')
    axes[2].bar(x + bar_size/2, avg_raise_bluff, width=bar_size, label='Bluff Raise',
                color='#E74C3C', edgecolor='black')
    axes[2].set_title('Average Raise Size: Honest vs Bluff', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Coins')
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(profile_keys, rotation=45, ha='right')
    axes[2].legend(fontsize=9)

    plt.suptitle('How Bluffing Affects Winning',
                 fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_BLUFFING, dpi=150, bbox_inches='tight')
    print(f"✓ Bluffing chart saved to: {PNG_PLOT_BLUFFING}")
    if display:
        plt.show()
    plt.close(fig)


def show_insight_plot(statistics_data, display=True):
    """
    Extra insight charts beyond bluffing:
    1. How often 'Joker Bomb' (loses outright) and 'Double Joker' (wins outright) occur.
    2. Average size of all raises (honest and bluff) per profile, to show
       each profile's betting aggression.
    3. Scatter: bluffs per 100 appearances vs tournament win rate, to see
       whether profiles that bluff more really do win more.
    """
    metrics = bluff_metrics(statistics_data)
    profile_keys = list(PROFILE_CHOICES)

    profile_colours = {
        'Rock': '#2E86C1', 'Calling_Station': '#28B463', 'Maniac': '#E74C3C',
        'Bomb_Fearer': '#F39C12', 'Trapper': '#9B59B6', 'Pressure_Sensitive': '#1ABC9C',
        'Copycat': '#E67E22', 'Kelly_like': '#34495E', 'Learning_AI': '#C0392B'
    }
    bar_colours = [profile_colours.get(p, '#95A5A6') for p in profile_keys]

    plt.style.use('seaborn-v0_8-darkgrid')
    fig, axes = plt.subplots(1, 3, figsize=(20, 6))

    label_bom = ['Joker Bomb\n(Loses Outright)', 'Double Joker\n(Wins Outright)']
    bomb_values = [statistics_data['bomb_total'], statistics_data['double_joker_total']]
    axes[0].bar(label_bom, bomb_values, color=['#C0392B', '#F1C40F'], edgecolor='black')
    axes[0].set_title('Frequency of Joker Combinations', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Number of Occurrences')
    for i, v in enumerate(bomb_values):
        axes[0].text(i, v + max(bomb_values) * 0.01, f"{v:,}", ha='center', fontweight='bold')

    avg_combined_raise = []
    for p in profile_keys:
        total_sum = statistics_data['honest_raise_sum'][p] + statistics_data['raise_bluff_sum'][p]
        total_count = statistics_data['honest_raise_count'][p] + statistics_data['raise_bluff_count'][p]
        avg_combined_raise.append(total_sum / total_count if total_count > 0 else 0)

    axes[1].bar(range(len(profile_keys)), avg_combined_raise, color=bar_colours, edgecolor='black')
    axes[1].set_title('Average Size of All Raises per Profile', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Coins')
    axes[1].set_xticks(range(len(profile_keys)))
    axes[1].set_xticklabels(profile_keys, rotation=45, ha='right')
    for i, v in enumerate(avg_combined_raise):
        axes[1].text(i, v + 0.5, f"{v:.1f}", ha='center', fontsize=8, fontweight='bold')

    freq_bluff_pct = []
    win_rate_list = []
    for p in profile_keys:
        appearances = statistics_data['appearances'][p]
        attempt = statistics_data['bluff_attempt'][p]
        freq = (attempt / appearances * 100) if appearances > 0 else 0
        freq_bluff_pct.append(freq)
        win_rate_list.append(metrics[p]['tournament_win_rate'])

    for i, p in enumerate(profile_keys):
        axes[2].scatter(freq_bluff_pct[i], win_rate_list[i], s=140,
                         color=bar_colours[i], edgecolor='black', label=p, zorder=3)
        axes[2].annotate(p, (freq_bluff_pct[i], win_rate_list[i]),
                          textcoords="offset points", xytext=(6, 4), fontsize=8)

    if len(profile_keys) > 1:
        coefficient = np.corrcoef(freq_bluff_pct, win_rate_list)[0, 1]
    else:
        coefficient = 0.0

    axes[2].set_title(f'Bluff Frequency vs Tournament Win Rate\n(correlation r = {coefficient:.2f})',
                      fontsize=12, fontweight='bold')
    axes[2].set_xlabel('Bluffs per 100 Appearances')
    axes[2].set_ylabel('Tournament Win Rate (%)')

    plt.suptitle('Further Insights: Joker Bomb, Raise Aggression and Bluffing Correlation',
                 fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(PNG_PLOT_INSIGHT, dpi=150, bbox_inches='tight')
    print(f"✓ Additional insight chart saved to: {PNG_PLOT_INSIGHT}")
    if display:
        plt.show()
    plt.close(fig)

    return coefficient


def show_training_plot(statistics_data, display=True):
    """AI win rate per batch and exploration decay."""
    number, rate, exploration = zip(*statistics_data['training_history'])
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].plot(number, rate, marker='o', markersize=3)
    axes[0].axhline(100 / PLAYER_COUNT, color='black', linestyle='--',
                    label='Random chance per seat')
    axes[0].set(title='AI Win Rate per Training Batch', ylabel='Win rate (%)')
    axes[0].legend()
    axes[1].plot(number, exploration, color='#E67E22')
    axes[1].set(title='Exploration Decay', ylabel='exploration_rate', ylim=(0, None))
    for ax in axes:
        ax.set_xlabel('Tournament (this session)')
        ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(PNG_PLOT_TRAINING, dpi=150)
    print(f"✓ Training curve saved to: {PNG_PLOT_TRAINING}")
    if display:
        plt.show()
    plt.close(fig)


def save_profile_csv(statistics_data, path=CSV_PROFILE_REPORT):
    """
    Saves a full summary per profile (win rate, rounds survived, action
    distribution and bluffing metrics) to a CSV file in 'results/'.
    """
    metrics = bluff_metrics(statistics_data)

    column = [
        'profile', 'appearances', 'wins', 'win_rate_percent',
        'avg_rounds_survived',
        'fold_percent', 'call_percent', 'raise_percent',
        'bluff_attempt', 'bluffs_won', 'bluff_win_rate_percent',
        'bluff_raise_percent', 'avg_honest_raise', 'avg_raise_bluff',
    ]

    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(column)

        for p in PROFILE_CHOICES:
            appearances = statistics_data['appearances'][p]
            wins = statistics_data['profile_wins'][p]
            round_no = statistics_data['total_rounds_survived'][p]
            action = statistics_data['total_actions'][p]

            win_rate = (wins / appearances * 100) if appearances > 0 else 0
            mean_rounds = (round_no / appearances) if appearances > 0 else 0
            total_actions = action['fold'] + action['call'] + action['raise']
            fold_pct = (action['fold'] / total_actions * 100) if total_actions > 0 else 0
            call_pct = (action['call'] / total_actions * 100) if total_actions > 0 else 0
            raise_pct = (action['raise'] / total_actions * 100) if total_actions > 0 else 0

            m = metrics[p]

            writer.writerow([
                p, appearances, wins, round(win_rate, 2),
                round(mean_rounds, 2),
                round(fold_pct, 2), round(call_pct, 2), round(raise_pct, 2),
                m['bluff_attempt'], m['bluffs_won'], round(m['bluff_win_rate'], 2),
                round(m['bluff_share_of_raises'], 2),
                round(m['avg_honest_raise_value'], 2), round(m['avg_raise_bluff'], 2),
            ])

    print(f"✓ Profile report (CSV) saved to: {path}")


def save_bluff_csv(statistics_data, path=CSV_BLUFF_REPORT):
    """
    Saves the table comparing bluffing with overall performance, plus a global
    summary, to a CSV file in 'results/'.
    """
    metrics = bluff_metrics(statistics_data)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'profile', 'bluff_attempt', 'bluffs_won', 'bluff_win_rate_percent',
            'tournament_win_rate_percent', 'bluff_value_coins', 'margin_95'
        ])

        for p in PROFILE_CHOICES:
            m = metrics[p]
            v = m['bluff_value']
            writer.writerow([
                p, m['bluff_attempt'], m['bluffs_won'],
                round(m['bluff_win_rate'], 2), round(m['tournament_win_rate'], 2),
                '' if v is None else round(v, 2),
                '' if v is None else round(m['bluff_margin'], 2),
            ])

        total_bluff = sum(statistics_data['bluff_attempt'].values())
        total_bluffs_won = sum(statistics_data['bluffs_won'].values())
        win_rate_global = (total_bluffs_won / total_bluff * 100) if total_bluff > 0 else 0

        writer.writerow([])
        writer.writerow(['GLOBAL_SUMMARY', '', '', '', '', ''])
        writer.writerow(['total_bluff_attempt', total_bluff])
        writer.writerow(['total_bluffs_won', total_bluffs_won])
        writer.writerow(['global_bluff_win_rate_percent', round(win_rate_global, 2)])
        writer.writerow(['bomb_total', statistics_data['bomb_total']])
        writer.writerow(['double_joker_total (double joker)', statistics_data['double_joker_total']])
        writer.writerow(['bomb_tie_total (pot refunded, no winner)', statistics_data['bomb_tie_total']])

    print(f"✓ Bluff report (CSV) saved to: {path}")


def save_history_csv(statistics_data, path=os.path.join(RESULTS_DIR, 'training_history.csv')):
    """AI win rate and exploration per batch (used by the dashboard)."""
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['tournament', 'win_rate_percent', 'exploration'])
        writer.writerows(statistics_data['training_history'])
