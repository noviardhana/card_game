"""
Streamlit dashboard (British English, dark theme).

    pip install -r requirements.txt
    streamlit run streamlit_app.py
"""
import re
from datetime import datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from red_blue.dashboard import read_rows
from red_blue.config import AI_MODEL_PATH
from red_blue.storage import load_model_file

ROOT = Path(__file__).parent
RESULTS = ROOT / 'results'
SIMULATE = 'python main.py train --tournaments 100000 --no-show'
# The game's own two colours: red for the learning agent, blue for everyone else.
ACCENT, MUTED, TEXT, GRID = '#E5615A', '#5B8DD6', '#E7ECF2', '#2B3749'
AI = 'Learning AI'

COLUMNS = {
    'profile': 'Profile', 'appearances': 'Appearances', 'wins': 'Wins',
    'win_rate_percent': 'Win rate (%)', 'avg_rounds_survived': 'Avg rounds survived',
    'fold_percent': 'Fold (%)', 'call_percent': 'Call (%)', 'raise_percent': 'Raise (%)',
    'bluff_attempt': 'Bluffs', 'bluffs_won': 'Bluffs won',
    'bluff_win_rate_percent': 'Bluff win rate (%)', 'bluff_raise_percent': 'Raises that are bluffs (%)',
    'avg_honest_raise': 'Avg honest raise', 'avg_raise_bluff': 'Avg bluff raise',
    'tournament_win_rate_percent': 'Tournament win rate (%)', 'bluff_value_coins': 'Bluff value (coins)',
    'margin_95': '95% margin', 'agent': 'Agent', 'training_tournaments': 'Training tournaments',
    'profit': 'Coins per round', 'configuration': 'Configuration', 'validation_profit': 'Validation coins per round',
    'seed_count': 'Seeds', 'rules': 'Rules', 'blue_card': 'Blue card',
    'profit_all_rounds': 'Coins per round', 'fold_%': 'Fold (%)', 'call_%': 'Call (%)',
    'raise_%': 'Raise (%)', 'trained_against': 'Trained against', 'tested_against': 'Tested against',
    'starting_coins': 'Starting coins', 'tournament_win_rate_%': 'Tournament win rate (%)',
    'learning_rate': 'Learning rate', 'tournament': 'Tournament', 'exploration': 'Exploration rate',
    'scenario': 'Scenario', 'strategy': 'Strategy', 'coins_per_round': 'Coins per round',
}
VALUES = {
    'Calling_Station': 'Calling Station', 'Bomb_Fearer': 'Bomb Fearer',
    'Pressure_Sensitive': 'Pressure Sensitive', 'Kelly_like': 'Kelly-like', 'Learning_AI': AI,
    'all': 'All cards', 'risky': 'Joker or 10', 'opponent': 'Opponent modelling',
    'q': 'Q-Learning', 'dqn': 'DQN', 'marl': 'Multi-agent', 'low_lr': 'low learning rate',
    'DQN low_lr': 'DQN low learning rate', 'high_lr': 'high learning rate',
    'neuron_32': '32 neurons', 'neuron_128': '128 neurons', 'batch_256': 'batch 256',
    'frequent_training': 'train more often', 'fast_exploration_decay': 'faster exploration decay',
}
STATE_WORDS = {
    'VeryWeak': 'Very weak', 'VeryStrong': 'Very strong', 'Moderate': 'Medium',
}
STRENGTHS = ['Very weak', 'Weak', 'Medium', 'Strong', 'Very strong']


# --- Data ---
def english(value):
    if not isinstance(value, str):
        return value
    return VALUES.get(value, value)


def load(name):
    """A result CSV as an English DataFrame, or None if it does not exist."""
    path = RESULTS / name
    if not path.exists():
        return None
    rows = read_rows(path)
    if len(rows) < 2:
        return None
    df = pd.DataFrame(rows[1:], columns=rows[0])
    for col in df.columns:
        numbers = pd.to_numeric(df[col].replace({'-': None, '': None}), errors='coerce')
        df[col] = numbers if numbers.notna().any() else df[col].map(english)
    return df.rename(columns={**COLUMNS, **VALUES})


@st.cache_resource
def load_model(path, modified):
    """`modified` is only there to refresh the cache when the file changes."""
    return load_model_file(path)


def missing(command):
    st.info(f'No data yet. Run `{command}`.')


