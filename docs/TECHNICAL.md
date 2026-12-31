[← Back to README](../README.md)

# Technical Document

## Reading order

| No. | Section | Contents |
|:---:|---|---|
| [1](#1-ai-model) | AI model | State, actions, learning, advanced agents |
| [2](#2-architecture) | Architecture | Code structure and flow |
| [3](#3-changelog) | Changelog | Version history |
| [4](#4-references) | References | Reading |

## 1. AI model

The AI uses *tabular Q-Learning* and accesses only legitimate information, namely its own cards and opponents’ Red cards.

### State representation (135 states)

Example state: `Strong_Moderate_Cheap_L23`

| Feature | Categories |
|---|---|
| Win probability | `VeryWeak`, very weak (<10%); `Weak`, weak (<25%); `Medium`, medium (<45%); `Strong`, strong (<70%); `VeryStrong`, very strong (the rest) |
| Remaining coins | `Low`, low (≤30); `Moderate`, medium (≤80); `High`, high (>80) |
| Pot odds: call / (pot + call) | `Cheap`, cheap (≤0.2); `Fair`, fair (≤0.4); `Expensive`, expensive (the rest) |
| Opponents remaining | `L1`, `L23`, `L4` (4 or more) |

### Action space

| Action | Description |
|---|---|
| `fold` | Withdraw from the round |
| `call` | Match the bet |
| `small_raise` | Small raise of +10 |
| `pot_raise` | Raise by the size of the pot |
| `all_in` | Wager all coins; may exceed the pot |

If the re-raise limit is reached or coins are insufficient, only `fold` and `call` are available.

### Learning process

- **Reward:** the change in coins since the decision point, so fold is always 0.
- **Exploration:** its probability starts at 0.3 and decays by a factor of `0.999995` to a minimum of 0.05. When exploring, the AI picks the action with the fewest samples.
- **Random bluffs:** not learnt from, because they are not the AI’s decisions.

### Training flow

```mermaid
flowchart TD
    A[Prepare agent] --> B[New tournament: draw characters for 8 seats]
    B --> C[Play one round]
    C --> D[AI updates its action values]
    D -->|2+ players remain| C
    D -->|only the champion left| E[Record statistics]
    E -->|not finished| B
    E --> F[Save model, reports, charts, CSV]
```

Several AI seats at one table use and update the same Q-table.

### Advanced agents

| Agent | How it works |
|---|---|
| DQN | NumPy neural network (9-64-64-5) with a replay buffer and target network |
| Opponent modelling | Q-Learning with an extra state feature for opponents’ raise frequency |
| Multi-agent RL | Several independent Q agents learning simultaneously at one table |

## 2. Architecture

### Folder structure

```
card_tournament_simulation/
├── main.py                  All commands
├── streamlit_app.py         Streamlit dashboard (British English)
├── retrain.py               Repeated training and comparison
├── requirements.txt         Dependencies
├── .streamlit/config.toml   Dashboard theme (dark)
├── red_blue/
│   ├── config.py            Constants, paths, helper functions
│   ├── cards.py             Scoring and win probability
│   ├── profiles.py          Raising, bluffing, rule-based players
│   ├── engine.py            One round, side pots, tournament loop
│   ├── tournament.py        train
│   ├── training.py          Training and testing functions
│   ├── evaluation.py        evaluate
│   ├── advanced.py          agent, tune
│   ├── experiments.py       experiment
│   ├── analysis.py          analyse
│   ├── god_mode.py          watch
│   ├── dashboard.py         dashboard
│   ├── reports.py           Metrics, text, charts, CSV
│   ├── report_charts.py     Uniform charts from CSV
│   ├── storage.py           Load and back up models
│   ├── legacy.py            Loads pre-translation models
│   └── agents/              q_learning, dqn, opponent_model
├── model/                   AI models (.pkl)
├── docs/                    Documentation
├── results/reports/           Images for RESULTS.md
├── retraining/              Repeated training results
└── tests/                   Automated tests
```

### Layers

```mermaid
flowchart TD
    M[main.py] --> A[Commands: tournament, evaluation, advanced, experiments, god_mode]
    M --> O[Output: analysis, dashboard]
    A --> R[engine]
    R --> K[cards, profiles]
    R --> G[agents]
    A --> P[storage]
    K --> C[config]
```

### One round

```mermaid
sequenceDiagram
    participant T as Flow
    participant R as engine
    participant P as profiles
    participant G as agents
    T->>R: play_round(profiles, coins, cards, agent)
    loop each turn
        alt AI seat
            R->>G: get_state, choose_action
        else rule-based player
            R->>P: non_ai_action
        end
        R->>G: observe(seat, action)
    end
    R->>R: split_pot
    R->>G: end_round(decisions, reward)
    R-->>T: pot, winner, profit, trend
```

### Agent contract

A new agent need only inherit from `MLAgent` and override the methods required.

| Method | Called when |
|---|---|
| `start_table()` | Sitting down at a new table |
| `get_state(...)` | On the AI’s turn, before choosing |
| `choose_action(state, legal)` | Choosing among legal actions |
| `observe(seat, action)` | A public action occurs at the table |
| `end_round(decisions)` | The round ends |

The attribute `frozen = True` switches off learning during testing. The `agent` parameter of `play_round` may be a single agent or `{seat: agent}`.

### Report charts

`report_charts.build_charts()` only reads CSV files in `results/`, so it can run without a model or retraining. The full report menu in `analyse` calls it automatically. `red_blue/__init__.py` uses the `Agg` backend, so no chart windows appear.

`retrain.py` sits outside the package. It calls `main.py train` and `main.py evaluate` as separate processes.

### Streamlit dashboard

`streamlit_app.py` only reads `results/`, `model/`, `simulations/` and `retraining/`. It no longer displays the files in `docs/`. Charts are drawn with Altair on a dark theme defined in `.streamlit/config.toml`. Column names and values are turned into display labels at load time, and interpretations are generated from the loaded data. Each chart sits in a bordered panel under a red-and-blue page banner. The Games page reads totals from the God Mode log and draws coins from the CSV file saved beside it.

### Design decisions

- **A single round engine** serves training, evaluation and God Mode, so the rules are identical.
- **Only legitimate information** enters the state: own cards, opponents’ Red cards and public actions.
- **Old models remain readable:** `storage` redirects `MLAgent` classes from the old structure to their new location.

### Points to watch when changing the code

- Elimination and the tournament loop exist only in `engine.play_table`, used by training, practice runs and God Mode.
- The `bomb` experiment and test modes change global values temporarily, so do not run them in parallel within one process.
- If the meaning of the state or reward changes, increase `MODEL_VERSION`.
- After changing the code, run `python -m unittest discover tests`.

## 3. Changelog

### v5.0 (December 2026)

> `ai_model*.pkl` files from earlier versions are **incompatible**. Retrain from scratch.

- Rules: the last remaining player wins immediately, and a small all-in no longer reopens betting.
- AI: reward is calculated from the decision point, and win probability is calculated exactly.
- Features: DQN, opponent modelling, multi-agent, experiments, DQN tuning and a dashboard.
- Structure: `red_blue/` package, `model/` folder and automated tests.
- Reports: uniform charts in `results/reports/`, with no chart windows.
- Tools: `retrain.py` to measure variation between trainings.
- Streamlit dashboard: dark theme, British English, five pages, tidier charts and data-based interpretations. The documentation pages have been removed. Each page now has headline figures, more charts and a themed banner.
- `retrain.py` no longer moves `results/reports/` during training.
- Results: the four-agent comparison (5 seeds) and variation between trainings (3 runs) added to `RESULTS.md`.

### v4.0 (December 2026): New betting rules

- The first turn rotates each round.
- Raises are limited to the size of the pot, except for a deliberately chosen all-in.
- At most 2 re-raises per round.

### v3.0 (December 2026): AI improvements

- New state based on win probability, pot odds, number of opponents and coins (135 states).
- The AI chooses its own raise size (5 actions).
- Bluffing measured with an A/B test and 95% confidence intervals. The chance-level baseline was removed.
- Added the `evaluation.py` script.

### v2.0 (December 2026): Bug fixes

<details>
<summary>Show details</summary>

**Fixes**

- Inverted sign of the AI’s reward for the ante.
- Pot lost in God Mode when every player folded.
- Eliminated players counted as folds in the `Copycat` trend.
- `--resume` and `--no-show` ignored without `--tournaments`.
- A typing error in the menu treated as a request for new training.
- `--tournaments 0` or non-numeric input caused a traceback.
- Champion not detected if a tournament stopped at the round limit.
- Rounds survived overstated by 1.
- Minimum `matplotlib` version raised to 3.6.

**Changes**

- Call matches the highest bet, with a response phase and side pots.
- The AI state uses both cards.
- Training and God Mode use one round function.
- Old models are backed up (`.bak`).

</details>

### v1.0 (May 2026)

- Initial version with 8 players.

## 4. References

- Sutton & Barto, *Reinforcement Learning: An Introduction*
- David Silver, *RL Course* (UCL)
- Stanford CS234
- Osborne & Rubinstein, *An Introduction to Game Theory*
- David Sklansky, *The Theory of Poker*
