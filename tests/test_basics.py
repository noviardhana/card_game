"""Basic tests. Run: python -m unittest discover tests"""
import random
import unittest

from red_blue.agents import DQNAgent, MLAgent, OpponentModelAgent
from red_blue.cards import calculate_score, win_chance
from red_blue.training import tournaments
from red_blue.engine import split_pot, play_round


class RuleTests(unittest.TestCase):
    def test_score(self):
        self.assertEqual(calculate_score('Joker', 'Joker'), float('inf'))
        self.assertEqual(calculate_score(10, 'Joker'), float('-inf'))
        self.assertEqual(calculate_score('Joker', 4), 8)
        self.assertEqual(calculate_score(3, 4), 7)

    def test_side_pot(self):
        pay, _ = split_pot([10, 30, 30], {0: 20, 1: 9, 2: 5}, [9, 5, 3])
        self.assertEqual(pay, [30, 40, 0])

    def test_lone_bomb_holder_takes_pot(self):
        pay, pot = split_pot([5, 5, 5], {0: float('-inf')}, [10, 1, 2])
        self.assertEqual(pay, [15, 0, 0])
        self.assertEqual(pot, [(15, 0)])


class FixTests(unittest.TestCase):
    def test_last_player_cannot_fold(self):
        for number in range(300):
            random.seed(number)
            r = play_round(['Rock'] * 4, [100] * 4, [True] * 4,
                              [1, 2, 3, 4], [5, 6, 7, 8], MLAgent('x'), 10, 'neutral')
            self.assertTrue(r['score'])

    def test_short_all_in_does_not_reopen_betting(self):
        class Scripted(MLAgent):
            def choose_action(self, state, legal):
                self.legal.append(legal)
                return self.action.pop(0)
        a = Scripted('x')
        # seat 0 raises, seat 1 calls, seat 2 goes all-in 1 coin above them
        a.action, a.legal = ['small_raise', 'call', 'all_in', 'call', 'call'], []
        play_round(['Learning_AI'] * 3, [100, 100, 16], [True] * 3,
                      [1, 2, 3], [4, 5, 6], a, 1, 'neutral')
        self.assertEqual([len(x) for x in a.legal[3:]], [2, 2])

    def test_fold_reward_is_zero(self):
        random.seed(0)
        a = MLAgent('x')
        for number in range(300):
            play_round(['Learning_AI', 'Maniac', 'Rock', 'Trapper'], [100] * 4,
                          [True] * 4, [1, 2, 3, 4], [5, 6, 7, 8], a, number, 'neutral')
        self.assertTrue(all(q['fold'] == 0 for q in a.q_table.values()))

    def test_chance_without_replacement(self):
        # Blue 3, two opponents with Red 1: Blue 1, 2, 4, 5, Joker lose -> 5 x 4 ways
        self.assertAlmostEqual(win_chance(4, 3, [1, 1]), 20 / 90)


class AgentTests(unittest.TestCase):
    def test_coins_are_not_lost(self):
        random.seed(0)
        for cls in (MLAgent, DQNAgent, OpponentModelAgent):
            agent = cls('test')
            for number in range(200):
                coins = [100] * 4
                play_round(['Learning_AI', 'Maniac', 'Rock', 'Learning_AI'],
                              coins, [True] * 4, [1, 2, 3, 4], [5, 6, 7, 8],
                              agent, number, 'neutral')
                self.assertEqual(sum(coins), 400)

    def test_multi_agent(self):
        random.seed(0)
        agent = {0: MLAgent('a'), 1: MLAgent('b')}
        tournaments(['Learning_AI', 'Learning_AI', 'Maniac', 'Rock'], agent)
        self.assertTrue(all(a.total_decisions for a in agent.values()))


if __name__ == '__main__':
    unittest.main()
