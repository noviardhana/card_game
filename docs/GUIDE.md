[← Back to README](../README.md)

# User Guide

## Reading order

| No. | Section | Contents |
|:---:|---|---|
| [1](#1-rules-of-the-game) | Rules of the game | Cards, scoring, betting |
| [2](#2-player-characters) | Player characters | Nine characters |
| [3](#3-set-up-and-workflow) | Set-up and workflow | Installation and main commands |
| [4](#4-advanced-commands) | Advanced commands | Agents, experiments, tuning, repeated training |
| [5](#5-dashboard) | Dashboard | HTML and Streamlit |
| [6](#6-god-mode) | God Mode | Watching games |
| [7](#7-models-and-result-files) | Models and result files | File locations |
| [8](#8-common-problems) | Common problems | Symptoms and solutions |
| [9](#9-glossary) | Glossary | List of terms |

## 1. Rules of the game

The deck has 11 cards: the numbers `1`–`10` and one `Joker`. Each player starts with **100 coins** and receives two cards:

- **Red card:** face up and visible to opponents.
- **Blue card:** face down and secret.

The last player with coins is the **champion**.

### Scoring

| Combination | Score | Note |
|---|---|---|
| Joker + Joker | +∞ | **Double Joker:** wins outright |
| Joker + 10 | −∞ | **Joker Bomb:** loses outright |
| Joker + any other card | Card × 2 | Multiplier |
| No Joker | Red + Blue | Ordinary score |

If scores are level, the highest Blue card decides the winner (a Joker counts as 11).

### Flow of a round

```mermaid
flowchart LR
    A[Deal] --> B[Ante 5]
    B --> C{Fold, Call,<br/>or Raise}
    C --> D[Response phase<br/>if there is a raise]
    D --> E[Showdown]
    E --> F[Pot distribution]
    F --> G[Elimination]
    G -->|2 or more players| A
    G -->|1 player left| H[Champion]
```

### Player actions

| Action | Terms |
|---|---|
| **Fold** | Withdraw from the round. Coins already paid are forfeited. |
| **Call** | Match the highest bet (at least 5), or go all-in if short of coins. |
| **Raise** | At least 10 above the highest bet, at most the size of the pot. |

### Betting rules

- **Rotating turns:** the first player moves to the next active seat each round.
- **Re-raises:** after the opening raise, only 2 re-raises are allowed. After that, players may only call or fold.
- **All-in:** may exceed the pot if chosen deliberately (the AI’s `all_in` action).
- **Side pots:** a player can win from each opponent only as much as they have contributed.
- **One player left:** the round ends and that player takes the pot without needing to act.
- **All-in below the minimum raise:** players who have already acted may only call or fold, and the re-raise allowance is not reduced.
- **Two or more players contest a pot and all have a Joker Bomb:** there is no winner. They get their shares back, but coins from folded players are not returned.

## 2. Player characters

In each tournament, a character is drawn for every seat. Rule-based players decide according to their **Blue card**.

| Character | Dashboard name | Behaviour | Raise style | Bluff chance |
|---|---|---|:---:|:---:|
| `Rock` | Rock | Very selective, tends to fold | Small | 4% |
| `Calling_Station` | Calling Station | Almost always calls | Small | 5% |
| `Maniac` | Maniac | Aggressive, raises often | Large | 30% |
| `Bomb_Fearer` | Bomb Fearer | Backs away on seeing a Joker or 10 | Normal | 6% |
| `Trapper` | Trapper | Feigns weakness in the first 5 rounds | Large | 20% |
| `Pressure_Sensitive` | Pressure Sensitive | Retreats readily when raised | Normal | 10% |
| `Copycat` | Copycat | Imitates the mood of the previous round | Normal | 10% |
| `Kelly_like` | Kelly-like | Raises in proportion to hand strength | Proportional | 7% |
| `Learning_AI` | Learning AI | Learns from experience | Chooses its own | 15% |

> [!NOTE]
> A **bluff** is an intention to fold that is randomly turned into a raise, only if there are enough coins to raise. The size of a bluff raise is random, including for the AI.

## 3. Set-up and workflow

```bash
pip install -r requirements.txt
```

| Step | Command |
|---|---|
| Test the code | `python -m unittest discover tests` |
| Train from scratch or continue (with menu) | `python main.py train` |
| Continue training without the menu | `python main.py train --tournaments 5000 --resume --no-show` |
| Test AI strength in six scenarios | `python main.py evaluate` |
| Analyse the Q-table | `python main.py analyse` |
| Watch a tournament | `python main.py watch` |
| Redraw report charts from CSV | `python -m red_blue.report_charts` |
| Train repeatedly and compare | `python retrain.py --runs 3` |

No chart windows appear. All charts are saved as PNG files.

## 4. Advanced commands

The following commands take a long time.

```bash
python main.py agent dqn             # or: opponent, marl (--agents 2-8)
python main.py agent compare         # train and compare all agents (--seed 3)
python main.py experiment           # bomb, duel, opponent, stake, rate (--quick for a trial run)
python main.py tune                 # DQN tuning (--quick for a trial run)
```

`main.py tune` saves interim results in `results/tuning_cache.csv`, so it can resume if interrupted. Delete that file if the code changes.

| `tune` | Normal | `--quick` |
|---|---:|---:|
| Tournaments per training | 20,000 | 500 |
| Seeds in the test stage | 5 | 2 |
| Test sessions | 1,000 | 50 |

A normal run is estimated at about 2 hours on one core. `--quick` only checks that the program runs, and it **overwrites** `results/dqn_tuning.csv` and `results/seed_comparison.csv`. Copy both files first.

### Repeated training

```bash
python retrain.py --runs 3                               # 3 x 80,000 tournaments
python retrain.py --runs 3 --tournaments 200 --rounds 300    # trial run
```

Each repetition trains from scratch and is then evaluated. Results are in `retraining/<date_time>/`: `comparison.csv`, `run_N/` folders (model, `results/`, log) and `_original/` (backup). `results/` and `model/ai_model.pkl` are restored when it finishes or is stopped with Ctrl+C. `results/reports/` is not moved, so the images in `RESULTS.md` still appear. While it is running, do not run other commands in this project, and do not delete the `retraining/` folder.

## 5. Dashboard

```bash
python main.py dashboard                # creates results/dashboard.html
python main.py dashboard --serve        # http://127.0.0.1:8000

streamlit run streamlit_app.py          # dark theme, British English
```

| Streamlit page | Contents |
|---|---|
| Overview | Headline figures, win rate and actions by profile, survival and aggression against winning |
| Performance | Training, six-scenario evaluation, bluffing and stability between trainings |
| Agents and experiments | Agent comparison with 95% intervals, DQN tuning and the five experiments, including a duel heatmap |
| Q-table | Filters, where the AI raises, best action by hand strength and the state table |
| Games | Champion and totals, coins round by round, pots won, player results and the game log |

The main charts and tables are accompanied by a short interpretation, calculated from the current data. The theme is set in `.streamlit/config.toml`. The interactive coin chart needs the `.csv` file that `watch` now saves with each log; older recordings show their PNG image instead.


## 6. God Mode

God Mode shows **every card**, including secret ones, and presents the game round by round. Logs are saved automatically, and results can be compared across tournaments.

| Setting | Training | God Mode |
|---|:---:|:---:|
| Number of players | 8 | 4–10 (default 8) |
| Starting coins | 100 | Any (default 25) |
| Round limit | None | Default 100 |
| AI exploration | On | Off |

## 7. Models and result files

### Model folder

All models and `.bak` backups are in `model/` at the project root. A file name without a folder given to `--model` is looked for there, for example `--model ai_model_dqn.pkl`.

- `main.py train` backs up the old model before overwriting it.
- Load only `.pkl` files you trust, because pickle can run code.

### Result files

| File | Contents |
|---|---|
| `model/ai_model*.pkl` | AI models |
| `results/*.png`, `results/*.csv` | Training charts and reports |
| `results/analysis/` | Q-table analysis results |
| `results/experiments/` | Experiment results |
| `results/reports/` | Uniform charts for [RESULTS.md](RESULTS.md) |
| `retraining/` | Repeated training results |
| `simulations/simulation_*` | God Mode logs and coin charts |

## 8. Common problems

| Symptom | Solution |
|---|---|
| `Model file not found` | Train first, or move the model to `model/` |
| `Model ... is from an old version` | Models older than v5 must be retrained |
| `No module named red_blue` | Run scripts from the project’s root folder |
| Empty dashboard | Run training first so that `results/` is populated |
| Broken images in `RESULTS.md` | Run `python -m red_blue.report_charts` from the project root |
| `... skipped, not found` appears | The source CSV for that chart has not been created. Run the command that produces it |

## 9. Glossary

| Term | Meaning |
|---|---|
| Ante | Compulsory bet at the start of a round |
| Side pot | Extra pot created when a player goes all-in with fewer coins |
| State | The summary of the situation that the AI sees |
| Q-table | Table of values for each action in each state |
| 95% interval | Range of uncertainty around an average |
