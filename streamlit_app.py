"""
Streamlit dashboard (British English, dark theme).

    pip install -r requirements.txt
    streamlit run streamlit_app.py
"""
import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from merah_biru.dashboard import baca
from merah_biru.konfigurasi import MODEL_AI_PATH
from merah_biru.penyimpanan import muat_model

ROOT = Path(__file__).parent
RESULTS = ROOT / 'hasil'
SIMULATE = 'python main.py latih --turnamen 80000 --no-show'
ACCENT, MUTED, TEXT, GRID = '#E5615A', '#6F8BA8', '#E7ECF2', '#2B3749'
AI = 'Learning AI'

COLUMNS = {
    'profil': 'Profile', 'jumlah_kemunculan': 'Appearances', 'jumlah_kemenangan': 'Wins',
    'win_rate_persen': 'Win rate (%)', 'rata_rata_ronde_bertahan': 'Avg rounds survived',
    'fold_persen': 'Fold (%)', 'call_persen': 'Call (%)', 'raise_persen': 'Raise (%)',
    'bluff_attempt': 'Bluffs', 'bluff_menang': 'Bluffs won',
    'win_rate_bluff_persen': 'Bluff win rate (%)', 'persentase_raise_yang_bluff': 'Raises that are bluffs (%)',
    'avg_raise_jujur': 'Avg honest raise', 'avg_raise_bluff': 'Avg bluff raise',
    'win_rate_turnamen_persen': 'Tournament win rate (%)', 'nilai_bluff_koin': 'Bluff value (coins)',
    'margin_95': '95% margin', 'agen': 'Agent', 'turnamen_latih': 'Training tournaments',
    'laba': 'Coins per round', 'konfigurasi': 'Configuration', 'laba_validasi': 'Validation coins per round',
    'jumlah_seed': 'Seeds', 'aturan': 'Rules', 'kartu_biru': 'Blue card',
    'laba_semua_ronde': 'Coins per round', 'fold_%': 'Fold (%)', 'call_%': 'Call (%)',
    'raise_%': 'Raise (%)', 'latih_lawan': 'Trained against', 'uji_lawan': 'Tested against',
    'koin_awal': 'Starting coins', 'win_rate_turnamen_%': 'Tournament win rate (%)',
    'learning_rate': 'Learning rate', 'turnamen': 'Tournament', 'eksplorasi': 'Exploration rate',
    'skenario': 'Scenario', 'strategi': 'Strategy', 'koin_per_ronde': 'Coins per round',
}
VALUES = {
    'Batu': 'Rock', 'Calling_Station': 'Calling Station', 'Maniak': 'Maniac',
    'Penakut_Bom': 'Bomb Fearer', 'Pressure_Sensitive': 'Pressure Sensitive',
    'Kelly_like': 'Kelly-like', 'AI_Belajar': AI,
    'Dengan Bom': 'With Joker Bomb', 'Tanpa Bom': 'Without Joker Bomb', 'semua': 'All cards',
    'rawan': 'Joker or 10', 'Pasif': 'Passive', 'Agresif': 'Aggressive',
    'lawan': 'Opponent modelling', 'Opponent modeling': 'Opponent modelling',
    'q': 'Q-Learning', 'dqn': 'DQN', 'marl': 'Multi-agent', 'DQN bawaan': 'DQN default',
    'bawaan': 'default', 'lr_kecil': 'low learning rate', 'DQN lr_kecil': 'DQN low learning rate',
    'lr_besar': 'high learning rate', 'neuron_32': '32 neurons', 'neuron_128': '128 neurons',
    'batch_256': 'batch 256', 'sering_latih': 'train more often',
    'eksplorasi_cepat_turun': 'faster exploration decay',
    'Selalu call': 'Always call', 'Selalu fold': 'Always fold',
}
PHRASES = [('tren netral', 'neutral trend'), ('Tren agresif', 'Aggressive trend'),
           ('Tren pasif', 'Passive trend'), ('Ronde', 'Round'), ('ronde', 'round'), ('koin', 'coins')]
