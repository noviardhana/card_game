# Red-Blue Card Tournament

A simulation of a card tournament built on bluffing and probability, with an AI agent that learns to play.

![Version](https://img.shields.io/badge/version-5.0-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Licence](https://img.shields.io/badge/licence-MIT-green)

## Features

- A Q-Learning agent that plays against eight rule-based characters.
- DQN, opponent modelling and multi-agent variants for comparison.
- Evaluation scenarios, experiments, Q-table analysis and repeated training.
- God Mode to watch games with every card visible.
- A dark-themed Streamlit dashboard with charts and short interpretations.

## The game in brief

Each player starts with 100 coins and receives one face-up Red card and one secret Blue card from a deck of `1`–`10` plus a Joker. Players fold, call or raise, and the last player with coins wins. See the [full rules](docs/GUIDE.md#1-rules-of-the-game).

## Requirements

- Python 3.10 or later (required by the dashboard's Streamlit version)
- The packages in `requirements.txt`

## Getting started

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py latih --turnamen 80000 --no-show   # train the AI
python main.py tonton                             # watch a tournament
streamlit run streamlit_app.py                    # open the dashboard
```

Trained models (`*.pkl`) are not stored in the repository, so train the AI before using the features that need a model.

## Commands

Command names are in Indonesian.

| Command | Purpose |
|---|---|
| `python main.py` | List all commands |
| `python main.py latih` | Train the AI |
| `python main.py evaluasi` | Evaluate it in six scenarios |
| `python main.py analisis` | Analyse the Q-table |
| `python main.py eksperimen` | Run the experiments |
| `python main.py agen banding` | Compare the agents |
| `python main.py tala` | Tune the DQN |
| `python main.py tonton` | Watch a tournament |
| `python ulang_latih.py --kali 3` | Repeat training and compare |
| `python -m unittest discover tests` | Run the automated tests |

## Headline results (v5.0)

| Measure | Value |
|---|---:|
| AI tournament win rate in training (chance level 12.5%) | 33.26% |
| Coins per round, 100-coin evaluation | +39.67 ± 2.05 |
| One-to-one duels won | 71.6–90.1% |

These results are against rule-based opponents only; see the [limitations](docs/ANALYSIS.md#9-limits-of-the-conclusions).

## Project layout

```
main.py            All commands
streamlit_app.py   Dashboard
ulang_latih.py     Repeated training
merah_biru/        Game engine and agents
docs/              Documentation
hasil/             Results and charts
tests/             Automated tests
```

## Documentation

| Document | Contents |
|---|---|
| [User guide](docs/GUIDE.md) | Rules, characters, commands, dashboard, common problems |
| [Technical](docs/TECHNICAL.md) | AI model, architecture, version history, references |
| [Results](docs/RESULTS.md) | Test figures and charts |
| [Analysis](docs/ANALYSIS.md) | Findings, cautions, limitations, plans |

## Licence

A portfolio and educational project released under the [MIT Licence](LICENSE). A credit to *"Simulasi Turnamen Kartu"* is appreciated.
