"""Constants, paths, profile configuration and helper functions."""
import os
import argparse

BASE_DECK = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 'Joker')  # 11 unique cards
PLAYER_COUNT = 8
STARTING_COINS = 100
ANTE_VALUE = 5
MAX_RERAISE = 2       # 1 opening raise + at most 2 re-raises per round
MODEL_VERSION = 5  # increase if the meaning of state/reward changes
AVAILABLE_ACTIONS = ('fold', 'call', 'raise')            # actions of non-AI players
AI_RAISE_ACTIONS = ('small_raise', 'pot_raise', 'all_in')
AI_ACTIONS = ('fold', 'call') + AI_RAISE_ACTIONS             # actions the AI learns
BET_VALUES = {'raise': 10, 'call': 5, 'fold': 0}  # 'raise' is the MINIMUM only
# Extended player profiles
PROFILE_CHOICES = (
    'Rock',                    # Tight-Passive: fold > call > raise
    'Calling_Station',         # Loose-Passive: call > fold, rare raise
    'Maniac',                  # Loose-Aggressive: raises aggressively
    'Bomb_Fearer',            # Bomb-Aware: sensitive to Joker/10
    'Trapper',                # Slow-player: tricky strategy
    'Pressure_Sensitive',      # Adjusts to the bets
    'Copycat',                # Follows momentum/trend
    'Kelly_like',             # Scientific bankroll manager
    'Learning_AI'              # Machine learning agent
)
# Folder for all report results (CSV and PNG)
RESULTS_DIR = 'results'
# Path for saving AI models (kept separately from reports)
# All models are saved to and read from the model/ folder in the project root.
# The environment variable is only for automated tests, so real models are untouched.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.environ.get('RED_BLUE_MODEL_DIR') or os.path.join(PROJECT_ROOT, 'model')
AI_MODEL_PATH = os.path.join(MODEL_DIR, 'ai_model.pkl')
# Report output paths (all saved in 'results/')
CSV_PROFILE_REPORT = os.path.join(RESULTS_DIR, 'profile_report.csv')
CSV_BLUFF_REPORT = os.path.join(RESULTS_DIR, 'bluff_report.csv')
PNG_PLOT_MAIN = os.path.join(RESULTS_DIR, 'tournament_results.png')
PNG_PLOT_BLUFFING = os.path.join(RESULTS_DIR, 'bluff_analysis.png')
PNG_PLOT_INSIGHT = os.path.join(RESULTS_DIR, 'additional_insights.png')
PNG_PLOT_TRAINING = os.path.join(RESULTS_DIR, 'training_curve.png')
PROFILE_RAISE_STYLE = {
    'Rock':                'small',
    'Calling_Station':     'small',
    'Maniac':               'large',
    'Bomb_Fearer':         'normal',
    'Trapper':              'large',
    'Pressure_Sensitive':  'normal',
    'Copycat':             'normal',
    'Kelly_like':          'normal',
    'Learning_AI':          'normal',
}
BLUFF_CHANCE = {
    'Rock':                0.04,
    'Calling_Station':     0.05,
    'Maniac':               0.30,
    'Bomb_Fearer':         0.06,
    'Trapper':              0.20,
    'Pressure_Sensitive':  0.10,
    'Copycat':             0.10,
    'Kelly_like':          0.07,
    'Learning_AI':          0.15,
}
os.makedirs(RESULTS_DIR, exist_ok=True)


def path_model(name):
    """A file name without a folder is assumed to be in model/."""
    name = str(name)
    return name if os.path.dirname(name) else os.path.join(MODEL_DIR, name)


def positive_int(text_value):
    try:
        value = int(text_value)
    except ValueError:
        value = 0
    if value <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value
