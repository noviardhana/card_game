"""The `experiment` command: bomb, duel, opponent, stake, rate."""
import argparse
from .config import positive_int
import csv
import os
import random
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from . import cards
from .agents import MLAgent
from .training import AGGRESSIVE, OPPONENTS, PASSIVE, train, test_mode, tournaments, measure
from .storage import load_model_file
from .config import *

matplotlib.use('Agg')


FOLDER = os.path.join(RESULTS_DIR, 'experiments')


def save_csv(name, column, rows):
    path = os.path.join(FOLDER, name + '.csv')
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(column)
        w.writerows(rows)
    print('  ' + ' | '.join(column))
    for b in rows:
        print('  ' + ' | '.join(str(x) for x in b))
    print(f"  ✓ {path}")


def save_png(fig, name):
    path = os.path.join(FOLDER, name + '.png')
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"  ✓ {path}")


def bar_figure(name, label, value, margin, heading, x_axis):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(label, value, yerr=margin, capsize=5, color='#3498DB', edgecolor='black')
    ax.axhline(0, color='black', linewidth=1)
    ax.set(title=heading, xlabel=x_axis, ylabel='AI profit (coins per round)')
    save_png(fig, name)


def bomb_experiment(args):
    original = cards.calculate_score

    def without_bomb(red, blue):
        # Joker + 10 treated like an ordinary Joker: card x 2
        if {red, blue} == {'Joker', 10}:
            return 20
        return original(red, blue)

    label, rows, distribution = ['With Bomb', 'Without Bomb'], [], []
    try:
        for name, func in zip(label, (original, without_bomb)):
            cards.calculate_score = func      # used by the round engine and win_chance
            mean_value, margin, action = measure(train(args.train), args.test)
            distribution.append(action)
            for group, d in action.items():
                rows.append([name, group, round(mean_value, 2), round(margin, 2)]
                             + [round(d[a], 1) for a in AVAILABLE_ACTIONS])
    finally:
        cards.calculate_score = original

    save_csv('joker_bomb', ['rules', 'blue_card', 'profit_all_rounds', 'margin_95',
                             'fold_%', 'call_%', 'raise_%'], rows)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    x = np.arange(len(AVAILABLE_ACTIONS))
    for ax, group, heading in zip(axes, ('all', 'risky'),
                                   ('All cards', 'Blue = Joker or 10')):
        for k, (name, d) in enumerate(zip(label, distribution)):
            ax.bar(x + (k - 0.5) * 0.4, [d[group][a] for a in AVAILABLE_ACTIONS],
                   width=0.4, label=name)
        ax.set(title=heading, xticks=x, xticklabels=AVAILABLE_ACTIONS)
        ax.legend()
    axes[0].set_ylabel('AI actions (%)')
    save_png(fig, 'joker_bomb')


def duel_experiment(args):
    agent = load_model_file() if os.path.exists(AI_MODEL_PATH) else None
    if agent is None:
        print(f"  Model unavailable; training a temporary AI ({args.train:,} tournaments)")
        agent = train(args.train)

    name = list(PROFILE_CHOICES)
    n = len(name)
    matrix = np.full((n, n), np.nan)
    with test_mode(agent):
        for i in range(n):
            for j in range(i + 1, n):
                random.seed(i * 100 + j)
                points = 0.0
                for _ in range(args.duel):
                    champions = tournaments([name[i], name[j]], agent)
                    points += 0.5 if len(champions) == 2 else float(champions[0] == 0)
                matrix[i, j] = 100 * points / args.duel
                matrix[j, i] = 100 - matrix[i, j]

    save_csv('duel', ['profile'] + name,
               [[p] + ['-' if np.isnan(v) else round(float(v), 1) for v in matrix[i]]
                for i, p in enumerate(name)])
    fig, ax = plt.subplots(figsize=(9, 7.5))
    image = ax.imshow(matrix, cmap='RdYlGn', vmin=0, vmax=100)
    ax.set(xticks=range(n), yticks=range(n), yticklabels=name,
           title=f'Win rate of row against column (%), {args.duel:,} duels')
    ax.set_xticklabels(name, rotation=45, ha='right')
    for i in range(n):
        for j in range(n):
            if i != j:
                ax.text(j, i, f'{matrix[i, j]:.0f}', ha='center', va='center')
    fig.colorbar(image, ax=ax)
    save_png(fig, 'duel_heatmap')


