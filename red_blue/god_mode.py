"""The `watch` command: a tournament with every card visible."""
import argparse
from .engine import play_table
import os
import random
import sys
from datetime import datetime
from pathlib import Path
from .agents import MLAgent
from .config import AI_MODEL_PATH, PROFILE_CHOICES, path_model

SIMULATION_FOLDER = 'simulations'


DEFAULT_STARTING_COINS = 25


DEFAULT_PLAYER_COUNT = 8


MIN_PLAYERS = 4


MAX_PLAYERS = 10


DEFAULT_MAX_ROUNDS = 100


class TeeOutput:
    """
    Writes every print() to several streams at once (e.g. the console AND a
    file), so the log appears on screen while being saved to .txt.
    """

    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            s.write(data)
            s.flush()

    def flush(self):
        for s in self.streams:
            s.flush()


def _prompt_number(prompt, default, minimum=None, maximum_value=None):
    """
    Asks the user for a whole number on the console.
    - Empty input -> use the default.
    - Invalid input (not a number) -> use the default and warn.
    - Outside [minimum, maximum] -> use the default and warn.
    """
    text_value = input(f"{prompt} [default: {default}]: ").strip()

    if text_value == "":
        return default

    try:
        value = int(text_value)
    except ValueError:
        print(f"   ⚠ Invalid input, using default: {default}")
        return default

    if minimum is not None and value < minimum:
        print(f"   ⚠ Value below the minimum ({minimum}), using default: {default}")
        return default
    if maximum_value is not None and value > maximum_value:
        print(f"   ⚠ Value above the maximum ({maximum_value}), using default: {default}")
        return default

    return value


def ask_tournament_settings():
    """
    Asks the user for 3 tournament settings before God Mode runs:
      1. Starting coins per player (default 25)
      2. Players at the table, 4-10 (default 8)
      3. Maximum number of rounds (default 100)
    Returns a tuple: (starting_coins, player_count, max_rounds)
    """
    print("\n" + "-"*60)
    print("⚙️  TOURNAMENT SETTINGS (press Enter to use the default)")
    print("-"*60)

    starting_coins = _prompt_number(
        "💰 Starting coins per player",
        DEFAULT_STARTING_COINS,
        minimum=1
    )

    player_count = _prompt_number(
        f"🪑 Players at the table ({MIN_PLAYERS}-{MAX_PLAYERS})",
        DEFAULT_PLAYER_COUNT,
        minimum=MIN_PLAYERS,
        maximum_value=MAX_PLAYERS
    )

    max_rounds = _prompt_number(
        "🔁 Maximum number of rounds",
        DEFAULT_MAX_ROUNDS,
        minimum=1
    )

    print("-"*60)
    print(f"✔ Starting coins per player : {starting_coins}")
    print(f"✔ Number of players         : {player_count}")
    print(f"✔ Maximum rounds            : {max_rounds}")
    print("-"*60)

    return starting_coins, player_count, max_rounds


def build_line_up(player_count=DEFAULT_PLAYER_COUNT):
    """
    Builds a random line-up of `player_count` from the profiles in
    PROFILE_CHOICES (the same as the main simulation), with these rules:
      - 'Learning_AI' is always included exactly once.
      - Other (non-AI) profiles appear at most twice per table.
    
    Also validates that player_count does not exceed the pool capacity.
    """
    non_ai_profiles = [p for p in PROFILE_CHOICES if p != 'Learning_AI']

    # Pool: each non-AI profile has 2 slots
    pool = []
    for p in non_ai_profiles:
        pool.extend([p, p])

    free_slots = player_count - 1  # apart from 1 slot for Learning_AI
    
    # Check the pool capacity
    if free_slots > len(pool):
        print(f"⚠ Player count {player_count} exceeds capacity.")
        print(f"  Maximum: {len(pool) + 1} players. Adjusting...")
        player_count = len(pool) + 1
        free_slots = player_count - 1

    line_up = ['Learning_AI'] + random.sample(pool, free_slots)
    random.shuffle(line_up)
    return line_up


