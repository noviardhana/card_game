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

- **The AI is clearly stronger than the rule-based opponents**, and the result is consistent across 3 separate trainings.
- **Its decisions follow hand strength:** the stronger the cards, the higher the value of calling and raising.
- **Random bluffing is harmful** to every character.
- **The advanced agents do not yet outperform Q-Learning** under the settings tested.

## 2. Testing sequence

| Order | Step | Command | Purpose |
|:---:|---|---|---|
| 1 | Training for 80,000 tournaments | `python main.py latih` | Build the model and statistics |
| 2 | Evaluation in six scenarios | `python main.py evaluasi` | Measure the AI without exploration or bluffing |
| 3 | Q-table analysis | `python main.py analisis` | See how the AI decides |
| 4 | Experiments | `python main.py eksperimen` | Test the effect of game conditions |
| 5 | DQN tuning | `python main.py tala` | Find a DQN configuration |
| 6 | Agent comparison | `python main.py agen banding --seed 5` | Compare four types of agent |
| 7 | Repeated training | `python ulang_latih.py --kali 3` | Measure variation between trainings |

This order arranges the analysis as a narrative; it is not the order in which the work was done.

## 3. Strength of the AI

**The AI is clearly stronger than the rule-based opponents.** Its training win rate is about 2.7 times chance level, its profit per round is about 3 times that of the runner-up (+40.3 against +12.9), and it comes out ahead in every duel.

**Tournament win rate and coins per round measure different things.** `Kelly_like` won 14.27% of tournaments but lost 4.5 coins per round on average. `Batu` gained 7.7 coins per round but won only 1.83%. The two figures come from tests under different conditions, so this is an indication rather than proof of cause and effect.

**Surviving longer is not the same as winning.** The AI survives 16 rounds on average, whereas `Batu` survives 83.

## 4. Stability of results

**The training results can be repeated.** Over 3 separate trainings, the win rate was 33.79–33.90% and the 100-coin evaluation 39.44–40.03 coins per round. The 50-coin scenario varied most (16.23–18.19). The conclusion about the AI’s strength does not depend on one lucky run.

**Training begins to level off.** After about 50,000 tournaments, the win rate per batch no longer rises clearly.

## 5. How the AI makes decisions

**The AI’s decisions follow hand strength.** The Q-values of call and raise rise steadily from SangatLemah (very weak) to SangatKuat (very strong).

**A high price against a single opponent tends to be avoided.** With plenty of coins (Banyak), the AI folds in `Mahal_L1` (expensive, one opponent) at every hand strength, including SangatKuat. The suspected reason is that a large bet from a lone opponent signals strong cards. This has not been tested.

## 6. Effect of bluffing

**Random bluffing is harmful to every character.** The percentage of bluffs won can be high (Maniak 51.7%), yet their value remains negative. This conclusion applies only to bluffs drawn at random, without regard to the situation.

- Every raise by `Batu` is a bluff (137,444 raises, 137,444 bluffs).
- About 21% of the AI’s raises during training are random bluffs.
- The AI’s honest raises are far larger than its bluffs (267.3 against 45.3 coins). An adaptive opponent could read this pattern.

## 7. Effect of game conditions

| Experiment | Reading |
|---|---|
| Starting stack | Win rate rises from 34.1% to 59.4% between 25 and 100 coins, then almost levels off at 200 coins |
| Learning rate | 0.001 and 0.01 are equivalent. 0.05 and 0.2 are clearly worse |
| New opponents | Profit depends more on the opponents at test time (aggressive ones are more lucrative) than on those in training |
| Joker Bomb | Profit is almost the same. With the Bomb, the AI calls more often and, with risky cards, raises less often |
| Duels | Hardest opponents for the AI: `Pressure_Sensitive` (AI wins 71.6%), then `Batu` (77.9%) |

## 8. Advanced agents