# --- Presentation ---
def style(chart):
    return (chart.configure(background='transparent')
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=TEXT, titleColor=TEXT, gridColor=GRID, domainColor=GRID,
                            labelFontSize=13, titleFontSize=13, titleFontWeight='normal', labelLimit=240)
            .configure_legend(labelColor=TEXT, titleColor=TEXT, orient='top', labelFontSize=13))


def show(chart):
    st.altair_chart(style(chart), theme=None, width='stretch')


def bars(df, label, value):
    """Sorted horizontal bars with value labels; the learning agents are highlighted."""
    low, high = min(0, df[value].min()), max(0, df[value].max())
    pad = (high - low) * 0.14 or 1
    domain = [low - (pad if low < 0 else 0), high + pad]
    base = alt.Chart(df).encode(
        y=alt.Y(field=label, type='nominal', sort=list(df.sort_values(value, ascending=False)[label]), title=None),
        x=alt.X(field=value, type='quantitative', title=value, scale=alt.Scale(domain=domain)))
    mine = [v for v in df[label] if str(v).endswith((AI, 'Q-Learning'))]
    colour = alt.condition(alt.FieldOneOfPredicate(field=label, oneOf=mine or [AI]),
                           alt.value(ACCENT), alt.value(MUTED))
    decimals = '.0f' if value == 'Coins won' else '.2f'
    text = alt.Text(field=value, type='quantitative', format=decimals)
    positive = base.transform_filter(alt.FieldGTEPredicate(field=value, gte=0)).mark_text(
        align='left', dx=5, color=TEXT).encode(text=text)
    negative = base.transform_filter(alt.FieldLTPredicate(field=value, lt=0)).mark_text(
        align='right', dx=-5, color=TEXT).encode(text=text)
    show(alt.layer(base.mark_bar(cornerRadius=2).encode(color=colour), positive, negative)
         .properties(height=alt.Step(30)))


def lines(df, x, y, colour=ACCENT):
    show(alt.Chart(df).mark_line(color=colour, strokeWidth=2).encode(
        x=alt.X(field=x, type='quantitative', title=x),
        y=alt.Y(field=y, type='quantitative', title=y, scale=alt.Scale(zero=False))
    ).properties(height=280))


def explain(build):
    """Writes the interpretation; says so if the CSV layout is not the expected one."""
    try:
        st.markdown(build())
    except (KeyError, IndexError, ValueError, TypeError, ZeroDivisionError):
        st.caption('No interpretation is available for this data layout.')


def data_table(df, label='View data'):
    with st.expander(label):
        st.dataframe(df, hide_index=True, width='stretch')


def panel(title, note=None):
    """A bordered box with a heading; every chart sits in one."""
    box = st.container(border=True, height='stretch')
    box.subheader(title)
    if note:
        box.caption(note)
    return box


def cards(*items):
    """A row of headline figures: (label, value, help text)."""
    for column, (label, value, hint) in zip(st.columns(len(items)), items):
        column.metric(label, value, help=hint, border=True)


def header(title, subtitle):
    st.markdown(f'<div class="hero"><div><h1>{title}</h1><p>{subtitle}</p></div>'
                '<div class="hand" aria-hidden="true"><span class="red">10<i>♦</i></span>'
                '<span class="blue">?<i>♠</i></span></div></div>', unsafe_allow_html=True)


def scatter(df, x, y):
    """One labelled point per profile."""
    base = alt.Chart(df).encode(
        x=alt.X(field=x, type='quantitative', title=x, scale=alt.Scale(zero=False, padding=45)),
        y=alt.Y(field=y, type='quantitative', title=y, scale=alt.Scale(zero=False, padding=20)),
        tooltip=['Profile', alt.Tooltip(field=x, type='quantitative'), alt.Tooltip(field=y, type='quantitative')])
    colour = alt.condition(alt.datum.Profile == AI, alt.value(ACCENT), alt.value(MUTED))
    show(alt.layer(base.mark_circle(size=160, opacity=1).encode(color=colour),
                   base.mark_text(dy=-14, color=TEXT, fontSize=12).encode(text='Profile:N'))
         .properties(height=320))


