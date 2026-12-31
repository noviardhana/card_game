"""Advanced agents: multi-agent, agent comparison and DQN tuning."""
from .agents import DQNAgent, MLAgent, OpponentModelAgent
from .config import RESULTS_DIR, PLAYER_COUNT, positive_int
from .training import OPPONENTS, train, tournaments, measure_sessions
from .storage import back_up_model
import random
import argparse
import csv
import os
from functools import partial
import numpy as np
from multiprocessing import Pool

def train_multi_agent(total, n_agents=4, factory=MLAgent, seed=1):
    """
    Independent learners: each agent has its own model and faces other agents
    that are also changing. The remaining seats go to rule-based players.

    Returns (agent_list, champion_count_per_agent).
    """
    if not 2 <= n_agents <= PLAYER_COUNT:
        raise ValueError(f"n_agents must be from 2 to {PLAYER_COUNT}")
    random.seed(seed)
    items = [factory(f'Agent{i}') for i in range(n_agents)]
    champions = [0.0] * n_agents
    for _ in range(total):
        seat = random.sample(range(PLAYER_COUNT), n_agents)
        profile = [random.choice(OPPONENTS) for _ in range(PLAYER_COUNT)]
        for k in seat:
            profile[k] = 'Learning_AI'
        winner = tournaments(profile, dict(zip(seat, items)))
        for i, k in enumerate(seat):
            if k in winner:
                champions[i] += 1 / len(winner)
    return items, champions


# two-sided 95% t values for degrees of freedom 1..9
AGENT_HELP = """Trains the advanced agents.

  python main.py agent dqn        Deep Q-Network        -> ai_model_dqn.pkl
  python main.py agent opponent   Opponent modelling    -> ai_model_opponent.pkl
  python main.py agent marl       Multi-agent RL        -> ai_model_marl_N.pkl
  python main.py agent compare    Train all and compare (CSV table)"""
TUNING_HELP = """Tunes the DQN and compares it with Q-Learning over several seeds.

Stage 1: each configuration is trained and scored on validation data.
Stage 2: the best DQN, the default DQN and Q-Learning are retrained with new
         seeds, then scored on test data not used before.

Usage: python main.py tune [--tournaments 20000] [--seed 5] [--quick]"""
T95 = (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26)
CLASSES = {'q': MLAgent, 'dqn': DQNAgent, 'opponent': OpponentModelAgent}


def save(agent, path):
    back_up_model(path)
    agent.save_model(path)


def train_one(kind, args, seed):
    if kind == 'marl':
        items, champions = train_multi_agent(args.tournaments, args.agents, seed=seed)
        for i, agent in enumerate(items):
            if seed == 1:
                save(agent, f'ai_model_marl_{i}.pkl')
            print(f"  {agent.name}: champion of {100 * champions[i] / args.tournaments:.1f}% of tournaments")
        return items[max(range(len(items)), key=champions.__getitem__)]
    factory = partial(DQNAgent, seed=seed) if kind == 'dqn' else CLASSES[kind]
    agent = train(args.tournaments, seed=seed, factory=factory)
    if kind != 'q' and seed == 1:        # the main ai_model.pkl is not changed
        save(agent, f'ai_model_{kind}.pkl')
    return agent


# delete this file if the game or agent code changes
CACHE = os.path.join(RESULTS_DIR, 'tuning_cache.csv')

CANDIDATES = {
    'default': {},
    'low_lr': {'learning_rate': 0.0003},
    'high_lr': {'learning_rate': 0.003},
    'neuron_32': {'neuron': 32},
    'neuron_128': {'neuron': 128},
    'batch_256': {'batch': 256},
    'frequent_training': {'train_every': 2},
    'fast_exploration_decay': {'exploration_decay': 0.99998},
}
# two-sided 95% t values for degrees of freedom 1..9


def single(tasks):
    """Trains one agent and returns its average profit."""
    name, seed, tournaments, sessions, start = tasks
    factory = MLAgent if name == 'q' else partial(DQNAgent, seed=seed, **CANDIDATES[name])
    agent = train(tournaments, seed=seed, factory=factory)
    return name, seed, measure_sessions(agent, sessions, start=start)[0]