**The advanced agents do not yet outperform Q-Learning.** Over 5 seeds, DQN is indistinguishable from Q-Learning. Opponent modelling was lower on all five seeds (−1.50 on average). Multi-agent also has a lower average (−2.19), but the evidence is weak because results vary between seeds. The causes have not been tested. Full figures are in [RESULTS.md](RESULTS.md).

**The `lr_kecil` (low learning rate) DQN is promising, but the margin is small.** It has the highest average (+40.05), although its interval still overlaps that of the default DQN. At the validation stage, `neuron_32` was almost as good (40.08 against 40.12).

## 9. Limits of the conclusions

### Testing limitations

- The rule-based opponents do not learn. These results do not yet show strength against people or adaptive opponents.
- Variation between trainings has been measured with only 3 runs, and only for the summary and evaluation. The Q-table, duels and experiments still come from a single training.
- The win rate of the first run (33.26%) lies outside the range of the 3 repeat runs. Possible differences in code or settings between runs have not been examined.
- The experiment log records neither the number of training tournaments nor the seed.
- The DQN tuning file was created before the 80,000-tournament training (06:02 against 08:35) and does not record the training size.
- There is only one table per tournament.
- The redesigned Streamlit dashboard has not yet been checked visually. Its narrative logic was tested only with stand-in libraries and sample data.

### Cautions when reading the `analisis` output

**The “gambler’s desperation” claim is not supported by the data.** The average delta of +1.3 comes from opposing figures: +56.7 for SangatLemah and −95.9 for SangatKuat. In addition, the aggression index is a Q-value in coins, not a raise frequency. With few coins, maximum gains and losses shrink automatically, so a value near zero does not mean the AI is becoming more reckless.

**The “most damaging state” is meaningless.** Its best value is 0, namely fold, and many other states are also 0.

**“ALL_IN is most profitable” does not mean that going all-in is always best.** The AI chooses all-in mainly when the situation is already favourable.

**There are 115 states, not 120.** Five states have no raise data and so appear to be left out of the summary.

**Some states have small samples.** There are 12 states with fewer than 30 visits, all `Cukup_Mahal` (medium coins, expensive). They total 130 visits, about 0.013% of training decisions. For example, `Sedang_Cukup_Mahal_L4` has only ever tried call (−75, 1 sample).

## 10. Status and next steps

### Status of fixes

This section summarises earlier documents, not logs.

| Status | Contents |
|---|---|
| Done | Last-player and small all-in rules, reward calculation, exact win probability, frozen model in God Mode, six-scenario evaluation, unified round engine, chart and analysis fixes, DQN file size, 14 automated tests |
| Reviewed | States with small samples. Merging related states was tried, brought no improvement and was reverted |
| Done (final stage) | Measurement of variation between trainings (3 runs) and the redesigned Streamlit dashboard |

Uniform report charts (including a fix to the bluff chart labels), a mode without chart windows and `ulang_latih.py` were added afterwards.

The bluff A/B test, previously not repeated for v5.0, is now in the training log.

### Remaining work

The change history is in [TECHNICAL.md](TECHNICAL.md#3-changelog). In order of importance:

| No. | Task | How |
|:---:|---|---|
| 1 | Explain the gap between the 33.26% and 33.85% win rates | Compare the old run’s code and settings with the current ones, then regenerate the charts and tables of sections 2–4 and 6–8 from a single run |
| 2 | Test a DQN learning rate of 0.0003 with 20,000 training tournaments | `python main.py tala` (about 2 hours on one core; the earlier tuning used 6,000 tournaments) |
| 3 | Confirm that the automated tests still pass on your computer | `python -m unittest discover tests` |
| 4 | Repeat the experiments with several seeds | Requires a seed option for `eksperimen` |
| 5 | Test the AI against adaptive opponents or people | No tool exists yet |

- [x] Compare Q-Learning, opponent modelling, DQN and multi-agent.
- [x] Measure variation between trainings of the main AI.
- [ ] Check the appearance of the redesigned Streamlit dashboard.
- [ ] Complete tasks 1–5 above.
