[← Back to README](../README.md) · [Figures and charts →](RESULTS.md)

# Analysis, Findings and Limitations

## Reading order

| Stage | Question answered | Figures in RESULTS.md |
|:---:|---|:---:|
| [1](#1-conclusions) | What is the conclusion? | 1 |
| [2](#2-testing-sequence) | How was the AI tested? | all |
| [3](#3-strength-of-the-ai) | How strong is the AI? | 2–4 |
| [4](#4-stability-of-results) | Can the results be repeated? | 5 |
| [5](#5-how-the-ai-makes-decisions) | How does the AI decide? | 6 |
| [6](#6-effect-of-bluffing) | Does bluffing pay? | 7 |
| [7](#7-effect-of-game-conditions) | How do game conditions matter? | 8 |
| [8](#8-advanced-agents) | Are other agents better? | 9–10 |
| [9](#9-limits-of-the-conclusions) | What cannot yet be concluded? | |
| [10](#10-status-and-next-steps) | What comes next? | |

## 1. Conclusions

- **The AI is clearly stronger than the rule-based opponents**. Training behaviour is consistent across 3 further trainings, but profit at 100 coins varies.
- **Its decisions follow hand strength:** the stronger the cards, the higher the value of calling and raising.
- **Random bluffing is harmful** to every character.
- **No advanced agent clearly outperforms Q-Learning** under the settings tested.

## 2. Testing sequence

| Order | Step | Command | Purpose |
|:---:|---|---|---|
| 1 | Training for 100,000 tournaments | `python main.py train --tournaments 100000` | Build the model and statistics |
| 2 | Evaluation in six scenarios | `python main.py evaluate` | Measure the AI without exploration or bluffing |
| 3 | Q-table analysis | `python main.py analyse` | See how the AI decides |
| 4 | Experiments | `python main.py experiment` | Test the effect of game conditions |
| 5 | DQN tuning | `python main.py tune` | Find a DQN configuration |
| 6 | Agent comparison | `python main.py agent compare --seed 5` | Compare four types of agent |
| 7 | Repeated training | `python retrain.py --runs 3 --tournaments 100000` | Measure variation between trainings |

This order arranges the analysis as a narrative; it is not the order in which the work was done.

## 3. Strength of the AI

**The AI is clearly stronger than the rule-based opponents.** Its training win rate is about 2.7 times chance level, its profit per round is about 3 times that of the runner-up (+41.0 against +12.6), and it comes out ahead in every duel.

**Tournament win rate and coins per round measure different things.** `Kelly_like` won 14.17% of tournaments but lost 4.3 coins per round on average. `Rock` gained 7.1 coins per round but won only 1.72%. The two figures come from tests under different conditions, so this is an indication rather than proof of cause and effect.

**Surviving longer is not the same as winning.** The AI survives 15 rounds on average, whereas `Rock` survives 112.

## 4. Stability of results

**Training behaviour can be repeated.** Over 3 separate trainings, the training win rate was 34.04–34.38% and the action mix differed by less than 1.5 percentage points. The single run reported elsewhere (33.88%) lies slightly below this range.

**Evaluation profit at 100 coins is less stable.** Two runs earned about 38.3–38.7 coins per round, while the third earned 33.23 (mean 36.74 ± 7.56). The 25-coin and 50-coin scenarios varied much less. All runs remained profitable. The cause has not been examined, so the headline +39.35 should be read as the result of one training, above all three repeats.

## 5. How the AI makes decisions

**The AI’s decisions follow hand strength.** The Q-values of call and raise rise steadily from VeryWeak to VeryStrong.

**A high price against a single opponent tends to be avoided.** With plenty of coins (High), the AI folds in `Expensive_L1` (one opponent) with VeryWeak to Strong hands, but raises with VeryStrong ones. The suspected reason is that a large bet from a lone opponent signals strong cards. This has not been tested.

## 6. Effect of bluffing

**Random bluffing is harmful to every character.** The percentage of bluffs won can be high (Maniac 52.3%), yet their value remains negative. This conclusion applies only to bluffs drawn at random, without regard to the situation.

- Every raise by `Rock` is a bluff (222,343 raises, 222,343 bluffs).
- About 21% of the AI’s raises during training are random bluffs.
- The AI’s honest raises are far larger than its bluffs (279.2 against 44.5 coins). An adaptive opponent could read this pattern.

## 7. Effect of game conditions

| Experiment | Reading |
|---|---|
| Starting stack | Win rate rises from 38.0% to 60.0% between 25 and 100 coins, then almost levels off at 200 coins |
| Learning rate | 0.001 and 0.01 are equivalent. 0.05 and 0.2 are worse |
| New opponents | Profit depends far more on the opponents at test time (aggressive ones are more lucrative) than on those in training |
| Joker Bomb | Profit is almost the same. With the Bomb and risky cards, the AI folds more often and raises less often |
| Duels | Hardest opponents for the AI: `Pressure_Sensitive` (AI wins 70.8%), then `Rock` (77.8%) |

## 8. Advanced agents

**No advanced agent clearly outperforms Q-Learning.** Over 5 seeds, DQN has the highest average (+40.88 against +40.15), but the paired difference (+0.73 ± 1.38) includes zero. Opponent modelling (−1.34 ± 1.41) and multi-agent (−2.61 ± 2.55) average lower; the evidence is weak for both. The causes have not been tested. Full figures are in [RESULTS.md](RESULTS.md).

**Tuning found nothing better than the default DQN.** It had the highest validation profit (39.70). `low_lr` scored 38.74.

## 9. Limits of the conclusions

### Testing limitations

- The rule-based opponents do not learn. These results do not yet show strength against people or adaptive opponents.
- Variation between trainings has been measured with only 3 runs, and only for the summary and evaluation. The Q-table, duels and experiments come from a single training.
- The single run lies outside the range of the 3 repeats for both training win rate and 100-coin profit. This has not been examined.
- The experiment log records neither the number of training tournaments nor the seed.
- There is only one table per tournament.
- The redesigned Streamlit dashboard has not yet been checked visually. Its narrative logic was tested only with stand-in libraries and sample data.

### Cautions when reading the `ANALYSIS` output

**The “gambler’s desperation” claim is not supported by the data.** The average delta of +7.7 comes from opposing figures: +53.5 for VeryWeak and −87.5 for VeryStrong. In addition, the aggression index is a Q-value in coins, not a raise frequency. With few coins, maximum gains and losses shrink automatically, so a value near zero does not mean the AI is becoming more reckless.

**The “most costly state” is meaningless.** Its best value is 0, namely fold, and many other states are also 0.

**“ALL_IN is most profitable” does not mean that going all-in is always best.** The AI chooses all-in mainly when the situation is already favourable.

**The summary counts 119 states, not 120.** One state has no raise data and so appears to be left out.

**Some states have small samples.** There are 11 states with fewer than 30 visits, all `Moderate_Expensive`. They total 151 visits, about 0.013% of training decisions. For example, `Medium_Moderate_Expensive_L4` has only ever tried call. The highest Q-value in the summary (331, `VeryStrong_Moderate_Expensive_L4`) rests on 8 visits.

## 10. Status and next steps

### Status of fixes

This section summarises earlier documents, not logs.

| Status | Contents |
|---|---|
| Done | Last-player and small all-in rules, reward calculation, exact win probability, frozen model in God Mode, six-scenario evaluation, unified round engine, chart and analysis fixes, DQN file size, 15 automated tests |
| Reviewed | States with small samples. Merging related states was tried, brought no improvement and was reverted |
| Done (final stage) | Redesigned Streamlit dashboard, British English translation, side-pot fix for a sole Joker Bomb holder |

Uniform report charts (including a fix to the bluff chart labels), a mode without chart windows and `retrain.py` were added afterwards.

The bluff A/B test is in the training log.

### Remaining work

The change history is in [TECHNICAL.md](TECHNICAL.md#3-changelog). In order of importance:

| No. | Task | How |
|:---:|---|---|
| 1 | Explain the weaker Run 3 and measure with more trainings | Compare the models in `retraining/`, then `python retrain.py --runs 5 --tournaments 100000` |
| 2 | Repeat the experiments with several seeds | Requires a seed option for `experiment` |
| 3 | Test the AI against adaptive opponents or people | No tool exists yet |

- [x] Compare Q-Learning, opponent modelling, DQN and multi-agent.
- [x] Measure variation between trainings of the main AI.
- [ ] Check the appearance of the redesigned Streamlit dashboard.
- [ ] Complete tasks 1–3 above.