def watch_one_tournament(trained_agent, player_profiles=None,
                          player_count=DEFAULT_PLAYER_COUNT,
                          starting_coins=DEFAULT_STARTING_COINS,
                          max_rounds=DEFAULT_MAX_ROUNDS):
    """
    Runs one full tournament with God Mode logging.
    
    Return: dict with the tournament result
    """
    print("\n" + "="*60)
    print("🎬 STARTING EXHIBITION TOURNAMENT (DETAILED LOG & GOD MODE) 🎬")
    print("="*60)

    base_deck = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 'Joker']

    # Table line-up: drawn at random from the main simulation's 9 profiles.
    if player_profiles is None:
        player_profiles = build_line_up(player_count)
    else:
        player_count = len(player_profiles)

    print(f"\n🪑 TABLE LINE-UP ({player_count} players, random, AI once at most, other profiles twice at most):")
    for i, p in enumerate(player_profiles):
        print(f"   Seat {i}: {p}")
    print(f"💰 Starting coins per player : {starting_coins}")
    print(f"🔁 Maximum rounds : {max_rounds}")

    player_coins = [starting_coins] * player_count
    coin_history = [player_coins.copy()]
    active_players = [True] * player_count

    # Switch off the AI's trial and error (Exploration = 0)
    trained_agent.exploration_rate = 0.0
    trained_agent.frozen = True          # watch the model as it is

    round_no = 0

    # Track data for the summary at the end
    result = {
        'total_rounds': 0,
        'winner_id': None,
        'winner_profile': None,
        'final_coins': player_coins.copy(),
    }

    def show_cards(round_index, red, blue):
        print(f"\n" + "-"*40)
        print(f"🏁 ROUND {round_index} STARTED 🏁")
        print("-"*40)
        print("\n👁️  [GOD MODE] PLAYERS' CARDS THIS ROUND:")
        for i in range(player_count):
            if active_players[i]:
                print(f"   👀 Player {i} ({player_profiles[i]:<19}) -> Red: [{red[i]:<5}] "
                      f"| Blue (Secret): [{blue[i]:<5}]")
        print("\n🗣️  BETTING PHASE (ante 5 coins):")

    table_seats = play_table(player_profiles, player_coins, active_players, trained_agent,
                      max_rounds=max_rounds, log=print, before=show_cards)

    for round_no, red_deck, blue_deck, r, eliminated in table_seats:
        result['total_rounds'] = round_no
        coin_history.append(player_coins.copy())

        print(f"\n⚔️ SHOWDOWN! Total Pot: {r['pot']} coins.")
        if not r['score']:
            print("   Everyone folded; the pot is returned.")
        for i, score in r['score'].items():
            if score == float('-inf'):
                info = "💣 JOKER BOMB"
            elif score == float('inf'):
                info = "🌟 DOUBLE JOKER"
            else:
                info = f"Score: {score}"
            print(f"   - Player {i} ({player_profiles[i]}): Red [{red_deck[i]}] "
                  f"+ Blue [{blue_deck[i]}] -> {info}")
        for number, (total, winner) in enumerate(r['pot_list']):
            name = 'Main pot' if number == 0 else f'Side pot {number}'
            if winner is None:
                print(f"   💣 {name} ({total}): Joker Bomb tie, returned.")
            else:
                print(f"🏆 {name} ({total}): Player {winner} ({player_profiles[winner]})")

        for i in eliminated:
            print(f"💀 Player {i} ({player_profiles[i]}) ELIMINATED (Bankrupt).")

    # --- END OF TOURNAMENT ---
    print("\n" + "="*60)
    
    # Determine the champion
    remaining_players = [i for i in range(player_count) if active_players[i]]
    
    if len(remaining_players) == 1:
        result['winner_id'] = remaining_players[0]
        result['winner_profile'] = player_profiles[remaining_players[0]]
        print(f"🎉 TOURNAMENT OVER! THE CHAMPION IS PLAYER {result['winner_id']} ({result['winner_profile']}) 🎉")
    else:
        print("🎉 TOURNAMENT OVER!")
        if remaining_players:
            print(f"   Players remaining: {remaining_players}")
            max_coins = max([player_coins[i] for i in remaining_players])
            winner_candidates = [i for i in remaining_players if player_coins[i] == max_coins]
            if len(winner_candidates) == 1:
                result['winner_id'] = winner_candidates[0]
                result['winner_profile'] = player_profiles[winner_candidates[0]]
                print(f"   CHAMPION (most coins): PLAYER {result['winner_id']} ({result['winner_profile']}) with {max_coins} coins")
            else:
                print(f"   RESULT: TIE between players {winner_candidates} ({max_coins} coins)")
    
    print("="*60)
    
    result['final_coins'] = player_coins.copy()
    result['player_profiles'] = player_profiles
    result['coin_history'] = coin_history
    return result