def heatmap(long, x, y, value, title, x_sort=None, y_sort=None, height=44):
    base = alt.Chart(long).encode(x=alt.X(field=x, type='nominal', sort=x_sort, title=None,
                                          axis=alt.Axis(labelAngle=-30)),
                                  y=alt.Y(field=y, type='nominal', sort=y_sort, title=None))
    show(alt.layer(
        base.mark_rect(cornerRadius=3).encode(
            color=alt.Color(field=value, type='quantitative', title=title,
                            scale=alt.Scale(range=['#1F2C40', MUTED, ACCENT]))),
        base.mark_text(color='white', fontSize=12).encode(
            text=alt.Text(field=value, type='quantitative', format='.0f'))
    ).properties(height=alt.Step(height)))


# --- Overview ---
def overview():
    header('Red-Blue Card Tournament',
           'A bluffing card game in which a Q-Learning agent plays against eight rule-based opponents.')
    df = load('profile_report.csv')
    if df is None:
        return missing(SIMULATE)
    ai = df[df['Profile'] == AI].iloc[0]
    best = df[df['Profile'] != AI].sort_values('Win rate (%)', ascending=False).iloc[0]
    cards(('AI win rate', f"{ai['Win rate (%)']:.1f}%", 'Tournaments won during training'),
          (f"Next best: {best['Profile']}", f"{best['Win rate (%)']:.1f}%", 'Strongest rule-based profile'),
          ('Chance level per seat', '12.5%', 'One seat in eight'),
          ('AI rounds survived', f"{ai['Avg rounds survived']:.1f}", 'Average per tournament'))
    cards(('Tournament wins', f"{ai['Wins']:,.0f}", 'Won by the AI'),
          ('AI fold share', f"{ai['Fold (%)']:.1f}%", 'Share of its decisions'),
          ('AI raise share', f"{ai['Raise (%)']:.1f}%", 'Share of its decisions'),
          ('Profiles at play', f'{len(df)}', 'The AI and its opponents'))

    left, right = st.columns(2, gap='large')
    with left, panel('Win rate by profile'):
        bars(df, 'Profile', 'Win rate (%)')
        explain(lambda: (
            f"The learning AI wins {ai['Win rate (%)']:.1f}% of its tournaments, "
            f"{ai['Win rate (%)'] / 12.5:.1f} times the chance level and "
            f"{ai['Win rate (%)'] - best['Win rate (%)']:+.1f} points against {best['Profile']}, "
            "the strongest other profile. These figures come from training, "
            "with exploration and bluffing switched on."))
    with right, panel('How each profile acts'):
        acts = df.melt('Profile', ['Fold (%)', 'Call (%)', 'Raise (%)'], 'Action', 'Share')
        acts['Action'] = acts['Action'].str.replace(' (%)', '', regex=False)
        show(alt.Chart(acts).mark_bar().encode(
            y=alt.Y('Profile:N', sort=list(df.sort_values('Win rate (%)', ascending=False)['Profile']), title=None),
            x=alt.X('Share:Q', stack='normalize', axis=alt.Axis(format='%'), title='Share of decisions'),
            color=alt.Color('Action:N', title=None, scale=alt.Scale(
                domain=['Fold', 'Call', 'Raise'], range=['#4A5B70', MUTED, ACCENT])),
            tooltip=['Profile', 'Action', 'Share']).properties(height=alt.Step(30)))
        explain(lambda: (
            f"The AI folds {ai['Fold (%)']:.0f}% of the time, calls {ai['Call (%)']:.0f}% and raises "
            f"{ai['Raise (%)']:.0f}%. It tends either to leave a hand or to press it. "
            f"{df.loc[df['Avg rounds survived'].idxmax(), 'Profile']} survives longest "
            f"({df['Avg rounds survived'].max():.0f} rounds), so lasting longer is not the same as winning."))
    left, right = st.columns(2, gap='large')
    with left, panel('Survival against winning', 'Lasting longer does not guarantee more wins.'):
        scatter(df, 'Avg rounds survived', 'Win rate (%)')
    with right, panel('Aggression against winning', 'How often each profile raises.'):
        scatter(df, 'Raise (%)', 'Win rate (%)')
    data_table(df, 'View full profile table')


