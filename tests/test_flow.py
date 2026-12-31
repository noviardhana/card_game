"""End-to-end tests: reports, God Mode, analysis and dashboard."""
import os
import pickle
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]


class FlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.run_cli(str(ROOT_DIR / 'main.py'), 'train', '--tournaments', '30', '--no-show')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def run_cli(cls, *cli_args, input_data=''):
        env = {**os.environ, 'PYTHONPATH': str(ROOT_DIR), 'MPLBACKEND': 'Agg',
               'PYTHONIOENCODING': 'utf-8',
               'RED_BLUE_MODEL_DIR': str(cls.dir / 'model')}
        p = subprocess.run([sys.executable, *cli_args], cwd=cls.dir, env=env, input=input_data,
                           capture_output=True, text=True, encoding='utf-8', timeout=240)
        assert p.returncode == 0, p.stderr[-2000:]
        return p.stdout

    def test_reports(self):
        for name in ('profile_report.csv', 'bluff_report.csv', 'training_history.csv',
                     'tournament_results.png', 'training_curve.png'):
            self.assertTrue((self.dir / 'results' / name).exists(), name)

    def test_model_in_model_folder(self):
        self.assertTrue((self.dir / 'model' / 'ai_model.pkl').exists())
        self.assertFalse((self.dir / 'ai_model.pkl').exists())

    def test_god_mode(self):
        self.run_cli(str(ROOT_DIR / 'main.py'), 'watch', input_data='1\n\n\n\n0\n')
        self.assertTrue(list((self.dir / 'simulations').glob('*.txt')))
        self.assertTrue(list((self.dir / 'simulations').glob('*.png')))

    def test_analysis(self):
        code = ("from red_blue.analysis import ResultAnalyser as A\n"
                "a = A(); assert a.load_model(); a.generate_report()")
        output = self.run_cli('-c', code)
        self.assertIn('STRATEGY COMPARISON', output)

    def test_dashboard(self):
        self.run_cli(str(ROOT_DIR / 'main.py'), 'dashboard')
        content = (self.dir / 'results' / 'dashboard.html').read_text(encoding='utf-8')
        self.assertIn('Player profiles', content)


class ModelTests(unittest.TestCase):
    def test_dqn_does_not_save_replay_buffer(self):
        from red_blue.agents import DQNAgent
        from red_blue.training import train
        agent = train(20, factory=DQNAgent)
        self.assertTrue(agent.memory)
        self.assertEqual(pickle.loads(pickle.dumps(agent)).memory, [])


if __name__ == '__main__':
    unittest.main()
