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
- **Every player contesting a pot has a Joker Bomb:** there is no winner. They get their shares back, but coins from folded players are not returned.

## 2. Player characters

In each tournament, a character is drawn for every seat. Rule-based players decide according to their **Blue card**.

| Character | Dashboard name | Behaviour | Raise style | Bluff chance |
|---|---|---|:---:|:---:|
| `Batu` | Rock | Very selective, tends to fold | Small | 4% |
| `Calling_Station` | Calling Station | Almost always calls | Small | 5% |
| `Maniak` | Maniac | Aggressive, raises often | Large | 30% |
| `Penakut_Bom` | Bomb Fearer | Backs away on seeing a Joker or 10 | Normal | 6% |
| `Trapper` | Trapper | Feigns weakness in the first 5 rounds | Large | 20% |
| `Pressure_Sensitive` | Pressure Sensitive | Retreats readily when raised | Normal | 10% |
| `Copycat` | Copycat | Imitates the mood of the previous round | Normal | 10% |
| `Kelly_like` | Kelly-like | Raises in proportion to hand strength | Proportional | 7% |
| `AI_Belajar` | Learning AI | Learns from experience | Chooses its own | 15% |

> [!NOTE]
> A **bluff** is an intention to fold that is randomly turned into a raise, only if there are enough coins to raise. The size of a bluff raise is random, including for the AI.

## 3. Set-up and workflow

```bash
pip install -r requirements.txt
```

| Step | Command |
|---|---|
| Test the code | `python -m unittest discover tests` |
| Train from scratch or continue (with menu) | `python main.py latih` |
| Continue training without the menu | `python main.py latih --turnamen 5000 --lanjut --no-show` |
| Test AI strength in six scenarios | `python main.py evaluasi` |
| Analyse the Q-table | `python main.py analisis` |
| Watch a tournament | `python main.py tonton` |
| Redraw report charts from CSV | `python -m merah_biru.grafik_laporan` |
| Train repeatedly and compare | `python ulang_latih.py --kali 3` |

No chart windows appear. All charts are saved as PNG files.

## 4. Advanced commands

The following commands take a long time.

```bash
python main.py agen dqn             # or: lawan, marl (--agen 2-8)
python main.py agen banding         # train and compare all agents (--seed 3)
python main.py eksperimen           # bom, duel, lawan, modal, laju (--cepat for a trial run)
python main.py tala                 # DQN tuning (--cepat for a trial run)
```

`main.py tala` saves interim results in `hasil/tala_cache.csv`, so it can resume if interrupted. Delete that file if the code changes.

| `tala` | Normal | `--cepat` |
|---|---:|---:|
| Tournaments per training | 20,000 | 500 |
| Seeds in the test stage | 5 | 2 |
| Test sessions | 1,000 | 50 |

A normal run is estimated at about 2 hours on one core. `--cepat` only checks that the program runs, and it **overwrites** `hasil/tuning_dqn.csv` and `hasil/banding_seed.csv`. Copy both files first.

### Repeated training

```bash
python ulang_latih.py --kali 3                               # 3 x 80,000 tournaments
python ulang_latih.py --kali 3 --turnamen 200 --ronde 300    # trial run
```

Each repetition trains from scratch and is then evaluated. Results are in `ulangan/<date_time>/`: `perbandingan.csv`, `run_N/` folders (model, `hasil/`, log) and `_asli/` (backup). `hasil/` and `model/ai_model.pkl` are restored when it finishes or is stopped with Ctrl+C. `hasil/laporan/` is not moved, so the images in `RESULTS.md` still appear. While it is running, do not run other commands in this project, and do not delete the `ulangan/` folder.

## 5. Dashboard

```bash
python main.py dashboard                # creates hasil/dashboard.html
python main.py dashboard --serve        # http://127.0.0.1:8000

streamlit run streamlit_app.py          # dark theme, British English
```

| Streamlit page | Contents |
|---|---|
| Overview | Headline figures, win rate and action mix of each character |
| Performance | Tabs: Training, Evaluation, Bluffing, Stability |
| Agents and experiments | Tabs: Comparison, DQN tuning, Experiments |
| Q-table | Best action by hand strength, with filters |
| Games | God Mode coin chart and log |

The main charts and tables are accompanied by a short interpretation, calculated from the current data. The theme is set in `.streamlit/config.toml`. God Mode logs and chart images are shown as recorded, in Indonesian.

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

- `main.py latih` backs up the old model before overwriting it.
- Load only `.pkl` files you trust, because pickle can run code.

### Result files

| File | Contents |
|---|---|
| `model/ai_model*.pkl` | AI models |
| `hasil/*.png`, `hasil/*.csv` | Training charts and reports |
| `hasil/analisis/` | Q-table analysis results |
| `hasil/eksperimen/` | Experiment results |
| `hasil/laporan/` | Uniform charts for [RESULTS.md](RESULTS.md) |
| `ulangan/` | Repeated training results |
| `simulasi/simulasi_*` | God Mode logs and coin charts |

## 8. Common problems

| Symptom | Solution |
|---|---|
| `File model tidak ditemukan` (model file not found) | Train first, or move the model to `model/` |
| `Model dari versi lama` (model from an old version) | Models older than v5 must be retrained |
| `No module named merah_biru` | Run scripts from the project’s root folder |
| Empty dashboard | Run training first so that `hasil/` is populated |
| Broken images in `RESULTS.md` | Run `python -m merah_biru.grafik_laporan` from the project root |
| `... dilewati, belum ada` (skipped, not yet present) appears | The source CSV for that chart has not been created. Run the command that produces it |

## 9. Glossary

| Term | Meaning |
|---|---|
| Ante | Compulsory bet at the start of a round |
| Side pot | Extra pot created when a player goes all-in with fewer coins |
| State | The summary of the situation that the AI sees |
| Q-table | Table of values for each action in each state |
| 95% interval | Range of uncertainty around an average |