# --- Performance ---
def training_tab():
    df = load('training_history.csv')
    if df is None:
        return missing(SIMULATE)
    rate = df['Win rate (%)']
    cards(('First batch', f'{rate.iloc[0]:.1f}%', 'AI win rate at the start'),
          ('Last 10 batches', f'{rate.tail(10).mean():.1f}%', 'Average win rate'),
          ('Best batch', f'{rate.max():.1f}%', 'Highest single batch'),
          ('Tournaments', f"{df['Tournament'].max():,.0f}", 'Trained in this run'))
    left, right = st.columns(2, gap='large')
    with left, panel('AI win rate per batch'):
        lines(df, 'Tournament', 'Win rate (%)')
        explain(lambda: (
            f"The win rate moves from {df['Win rate (%)'].iloc[0]:.1f}% in the first batch to an average of "
            f"{df['Win rate (%)'].tail(10).mean():.1f}% over the last {len(df.tail(10))}. "
            "Batch-to-batch swings are normal, so read the overall trend rather than single points."))
    with right, panel('Exploration rate'):
        lines(df, 'Tournament', 'Exploration rate', MUTED)
        explain(lambda: (
            f"Exploration falls from {df['Exploration rate'].iloc[0]:.2f} to "
            f"{df['Exploration rate'].iloc[-1]:.2f}. As it falls, the AI relies more on what it has "
            "learnt and tries fewer unfamiliar actions."))
    data_table(df)


def evaluation_tab():
    df = load('evaluation.csv')
    if df is None:
        return missing('python main.py evaluate')
    mine = df[~df['Strategy'].str.startswith('Always')]
    cards(('Best scenario', f"{mine['Coins per round'].max():+.2f}", 'AI coins per round'),
          ('Weakest scenario', f"{mine['Coins per round'].min():+.2f}", 'AI coins per round'),
          ('Scenarios tested', f"{df['Scenario'].nunique()}", 'Each against two baselines'))
    st.subheader('Coins per round across scenarios')
    show(alt.Chart(df).mark_bar().encode(
        y=alt.Y('Scenario:N', title=None, sort=None),
        yOffset='Strategy:N',
        x=alt.X('Coins per round:Q', title='Coins per round'),
        color=alt.Color('Strategy:N', title=None, scale=alt.Scale(range=[ACCENT, MUTED, '#B8C4D2'])),
        tooltip=list(df.columns)).properties(height=alt.Step(18)))

    def text():
        mine = df[~df['Strategy'].str.startswith('Always')]
        top, low = mine.loc[mine['Coins per round'].idxmax()], mine.loc[mine['Coins per round'].idxmin()]
        verdict = ('is profitable in every scenario' if low['Coins per round'] > 0
                   else 'makes a loss in at least one scenario')
        return (f"With exploration and bluffing off, the AI {verdict}. Its best result is "
                f"{top['Coins per round']:+.2f} ({top['Scenario']}) and its weakest is "
                f"{low['Coins per round']:+.2f} ({low['Scenario']}). Always call and Always fold are "
                "simple baselines showing what play without judgement earns.")
    explain(text)
    data_table(df)


def bluffing_tab():
    df = load('bluff_report.csv')
    if df is None:
        return missing(SIMULATE)
    cards(('Bluffs made', f"{df['Bluffs'].sum():,.0f}", 'All profiles'),
          ('Bluffs won', f"{df['Bluffs won'].sum() / df['Bluffs'].sum():.1%}", 'Share that won the pot'),
          ('Profiles gaining from bluffs', f"{(df['Bluff value (coins)'] > 0).sum()} of {len(df)}",
           'Value above folding'))
    left, right = st.columns(2, gap='large')
    with left, panel('Value of a bluff by profile', 'Compared with folding.'):
        bars(df, 'Profile', 'Bluff value (coins)')
    with right, panel('Bluffs won against tournaments won'):
        scatter(df, 'Bluff win rate (%)', 'Tournament win rate (%)')

    def text():
        value = df['Bluff value (coins)']
        best, worst = df.loc[value.idxmax()], df.loc[value.idxmin()]
        lead = ('Random bluffing loses coins for every profile.' if value.max() < 0
                else 'Random bluffing pays off for at least one profile.')
        return (f"{lead} The value is the average result of bluffing minus that of folding. "
                f"{best['Profile']} fares best ({best['Bluff value (coins)']:+.2f}) and "
                f"{worst['Profile']} worst ({worst['Bluff value (coins)']:+.2f}). This applies only to "
                "bluffs drawn at random, not to bluffs chosen by reading the table.")
    explain(text)
    data_table(df)


