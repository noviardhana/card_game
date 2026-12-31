"""Tabular Q-Learning agent."""
import os
import pickle
import random
from collections import deque

import numpy as np

from ..cards import win_chance
from ..config import *
from ..storage import load_model_file

class MLAgent:
    """
    Epsilon-greedy Q-Learning agent that chooses to fold, call or raise.
    Includes model saving and statistics tracking.
    """

    frozen = False      # True while being tested: no learning

    def __init__(self, name, learning_rate=0.01, exploration_rate=0.3,
                 exploration_decay=0.999995, exploration_min=0.05):
        self.name = name
        self.version = MODEL_VERSION
        self.q_table = {}
        self.learning_rate = learning_rate
        self.exploration_rate = exploration_rate
        self.exploration_decay = exploration_decay
        self.exploration_min = exploration_min

        # Statistics tracking
        self.total_decisions = 0
        self.total_reward = 0
        self.decisions_per_state = {}
        self.reward_per_action = {a: deque(maxlen=20000) for a in AI_ACTIONS}

    def _ensure_state(self, state):
        """Initialises the Q-table entry for a new state."""
        if state not in self.q_table:
            self.q_table[state] = {action: 0.0 for action in AI_ACTIONS}
            self.decisions_per_state[state] = {action: 0 for action in AI_ACTIONS}

    def get_state(self, red_card, blue_card, opponent_reds, pot,
                       call_price, coins_left, opponent_ids=None):
        """
        State: WinChance_Coins_PotOdds_OpponentCount.
        Uses legitimate information only: own cards and opponents' Red cards.
        """
        chance = win_chance(red_card, blue_card, opponent_reds)
        name = ('VeryWeak', 'Weak', 'Medium', 'Strong', 'VeryStrong')
        category = name[sum(chance >= b for b in (0.1, 0.25, 0.45, 0.7))]
        coins = 'Low' if coins_left <= 30 else 'Moderate' if coins_left <= 80 else 'High'
        odds = call_price / (pot + call_price) if call_price > 0 else 0
        price = 'Cheap' if odds <= 0.2 else 'Fair' if odds <= 0.4 else 'Expensive'
        n = len(opponent_reds)
        opponents = 'L1' if n <= 1 else 'L23' if n <= 3 else 'L4'
        return f"{category}_{coins}_{price}_{opponents}"

    def choose_action(self, state, legal=AI_ACTIONS):
        """Epsilon-greedy over the legal actions."""
        total = self.decisions_per_state.get(state, {})
        if random.random() < self.exploration_rate:
            # Exploration favours the action with the fewest samples
            return min(legal, key=lambda a: (total.get(a, 0), random.random()))

        tried = [a for a in legal if total.get(a, 0) > 0]
        if self.exploration_rate > 0:
            untried = [a for a in legal if a not in tried]
            if untried:
                return random.choice(untried)
        if not tried:
            return 'fold'      # state never trained
        return max(tried, key=self.q_table[state].get)

    def learn(self, state, action, reward):
        """Q update: sample average, then a fixed rate of at least learning_rate."""
        self._ensure_state(state)
        self.decisions_per_state[state][action] += 1
        rate = max(self.learning_rate, 1 / self.decisions_per_state[state][action])
        self.q_table[state][action] += rate * (reward - self.q_table[state][action])

        self.total_decisions += 1
        self.total_reward += reward
        self.reward_per_action[action].append(reward)

    # --- Hooks called by the game engine ---
    def start_table(self):
        """Called when sitting down at a new table."""

    def observe(self, seat, action):
        """Called for every public action at the table."""

    def end_round(self, decisions):
        """decisions: list of (seat, state, action, legal, reward)."""
        if self.frozen:
            return
        for _, state, action, _, reward in decisions:
            self.learn(state, action, reward)
            self.decay_exploration()

    def decay_exploration(self):
        """Decays exploration_rate towards exploration_min."""
        if self.exploration_rate > self.exploration_min:
            self.exploration_rate *= self.exploration_decay

    def save_model(self, path=AI_MODEL_PATH):
        """Saves the AI model to a pickle file."""
        path = path_model(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump(self, f)
        print(f"✓ AI model saved to: {path}")

    @staticmethod
    def load_model_file(path=AI_MODEL_PATH):
        """Loads an AI model (including old-format models)."""
        return load_model_file(path)

    def get_statistics(self):
        """Returns the agent's learning statistics."""
        avg_reward = self.total_reward / self.total_decisions \
                    if self.total_decisions > 0 else 0

        avg_reward_per_action = {}
        for action in AI_ACTIONS:
            rewards = self.reward_per_action[action]
            avg_reward_per_action[action] = np.mean(rewards) if rewards else 0

        return {
            'total_decisions': self.total_decisions,
            'total_reward': self.total_reward,
            'avg_reward': avg_reward,
            'exploration_rate': self.exploration_rate,
            'avg_reward_per_action': avg_reward_per_action,
            'num_states': len(self.q_table)
        }
