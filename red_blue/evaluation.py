"""The `evaluate` command: AI profit per round against baseline strategies."""
from .agents import MLAgent
from .config import *
from .config import positive_int
from .storage import load_model_file
from .engine import play_round
import argparse
import csv
import os
import random
import matplotlib.pyplot as plt
import numpy as np

class FixedAgent(MLAgent):
    """Baseline: always picks the same action."""
    def __init__(self, action):
        super().__init__(action, exploration_rate=0)
        self.action = action

    def choose_action(self, state, legal=AI_ACTIONS):
        return self.action

    def learn(self, *args):
        pass


SCENARIOS = {
    '100 coins, round 10, neutral trend': {},
    '25 coins': {'coins': 25},
    '50 coins': {'coins': 50},
    'Rounds 1-5': {'round_number': (1, 5)},
    'Aggressive trend': {'trend_name': 'aggressive'},
    'Passive trend': {'trend_name': 'passive'},
}


def test_run(agent, round_count, coins=STARTING_COINS, round_number=(10, 10), trend_name='neutral'):
    """Returns the AI's profit or loss for each round."""
    opponents = [p for p in PROFILE_CHOICES if p != 'Learning_AI']
    result = []
    for number in range(round_count):
        random.seed(number)                   # same table and cards for every agent
        profile = [random.choice(opponents) for _ in range(PLAYER_COUNT)]
        seat = random.randrange(PLAYER_COUNT)
        profile[seat] = 'Learning_AI'
        red = random.sample(BASE_DECK, PLAYER_COUNT)
        blue = random.sample(BASE_DECK, PLAYER_COUNT)
        before = random.randrange(PLAYER_COUNT)
        round_index = random.randint(*round_number)
        agent.start_table()
        r = play_round(profile, [coins] * PLAYER_COUNT,
                            [True] * PLAYER_COUNT, red, blue, agent,
                            round_index, trend_name, previous_first=before)
        result.append(r['profit'][seat])
    return result


def summarise(x):
    n = len(x)
    mean_value = sum(x) / n
    var = sum((v - mean_value) ** 2 for v in x) / (n - 1)
    return mean_value, 1.96 * (var / n) ** 0.5


def save_results(recap, folder=RESULTS_DIR):
    """
    Saves the evaluation to evaluation.csv and evaluation.png.
    recap: {scenario: {strategy: (mean, half of the 95% interval)}}
    """
    os.makedirs(folder, exist_ok=True)
    path_csv = os.path.join(folder, 'evaluation.csv')
    with open(path_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['scenario', 'strategy', 'coins_per_round', 'margin_95'])
        for name, data in recap.items():
            for strategy, (mean_value, margin) in data.items():
                w.writerow([name, strategy, round(mean_value, 2), round(margin, 2)])

    x = np.arange(len(recap))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    colour = {'AI': '#C0392B', 'Always call': '#2C6FBB', 'Always fold': '#A8B0B8'}
    for offset, (strategy, w_) in zip((-0.27, 0, 0.27), colour.items()):
        ax.bar(x + offset, [d[strategy][0] for d in recap.values()], 0.27,
               yerr=[d[strategy][1] for d in recap.values()], label=strategy, color=w_)
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace(', ', '\n') for n in recap], fontsize=8)
    ax.set(title='Six-Scenario Evaluation', ylabel='coins/round')
    ax.legend(ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.18))
    path_png = os.path.join(folder, 'evaluation.png')
    fig.savefig(path_png, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"\n✓ Chart saved to: {path_png}")
    print(f"✓ CSV saved to: {path_csv}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rounds', type=positive_int, default=20000)
    parser.add_argument('--model', default=AI_MODEL_PATH)
    args = parser.parse_args()
    n = max(2, args.rounds)

    agent = load_model_file(args.model)
    if agent is None:
        raise SystemExit(1)
    agent.exploration_rate = 0.0
    agent.frozen = True                         # do not learn while being tested
    BLUFF_CHANCE['Learning_AI'] = 0.0

    recap = {}
    for name, options in SCENARIOS.items():
        base_result = test_run(agent, n, **options)
        print(f"\n=== {name} ===")
        recap[name] = {'AI': summarise(base_result)}
        print("AI           : {:+.2f} ± {:.2f} coins/round".format(*recap[name]['AI']))
        for action in ('call', 'fold'):
            baseline = test_run(FixedAgent(action), n, **options)
            recap[name]['Always ' + action] = summarise(baseline)
            print("Always {:<6}: {:+.2f} ± {:.2f} coins/round".format(
                action, *recap[name]['Always ' + action]))
            print("  AI - base  : {:+.2f} ± {:.2f}".format(
                *summarise([a - b for a, b in zip(base_result, baseline)])))

    save_results(recap)