def stability_tab():
    """Results of retrain.py: how much separate trainings differ."""
    batches = sorted((ROOT / 'retraining').glob('*/'), reverse=True)
    if not batches:
        return missing('python retrain.py --runs 3')
    batch = st.selectbox('Batch', batches, format_func=lambda p: p.name)
    result = batch / 'comparison.csv'
    if not result.exists():
        return st.info('This batch is unfinished. The comparison is written when it ends.')
    data = pd.read_csv(result)

    def label(name):
        scenario = re.match(r'Evaluation: (.+) \(coins/round\)', name)
        return f'Coins per round: {english(scenario[1])}' if scenario else english(name)

    data['measure'] = data['measure'].map(label)
    runs = [c for c in data.columns if c.startswith('run_')]
    pick = st.selectbox('Measure', list(data['measure']))
    row = data[data['measure'] == pick].iloc[0]
    a, b, c = st.columns(3)
    a.metric('Mean', f"{row['mean']:.2f}", border=True)
    b.metric('95% margin', f"± {row['margin_95']:.2f}", border=True)
    c.metric('Range', f'{row[runs].min():.2f} to {row[runs].max():.2f}', border=True)
    explain(lambda: (
        f"Across {len(runs)} independent trainings, {pick} averages {row['mean']:.2f} and the runs "
        f"differ by at most {row[runs].max() - row[runs].min():.2f}. A small gap relative to the mean "
        "suggests the result does not rest on one lucky run. With few runs, the margin is only a rough guide."))
    data_table(data.rename(columns={'measure': 'Measure', 'mean': 'Mean',
                                    'std_dev': 'Std dev', 'margin_95': '95% margin'}), 'View all measures')


def performance():
    header('Performance', 'How the AI learns, how strong it is and whether the result repeats.')
    for tab, body in zip(st.tabs(['Training', 'Evaluation', 'Bluffing', 'Stability']),
                         [training_tab, evaluation_tab, bluffing_tab, stability_tab]):
        with tab:
            body()


# --- Agents and experiments ---
def ranked(title, name, command, label, value, caveat):
    df = load(name)
    if df is None:
        return missing(command)
    with panel(title):
        bars(df, label, value)

    def text():
        order = df.sort_values(value, ascending=False)
        first, second = order.iloc[0], order.iloc[1]
        return (f"{first[label]} ranks first with {first[value]:.2f} coins per round, "
                f"{first[value] - second[value]:.2f} ahead of {second[label]}. {caveat}")
    explain(text)
    data_table(df)


def margins(df, label, value):
    """The mean with its 95% interval."""
    data = df.assign(Low=df[value] - df['95% margin'], High=df[value] + df['95% margin'])
    base = alt.Chart(data).encode(y=alt.Y(field=label, type='nominal', title=None,
                                          sort=alt.EncodingSortField(value, order='descending')))
    x = alt.X('Low:Q', title=value, scale=alt.Scale(zero=False, padding=20))
    show(alt.layer(base.mark_rule(strokeWidth=3, color=MUTED).encode(x=x, x2='High:Q'),
                   base.mark_circle(size=130, color=ACCENT, opacity=1).encode(
                       x=alt.X(field=value, type='quantitative'), tooltip=[label, value, '95% margin']))
         .properties(height=alt.Step(36)))


def duel_summary(df):
    key = df.columns[0]
    grid = df.set_index(key)
    ai = grid.loc[AI].drop(AI, errors='ignore').dropna()
    return (f"Each cell is the percentage of duels won by the row profile. The AI wins between "
            f"{ai.min():.1f}% and {ai.max():.1f}%; its toughest opponent is {ai.idxmin()}.")