def run(pool, name, seeds, tournaments, sessions, start):
    """Runs the tasks; those already cached are not repeated."""
    tasks = [(n, s, tournaments, sessions, start) for n in name for s in seeds]
    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding='utf-8') as f:
            cache = {tuple(b[:-1]): float(b[-1]) for b in csv.reader(f)}
    key_of = lambda t: tuple(str(x) for x in t)
    for n, s, profit in pool.imap(single, [t for t in tasks if key_of(t) not in cache]):
        print(f"  {n:<24} seed {s:<4} {profit:+.2f}", flush=True)
        t = (n, s, tournaments, sessions, start)
        cache[key_of(t)] = profit
        with open(CACHE, 'a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow([*t, profit])
    return {n: [cache[key_of(t)] for t in tasks if t[0] == n] for n in name}


def save_table(file_name, column, rows):
    path = os.path.join(RESULTS_DIR, file_name)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(column)
        w.writerows(rows)
    print(f"✓ {path}")


def main_agent():
    parser = argparse.ArgumentParser(description=AGENT_HELP,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kind', choices=['dqn', 'opponent', 'marl', 'compare'])
    parser.add_argument('--tournaments', type=positive_int, default=20000)
    parser.add_argument('--agents', type=int, default=4, choices=range(2, 9),
                        help='number of agents for marl')
    parser.add_argument('--sessions', type=positive_int, default=2000,
                        help='test sessions (30 rounds per session)')
    parser.add_argument('--seed', type=int, default=3, choices=range(2, 11),
                        help='number of training seeds')
    args = parser.parse_args()

    rows = []
    for kind in ['q', 'opponent', 'dqn', 'marl'] if args.kind == 'compare' else [args.kind]:
        print(f"\n=== {kind.upper()}: {args.tournaments:,} tournaments ===", flush=True)
        value = []
        for seed in range(1, args.seed + 1):
            agent = train_one(kind, args, seed)
            # test data kept separate from the data used for tuning
            value.append(measure_sessions(agent, max(2, args.sessions), start=2_000_000)[0])
            print(f"  seed {seed}: {value[-1]:+.2f}", flush=True)
        mean_value = float(np.mean(value))
        margin = float(T95[len(value) - 2] * np.std(value, ddof=1) / len(value) ** 0.5)
        print(f"  Profit against rule-based players: {mean_value:+.2f} ± {margin:.2f} coins/round")
        rows.append([kind, args.tournaments, args.seed, round(mean_value, 2), round(margin, 2)])

    if args.kind == 'compare':
        path = os.path.join(RESULTS_DIR, 'agent_comparison.csv')
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['agent', 'training_tournaments', 'seed_count', 'profit', 'margin_95'])
            w.writerows(rows)
        print(f"\n✓ {path}")


def main_tuning():
    p = argparse.ArgumentParser(description=TUNING_HELP,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--tournaments', type=positive_int, default=20000)
    p.add_argument('--seed', type=int, default=5, choices=range(2, 11),
                   help='number of seeds for stage 2')
    p.add_argument('--sessions', type=positive_int, default=1000)
    p.add_argument('--quick', action='store_true')
    a = p.parse_args()
    if a.quick:
        a.tournaments, a.seed, a.sessions = 500, 2, 50
    a.sessions = max(2, a.sessions)

    with Pool() as pool:
        print("Stage 1: validation")
        val = run(pool, list(CANDIDATES), (1, 2), a.tournaments, a.sessions, 0)
        save_table('dqn_tuning.csv', ['configuration', 'validation_profit'],
               [[n, round(float(np.mean(v)), 2)] for n, v in val.items()])
        best = max(val, key=lambda n: np.mean(val[n]))
        print(f"Best: {best}\n\nStage 2: test")
        name = list(dict.fromkeys(['q', 'default', best]))
        test_run = run(pool, name, range(100, 100 + a.seed), a.tournaments,
                       a.sessions, 1_000_000)

    label = {'q': 'Q-Learning', 'default': 'Default DQN'}
    rows = []
    for n, v in test_run.items():
        margin = T95[len(v) - 2] * np.std(v, ddof=1) / len(v) ** 0.5
        rows.append([label.get(n, f'DQN {n}'), len(v), round(float(np.mean(v)), 2),
                      round(float(margin), 2)])
        print(f"{rows[-1][0]:<30} {rows[-1][2]:+.2f} ± {rows[-1][3]:.2f}")
    save_table('seed_comparison.csv', ['agent', 'seed_count', 'profit', 'margin_95'], rows)