STATE_WORDS = {
    'SangatLemah': 'Very weak', 'Lemah': 'Weak', 'Sedang': 'Medium', 'Kuat': 'Strong',
    'SangatKuat': 'Very strong', 'Sedikit': 'Low', 'Cukup': 'Medium', 'Banyak': 'High',
    'Murah': 'Cheap', 'Wajar': 'Fair', 'Mahal': 'Expensive',
}
STRENGTHS = ['Very weak', 'Weak', 'Medium', 'Strong', 'Very strong']


# --- Data ---
def english(value):
    if not isinstance(value, str):
        return value
    if value in VALUES:
        return VALUES[value]
    for old, new in PHRASES:
        value = value.replace(old, new)
    return value


def load(name):
    """A result CSV as an English DataFrame, or None if it does not exist."""
    path = RESULTS / name
    if not path.exists():
        return None
    rows = baca(path)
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
    return muat_model(path)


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
        y=alt.Y(field=label, type='nominal', sort=alt.EncodingSortField(value, order='descending'), title=None),
        x=alt.X(field=value, type='quantitative', title=value, scale=alt.Scale(domain=domain)))
    colour = alt.condition(alt.FieldOneOfPredicate(field=label, oneOf=[AI, 'Q-Learning']),
                           alt.value(ACCENT), alt.value(MUTED))
    text = alt.Text(field=value, type='quantitative', format='.2f')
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


def header(title, subtitle):
    st.title(title)
    st.caption(subtitle)


# --- Overview ---
def overview():
    header('Red-Blue Card Tournament',
           'A bluffing card game in which a Q-Learning agent plays against rule-based opponents.')
    df = load('laporan_profil.csv')
    if df is None:
        return missing(SIMULATE)
    ai = df[df['Profile'] == AI].iloc[0]
    best = df[df['Profile'] != AI].sort_values('Win rate (%)', ascending=False).iloc[0]
    a, b, c, d = st.columns(4)
    a.metric('AI win rate', f"{ai['Win rate (%)']:.1f}%", border=True)
    b.metric(f"Next best: {best['Profile']}", f"{best['Win rate (%)']:.1f}%", border=True)
    c.metric('Chance level per seat', '12.5%', border=True)
    d.metric('AI rounds survived', f"{ai['Avg rounds survived']:.1f}", border=True)

    left, right = st.columns(2, gap='large')
    with left:
        st.subheader('Win rate by profile')
        bars(df, 'Profile', 'Win rate (%)')
        explain(lambda: (
            f"The learning AI wins {ai['Win rate (%)']:.1f}% of its tournaments, "
            f"{ai['Win rate (%)'] / 12.5:.1f} times the chance level and "
            f"{ai['Win rate (%)'] - best['Win rate (%)']:+.1f} points against {best['Profile']}, "
            "the strongest other profile. These figures come from training, "
            "with exploration and bluffing switched on."))
    with right:
        st.subheader('How each profile acts')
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
    data_table(df, 'View full profile table')


# --- Performance ---
def training_tab():
    df = load('riwayat_training.csv')
    if df is None:
        return missing(SIMULATE)
    left, right = st.columns(2, gap='large')
    with left:
        st.subheader('AI win rate per batch')
        lines(df, 'Tournament', 'Win rate (%)')
        explain(lambda: (
            f"The win rate moves from {df['Win rate (%)'].iloc[0]:.1f}% in the first batch to an average of "
            f"{df['Win rate (%)'].tail(10).mean():.1f}% over the last {len(df.tail(10))}. "
            "Batch-to-batch swings are normal, so read the overall trend rather than single points."))
    with right:
        st.subheader('Exploration rate')
        lines(df, 'Tournament', 'Exploration rate', MUTED)
        explain(lambda: (
            f"Exploration falls from {df['Exploration rate'].iloc[0]:.2f} to "
            f"{df['Exploration rate'].iloc[-1]:.2f}. As it falls, the AI relies more on what it has "
            "learnt and tries fewer unfamiliar actions."))
    data_table(df)