def experiment_tab():
    choices = {'Head-to-head': ('duel', 'duel'), 'Starting coins': ('starting_stake', 'stake'),
               'Learning rate': ('learning_rate', 'rate'), 'Joker Bomb': ('joker_bomb', 'bomb'),
               'New opponents': ('new_opponents', 'opponent')}
    pick = st.radio('Experiment', list(choices), horizontal=True)
    name, key = choices[pick]
    df = load(f'experiments/{name}.csv')
    if df is None:
        return missing(f'python main.py experiment {key}')
    value = 'Coins per round'

    def extreme():
        return df.loc[df[value].idxmax()], df.loc[df[value].idxmin()]

    if pick == 'Head-to-head':
        order = [c for c in df.columns[1:]]
        long = df.melt(df.columns[0], order, 'Opponent', 'Win (%)').dropna()
        with panel('Duel win rates', 'Row profile against column opponent.'):
            heatmap(long, 'Opponent', df.columns[0], 'Win (%)', 'Win (%)', order, order)
        explain(lambda: duel_summary(df))
        return data_table(df)

    def text():
        best, worst = extreme()
        if pick == 'Starting coins':
            return (f"Profit rises from {worst[value]:.2f} to {best[value]:.2f} coins per round as the "
                    "stack grows, largely because more coins can be wagered. Compare win rates as well.")
        if pick == 'Learning rate':
            return (f"A rate of {best['Learning rate']:g} earns most ({best[value]:.2f}); "
                    f"{worst['Learning rate']:g} earns least ({worst[value]:.2f}). "
                    "Check the margins before treating close values as different.")
        if pick == 'Joker Bomb':
            return (f"Results range from {worst[value]:.2f} to {best[value]:.2f} coins per round. "
                    "Compare fold, call and raise shares to see how the rule changes playing style.")
        return (f"The best pairing is trained against {best['Trained against']} and tested against "
                f"{best['Tested against']} ({best[value]:.2f}); the weakest is trained against "
                f"{worst['Trained against']} and tested against {worst['Tested against']} ({worst[value]:.2f}).")
    with panel(f'{pick}: coins per round'):
        if pick == 'Joker Bomb':
            data = df.melt(['Rules', 'Blue card'], ['Fold (%)', 'Call (%)', 'Raise (%)'], 'Action', 'Share')
            data['Case'] = data['Rules'] + ', ' + data['Blue card']
            show(alt.Chart(data).mark_bar().encode(
                y=alt.Y('Case:N', title=None), x=alt.X('Share:Q', stack='normalize', title='Share of decisions',
                                                       axis=alt.Axis(format='%')),
                color=alt.Color('Action:N', title=None, scale=alt.Scale(range=[MUTED, ACCENT, '#4A5B70'])),
                tooltip=['Case', 'Action', 'Share']).properties(height=alt.Step(36)))
        else:
            label = {'Starting coins': 'Starting coins', 'Learning rate': 'Learning rate'}.get(pick)
            data = df.copy()
            if label is None:
                data['Pairing'] = data['Trained against'] + ' → ' + data['Tested against']
                label = 'Pairing'
            data[label] = data[label].astype(str)
            bars(data, label, value)
    explain(text)
    data_table(df)


def agents():
    header('Agents and experiments', 'Alternative learning methods and changes to game conditions.')
    compare, tuning, experiments = st.tabs(['Comparison', 'DQN tuning', 'Experiments'])
    with compare:
        ranked('Coins per round by agent', 'agent_comparison.csv', 'python main.py agent compare --seed 5',
               'Agent', 'Coins per round',
               'A gap smaller than the 95% margins should not be read as a real difference.')
        compared = load('agent_comparison.csv')
        if compared is not None:
            with panel('Spread between seeds', 'Dot: mean. Line: 95% interval.'):
                margins(compared, 'Agent', 'Coins per round')
    with tuning:
        left, right = st.columns(2, gap='large')
        with left:
            ranked('Multi-seed test', 'seed_comparison.csv', 'python main.py tune', 'Agent',
                   'Coins per round', 'Overlapping margins mean the lead is not firmly established.')
        with right:
            ranked('Validation', 'dqn_tuning.csv', 'python main.py tune', 'Configuration',
                   'Validation coins per round', 'This stage only shortlists configurations.')
    with experiments:
        experiment_tab()


