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

Example state: `Kuat_Cukup_Murah_L23`

| Feature | Categories |
|---|---|
| Win probability | `SangatLemah`, very weak (<10%); `Lemah`, weak (<25%); `Sedang`, medium (<45%); `Kuat`, strong (<70%); `SangatKuat`, very strong (the rest) |
| Remaining coins | `Sedikit`, low (≤30); `Cukup`, medium (≤80); `Banyak`, high (>80) |
| Pot odds: call / (pot + call) | `Murah`, cheap (≤0.2); `Wajar`, fair (≤0.4); `Mahal`, expensive (the rest) |
| Opponents remaining | `L1`, `L23`, `L4` (4 or more) |

### Action space

| Action | Description |
|---|---|
| `fold` | Withdraw from the round |
| `call` | Match the bet |
| `raise_kecil` | Small raise of +10 |
| `raise_pot` | Raise by the size of the pot |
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
simulasi_turnamen_kartu/
├── main.py                  All commands
├── streamlit_app.py         Streamlit dashboard (British English)
├── ulang_latih.py           Repeated training and comparison
├── requirements.txt         Dependencies
├── .streamlit/config.toml   Dashboard theme (dark)
├── merah_biru/
│   ├── konfigurasi.py       Constants, paths, helper functions
│   ├── kartu.py             Scoring and win probability
│   ├── profil.py            Raising, bluffing, rule-based players
│   ├── ronde.py             One round, side pots, tournament loop
│   ├── turnamen.py          latih
│   ├── latihan.py           Training and testing functions
│   ├── evaluasi.py          evaluasi
│   ├── lanjutan.py          agen, tala
│   ├── eksperimen.py        eksperimen
│   ├── analisis.py          analisis
│   ├── god_mode.py          tonton
│   ├── dashboard.py         dashboard
│   ├── laporan.py           Metrics, text, charts, CSV
│   ├── grafik_laporan.py    Uniform charts from CSV
│   ├── penyimpanan.py       Load and back up models
│   └── agen/                q_learning, dqn, model_lawan
├── model/                   AI models (.pkl)
├── docs/                    Documentation
├── hasil/laporan/           Images for RESULTS.md
├── ulangan/                 Repeated training results
└── tests/                   Automated tests
```

### Layers

```mermaid
flowchart TD
    M[main.py] --> A[Commands: turnamen, evaluasi, lanjutan, eksperimen, god_mode]
    M --> O[Output: analisis, dashboard]
    A --> R[ronde]
    R --> K[kartu, profil]
    R --> G[agen]
    A --> P[penyimpanan]
    K --> C[konfigurasi]
```

### One round

```mermaid
sequenceDiagram
    participant T as Flow
    participant R as ronde
    participant P as profil
    participant G as agen
    T->>R: mainkan_ronde(profil, koin, kartu, agen)
    loop each turn
        alt AI seat
            R->>G: dapatkan_state, pilih_aksi
        else rule-based player
            R->>P: tentukan_aksi_non_ai
        end
        R->>G: amati(kursi, aksi)
    end
    R->>R: bagi_pot
    R->>G: akhiri_ronde(keputusan, reward)
    R-->>T: pot, winner, profit, trend
```

### Agent contract

A new agent need only inherit from `AgenML` and override the methods required.

| Method | Called when |
|---|---|
| `mulai_meja()` | Sitting down at a new table |
| `dapatkan_state(...)` | On the AI’s turn, before choosing |
| `pilih_aksi(state, legal)` | Choosing among legal actions |
| `amati(kursi, aksi)` | A public action occurs at the table |
| `akhiri_ronde(keputusan)` | The round ends |

The attribute `beku = True` switches off learning during testing. The `agen` parameter of `mainkan_ronde` may be a single agent or `{seat: agent}`.

### Report charts

`grafik_laporan.buat()` only reads CSV files in `hasil/`, so it can run without a model or retraining. The full report menu in `analisis` calls it automatically. `merah_biru/__init__.py` uses the `Agg` backend, so no chart windows appear.

`ulang_latih.py` sits outside the package. It calls `main.py latih` and `main.py evaluasi` as separate processes.

### Streamlit dashboard

`streamlit_app.py` only reads `hasil/`, `model/`, `simulasi/` and `ulangan/`. It no longer displays the files in `docs/`. Charts are drawn with Altair on a dark theme defined in `.streamlit/config.toml`. Indonesian column names and values are translated at load time, and interpretations are generated from the loaded data.

### Design decisions

- **A single round engine** serves training, evaluation and God Mode, so the rules are identical.
- **Only legitimate information** enters the state: own cards, opponents’ Red cards and public actions.
- **Old models remain readable:** `penyimpanan` redirects `AgenML` classes from the old structure to their new location.

### Points to watch when changing the code

- Elimination and the tournament loop exist only in `ronde.putar_meja`, used by training, practice runs and God Mode.
- The `bom` experiment and test modes change global values temporarily, so do not run them in parallel within one process.
- If the meaning of the state or reward changes, increase `VERSI_MODEL`.
- After changing the code, run `python -m unittest discover tests`.

## 3. Changelog

### v5.0 (December 2026)

> `ai_model*.pkl` files from earlier versions are **incompatible**. Retrain from scratch.

- Rules: the last remaining player wins immediately, and a small all-in no longer reopens betting.
- AI: reward is calculated from the decision point, and win probability is calculated exactly.
- Features: DQN, opponent modelling, multi-agent, experiments, DQN tuning and a dashboard.
- Structure: `merah_biru/` package, `model/` folder and automated tests.
- Reports: uniform charts in `hasil/laporan/`, with no chart windows.
- Tools: `ulang_latih.py` to measure variation between trainings.
- Streamlit dashboard: dark theme, British English, five pages, tidier charts and data-based interpretations. The documentation pages have been removed.
- `ulang_latih.py` no longer moves `hasil/laporan/` during training.
- Results: the four-agent comparison (5 seeds) and variation between trainings (3 runs) added to `RESULTS.md`.

### v4.0 (December 2026): New betting rules

- The first turn rotates each round.
- Raises are limited to the size of the pot, except for a deliberately chosen all-in.
- At most 2 re-raises per round.

### v3.0 (December 2026): AI improvements

- New state based on win probability, pot odds, number of opponents and coins (135 states).
- The AI chooses its own raise size (5 actions).
- Bluffing measured with an A/B test and 95% confidence intervals. The chance-level baseline was removed.
- Added the `evaluasi_ai.py` script.

### v2.0 (December 2026): Bug fixes

<details>
<summary>Show details</summary>

**Fixes**

- Inverted sign of the AI’s reward for the ante.
- Pot lost in God Mode when every player folded.
- Eliminated players counted as folds in the `Copycat` trend.
- `--lanjut` and `--no-show` ignored without `--turnamen`.
- A typing error in the menu treated as a request for new training.
- `--turnamen 0` or non-numeric input caused a traceback.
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
