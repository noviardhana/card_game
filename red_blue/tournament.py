"""Training: tournaments, statistics and the `train` command."""
from .config import positive_int as _positive_int
from .reports import *
from .storage import back_up_model
from .engine import play_table
import random
from . import cards
from .agents import MLAgent
from .config import *
import argparse

def run_one_tournament(smart_agent):
    """
    Runs one 8-player tournament until one player is left.
    Also records bluffing statistics and Joker Bomb occurrences.
    """
    player_coins = [STARTING_COINS] * PLAYER_COUNT
    active_players = [True] * PLAYER_COUNT
    player_profiles = [random.choice(PROFILE_CHOICES) for _ in range(PLAYER_COUNT)]
    rounds_survived = [0] * PLAYER_COUNT
    player_actions = [{'fold': 0, 'call': 0, 'raise': 0} for _ in range(PLAYER_COUNT)]

    # --- Tracking: Bluffing & Bom Joker ---
    bluff_attempt = [0] * PLAYER_COUNT        # times this profile bluffed
    bluffs_won = [0] * PLAYER_COUNT         # times a bluff ended in winning the round
    honest_raise_sum = [0] * PLAYER_COUNT       # total value of HONEST raises (not bluffs)
    honest_raise_count = [0] * PLAYER_COUNT
    raise_bluff_sum = [0] * PLAYER_COUNT      # total value of BLUFF raises
    raise_bluff_count = [0] * PLAYER_COUNT
    bomb_total = 0                      # number of 'Joker Bomb' hands (-inf)
    double_joker_total = 0                      # number of 'Double Joker' hands (+inf)
    bomb_tie_total = 0                   # number of 'tie' rounds (everyone left = -inf, pot refunded)

    # per seat, groups [bluffed, folded]: [n, sum, sum of squares]
    bluff_test = [[[0, 0, 0], [0, 0, 0]] for _ in range(PLAYER_COUNT)]

    round_number = 0
    first_seat = random.randrange(PLAYER_COUNT) - 1
    table_seats = play_table(player_profiles, player_coins, active_players, smart_agent, first_seat)

    for round_number, red_card, blue_card, r, eliminated in table_seats:
        present = [active_players[i] or i in eliminated for i in range(PLAYER_COUNT)]
        for i in range(PLAYER_COUNT):
            if present[i]:
                score_i = cards.calculate_score(red_card[i], blue_card[i])
                if score_i == float('-inf'):
                    bomb_total += 1
                elif score_i == float('inf'):
                    double_joker_total += 1

        if any(w is None for _, w in r['pot_list']):
            bomb_tie_total += 1

        for i in range(PLAYER_COUNT):
            if i in r['fold_intent']:
                g = bluff_test[i][0 if r['fold_intent'][i] else 1]
                g[0] += 1
                g[1] += r['profit'][i]
                g[2] += r['profit'][i] ** 2
            for action in r['action'][i]:
                player_actions[i][action] += 1
            for player, amount, is_bluff in r['raise_info']:
                if player != i:
                    continue
                if is_bluff:
                    bluff_attempt[i] += 1
                    raise_bluff_sum[i] += amount
                    raise_bluff_count[i] += 1
                    if r['winner'] == i:
                        bluffs_won[i] += 1
                else:
                    honest_raise_sum[i] += amount
                    honest_raise_count[i] += 1

        for i in eliminated:
            rounds_survived[i] = round_number

    if sum(active_players) == 1:
        winner = active_players.index(True)
    else:
        winner = player_coins.index(max(player_coins))

    rounds_survived[winner] = round_number

    return {
        'player_profiles': player_profiles,
        'winner': winner,
        'rounds_per_player': rounds_survived,
        'actions_per_player': player_actions,
        'bluff_attempt': bluff_attempt,
        'bluffs_won': bluffs_won,
        'honest_raise_sum': honest_raise_sum,
        'honest_raise_count': honest_raise_count,
        'raise_bluff_sum': raise_bluff_sum,
        'raise_bluff_count': raise_bluff_count,
        'bomb_total': bomb_total,
        'double_joker_total': double_joker_total,
        'bomb_tie_total': bomb_tie_total,
        'bluff_test': bluff_test,
    }