# --- Q-table ---
def q_table():
    header('Q-table', 'The action the AI currently rates highest in each situation.')
    path = Path(AI_MODEL_PATH)
    model = load_model(str(path), path.stat().st_mtime) if path.exists() else None
    if model is None or not model.q_table:
        return missing(SIMULATE)
    actions = {'fold': 'Fold', 'call': 'Call', 'small_raise': 'Small raise',
               'pot_raise': 'Pot raise', 'all_in': 'All-in'}
    rows = []
    for state, q in model.q_table.items():
        strength, coins, price, opponents = state.split('_')[:4]
        visits = model.decisions_per_state[state]
        tried = [a for a in q if visits[a]]     # untried actions keep a meaningless 0.0
        if tried:
            best = max(tried, key=q.get)
            rows.append({'Strength': STATE_WORDS.get(strength, strength), 'Coins': STATE_WORDS.get(coins, coins),
                         'Price': STATE_WORDS.get(price, price), 'Opponents': {'L1': '1', 'L23': '2-3', 'L4': '4+'}[opponents],
                         'Best action': actions.get(best, best), 'Best Q': round(q[best], 1),
                         'Samples': sum(visits.values())})
    table = pd.DataFrame(rows)
    if table.empty:
        return missing(SIMULATE)
    for col, name in zip(st.columns(4), ['Strength', 'Coins', 'Price', 'Opponents']):
        chosen = col.multiselect(name, sorted(table[name].unique()))
        if chosen:
            table = table[table[name].isin(chosen)]
    if table.empty:
        return st.info('No state matches these filters.')
    raising = ~table['Best action'].isin(['Fold', 'Call'])
    cards(('States shown', f'{len(table)}', 'After filtering'),
          ('Fold rated best', f"{(table['Best action'] == 'Fold').mean():.0%}", 'Share of states'),
          ('Raise rated best', f'{raising.mean():.0%}', 'Any raise size'),
          ('Decisions recorded', f"{table['Samples'].sum():,}", 'Samples behind these states'))
    grid = (table.assign(Raise=raising * 100).groupby(['Strength', 'Price'], as_index=False)['Raise'].mean()
            .rename(columns={'Raise': 'Raise best (%)'}))
    with panel('Where the AI raises', 'Share of states where a raise is rated best.'):
        heatmap(grid, 'Price', 'Strength', 'Raise best (%)', '%', ['Cheap', 'Fair', 'Expensive'], STRENGTHS)
    st.subheader('Best action by hand strength')
    show(alt.Chart(table).mark_bar().encode(
        y=alt.Y('Strength:N', sort=STRENGTHS, title=None),
        x=alt.X('count():Q', stack='normalize', axis=alt.Axis(format='%'), title='Share of states'),
        color=alt.Color('Best action:N', title=None, scale=alt.Scale(
            domain=list(actions.values()), range=['#4A5B70', MUTED, '#F0A29C', ACCENT, '#A8322C']))
    ).properties(height=alt.Step(30)))
    share = table['Best action'].value_counts(normalize=True) * 100
    thin = int((table['Samples'] < 30).sum())
    st.markdown(f"In the {len(table)} states shown, {share.index[0].lower()} is most often rated highest "
                f"({share.iloc[0]:.0f}%). {thin} states have fewer than 30 samples, so treat them with caution.")
    st.dataframe(table.sort_values('Samples', ascending=False), hide_index=True, width='stretch')
    st.caption('Only actions tried at least once are ranked.')


# --- Games ---
def read_log(text):
    """The line-up, champion and per-seat results of one God Mode log."""
    seats = {int(i): english(p) for i, p in re.findall(r'^   Seat (\d+): (\w+)', text, re.M)}
    stats = {i: {'Seat': i, 'Profile': p, 'Pots won': 0, 'Coins from pots': 0, 'Bluffs': 0, 'Out in round': None}
             for i, p in seats.items()}
    round_no = 0
    for line in text.splitlines():
        if found := re.search(r'ROUND (\d+) STARTED', line):
            round_no = int(found[1])
        elif found := re.search(r'pot.*\((\d+)\): Player (\d+)', line):
            stats[int(found[2])]['Pots won'] += 1
            stats[int(found[2])]['Coins from pots'] += int(found[1])
        elif found := re.search(r'Player (\d+) .*ELIMINATED', line):
            stats[int(found[1])]['Out in round'] = round_no
        elif '[BLUFF]' in line and (found := re.search(r'Player (\d+)', line)):
            stats[int(found[1])]['Bluffs'] += 1
    champion = re.search(r'THE CHAMPION IS PLAYER (\d+)|CHAMPION \(most coins\): PLAYER (\d+)', text)
    champion = int(champion[1] or champion[2]) if champion else None
    return seats, pd.DataFrame(stats.values()), champion, round_no


