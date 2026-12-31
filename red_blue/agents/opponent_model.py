"""Opponent modelling: Q-Learning that also recognises opponents' styles."""
from .q_learning import MLAgent


class OpponentModelAgent(MLAgent):
    """
    Counts how often each seat raises during one table, then adds the average
    style of the opponents still in to the state. Uses public actions only and
    never sees opponents' cards or profile names.
    """
    MIN_OBSERVATIONS = 5

    def __init__(self, name, **options):
        super().__init__(name, **options)
        self.observations = {}              # seat -> [number of raises, number of actions]

    def start_table(self):
        self.observations = {}

    def observe(self, seat, action):
        data = self.observations.setdefault(seat, [0, 0])
        data[0] += action == 'raise'
        data[1] += 1

    def opponent_style(self, opponent_ids):
        ratios = [r / n for r, n in (self.observations.get(j, (0, 0)) for j in opponent_ids)
                 if n >= self.MIN_OBSERVATIONS]
        if not ratios:
            return 'Unknown'
        mean_value = sum(ratios) / len(ratios)
        return 'Passive' if mean_value < 0.1 else 'Normal' if mean_value < 0.3 else 'Aggressive'

    def get_state(self, *args, opponent_ids=None):
        return f"{super().get_state(*args)}_{self.opponent_style(opponent_ids or [])}"
