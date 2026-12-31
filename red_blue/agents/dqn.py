"""A small NumPy-based Deep Q-Network (no extra dependencies)."""
import random

import numpy as np

from ..cards import blue_value, win_chance
from ..config import AI_ACTIONS
from .q_learning import MLAgent

N_FEATURES = 9
REWARD_SCALE = 100.0


class DQNAgent(MLAgent):
    """
    A 9-64-64-5 network with a replay buffer and target network.

    Within a round, consecutive decisions are linked by bootstrapping from the
    target network; the last decision receives the round's profit or loss.
    The loss is MSE (not Huber) because the aim is the expected value of a
    long-tailed reward.
    """

    def __init__(self, name, learning_rate=0.001, memory_size=50000,
                 batch=64, train_every=4, sync_every=500, seed=0, neuron=64,
                 **options):
        super().__init__(name, learning_rate=learning_rate, **options)
        self.rng = np.random.default_rng(seed)
        size_value = (N_FEATURES, neuron, neuron, len(AI_ACTIONS))
        self.weights = []
        for in_size, out_size in zip(size_value, size_value[1:]):
            self.weights += [self.rng.normal(0, (2 / in_size) ** 0.5, (in_size, out_size)),
                           np.zeros(out_size)]
        self.weights[-2] *= 0.1
        self.target = [w.copy() for w in self.weights]
        self.adam_m = [np.zeros_like(w) for w in self.weights]
        self.adam_v = [np.zeros_like(w) for w in self.weights]
        self.step_count = 0
        self.memory, self.memory_size, self.write_pos = [], memory_size, 0
        self.batch, self.train_every, self.sync_every = batch, train_every, sync_every

    def __getstate__(self):
        # The replay buffer is for training only; it is not saved
        return {**self.__dict__, 'memory': [], 'write_pos': 0}

    def get_state(self, red_card, blue_card, opponent_reds, pot,
                       call_price, coins_left, opponent_ids=None):
        return np.array([
            win_chance(red_card, blue_card, opponent_reds),
            blue_value(red_card) / 11, blue_value(blue_card) / 11,
            red_card == 'Joker', blue_card == 'Joker',
            min(coins_left / 200, 4), min(pot / 400, 4),
            call_price / (pot + call_price) if call_price > 0 else 0,
            len(opponent_reds) / 7,
        ], dtype=float)

    @staticmethod
    def _forward(weights, x):
        layer_outputs = [x]
        for k in range(0, len(weights) - 2, 2):
            layer_outputs.append(np.maximum(layer_outputs[-1] @ weights[k] + weights[k + 1], 0))
        return layer_outputs, layer_outputs[-1] @ weights[-2] + weights[-1]

    def choose_action(self, state, legal=AI_ACTIONS):
        if random.random() < self.exploration_rate:
            return random.choice(legal)
        q = self._forward(self.weights, state)[1]
        return max(legal, key=lambda a: q[AI_ACTIONS.index(a)])

    def end_round(self, decisions):
        if self.frozen:
            return
        by_seat = {}
        for seat, *data in decisions:
            by_seat.setdefault(seat, []).append(data)
        for sequence in by_seat.values():
            for k, (state, action, _, reward) in enumerate(sequence):
                is_last = k == len(sequence) - 1
                resume = np.zeros(N_FEATURES) if is_last else sequence[k + 1][0]
                mask_array = np.array([not is_last and a in sequence[k + 1][2] for a in AI_ACTIONS])
                self._remember((state, AI_ACTIONS.index(action),
                             (reward - (0 if is_last else sequence[k + 1][3])) / REWARD_SCALE, resume, mask_array))
                self.total_decisions += 1
                self.total_reward += reward
                self.reward_per_action[action].append(reward)
                self.decay_exploration()
                if self.total_decisions % self.train_every == 0:
                    self._train_batch()

    def _remember(self, transition):
        if len(self.memory) < self.memory_size:
            self.memory.append(transition)
        else:
            self.memory[self.write_pos] = transition
        self.write_pos = (self.write_pos + 1) % self.memory_size

    def _train_batch(self):
        if len(self.memory) < 1000:
            return
        chosen_idx = self.rng.integers(len(self.memory), size=self.batch)
        s, a, r, s2, mask_array = map(np.array, zip(*(self.memory[i] for i in chosen_idx)))
        q2 = np.where(mask_array, self._forward(self.target, s2)[1], -np.inf).max(axis=1)
        targets = r + np.where(mask_array.any(axis=1), q2, 0)

        layer_outputs, q = self._forward(self.weights, s)
        rows = np.arange(self.batch)
        delta = np.zeros_like(q)
        delta[rows, a] = (q[rows, a] - targets) / self.batch
        gradients = [None] * len(self.weights)
        for k in range(len(self.weights) - 2, -1, -2):
            input_data = layer_outputs[k // 2]
            gradients[k], gradients[k + 1] = input_data.T @ delta, delta.sum(axis=0)
            if k:
                delta = (delta @ self.weights[k].T) * (input_data > 0)

        norm = sum(float((g * g).sum()) for g in gradients) ** 0.5
        scale_factor = min(1.0, 5.0 / (norm + 1e-8))
        self.step_count += 1
        for w, g, m, v in zip(self.weights, gradients, self.adam_m, self.adam_v):
            g = g * scale_factor
            m += 0.1 * (g - m)
            v += 0.001 * (g * g - v)
            w -= (self.learning_rate * (m / (1 - 0.9 ** self.step_count))
                  / (np.sqrt(v / (1 - 0.999 ** self.step_count)) + 1e-8))
        if self.step_count % self.sync_every == 0:
            self.target = [w.copy() for w in self.weights]