def games():
    header('Games', 'Replays recorded in God Mode, with every card visible.')
    logs = sorted((ROOT / 'simulations').glob('simulation_*.txt'), reverse=True)
    if not logs:
        return missing('python main.py watch')
    log = st.selectbox('Game', logs, format_func=lambda p: p.stem)
    text = log.read_text(encoding='utf-8')
    seats, table, champion, rounds = read_log(text)
    if not table.empty:
        cards(('Champion', seats.get(champion, 'Tie'), None if champion is None else f'Seat {champion}'),
              ('Rounds played', f'{rounds}', 'Until the tournament ended'),
              ('Players', f'{len(seats)}', 'Seats at the table'),
              ('Bluffs', f"{table['Bluffs'].sum()}", 'Raises made instead of folding'))

    history = log.with_suffix('.csv')
    with panel('Coins round by round', 'A line reaching zero means the player has been eliminated.'):
        if history.exists():
            data = pd.read_csv(history).melt('Round', var_name='Player', value_name='Coins')
            picked = alt.selection_point(fields=['Player'], bind='legend')
            show(alt.Chart(data).mark_line(strokeWidth=2.5).encode(
                x=alt.X('Round:Q', title='Round'), y=alt.Y('Coins:Q', title='Coins'),
                color=alt.Color('Player:N', title=None, scale=alt.Scale(scheme='tableau10')),
                opacity=alt.condition(picked, alt.value(1), alt.value(0.12)),
                tooltip=['Player', 'Round', 'Coins']).add_params(picked).properties(height=360))
            st.caption('Select a name in the legend to highlight that player.')
        elif log.with_suffix('.png').exists():
            st.image(str(log.with_suffix('.png')), width='stretch')
            st.caption('This game was recorded before interactive charts. Record a new one to get them.')

    if not table.empty:
        left, right = st.columns(2, gap='large')
        with left, panel('Coins won from pots'):
            data = table.assign(Player=table['Seat'].astype(str) + ': ' + table['Profile'])
            bars(data.rename(columns={'Coins from pots': 'Coins won'}), 'Player', 'Coins won')
        with right, panel('Player results', 'An empty last column means the player survived.'):
            st.dataframe(table, hide_index=True, width='stretch')
    with st.expander('Game log'):
        st.code(text, language=None, height=500)


st.set_page_config(page_title='Red-Blue Card Tournament', page_icon='🃏', layout='wide')
st.markdown('''<style>
.block-container {max-width: 1360px; padding-top: 3.5rem}
h1 {font-size: 2.1rem !important; padding: 0 !important}
h3 {font-size: 1.1rem !important}
.hero {display:flex; justify-content:space-between; align-items:center; gap:1.5rem; padding:1.4rem 1.8rem;
  border-radius:14px; margin-bottom:.6rem; border:1px solid #2B3749;
  background:linear-gradient(100deg, rgba(229,97,90,.22), #1A2330 45%, rgba(91,141,214,.24))}
.hero p {margin:.4rem 0 0; color:#B8C4D2}
.hand {display:flex}
.hand span {width:54px; height:76px; border-radius:8px; border:2px solid #E7ECF2; display:flex; color:white;
  flex-direction:column; align-items:center; justify-content:center; font-size:1.35rem; font-weight:700}
.hand i {font-style:normal; font-size:1rem}
.hand .red {background:#C4423C; transform:rotate(-8deg)}
.hand .blue {background:#2F5FA8; transform:rotate(8deg); margin-left:-10px}
@media (max-width: 640px) {.hand {display:none}}
[data-testid="stMetric"] {background:#1A2330; border-top:3px solid #5B8DD6 !important}
[data-testid="stMetricValue"] {font-size: 1.7rem}
[data-testid="stMarkdownContainer"] p {max-width: 75ch; line-height: 1.6}
</style>''', unsafe_allow_html=True)
page = st.navigation([
    st.Page(overview, title='Overview', icon=':material/dashboard:', default=True),
    st.Page(performance, title='Performance', icon=':material/trending_up:', url_path='performance'),
    st.Page(agents, title='Agents and experiments', icon=':material/science:', url_path='agents'),
    st.Page(q_table, title='Q-table', icon=':material/grid_on:', url_path='q-table'),
    st.Page(games, title='Games', icon=':material/playing_cards:', url_path='games'),
])
with st.sidebar:
    with st.container(border=True):
        st.markdown('**Rules at a glance**')
        st.caption('One open Red card and one secret Blue card each. Fold, call or raise. '
                   'Two Jokers win outright; a Joker with a 10 is the Joker Bomb and loses.')
    model_file = Path(AI_MODEL_PATH)
    if model_file.exists():
        saved = datetime.fromtimestamp(model_file.stat().st_mtime)
        st.caption(f'Model saved {saved:%d %b %Y, %H:%M}')
page.run()
