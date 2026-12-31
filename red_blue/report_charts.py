"""
Uniform report charts, drawn from the CSV files in results/ into results/reports/.

    python -m red_blue.report_charts
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

BLUE, RED, GREY, GREEN = '#2C6FBB', '#C0392B', '#A8B0B8', '#3C8D5A'
CARD_LABELS = ['VeryWeak', 'Weak', 'Medium', 'Strong', 'VeryStrong']
STYLES = {'axes.spines.top': False, 'axes.spines.right': False, 'axes.titleweight': 'bold',
        'axes.titlesize': 11, 'font.size': 9.5, 'axes.axisbelow': True, 'savefig.dpi': 140}


def panel(rows=1, column=1, height_value=4.2, **options):
    return plt.subplots(rows, column, figsize=(10, height_value), layout='constrained', **options)


def bar_chart(ax, name, value, heading, colour=BLUE, fmt='{:.1f}', margin=None, label=''):
    """Horizontal bars with values; data order is kept from top to bottom."""
    b = ax.barh([str(n) for n in name], value, color=colour, xerr=margin,
                error_kw={'capsize': 3, 'lw': 1})
    ax.bar_label(b, labels=[fmt.format(v) for v in value], padding=4, fontsize=8.5)
    ax.invert_yaxis()
    ax.margins(x=0.2)
    ax.axvline(0, color='black', lw=0.8)
    ax.grid(axis='x', alpha=0.3)
    ax.set_title(heading)
    ax.set_xlabel(label)


def highlight(name):
    return [RED if n == 'Learning_AI' else GREY for n in name]


def character(d):
    d = d['profile_report'].sort_values('win_rate_percent', ascending=False)
    fig, ax = panel(1, 3, 4, sharey=True)
    bar_chart(ax[0], d.profile, d.win_rate_percent, 'Win rate (%)', highlight(d.profile))
    bar_chart(ax[1], d.profile, d.avg_rounds_survived, 'Rounds survived', highlight(d.profile))
    start = np.zeros(len(d))
    for column, colour in (('fold_percent', GREY), ('call_percent', BLUE), ('raise_percent', RED)):
        ax[2].barh(d.profile, d[column], left=start, color=colour, label=column.split('_')[0])
        start += d[column].to_numpy()
    ax[2].set_title('Share of actions (%)', pad=20)
    ax[2].legend(ncol=3, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 0.99), fontsize=8)
    return fig


def training(d):
    d = d['training_history']
    fig, ax = panel(2, 1, 5.5, sharex=True, height_ratios=[2, 1])
    ax[0].plot(d.tournament, d.win_rate_percent, color=RED, marker='o', ms=3)
    ax[0].axhline(12.5, color='black', ls='--', lw=1, label='Random chance (12.5%)')
    ax[0].set(title='AI win rate per batch', ylabel='%', ylim=(0, None))
    ax[0].legend(frameon=False)
    ax[1].plot(d.tournament, d.exploration, color=BLUE)
    ax[1].set(title='Exploration chance', xlabel='Tournament', ylim=(0, None))
    for a in ax:
        a.grid(alpha=0.3)
    return fig


def evaluation(d):
    d = d['evaluation']
    scenario = list(dict.fromkeys(d.scenario))
    fig, ax = panel(height_value=5)
    y = np.arange(len(scenario))
    for k, (name, colour) in enumerate((('AI', RED), ('Always call', BLUE), ('Always fold', GREY))):
        x = d[d.strategy == name].set_index('scenario').loc[scenario]
        b = ax.barh(y + (k - 1) * 0.27, x.coins_per_round, 0.27, xerr=x.margin_95,
                    color=colour, label=name, error_kw={'capsize': 2, 'lw': 1})
        ax.bar_label(b, fmt='%+.1f', padding=4, fontsize=8)
    ax.set(yticks=y, yticklabels=scenario, xlabel='coins per round')
    ax.set_title('Six-scenario evaluation', pad=24)
    ax.invert_yaxis()
    ax.margins(x=0.12)
    ax.axvline(0, color='black', lw=0.8)
    ax.grid(axis='x', alpha=0.3)
    ax.legend(ncol=3, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 0.99))
    return fig


def coins_per_round(d):
    d = d['analysis/strategy_comparison']
    fig, ax = panel(height_value=3.8)
    bar_chart(ax, d.profile, d.coins_per_round, 'Coins per round (20,000 rounds)',
           highlight(d.profile), '{:+.1f}', label='coins per round')
    return fig


def bluff(d):
    d = d['bluff_report'].sort_values('bluff_value_coins', ascending=False)
    p = BLUFF_BY_PROFILE.set_index('profile').loc[d.profile]
    fig, ax = panel(1, 2, 4.2, sharey=True)
    bar_chart(ax[0], d.profile, d.bluff_value_coins, 'Bluff value (coins, 95% interval)',
           highlight(d.profile), '{:.1f}', d.margin_95)
    y = np.arange(len(d))
    ax[1].barh(y - 0.2, p.avg_honest_raise, 0.4, color=GREEN, label='honest')
    ax[1].barh(y + 0.2, p.avg_raise_bluff, 0.4, color=RED, label='bluff')
    ax[1].set_title('Average raise size (coins)')
    ax[1].grid(axis='x', alpha=0.3)
    ax[1].legend(frameon=False)
    return fig


def q_table(d):
    q = d['analysis/q_table_export'].set_index('State')
    n = d['analysis/state_visit_confidence'].set_index('state').visit_count
    column = [(h, l) for h in ('Cheap', 'Fair', 'Expensive') for l in ('L1', 'L23', 'L4')]
    action = ['fold', 'call', 'raise']
    cmap = ListedColormap(['#E3E6E9', '#A9C8EC', '#F2AFA8'])
    cmap.set_bad('white')
    fig, axes = panel(3, 1, 8.5, sharex=True)
    for ax, coins in zip(axes, ('High', 'Moderate', 'Low')):
        grid = np.full((5, 9), np.nan)
        for i, cards in enumerate(CARD_LABELS):
            for j, (price, opponents) in enumerate(column):
                s = f'{cards}_{coins}_{price}_{opponents}'
                if s not in q.index:
                    ax.text(j, i, '–', ha='center', va='center', color='gray')
                    continue
                best = q.Best_Action[s]
                grid[i, j] = action.index(best)
                marker_text = '*' if n.get(s, 0) < 30 else ''
                ax.text(j, i, f'{best} {q.Max_Q[s]:.0f}{marker_text}', ha='center', va='center', fontsize=8)
        ax.imshow(np.ma.masked_invalid(grid), cmap=cmap, vmin=0, vmax=2, aspect='auto')
        ax.set(title=f'Coins {coins}', yticks=range(5), yticklabels=CARD_LABELS)
        for limits in (2.5, 5.5):
            ax.axvline(limits, color='black', lw=1)
    axes[-1].set_xticks(range(9), [f'{h}\n{l}' for h, l in column])
    fig.supxlabel('– = incomplete data    * = fewer than 30 visits', fontsize=8.5)
    return fig


def card_strength(d):
    a = d['analysis/card_aggression']
    b = d['analysis/bankroll_effect']
    fig, ax = panel(1, 2, 3.8)
    y = np.arange(len(a))
    ax[0].barh(y - 0.2, a.avg_q_call, 0.4, color=BLUE, label='call')
    ax[0].barh(y + 0.2, a.avg_q_raise, 0.4, color=RED, label='raise')
    ax[0].set(title='Mean Q-value (fold = 0)', yticks=y, yticklabels=a.card_category)
    yb = np.arange(len(b))  # b can have fewer rows than a when data is scarce
    ax[1].barh(yb - 0.2, b.safe_aggression, 0.4, color=GREEN, label='high coins')
    ax[1].barh(yb + 0.2, b.low_aggression, 0.4, color='#D98C2B', label='low coins')
    ax[1].set(title='Q raise − Q fold by remaining coins', yticks=yb, yticklabels=b.card_category)
    for x in ax:
        x.invert_yaxis()
        x.axvline(0, color='black', lw=0.8)
        x.grid(axis='x', alpha=0.3)
        x.legend(frameon=False)
    return fig


def reliability(d):
    m = d['analysis/decision_margin'].sort_values('q_margin', ascending=False).head(10)
    k = d['analysis/state_visit_confidence'].visit_count
    fig, ax = panel(1, 2, 3.8, width_ratios=[1.3, 1])
    bar_chart(ax[0], m.state, m.q_margin, '10 most decisive choices', BLUE, '{:.0f}', label='Q difference')
    edge = [0, 30, 100, 1000, 10000, np.inf]
    name = ['<30', '30–99', '100–999', '1k–10k', '≥10k']
    total = pd.cut(k, edge, right=False, labels=name).value_counts().loc[name]
    b = ax[1].bar(name, total, color=[RED] + [BLUE] * 4)
    ax[1].bar_label(b)
    ax[1].set(title='Number of states per visit level', ylabel='state')
    return fig


def duel(d):
    t = d['experiments/duel'].set_index('profile').apply(pd.to_numeric, errors='coerce')
    fig, ax = panel(height_value=6.5)
    image = ax.imshow(t, cmap='RdYlGn', vmin=0, vmax=100, aspect='auto')
    ax.set(title='Win rate of row against column (%)', yticks=range(len(t)), yticklabels=t.index)
    ax.set_xticks(range(len(t)), t.columns, rotation=35, ha='right')
    for (i, j), v in np.ndenumerate(t.to_numpy()):
        if not np.isnan(v):
            ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=8.5)
    fig.colorbar(image, ax=ax, shrink=0.8)
    return fig


def experiments(d):
    m, l = d['experiments/starting_stake'], d['experiments/learning_rate']
    g, b = d['experiments/new_opponents'], d['experiments/joker_bomb']
    fig, ax = panel(2, 2, 6.5)
    bar_chart(ax[0, 0], m.starting_coins, m['tournament_win_rate_%'], 'Starting stake: win rate (%)')
    bar_chart(ax[0, 1], l.learning_rate, l.profit, 'Learning rate: coins per round', margin=l.margin_95)
    bar_chart(ax[1, 0], g.trained_against + ' → ' + g.tested_against, g.profit,
           'New opponents (train → test): coins per round', margin=g.margin_95)
    r = b[b.blue_card == 'risky']
    y = np.arange(3)
    for k, (_, rows) in enumerate(r.iterrows()):
        bar = ax[1, 1].barh(y + (k - 0.5) * 0.4, rows[['fold_%', 'call_%', 'raise_%']].astype(float),
                            0.4, label=rows.rules, color=[RED, GREY][k])
        ax[1, 1].bar_label(bar, fmt='%.0f', padding=3, fontsize=8)
    ax[1, 1].set(title='Joker Bomb: actions with risky cards (%)', yticks=y, yticklabels=['fold', 'call', 'raise'])
    ax[1, 1].invert_yaxis()
    ax[1, 1].margins(x=0.15)
    ax[1, 1].legend(frameon=False, fontsize=8)
    return fig


def dqn(d):
    t = d['dqn_tuning'].sort_values('validation_profit', ascending=False)
    s = d['seed_comparison'].sort_values('profit', ascending=False)
    fig, ax = panel(1, 2, 3.6)
    bar_chart(ax[0], t.configuration, t.validation_profit, 'Tuning: validation profit', fmt='{:.2f}')
    bar_chart(ax[1], s.agent, s.profit, '5-seed test (95% interval)', fmt='{:.2f}', margin=s.margin_95)
    return fig


def agent(d):
    a = d['agent_comparison'].sort_values('profit', ascending=False)
    name = a.agent.replace({'q': 'Q-Learning', 'opponent': 'Opponent modelling',
                           'dqn': 'DQN', 'marl': 'Multi-agent'})
    fig, ax = panel(height_value=2.8)
    bar_chart(ax, name, a.profit, 'Agent comparison (95% interval between seeds)',
           fmt='{:.2f}', margin=a.margin_95, label='coins per round')
    return fig


CHARTS = [
    ('01_characters', character, ['profile_report']),
    ('02_training', training, ['training_history']),
    ('03_evaluation', evaluation, ['evaluation']),
    ('04_coins_per_round', coins_per_round, ['analysis/strategy_comparison']),
    ('05_q_table', q_table, ['analysis/q_table_export', 'analysis/state_visit_confidence']),
    ('06_card_strength', card_strength,
     ['analysis/card_aggression', 'analysis/bankroll_effect']),
    ('07_reliability', reliability, ['analysis/decision_margin', 'analysis/state_visit_confidence']),
    ('08_duel', duel, ['experiments/duel']),
    ('09_experiments', experiments, ['experiments/' + n for n in
                                   ('starting_stake', 'learning_rate', 'new_opponents', 'joker_bomb')]),
    ('10_bluff', bluff, ['bluff_report', 'profile_report']),
    ('11_dqn', dqn, ['dqn_tuning', 'seed_comparison']),
    ('12_agents', agent, ['agent_comparison']),
]
BLUFF_BY_PROFILE = None


def read_rows(path):
    """CSV up to the first empty row (the bluff report has a summary below)."""
    text_value = path.read_text(encoding='utf-8', errors='replace').replace('\r\n', '\n')
    return pd.read_csv(__import__('io').StringIO(text_value.split('\n\n')[0]))


def build_charts(folder='results'):
    """Draws every chart whose data is available; the rest are skipped."""
    global BLUFF_BY_PROFILE
    folder = Path(folder)
    out_size = folder / 'reports'
    out_size.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(STYLES):
        for name, func, source_name in CHARTS:
            lacking = [s for s in source_name if not (folder / f'{s}.csv').exists()]
            if lacking:
                print(f"- {name} skipped, not found: {', '.join(lacking)}")
                continue
            data = {s: read_rows(folder / f'{s}.csv') for s in source_name}
            BLUFF_BY_PROFILE = data.get('profile_report')
            fig = func(data)
            fig.savefig(out_size / f'{name}.png')
            plt.close(fig)
            print(f"✓ {out_size / f'{name}.png'}")


if __name__ == '__main__':
    build_charts()