def run_tournament_simulation(tournament_count, smart_agent=None, resume_training=False):
    """
    Runs `tournament_count` tournaments, resuming or training afresh, and
    aggregates bluffing statistics and extra insights.
    """
    if not isinstance(tournament_count, int) or tournament_count <= 0:
        raise ValueError("tournament_count must be a positive integer")

    if smart_agent is None:
        if resume_training:
            smart_agent = MLAgent.load_model_file(AI_MODEL_PATH)
            if smart_agent is None:
                print("⚠ Model not found; creating a new agent...")
                smart_agent = MLAgent("AlphaBot")
        else:
            smart_agent = MLAgent("AlphaBot")

    statistics_data = {
        'total_tournaments': tournament_count,
        'appearances': {p: 0 for p in PROFILE_CHOICES},
        'profile_wins': {p: 0 for p in PROFILE_CHOICES},
        'total_actions': {p: {'fold': 0, 'call': 0, 'raise': 0}
                      for p in PROFILE_CHOICES},
        'total_rounds_survived': {p: 0 for p in PROFILE_CHOICES},

        # --- Bluffing statistics ---
        'bluff_attempt': {p: 0 for p in PROFILE_CHOICES},
        'bluffs_won': {p: 0 for p in PROFILE_CHOICES},
        'bluff_test': {p: [[0, 0, 0], [0, 0, 0]] for p in PROFILE_CHOICES},
        'honest_raise_sum': {p: 0 for p in PROFILE_CHOICES},
        'honest_raise_count': {p: 0 for p in PROFILE_CHOICES},
        'raise_bluff_sum': {p: 0 for p in PROFILE_CHOICES},
        'raise_bluff_count': {p: 0 for p in PROFILE_CHOICES},

        # --- Joker Bomb statistics ---
        'bomb_total': 0,
        'double_joker_total': 0,
        'bomb_tie_total': 0,
    }

    print(f"\n{'='*70}")
    print(f"Starting simulation of {tournament_count:,} tournaments ({PLAYER_COUNT} Players/Table)")
    print(f"AI Model: {smart_agent.name}")
    print(f"Exploration Rate: {smart_agent.exploration_rate:.4f}")
    print(f"{'='*70}\n")

    # History per batch (about 50 points at most) for the training curve
    batch_size = max(1, tournament_count // 50)
    history = []                      # (tournament number, AI win rate, exploration)
    batch_wins = batch_appearances = 0

    for number in range(1, tournament_count + 1):
        result = run_one_tournament(smart_agent)
        player_profiles = result['player_profiles']

        for i in range(PLAYER_COUNT):
            profile = player_profiles[i]
            statistics_data['appearances'][profile] += 1
            statistics_data['total_rounds_survived'][profile] += result['rounds_per_player'][i]
            for action in AVAILABLE_ACTIONS:
                statistics_data['total_actions'][profile][action] += \
                    result['actions_per_player'][i][action]

            statistics_data['bluff_attempt'][profile] += result['bluff_attempt'][i]
            statistics_data['bluffs_won'][profile] += result['bluffs_won'][i]
            for k in range(2):
                for m in range(3):
                    statistics_data['bluff_test'][profile][k][m] += result['bluff_test'][i][k][m]
            statistics_data['honest_raise_sum'][profile] += result['honest_raise_sum'][i]
            statistics_data['honest_raise_count'][profile] += result['honest_raise_count'][i]
            statistics_data['raise_bluff_sum'][profile] += result['raise_bluff_sum'][i]
            statistics_data['raise_bluff_count'][profile] += result['raise_bluff_count'][i]

        statistics_data['profile_wins'][player_profiles[result['winner']]] += 1
        statistics_data['bomb_total'] += result['bomb_total']
        statistics_data['double_joker_total'] += result['double_joker_total']
        statistics_data['bomb_tie_total'] += result['bomb_tie_total']

        batch_appearances += result['player_profiles'].count('Learning_AI')
        batch_wins += player_profiles[result['winner']] == 'Learning_AI'
        if number % batch_size == 0 or number == tournament_count:
            rate = 100 * batch_wins / batch_appearances if batch_appearances else float('nan')
            history.append((number, rate, smart_agent.exploration_rate))
            batch_wins = batch_appearances = 0

    statistics_data['training_history'] = history

    print(f"\n{'='*70}")
    print(f"INSIDE THE AI'S BRAIN (JOKER BOMB RULE)")
    print(f"After {tournament_count:,} Tournaments")
    print(f"{'='*70}\n")

    for state, q_values in sorted(smart_agent.q_table.items()):
        total = smart_agent.decisions_per_state[state]
        tried = [a for a in q_values if total[a]]
        best_action_name = max(tried, key=q_values.get) if tried else 'fold'
        short_q = {k: round(v, 3) for k, v in q_values.items() if total[k]}
        print(f"  [{state:<22}] → {best_action_name.upper():5} | {short_q}")
        print(f"      samples: {sum(total.values()):,}")

    print(f"\n{'='*70}")
    stats_ai = smart_agent.get_statistics()
    print(f"AI STATISTICS:")
    print(f"  Total Decisions: {stats_ai['total_decisions']:,}")
    print(f"  Total Reward: {stats_ai['total_reward']:.1f}")
    print(f"  Average Reward: {stats_ai['avg_reward']:.3f}")
    print(f"  Exploration Rate: {stats_ai['exploration_rate']:.4f}")
    print(f"  States Learnt: {stats_ai['num_states']}")
    print(f"  Avg Reward per Action: {stats_ai['avg_reward_per_action']}")
    print(f"{'='*70}\n")

    statistics_data['smart_agent'] = smart_agent
    return statistics_data


def _parse_args():
    parser = argparse.ArgumentParser(
        description="Red-Blue Card Tournament Simulation with the Joker Bomb Rule"
    )
    parser.add_argument('--tournaments', type=_positive_int, default=None,
                         help='Number of tournaments to run (default: 1000)')
    parser.add_argument('--resume', action='store_true',
                         help='Resume training the previous AI model, if any')
    parser.add_argument('--no-show', action='store_true',
                         help='Do not show plot windows (only save PNGs)')
    return parser.parse_args()


def main():
    print("\n" + "="*70)
    print("'RED-BLUE' CARD TOURNAMENT SIMULATION WITH THE 'JOKER BOMB' RULE")
    print("8 Players x 9 Profiles x Q-Learning AI with Model Persistence")
    print("Variable Raises (10-AllIn), Bluffing and Analysis of its Effect")
    print(f"CSV and PNG output will be saved in the folder: '{RESULTS_DIR}/'")
    print("="*70 + "\n")

    args = _parse_args()

    if args.tournaments is not None or args.resume or args.no_show:
        resume = args.resume
        tournament_count = args.tournaments or 1000
        show_plot_flag = not args.no_show
    else:
        print("Options:")
        print("  1. Train a new AI (fresh start)")
        print("  2. Resume training the previous AI")
        choice = ''
        while choice not in ('1', '2'):
            choice = input("Choose (1 or 2): ").strip()
        resume = (choice == '2')

        tournament_count = None
        while tournament_count is None:
            text_value = input("Number of tournaments (default 1000): ").strip() or '1000'
            try:
                tournament_count = _positive_int(text_value)
            except argparse.ArgumentTypeError as e:
                print(f"⚠ Number of tournaments {e}.")
        show_plot_flag = True

    back_up_model()

    statistics_data = run_tournament_simulation(tournament_count, resume_training=resume)

    agent = statistics_data['smart_agent']
    agent.save_model(AI_MODEL_PATH)

    print_detail_report(statistics_data)
    show_plot(statistics_data, display=show_plot_flag)

    print_bluff_report(statistics_data)
    show_bluff_plot(statistics_data, display=show_plot_flag)

    show_insight_plot(statistics_data, display=show_plot_flag)
    show_training_plot(statistics_data, display=show_plot_flag)

    save_profile_csv(statistics_data)
    save_bluff_csv(statistics_data)
    save_history_csv(statistics_data)

    print("\n✓ Simulation complete!")
    print(f"  - AI model saved to          : {AI_MODEL_PATH}")
    print(f"  - Main chart                 : {PNG_PLOT_MAIN}")
    print(f"  - Bluffing chart             : {PNG_PLOT_BLUFFING}")
    print(f"  - Additional insight chart   : {PNG_PLOT_INSIGHT}")
    print(f"  - Per-profile CSV report     : {CSV_PROFILE_REPORT}")
    print(f"  - Bluffing CSV report        : {CSV_BLUFF_REPORT}")
    print(f"  - Total AI simulation: {agent.get_statistics()['total_decisions']:,} decisions")