def save_coin_chart(result, path):
    """Saves each player's coins as a PNG chart and a CSV file."""
    with open(os.path.splitext(path)[0] + '.csv', 'w', encoding='utf-8') as f:
        f.write(','.join(['Round'] + [f'{i}: {p}' for i, p in enumerate(result['player_profiles'])]) + '\n')
        for round_no, coins in enumerate(result['coin_history']):
            f.write(','.join(map(str, [round_no, *coins])) + '\n')
    # A Figure without pyplot: no window opens
    from matplotlib.figure import Figure
    fig = Figure(figsize=(12, 6))
    ax = fig.subplots()
    for i, profile in enumerate(result['player_profiles']):
        ax.plot([k[i] for k in result['coin_history']], label=f'{i}: {profile}')
    ax.set(title='Coin Changes per Round', xlabel='Round', ylabel='Coins')
    ax.grid(alpha=0.3)
    ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1))
    fig.savefig(path, dpi=150, bbox_inches='tight')


def run_god_mode_and_save(model_path=AI_MODEL_PATH):
    """
    Asks for the tournament settings (starting coins, players, round limit),
    loads the AI model, runs one God Mode exhibition tournament, shows it on
    screen AND saves the full log to a .txt file in 'simulations/' with a
    unique timestamped name.
    """
    # 1. Make sure the 'simulations/' folder exists
    Path(SIMULATION_FOLDER).mkdir(exist_ok=True)

    # 2. Load the trained AI model
    model_path = path_model(model_path)
    if not os.path.exists(model_path):
        print(f"✗ Model '{model_path}' not found.")
        # The training script is main.py train.
        print("  Run main.py train first to train and save a model.")
        print("  Looked for the file at: ", os.path.abspath(model_path))
        return None

    try:
        agent = MLAgent.load_model_file(model_path)
        if agent is None:
            print(f"✗ Failed to load the model from '{model_path}'.")
            return None
    except Exception as e:
        print(f"✗ Error while loading the model: {e}")
        return None

    # 3. Ask the user for the tournament settings
    starting_coins, player_count, max_rounds = ask_tournament_settings()

    # 4. Create a unique timestamped file name
    timestamp = datetime.now().strftime('%Y%m%d_%H-%M-%S')
    file_name = f"simulation_{timestamp}.txt"
    file_path = os.path.join(SIMULATION_FOLDER, file_name)

    # 5. Run the tournament, copying every print() to screen and file
    original_stdout = sys.stdout
    tournament_result = None
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            sys.stdout = TeeOutput(original_stdout, f)
            try:
                print("God Mode Simulation Log")
                print(f"Time    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"Model   : {model_path}")
                print(f"Log File: {file_path}")
                print(f"Settings: starting_coins={starting_coins}, player_count={player_count}, max_rounds={max_rounds}")
                print()
                tournament_result = watch_one_tournament(
                    agent,
                    player_count=player_count,
                    starting_coins=starting_coins,
                    max_rounds=max_rounds
                )
            finally:
                sys.stdout = original_stdout
    except Exception as e:
        sys.stdout = original_stdout
        print(f"✗ Error while running the tournament: {e}")
        return None

    print(f"\n✓ Tournament log saved to: {file_path}")
    chart_path = os.path.splitext(file_path)[0] + '.png'
    save_coin_chart(tournament_result, chart_path)
    print(f"✓ Coin chart saved to: {chart_path}")
    return file_path


def list_simulations():
    """Lists all saved simulation log files (newest first)."""
    Path(SIMULATION_FOLDER).mkdir(exist_ok=True)
    files = sorted(Path(SIMULATION_FOLDER).glob('simulation_*.txt'), reverse=True)

    if not files:
        print("No saved simulation results in 'simulations/' yet.")
        return []

    print(f"\n{'='*60}")
    print(f"SAVED SIMULATION RESULTS ({len(files)} files)")
    print(f"{'='*60}")
    for idx, f in enumerate(files, 1):
        print(f"  {idx}. {f.name}")
    print(f"{'='*60}\n")
    return files


def _extract_summary(file_path):
    """
    Extracts a summary from one log file: time, champion, number of rounds.
    """
    summary = {
        'file': Path(file_path).name,
        'time': '-',
        'champion_id': '-',
        'champion_profile': '-',
        'round_count': 0,
    }

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        summary['time'] = f"[Error: {str(e)[:20]}]"
        return summary

    for rows in content.splitlines():
        # Extract the time
        if rows.startswith('Time'):
            parts = rows.split(':', 1)
            if len(parts) > 1:
                summary['time'] = parts[1].strip()[:19]

        # Extract the number of rounds
        if '🏁 ROUND' in rows and 'STARTED' in rows:
            try:
                round_text = rows.split('ROUND')[1].split()[0]
                summary['round_count'] = int(round_text)
            except (IndexError, ValueError):
                pass

        # Extract the winner
        if 'CHAMPION IS PLAYER' in rows:
            try:
                section = rows.split('CHAMPION IS PLAYER')[1]
                summary['champion_id'] = section.split('(')[0].strip()
                summary['champion_profile'] = section.split('(')[1].split(')')[0]
            except IndexError:
                pass

        if 'CHAMPION (most coins): PLAYER' in rows:
            section = rows.split(': PLAYER')[1]
            summary['champion_id'] = section.split('(')[0].strip()
            summary['champion_profile'] = section.split('(')[1].split(')')[0]
        if 'RESULT: TIE' in rows:
            summary['champion_profile'] = 'TIE'

    return summary


def compare_simulations():
    """Shows a brief comparison table of all saved simulation logs."""
    files = list_simulations()
    if not files:
        return

    print(f"\n{'='*103}")
    print(f"{'File':<36} {'Time':<21} {'Rounds':<11} {'Champion ID':<10} {'Champion Profile'}")
    print(f"{'-'*103}")
    for f in files:
        r = _extract_summary(f)
        print(f"{r['file']:<36} {r['time']:<21} {r['round_count']:<11} "
              f"{r['champion_id']:<10} {r['champion_profile']}")
    print(f"{'='*103}\n")


def validate_choice(choice, span):
    """Validates the user's menu choice."""
    try:
        value = int(choice)
        return 0 <= value <= span
    except ValueError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default=AI_MODEL_PATH, help='model file to watch')
    model = parser.parse_args().model
    print("\n" + "="*60)
    print("GOD MODE VIEWER - Tournament Simulation with a Trained AI")
    print("="*60)
    print("  1. Run a new tournament (God Mode) and save the log")
    print("  2. List saved simulation results")
    print("  3. Compare all saved simulation results")
    print("  0. Exit")

    # Input validation
    while True:
        choice = input("\nChoose (0-3): ").strip()
        if validate_choice(choice, 3):
            choice = int(choice)
            break
        print("⚠ Invalid input. Choose 0-3.")

    if choice == 1:
        while True:
            run_god_mode_and_save(model)

            print("\n" + "-"*60)
            print("  1. Run another simulation")
            print("  0. Exit")

            while True:
                resume = input("Choose (0-1): ").strip()
                if validate_choice(resume, 1):
                    resume = int(resume)
                    break
                print("⚠ Invalid input. Choose 0-1.")

            if resume != 1:
                print("Exit.")
                break
    elif choice == 2:
        list_simulations()
    elif choice == 3:
        compare_simulations()
    else:
        print("Exit.")