def evaluation_tab():
    df = load('evaluasi.csv')
    if df is None:
        return missing('python main.py evaluasi')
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
    df = load('laporan_bluffing.csv')
    if df is None:
        return missing(SIMULATE)
    st.subheader('Value of a bluff by profile')
    bars(df, 'Profile', 'Bluff value (coins)')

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
    """Results of ulang_latih.py: how much separate trainings differ."""
    batches = sorted((ROOT / 'ulangan').glob('*/'), reverse=True)
    if not batches:
        return missing('python ulang_latih.py --kali 3')
    batch = st.selectbox('Batch', batches, format_func=lambda p: p.name)
    result = batch / 'perbandingan.csv'
    if not result.exists():
        return st.info('This batch is unfinished. The comparison is written when it ends.')
    data = pd.read_csv(result)
    names = {'Win rate training (%)': 'Training win rate (%)', 'Ronde bertahan': 'Rounds survived',
             'Win rate 10 batch terakhir (%)': 'Win rate, last 10 batches (%)'}

    def label(name):
        scenario = re.match(r'Evaluasi: (.+) \(koin/ronde\)', name)
        return f'Coins per round: {english(scenario[1])}' if scenario else names.get(name, english(name))

    data['ukuran'] = data['ukuran'].map(label)
    runs = [c for c in data.columns if c.startswith('run_')]
    pick = st.selectbox('Measure', list(data['ukuran']))
    row = data[data['ukuran'] == pick].iloc[0]
    a, b, c = st.columns(3)
    a.metric('Mean', f"{row['rata_rata']:.2f}", border=True)
    b.metric('95% margin', f"± {row['margin_95']:.2f}", border=True)
    c.metric('Range', f'{row[runs].min():.2f} to {row[runs].max():.2f}', border=True)
    explain(lambda: (
        f"Across {len(runs)} independent trainings, {pick} averages {row['rata_rata']:.2f} and the runs "
        f"differ by at most {row[runs].max() - row[runs].min():.2f}. A small gap relative to the mean "
        "suggests the result does not rest on one lucky run. With few runs, the margin is only a rough guide."))
    data_table(data.rename(columns={'ukuran': 'Measure', 'rata_rata': 'Mean',
                                    'simpangan_baku': 'Std dev', 'margin_95': '95% margin'}), 'View all measures')


def performance():
    header('Performance', 'How the AI learns, how strong it is and whether the result repeats.')
    for tab, body in zip(st.tabs(['Training', 'Evaluation', 'Bluffing', 'Stability']),
                         [training_tab, evaluation_tab, bluffing_tab, stability_tab]):
        with tab:
            body()


# --- Agents and experiments ---
def ranked(title, name, command, label, value, caveat):
    st.subheader(title)
    df = load(name)
    if df is None:
        return missing(command)
    bars(df, label, value)

    def text():
        order = df.sort_values(value, ascending=False)
        first, second = order.iloc[0], order.iloc[1]
        return (f"{first[label]} ranks first with {first[value]:.2f} coins per round, "
                f"{first[value] - second[value]:.2f} ahead of {second[label]}. {caveat}")
    explain(text)
    data_table(df)


def duel_text(df):
    key = df.columns[0]
    grid = df.set_index(key)
    ai = grid.loc[AI].drop(AI, errors='ignore').dropna()
    return (f"Each cell is the percentage of duels won by the row profile. The AI wins between "
            f"{ai.min():.1f}% and {ai.max():.1f}%; its toughest opponent is {ai.idxmin()}.")


