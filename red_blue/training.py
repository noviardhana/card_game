"""Trains and tests agents."""
import random
from contextlib import contextmanager

import numpy as np

from .agents import MLAgent
from .engine import play_table
from .engine import play_round
from .config import *

OPPONENTS = [p for p in PROFILE_CHOICES if p != 'Learning_AI']
PASSIVE = ['Rock', 'Calling_Station', 'Bomb_Fearer', 'Pressure_Sensitive']
AGGRESSIVE = ['Maniac', 'Trapper', 'Copycat', 'Kelly_like']
MAX_ROUNDS = 1000      # safeguard so a tournament always ends


def tournaments(profile, agent, starting_coins=STARTING_COINS):
    """One tournament. Returns the list of champion seats (more than one = tie)."""
    n = len(profile)
    coins, active = [starting_coins] * n, [True] * n
    first_seat = random.randrange(n) - 1
    for _ in play_table(profile, coins, active, agent, first_seat, MAX_ROUNDS):
        pass
    remaining = [i for i in range(n) if active[i]]
    most = max(coins[i] for i in remaining)
    return [i for i in remaining if coins[i] == most]


def train(n_games, opponents=OPPONENTS, starting_coins=STARTING_COINS, learning_rate=None, seed=1,
          factory=MLAgent):
    """Trains a new AI: 1 AI seat against 7 opponents from the `opponents` list."""
    random.seed(seed)
    options = {} if learning_rate is None else {'learning_rate': learning_rate}
    agent = factory('Experiment', **options)
    for _ in range(n_games):
        profile = [random.choice(opponents) for _ in range(PLAYER_COUNT)]
        profile[random.randrange(PLAYER_COUNT)] = 'Learning_AI'
        tournaments(profile, agent, starting_coins)
    return agent


@contextmanager
def test_mode(agent):
    """The AI does not learn, explore or bluff (as in evaluation)."""
    previous = agent.exploration_rate, BLUFF_CHANCE['Learning_AI']
    agent.exploration_rate = 0.0
    BLUFF_CHANCE['Learning_AI'] = 0.0
    agent.frozen = True
    try:
        yield
    finally:
        del agent.frozen
        agent.exploration_rate, BLUFF_CHANCE['Learning_AI'] = previous


def measure(agent, n_games, opponents=OPPONENTS, coins=STARTING_COINS):
    """
    Per-round test with a fixed seed. Returns the AI's mean profit, 95% margin
    and action distribution (all cards, and when Blue is Joker/10).
    """
    profit = []
    action = {'all': dict.fromkeys(AVAILABLE_ACTIONS, 0),
            'risky': dict.fromkeys(AVAILABLE_ACTIONS, 0)}
    n = PLAYER_COUNT
    with test_mode(agent):
        for number in range(n_games):
            random.seed(10_000_000 + number)
            profile = [random.choice(opponents) for _ in range(n)]
            seat = random.randrange(n)
            profile[seat] = 'Learning_AI'
            red = random.sample(BASE_DECK, n)
            blue = random.sample(BASE_DECK, n)
            r = play_round(profile, [coins] * n, [True] * n, red, blue,
                                agent, 10, 'neutral',
                                previous_first=random.randrange(n))
            profit.append(r['profit'][seat])
            for a in r['action'][seat]:
                action['all'][a] += 1
                if blue[seat] in ('Joker', 10):
                    action['risky'][a] += 1
    for k, v in action.items():
        total = sum(v.values()) or 1
        action[k] = {a: 100 * x / total for a, x in v.items()}
    margin = 1.96 * np.std(profit, ddof=1) / len(profit) ** 0.5
    return float(np.mean(profit)), float(margin), action


def measure_sessions(agent, sessions=2000, round_no=30, opponents=OPPONENTS, start=0):
    """
    Test with a fixed table for `round_no` rounds, so the opponent model has
    time to observe. Coins reset each round. The 95% interval is between
    sessions.
    """
    n = PLAYER_COUNT
    mean_value = []
    with test_mode(agent):
        for number in range(start, start + sessions):
            rng_state = random.Random(number)
            profile = [rng_state.choice(opponents) for _ in range(n)]
            seat = rng_state.randrange(n)
            profile[seat] = 'Learning_AI'
            agent.start_table()
            total, trend, first_seat = 0, 'neutral', rng_state.randrange(n)
            for r_ke in range(1, round_no + 1):
                random.seed(20_000_000 + number * 1000 + r_ke)
                r = play_round(profile, [STARTING_COINS] * n, [True] * n,
                                  random.sample(BASE_DECK, n),
                                  random.sample(BASE_DECK, n),
                                  agent, r_ke, trend, previous_first=first_seat)
                trend, first_seat = r['trend'], r['first_seat']
                total += r['profit'][seat]
            mean_value.append(total / round_no)
    margin = 1.96 * np.std(mean_value, ddof=1) / len(mean_value) ** 0.5
    return float(np.mean(mean_value)), float(margin)
