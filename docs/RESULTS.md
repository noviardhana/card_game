[← Back to README](../README.md) · [Analysis, findings and limitations →](ANALYSIS.md)

# v5.0 Test Results

The figures on this page come from the log `result_v5_new.txt` (`train` with 100,000 tournaments, `evaluate`, `experiment`, `tune`, `analyse` and `agent compare --seed 5`) and from `retrain.py --runs 3 --tournaments 100000`. All images are in `results/reports/` and are produced with `python -m red_blue.report_charts`. Their interpretation is in [ANALYSIS.md](ANALYSIS.md).

## Reading order

| No. | Section | Contents |
|:---:|---|---|
| [1](#1-summary) | Summary | Headline figures |
| [2](#2-training-over-100000-tournaments) | Training over 100,000 tournaments | Performance while learning |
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
| AI win rate during training | 33.88% (chance level per seat 12.5%) |
| Coins per round, 100-coin evaluation | +39.35 ± 2.02 |
| One-to-one duels won | 70.8–90.3% |
| Decisions learnt from | 1,169,094 |
| States encountered | 120 of 135 |
| Best agent in the 5-seed comparison (20,000 tournaments) | DQN, +40.88 ± 0.28 (Q-Learning indistinguishable) |

Sections 2–4 and 6–8 come from a single training. Variation between trainings is measured in [section 5](#5-variation-between-trainings).

## 2. Training over 100,000 tournaments

Each tournament has 8 players with randomly drawn characters. The AI learns as it plays.

![Win rate, survival and action mix of each character](../results/reports/01_characters.png)

*Figure 1. Win rate, survival and action mix of each character.*

| Character | Win rate | Rounds survived | Fold / Call / Raise (%) |
|---|---:|---:|---|
| Learning_AI | 33.88% | 15.47 | 54.8 / 6.8 / 38.5 |
| Trapper | 16.67% | 31.78 | 34.6 / 25.4 / 40.0 |
| Pressure_Sensitive | 14.29% | 122.98 | 33.4 / 49.9 / 16.7 |
| Kelly_like | 14.17% | 21.64 | 16.4 / 49.4 / 34.2 |
| Copycat | 12.21% | 40.52 | 26.5 / 51.9 / 21.6 |
| Bomb_Fearer | 9.47% | 45.53 | 48.1 / 22.4 / 29.4 |
| Calling_Station | 5.46% | 40.14 | 0.9 / 95.6 / 3.5 |
| Maniac | 4.80% | 12.16 | 18.4 / 20.1 / 61.6 |
| Rock | 1.72% | 111.64 | 67.9 / 29.4 / 2.7 |

The AI wins most often (33.88%, followed by `Trapper` at 16.67%) although it survives only 15.47 rounds on average. `Pressure_Sensitive` survives longest (122.98 rounds).

![AI win rate and exploration probability over time](../results/reports/02_training.png)

*Figure 2. AI win rate and exploration probability over time.*

These figures were measured during training, while exploration and bluffing were still active. The history per batch is in `results/training_history.csv`.

## 3. Evaluation in six scenarios

The model is tested under different conditions and compared with two baseline strategies: always call and always fold.

![The AI compared with two baseline strategies](../results/reports/03_evaluation.png)

*Figure 3. The AI compared with two baseline strategies.*

| Scenario | AI | Always call | Always fold |
|---|---:|---:|---:|
| 100 coins, round 10, neutral trend | +39.35 ± 2.02 | −16.83 ± 2.12 | −5.00 |
| 25 coins | +7.78 ± 0.58 | −3.85 ± 0.65 | −5.00 |
| 50 coins | +18.65 ± 1.08 | −9.29 ± 1.19 | −5.00 |
| Rounds 1–5 | +39.30 ± 2.02 | −15.09 ± 2.06 | −5.00 |
| Aggressive trend | +38.91 ± 2.00 | −18.24 ± 2.24 | −5.00 |
| Passive trend | +38.25 ± 1.98 | −18.63 ± 2.19 | −5.00 |

Unit: coins per round.

The AI is profitable in all six scenarios, whereas both baselines always lose. Table trend and early-game phase make little difference (38.25 to 39.35). Stack size matters most: profit falls to 18.65 with 50 coins and 7.78 with 25 coins, because less can be wagered. The loss from always folding stays at −5, the size of the ante.

## 4. Strategy comparison (20,000 rounds, 100 coins)

This section measures the average coins each character earns per round. The AI earns +41.00, more than three times as much as `Pressure_Sensitive` in second place (+12.63). The AI folds in 78.1% of decisions, calls in 2.0% and raises in 19.9%. `Maniac` and `Calling_Station` lose most, at −25.78 and −23.62 respectively.

![Average coins per round for each character](../results/reports/04_coins_per_round.png)

*Figure 4. Average coins per round for each character.*

## 5. Variation between trainings

The main AI was retrained from scratch 3 times, with 100,000 tournaments each, then evaluated (`python retrain.py --runs 3 --tournaments 100000`).

| Measure | Run 1 | Run 2 | Run 3 | Mean ± 95% interval |
|---|---:|---:|---:|---:|
| Training win rate (%) | 34.11 | 34.38 | 34.04 | 34.18 ± 0.45 |
| Win rate, last 10 batches (%) | 36.46 | 36.60 | 35.71 | 36.26 ± 1.19 |
| Rounds survived | 16.23 | 16.66 | 17.01 | 16.63 ± 0.97 |
| Fold (%) | 54.71 | 54.97 | 55.03 | 54.90 ± 0.42 |
| Call (%) | 6.99 | 7.10 | 6.52 | 6.87 ± 0.76 |
| Raise (%) | 38.31 | 37.93 | 38.45 | 38.23 ± 0.67 |

| Evaluation (coins per round) | Run 1 | Run 2 | Run 3 | Mean ± 95% interval |
|---|---:|---:|---:|---:|
| 100 coins, round 10, neutral trend | 38.28 | 38.70 | 33.23 | 36.74 ± 7.56 |
| 25 coins | 7.62 | 7.56 | 7.61 | 7.60 ± 0.08 |
| 50 coins | 16.67 | 17.84 | 16.68 | 17.06 ± 1.67 |
| Rounds 1–5 | 38.49 | 38.90 | 32.50 | 36.63 ± 8.89 |
| Aggressive trend | 38.38 | 38.71 | 34.78 | 37.29 ± 5.41 |
| Passive trend | 37.88 | 37.99 | 33.46 | 36.44 ± 6.42 |

Intervals are calculated between trainings (t-distribution, 3 runs). Training behaviour is stable, but the 100-coin evaluations are not: Run 3 is about 3.5 to 6 coins below Runs 1 and 2 in the four 100-coin scenarios. The cause has not been examined.

## 6. Contents of the Q-table

The Q-table stores the estimated coins from each action in each situation (state). Fold is always 0.

![Best action and Q-value per state](../results/reports/05_q_table.png)

*Figure 5. Best action and Q-value per state.*

![Q-values by hand strength and remaining coins](../results/reports/06_card_strength.png)

*Figure 6. Q-values by hand strength and remaining coins.*

| Hand strength | Mean Q, call | Mean Q, raise |
|---|---:|---:|
| VeryWeak | −59.2 | −37.4 |
| Weak | −45.2 | −21.8 |
| Medium | −31.3 | −2.9 |
| Strong | −1.0 | +19.0 |
| VeryStrong | +82.4 | +102.5 |

The gap between the Q-values of raise and fold grows with hand strength. With few coins the values are generally closer to zero, which does not mean the AI is more reckless (see [ANALYSIS.md](ANALYSIS.md)).

![Decisiveness and amount of data per state](../results/reports/07_reliability.png)

*Figure 7. Decisiveness and amount of data per state.*

The most frequent state was visited 176,049 times, whereas 11 states were visited fewer than 30 times, so their values are less reliable.

Of the 119 states in the automatic summary, the best action is fold in 69 (58.0%), call in 10 (8.4%) and raise in 40 (33.6%). Raise is best less often when the price is high (17.2%, against 40.0% when cheap) and when there is only one opponent (22.5%, against 46.2% with four or more).

## 7. Effect of bluffing

In this simulation, a bluff is an intention to fold that is randomly turned into a raise. Its value is measured by comparing the result of bluffing with the result of folding.

Every character has a negative value, meaning that folding is better than bluffing at random. The smallest loss is for `Maniac` (−2.02) and the largest for the AI (−25.94). A high percentage of bluffs won does not guarantee a profit.

![Bluff value and raise size](../results/reports/10_bluff.png)

*Figure 8. Bluff value and raise size.*

| Character | Bluffs | Bluffs won | Honest / bluff raise (coins) | Bluff value |
|---|---:|---:|---|---:|
| Maniac | 70,545 | 52.27% | 40.5 / 39.7 | −2.02 ± 0.56 |
| Rock | 222,343 | 49.35% | 0.0 / 21.0 | −2.56 ± 0.13 |
| Bomb_Fearer | 111,591 | 48.72% | 33.6 / 25.7 | −4.81 ± 0.20 |
| Copycat | 100,539 | 38.82% | 33.9 / 25.9 | −9.73 ± 0.18 |
| Kelly_like | 22,135 | 36.49% | 42.1 / 24.9 | −10.52 ± 0.36 |
| Trapper | 215,954 | 41.13% | 38.0 / 29.5 | −11.08 ± 0.15 |
| Pressure_Sensitive | 372,789 | 33.04% | 18.9 / 38.3 | −17.07 ± 0.14 |
| Calling_Station | 1,600 | 30.25% | 26.1 / 26.9 | −20.46 ± 2.53 |
| Learning_AI | 104,663 | 26.21% | 279.2 / 44.5 | −25.94 ± 0.38 |

Bluff value = the average result of “bluffing” minus that of “folding” (95% interval). There were 9,258 “Joker Bomb tie” rounds in which the pot was returned. Since the side-pot fix, a sole remaining player with a Joker Bomb takes the pot and is no longer counted here.

## 8. Experiments

Each experiment changes one condition to see its effect on the AI’s results.

### One-to-one duels

Figures show the win percentage of the row character against the column character, over 2,000 duels.

The AI wins 70.8–90.3% of every match-up. `Pressure_Sensitive` is its hardest opponent. Among the rule-based characters, `Kelly_like` beats all the others, whereas `Rock` almost always loses.

![One-to-one duel results](../results/reports/08_duel.png)

*Figure 9. One-to-one duel results.*

### Starting stack, learning rate, Joker Bomb and new opponents

![Summary of four experiments](../results/reports/09_experiments.png)

*Figure 10. Summary of four experiments.*

#### Starting stack and learning rate

The AI’s tournament win rate rises from 38.0% to 60.0% between 25 and 100 coins, then rises only a little at 200 coins. Profit per round keeps growing roughly in proportion to the stack. For the learning rate, 0.001 and 0.01 give equivalent results, while larger values reduce profit.

| Starting coins | Profit per round | Tournament win rate |
|---:|---:|---:|
| 25 | 8.07 ± 0.37 | 38.0% |
| 50 | 18.32 ± 0.70 | 44.6% |
| 100 | 40.79 ± 1.32 | 60.0% |
| 200 | 82.41 ± 2.57 | 62.7% |

| Learning rate | Profit per round |
|---:|---:|
| 0.001 | 40.75 ± 1.34 |
| 0.01 | 40.79 ± 1.32 |
| 0.05 | 38.34 ± 1.26 |
| 0.2 | 31.80 ± 1.18 |

#### Joker Bomb

This experiment compares play with and without the Joker Bomb rule. “Risky cards” means a Blue card that is a Joker or a 10. Profit is almost the same in both conditions. The difference lies in playing style: with risky cards, the Bomb makes the AI fold more often (57.0% against 48.1%) and raise less often (39.5% against 45.9%).

| Rules | Profit, all rounds | Fold / Call / Raise, all (%) | Fold / Call / Raise, risky cards (%) |
|---|---:|---|---|
| With Bomb | 40.79 ± 1.32 | 79.0 / 1.7 / 19.3 | 57.0 / 3.5 / 39.5 |
| Without Bomb | 41.07 ± 1.31 | 77.6 / 3.1 / 19.3 | 48.1 / 6.0 / 45.9 |

#### New opponents

The AI is trained against one type of opponent, then tested against the same or a different type. Every combination is profitable. Results depend on the opponents at test time far more than on those in training.

| Trained against | Tested against | Profit per round |
|---|---|---:|
| Passive | Passive | 34.18 ± 1.13 |
| Passive | Aggressive | 44.71 ± 1.44 |
| Aggressive | Passive | 33.97 ± 1.15 |
| Aggressive | Aggressive | 44.73 ± 1.47 |

## 9. DQN tuning

DQN is a version of the AI that uses a neural network in place of a table. Tuning was done in two stages: choosing configurations by validation profit, then comparing those selected over 5 seeds.

![DQN tuning and multi-seed test](../results/reports/11_dqn.png)

*Figure 11. DQN tuning and multi-seed test.*

From `results/dqn_tuning.csv` (validation profit per configuration, mean of 2 seeds):

| Configuration | Validation profit |
|---|---:|
| default | 39.70 |
| fast_exploration_decay | 39.44 |
| high_lr | 39.28 |
| neuron_128 | 39.20 |
| batch_256 | 39.19 |
| frequent_training | 39.10 |
| neuron_32 | 38.88 |
| low_lr | 38.74 |

From `results/seed_comparison.csv` (5 seeds, 95% interval):

| Agent | Coins per round |
|---|---:|
| Default DQN | +38.98 ± 0.39 |
| Q-Learning | +38.36 ± 1.92 |

The default configuration is highest at the validation stage, so only it and Q-Learning were tested further. Their intervals overlap.

## 10. Agent comparison

Four types of agent were each trained for 20,000 tournaments with 5 seeds, then tested against the rule-based players (`python main.py agent compare --seed 5`).

![Agent comparison](../results/reports/12_agents.png)

*Figure 12. Coins per round for each type of agent.*

| Agent | Coins per round | Paired difference from Q-Learning |
|---|---:|---:|
| DQN | +40.88 ± 0.28 | +0.73 ± 1.38 |
| Q-Learning | +40.15 ± 1.17 | (reference) |
| Opponent modelling | +38.81 ± 0.82 | −1.34 ± 1.41 |
| Multi-agent | +37.54 ± 2.15 | −2.61 ± 2.55 |

The 95% intervals are calculated between seeds. For multi-agent, the agent tested is the one with the most tournament wins for each seed. Training here was 20,000 tournaments, so these figures are not directly comparable with the 100,000-tournament AI elsewhere.