def experiment_tab():
    choices = {'Head-to-head': ('duel', 'duel'), 'Starting coins': ('modal_awal', 'modal'),
               'Learning rate': ('learning_rate', 'laju'), 'Joker Bomb': ('bom_joker', 'bom'),
               'New opponents': ('lawan_baru', 'lawan')}
    pick = st.radio('Experiment', list(choices), horizontal=True)
    name, key = choices[pick]
    df = load(f'eksperimen/{name}.csv')
    if df is None:
        return missing(f'python main.py eksperimen {key}')
    value = 'Coins per round'

    def extreme():
        return df.loc[df[value].idxmax()], df.loc[df[value].idxmin()]

    if pick == 'Head-to-head':
        st.dataframe(df, hide_index=True, width='stretch')
        return explain(lambda: duel_text(df))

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
    explain(text)
    st.dataframe(df, hide_index=True, width='stretch')


def agents():
    header('Agents and experiments', 'Alternative learning methods and changes to game conditions.')
    compare, tuning, experiments = st.tabs(['Comparison', 'DQN tuning', 'Experiments'])
    with compare:
        ranked('Coins per round by agent', 'banding_agen.csv', 'python main.py agen banding --seed 5',
               'Agent', 'Coins per round',
               'A gap smaller than the 95% margins should not be read as a real difference.')
    with tuning:
        left, right = st.columns(2, gap='large')
        with left:
            ranked('Multi-seed test', 'banding_seed.csv', 'python main.py tala', 'Agent',
                   'Coins per round', 'Overlapping margins mean the lead is not firmly established.')
        with right:
            ranked('Validation', 'tuning_dqn.csv', 'python main.py tala', 'Configuration',
                   'Validation coins per round', 'This stage only shortlists configurations.')
    with experiments:
        experiment_tab()


# --- Q-table ---
def q_table():
    header('Q-table', 'The action the AI currently rates highest in each situation.')
    path = Path(MODEL_AI_PATH)
    model = load_model(str(path), path.stat().st_mtime) if path.exists() else None
    if model is None or not model.q_table:
        return missing(SIMULATE)
    actions = {'fold': 'Fold', 'call': 'Call', 'raise_kecil': 'Small raise',
               'raise_pot': 'Pot raise', 'all_in': 'All-in'}
    rows = []
    for state, q in model.q_table.items():
        strength, coins, price, opponents = state.split('_')[:4]
        visits = model.keputusan_per_state[state]
        tried = [a for a in q if visits[a]]     # untried actions keep a meaningless 0.0
        if tried:
            best = max(tried, key=q.get)
            rows.append({'Strength': STATE_WORDS[strength], 'Coins': STATE_WORDS[coins],
                         'Price': STATE_WORDS[price], 'Opponents': {'L1': '1', 'L23': '2-3', 'L4': '4+'}[opponents],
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
def games():
    header('Games', 'Replays recorded in God Mode.')
    logs = sorted((ROOT / 'simulasi').glob('simulasi_*.txt'), reverse=True)
    if not logs:
        return missing('python main.py tonton')
    log = st.selectbox('Game', logs, format_func=lambda p: p.stem)
    image = log.with_suffix('.png')
    if image.exists():
        _, middle, _ = st.columns([1, 6, 1])
        middle.image(str(image), width='stretch')
        st.markdown('The chart traces each player’s coins round by round. A rising line means pots won; '
                    'a line reaching zero means the player has been eliminated.')
    with st.expander('Game log (recorded in Indonesian)'):
        st.code(log.read_text(encoding='utf-8'), language=None, height=500)


st.set_page_config(page_title='Red-Blue Card Tournament', page_icon='🃏', layout='wide')
st.markdown('''<style>
.block-container {max-width: 1200px; padding-top: 3.5rem}
h1 {font-size: 1.9rem !important}
h3 {font-size: 1.15rem !important}
[data-testid="stMarkdownContainer"] p {max-width: 75ch; line-height: 1.6}
[data-testid="stMetricValue"] {font-size: 1.6rem}
</style>''', unsafe_allow_html=True)
st.navigation([
    st.Page(overview, title='Overview', default=True),
    st.Page(performance, title='Performance', url_path='performance'),
    st.Page(agents, title='Agents and experiments', url_path='agents'),
    st.Page(q_table, title='Q-table', url_path='q-table'),
    st.Page(games, title='Games', url_path='games'),
]).run()