def opponent_experiment(args):
    group = {'Passive': PASSIVE, 'Aggressive': AGGRESSIVE}
    matrix, rows = np.zeros((2, 2)), []
    for i, (origin, training_opponents) in enumerate(group.items()):
        agent = train(args.train, opponents=training_opponents)
        for j, (destination, test_opponents) in enumerate(group.items()):
            mean_value, margin, _ = measure(agent, args.test, opponents=test_opponents)
            matrix[i, j] = mean_value
            rows.append([origin, destination, round(mean_value, 2), round(margin, 2)])
    save_csv('new_opponents', ['trained_against', 'tested_against', 'profit', 'margin_95'], rows)
    fig, ax = plt.subplots(figsize=(6, 5))
    fig.colorbar(ax.imshow(matrix, cmap='viridis'), ax=ax, label='Coins per round')
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=list(group),
           yticklabels=list(group), xlabel='Tested against',
           ylabel='Trained against', title='AI Generalisation')
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f'{matrix[i, j]:+.1f}', ha='center', va='center',
                    color='white', fontweight='bold',
                    bbox={'facecolor': 'black', 'alpha': 0.5})
    save_png(fig, 'new_opponents')


def stake_experiment(args):
    items, rows = [25, 50, 100, 200], []
    for coins in items:
        agent = train(args.train, starting_coins=coins)
        mean_value, m, _ = measure(agent, args.test, coins=coins)
        random.seed(2)
        wins = 0.0
        with test_mode(agent):
            for _ in range(args.duel):
                profile = [random.choice(OPPONENTS) for _ in range(PLAYER_COUNT)]
                seat = random.randrange(PLAYER_COUNT)
                profile[seat] = 'Learning_AI'
                champions = tournaments(profile, agent, coins)
                wins += (seat in champions) / len(champions)
        rows.append([coins, round(mean_value, 2), round(m, 2),
                      round(100 * wins / args.duel, 1)])
    save_csv('starting_stake', ['starting_coins', 'profit', 'margin_95', 'tournament_win_rate_%'], rows)
    # The chart uses win rate: profit in coins naturally grows with the stake
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar([str(k) for k in items], [b[3] for b in rows], color='#3498DB',
           edgecolor='black')
    ax.set(title='Effect of starting stake', xlabel='Starting coins',
           ylabel='AI tournament win rate (%)')
    save_png(fig, 'starting_stake')


def rate_experiment(args):
    items, rows, value, margin = [0.001, 0.01, 0.05, 0.2], [], [], []
    for rate in items:
        mean_value, m, _ = measure(train(args.train, learning_rate=rate), args.test)
        value.append(mean_value)
        margin.append(m)
        rows.append([rate, round(mean_value, 2), round(m, 2)])
    save_csv('learning_rate', ['learning_rate', 'profit', 'margin_95'], rows)
    bar_figure('learning_rate', [str(x) for x in items], value, margin,
                  'Effect of learning_rate', 'learning_rate')


ALL_EXPERIMENTS = {'bomb': bomb_experiment, 'duel': duel_experiment, 'opponent': opponent_experiment,
         'stake': stake_experiment, 'rate': rate_experiment}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('name', nargs='*', help=' / '.join(ALL_EXPERIMENTS) + ' (empty = all)')
    parser.add_argument('--train', type=positive_int, default=20000,
                        help='training tournaments per condition')
    parser.add_argument('--test', type=positive_int, default=50000,
                        help='test rounds per condition')
    parser.add_argument('--duel', type=positive_int, default=2000,
                        help='tournaments per pairing (duel) / per stake')
    parser.add_argument('--quick', action='store_true', help='small sizes for a trial run')
    args = parser.parse_args()
    invalid = [x for x in args.name if x not in ALL_EXPERIMENTS]
    if invalid:
        parser.error(f"unknown experiment: {', '.join(invalid)}")
    if args.quick:
        args.train, args.test, args.duel = 1000, 5000, 200
    args.test = max(2, args.test)

    os.makedirs(FOLDER, exist_ok=True)
    for name in args.name or ALL_EXPERIMENTS:
        print(f"\n=== {name.upper()} ===", flush=True)
        ALL_EXPERIMENTS[name](args)
