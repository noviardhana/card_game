[← Back to README](../README.md) · [Analysis, findings and limitations →](ANALYSIS.md)

# v5.0 Test Results

The figures on this page come from the log `result_v5.txt` (`latih` with 80,000 tournaments, `evaluasi`, `analisis`, `eksperimen`), the `agen banding --seed 5` run, the `ulang_latih.py --kali 3` run and the files in `hasil/`. All images are in `hasil/laporan/` and are produced with `python -m merah_biru.grafik_laporan`. Their interpretation is in [ANALYSIS.md](ANALYSIS.md).

## Reading order

| No. | Section | Contents |
|:---:|---|---|
| [1](#1-summary) | Summary | Headline figures |
| [2](#2-training-over-80000-tournaments) | Training over 80,000 tournaments | Performance while learning |
| [3](#3-evaluation-in-six-scenarios) | Evaluation in six scenarios | AI strength without exploration or bluffing |
| [4](#4-strategy-comparison-20000-rounds-100-coins) | Strategy comparison (20,000 rounds, 100 coins) | Coins per round for each character |
| [5](#5-variation-between-trainings) | Variation between trainings | Consistency over 3 trainings |
| [6](#6-contents-of-the-q-table) | Contents of the Q-table | How the AI decides |
| [7](#7-effect-of-bluffing) | Effect of bluffing | A/B test results |
| [8](#8-experiments) | Experiments | Duels and game conditions |
| [9](#9-dqn-tuning) | DQN tuning | Network configurations |
| [10](#10-agent-comparison) | Agent comparison | Four types of agent |

## 1. Summary

These tests answer two questions: how strong is the AI against eight rule-based characters, and how does it make decisions? In brief, the AI wins most often during training, makes a profit in every evaluation scenario and comes out ahead in every duel.

| Measure | Value |
|---|---:|
| AI win rate during training | 33.26% (chance level per seat 12.5%) |
| Coins per round, 100-coin evaluation | +39.67 ± 2.05 |
| One-to-one duels won | 71.6–90.1% |
| Decisions learnt from | 983,660 |
| States encountered | 120 of 135 |
| Best agent in the 5-seed test (20,000 tournaments) | Q-Learning, +40.28 ± 0.32 (DQN indistinguishable) |

Sections 2–4 and 6–8 come from a single training. Variation between trainings is measured separately in [section 5](#5-variation-between-trainings).

## 2. Training over 80,000 tournaments

Each tournament has 8 players with randomly drawn characters. The AI learns as it plays.

![Win rate, survival and action mix of each character](../hasil/laporan/01_karakter.png)

*Figure 1. Win rate, survival and action mix of each character.*

| Character | Win rate | Rounds survived | Fold / Call / Raise (%) |
|---|---:|---:|---|
| AI_Belajar | 33.26% | 16.20 | 54.4 / 7.4 / 38.1 |
| Trapper | 16.85% | 32.08 | 34.6 / 25.4 / 40.0 |
| Pressure_Sensitive | 14.60% | 116.29 | 33.5 / 49.8 / 16.7 |
| Kelly_like | 14.27% | 21.38 | 16.5 / 49.3 / 34.2 |
| Copycat | 11.91% | 39.04 | 26.4 / 52.1 / 21.4 |
| Penakut_Bom | 9.53% | 44.91 | 48.1 / 22.5 / 29.4 |
| Calling_Station | 5.45% | 39.35 | 0.9 / 95.6 / 3.5 |
| Maniak | 4.82% | 12.05 | 18.3 / 20.2 / 61.5 |
| Batu | 1.83% | 82.78 | 67.2 / 30.1 / 2.7 |

The AI wins most often (33.26%, followed by `Trapper` at 16.85%) although it survives only 16.20 rounds on average. `Pressure_Sensitive` survives longest (116.29 rounds).

![AI win rate and exploration probability over time](../hasil/laporan/02_training.png)

*Figure 2. AI win rate and exploration probability over time.*

The AI’s win rate rises from 21.2% in the first batch to an average of 36.4% over the last 10 batches. Exploration reaches its floor of 0.05 at around tournament 33,600. A Joker Bomb was recorded 474,836 times and a Double Joker 237,375 times.

These figures were measured during training, while exploration and bluffing were still active.

## 3. Evaluation in six scenarios

The model is tested under different conditions and compared with two baseline strategies: always call and always fold.

![The AI compared with two baseline strategies](../hasil/laporan/03_evaluasi.png)

*Figure 3. The AI compared with two baseline strategies.*

| Scenario | AI | Always call | Always fold |
|---|---:|---:|---:|
| 100 coins, round 10, neutral trend | +39.67 ± 2.05 | −16.83 ± 2.12 | −5.00 |
| 25 coins | +7.64 ± 0.57 | −3.85 ± 0.65 | −5.00 |
| 50 coins | +16.18 ± 0.99 | −9.29 ± 1.19 | −5.00 |
| Rounds 1–5 | +39.90 ± 2.06 | −15.09 ± 2.06 | −5.00 |
| Aggressive trend | +39.34 ± 2.04 | −18.24 ± 2.24 | −5.00 |
| Passive trend | +38.62 ± 2.02 | −18.63 ± 2.19 | −5.00 |

Unit: coins per round.

The AI is profitable in all six scenarios, whereas both baselines always lose. Table trend and early-game phase make almost no difference (38.62 to 39.90). Stack size matters most: profit falls to 16.18 with 50 coins and 7.64 with 25 coins, because less can be wagered. The loss from always folding stays at −5, the size of the ante.

## 4. Strategy comparison (20,000 rounds, 100 coins)

This section measures the average coins each character earns per round. The AI earns +40.29, about three times as much as `Pressure_Sensitive` in second place (+12.93). The AI folds in 77.6% of decisions, calls in 3.0% and raises in 19.4%. `Calling_Station` and `Maniak` lose most, at −25.75 and −25.11 respectively.

![Average coins per round for each character](../hasil/laporan/04_koin_per_ronde.png)

*Figure 4. Average coins per round for each character.*

## 5. Variation between trainings

The main AI was retrained from scratch 3 times, with 80,000 tournaments each, then evaluated (`python ulang_latih.py --kali 3`).

| Measure | Run 1 | Run 2 | Run 3 | Mean ± 95% interval |
|---|---:|---:|---:|---:|
| Training win rate (%) | 33.85 | 33.79 | 33.90 | 33.85 ± 0.14 |
| Win rate, last 10 batches (%) | 37.49 | 37.92 | 36.93 | 37.45 ± 1.24 |
| Rounds survived | 15.44 | 15.64 | 15.86 | 15.65 ± 0.52 |
| Fold (%) | 54.07 | 54.46 | 54.37 | 54.30 ± 0.51 |
| Call (%) | 7.47 | 6.84 | 6.95 | 7.09 ± 0.84 |
| Raise (%) | 38.46 | 38.70 | 38.68 | 38.61 ± 0.33 |

| Evaluation (coins per round) | Run 1 | Run 2 | Run 3 | Mean ± 95% interval |
|---|---:|---:|---:|---:|
| 100 coins, round 10, neutral trend | 40.03 | 39.44 | 39.89 | 39.79 ± 0.77 |
| 25 coins | 7.51 | 7.66 | 7.79 | 7.65 ± 0.35 |
| 50 coins | 18.19 | 17.90 | 16.23 | 17.44 ± 2.63 |
| Rounds 1–5 | 40.12 | 39.66 | 39.95 | 39.91 ± 0.58 |
| Aggressive trend | 39.56 | 39.24 | 39.38 | 39.39 ± 0.40 |
| Passive trend | 38.83 | 38.45 | 38.74 | 38.67 ± 0.49 |

Intervals are calculated between trainings (t-distribution, 3 runs). The results are stable: the standard deviation of the evaluation is below 0.35 coins, except in the 50-coin scenario (1.06).

The training win rate in section 2 (33.26%) is slightly below these three runs (33.79–33.90%). The cause has not been examined. The old run’s 100-coin evaluation (+39.67) agrees with the new runs.

## 6. Contents of the Q-table

The Q-table stores the estimated coins from each action in each situation (state). Fold is always 0.

![Best action and Q-value per state](../hasil/laporan/05_q_table.png)

*Figure 5. Best action and Q-value per state.*

![Q-values by hand strength and remaining coins](../hasil/laporan/06_kekuatan_kartu.png)

*Figure 6. Q-values by hand strength and remaining coins.*

| Hand strength | Mean Q, call | Mean Q, raise |
|---|---:|---:|
| SangatLemah (very weak) | −61.5 | −38.2 |
| Lemah (weak) | −45.1 | −20.5 |
| Sedang (medium) | −23.7 | −4.9 |
| Kuat (strong) | +1.5 | +29.3 |
| SangatKuat (very strong) | +80.2 | +99.4 |

The gap between the Q-values of raise and fold grows with hand strength. With few coins the values are closer to zero, which does not yet mean the AI is more reckless (see [ANALYSIS.md](ANALYSIS.md)).

![Decisiveness and amount of data per state](../hasil/laporan/07_keandalan.png)

*Figure 7. Decisiveness and amount of data per state.*

The most frequent state was visited 158,323 times, whereas 12 states were visited fewer than 30 times, so their values are less reliable.

Of the 115 states in the automatic summary, the best action is fold in 66 (57.4%), call in 14 (12.2%) and raise in 35 (30.4%). The share of raises is lower when the price is high (24.0%, against 31.1% when cheap) and when there is only one opponent (25.6%, against 33.3% with four or more).

## 7. Effect of bluffing

In this simulation, a bluff is an intention to fold that is randomly turned into a raise. Its value is measured by comparing the result of bluffing with the result of folding.

Every character has a negative value, meaning that folding is better than bluffing at random. The smallest loss is for `Maniak` (−2.03) and the largest for the AI (−25.47). A high percentage of bluffs won does not guarantee a profit.

![Bluff value and raise size](../hasil/laporan/10_bluff.png)

*Figure 8. Bluff value and raise size.*

| Character | Bluffs | Bluffs won | Honest / bluff raise (coins) | Bluff value |
|---|---:|---:|---|---:|
| Maniak | 55,930 | 51.70% | 40.6 / 39.4 | −2.03 ± 0.62 |
| Batu | 137,444 | 43.76% | 0.0 / 22.3 | −4.36 ± 0.18 |
| Penakut_Bom | 87,358 | 47.43% | 33.6 / 25.8 | −5.13 ± 0.22 |
| Copycat | 78,070 | 37.93% | 33.9 / 26.2 | −10.20 ± 0.21 |
| Kelly_like | 17,173 | 36.85% | 42.2 / 25.5 | −10.73 ± 0.42 |
| Trapper | 173,266 | 41.25% | 37.7 / 29.3 | −10.92 ± 0.16 |
| Pressure_Sensitive | 282,091 | 32.09% | 18.9 / 38.3 | −17.53 ± 0.16 |
| Calling_Station | 1,271 | 31.16% | 26.2 / 26.7 | −20.94 ± 2.69 |
| AI_Belajar | 87,911 | 26.90% | 267.3 / 45.3 | −25.47 ± 0.43 |

Bluff value = the average result of “bluffing” minus that of “folding” (95% interval). There were 167,229 “Joker Bomb draw” rounds in which the pot was returned.

## 8. Experiments

Each experiment changes one condition to see its effect on the AI’s results.

### One-to-one duels

Figures show the win percentage of the row character against the column character, over 2,000 duels.

The AI wins 71.6–90.1% of every match-up. `Pressure_Sensitive` is its hardest opponent. Among the rule-based characters, `Kelly_like` beats all the others, whereas `Batu` almost always loses.

![One-to-one duel results](../hasil/laporan/08_duel.png)

*Figure 9. One-to-one duel results.*

### Starting stack, learning rate, Joker Bomb and new opponents

![Summary of four experiments](../hasil/laporan/09_eksperimen.png)

*Figure 10. Summary of four experiments.*

#### Starting stack and learning rate

The AI’s win rate climbs sharply from 25 to 100 coins, then rises only a little at 200 coins. Profit per round keeps growing roughly in proportion to the stack. For the learning rate, 0.001 and 0.01 give equivalent results, while larger values reduce profit.

| Starting coins | Profit per round | Tournament win rate |
|---:|---:|---:|
| 25 | 8.61 ± 0.38 | 34.1% |
| 50 | 18.79 ± 0.67 | 49.5% |
| 100 | 40.95 ± 1.34 | 59.4% |
| 200 | 81.98 ± 2.54 | 61.6% |

| Learning rate | Profit per round |
|---:|---:|
| 0.001 | 41.04 ± 1.35 |
| 0.01 | 40.95 ± 1.34 |
| 0.05 | 35.96 ± 1.23 |
| 0.2 | 27.55 ± 1.05 |

#### Joker Bomb

This experiment compares play with and without the Joker Bomb rule. “Risky cards” means a Blue card that is a Joker or a 10. Profit is almost the same in both conditions. The difference lies in playing style: with risky cards, the Bomb makes the AI call more often (10.9% against 6.0%) and raise less often (38.8% against 45.9%).

| Rules | Profit, all rounds | Fold / Call / Raise, all (%) | Fold / Call / Raise, risky cards (%) |
|---|---:|---|---|
| With Bomb | 40.95 ± 1.34 | 72.3 / 8.0 / 19.7 | 50.3 / 10.9 / 38.8 |
| Without Bomb | 41.07 ± 1.31 | 77.6 / 3.1 / 19.3 | 48.1 / 6.0 / 45.9 |

#### New opponents

The AI is trained against one type of opponent, then tested against the same or a different type. Every combination is still profitable. The lowest result occurs when it is trained against aggressive opponents and tested against passive ones (30.08).

| Trained against | Tested against | Profit per round |
|---|---|---:|
| Passive | Passive | 35.09 ± 1.16 |
| Passive | Aggressive | 44.83 ± 1.45 |
| Aggressive | Passive | 30.08 ± 1.05 |
| Aggressive | Aggressive | 43.03 ± 1.40 |

## 9. DQN tuning

DQN is a version of the AI that uses a neural network in place of a table. Tuning was done in two stages: choosing configurations by validation profit, then comparing those selected over 5 seeds.

![DQN tuning and multi-seed test](../hasil/laporan/11_dqn.png)

*Figure 11. DQN tuning and multi-seed test.*

From `hasil/tuning_dqn.csv` (validation profit per configuration):

| Configuration | Validation profit |
|---|---:|
| lr_kecil (low learning rate) | 40.12 |
| neuron_32 (32 neurons) | 40.08 |
| bawaan (default) | 39.72 |
| sering_latih (train more often) | 39.69 |
| neuron_128 (128 neurons) | 39.20 |
| eksplorasi_cepat_turun (faster exploration decay) | 38.65 |
| batch_256 | 38.40 |
| lr_besar (high learning rate) | 38.02 |

From `hasil/banding_seed.csv` (5 seeds, 95% interval):

| Agent | Coins per round |
|---|---:|
| DQN lr_kecil | +40.05 ± 0.32 |
| DQN default | +38.93 ± 1.17 |
| Q-Learning | +38.75 ± 0.75 |

At the validation stage, `lr_kecil` is highest, almost level with `neuron_32`. Over 5 seeds, `lr_kecil` remains highest and most stable (interval ±0.32), but its interval still overlaps that of the default DQN.

## 10. Agent comparison

Four types of agent were each trained for 20,000 tournaments with 5 seeds, then tested against the rule-based players (`python main.py agen banding --seed 5`).

![Agent comparison](../hasil/laporan/12_agen.png)

*Figure 12. Coins per round for each type of agent.*

| Agent | Coins per round | Paired difference from Q-Learning |
|---|---:|---:|
| Q-Learning | +40.28 ± 0.32 | (reference) |
| DQN | +39.84 ± 1.22 | −0.44 ± 1.24 |
| Opponent modelling | +38.78 ± 0.66 | −1.50 ± 0.60 |
| Multi-agent | +38.09 ± 2.11 | −2.19 ± 2.12 |

The 95% intervals are calculated between seeds. For multi-agent, the agent tested is the one with the most tournament wins for each seed. Training here was 20,000 tournaments, so these figures are not directly comparable with the 80,000-tournament AI elsewhere.
