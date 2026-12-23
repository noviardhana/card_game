"""
Streamlit dashboard (English UI). The four reports in docs/ are shown as written.

    pip install -r requirements.txt
    streamlit run streamlit_app.py
"""
import re
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from merah_biru.dashboard import baca
from merah_biru.konfigurasi import MODEL_AI_PATH
from merah_biru.penyimpanan import muat_model

ROOT = Path(__file__).parent
RESULTS = ROOT / 'hasil'
DOCS = ROOT / 'docs'
SIMULATE = 'python main.py latih --turnamen 80000 --no-show'

# Indonesian column names and values -> English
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
    'laba_semua_ronde': 'Coins per round (all)', 'fold_%': 'Fold (%)', 'call_%': 'Call (%)',
    'raise_%': 'Raise (%)', 'latih_lawan': 'Trained against', 'uji_lawan': 'Tested against',
    'koin_awal': 'Starting coins', 'win_rate_turnamen_%': 'Tournament win rate (%)',
    'learning_rate': 'Learning rate',
}
VALUES = {
    'Batu': 'Rock', 'Calling_Station': 'Calling Station', 'Maniak': 'Maniac',
    'Penakut_Bom': 'Bomb Fearer', 'Trapper': 'Trapper', 'Pressure_Sensitive': 'Pressure Sensitive',
    'Copycat': 'Copycat', 'Kelly_like': 'Kelly-like', 'AI_Belajar': 'Learning AI',
    'Dengan Bom': 'With Joker Bomb', 'Tanpa Bom': 'Without Joker Bomb', 'semua': 'All cards',
    'rawan': 'Joker or 10', 'Pasif': 'Passive', 'Agresif': 'Aggressive',
    'lawan': 'Opponent modeling', 'q': 'Q-Learning', 'dqn': 'DQN', 'marl': 'Multi-agent',
    'bawaan': 'default', 'DQN bawaan': 'DQN default', 'lr_kecil': 'low learning rate',
    'lr_besar': 'high learning rate', 'neuron_32': '32 neurons', 'neuron_128': '128 neurons',
    'batch_256': 'batch 256', 'sering_latih': 'train more often',
    'eksplorasi_cepat_turun': 'faster exploration decay',
}
STATE_WORDS = {
    'SangatLemah': 'Very weak', 'Lemah': 'Weak', 'Sedang': 'Medium', 'Kuat': 'Strong',
    'SangatKuat': 'Very strong', 'Sedikit': 'Low', 'Cukup': 'Medium', 'Banyak': 'High',
    'Murah': 'Cheap', 'Wajar': 'Fair', 'Mahal': 'Expensive',
}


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
        if col in ('profil', 'aturan', 'kartu_biru', 'latih_lawan', 'uji_lawan', 'agen', 'konfigurasi'):
            df[col] = df[col].map(lambda v: VALUES.get(v, v.replace('DQN batch_256', 'DQN batch 256')))
        else:
            numbers = pd.to_numeric(df[col].replace({'-': None, '': None}), errors='coerce')
            df[col] = numbers
    return df.rename(columns={**COLUMNS, **VALUES})


@st.cache_resource
def load_model(path, modified):
    """`modified` is only there to refresh the cache when the file changes."""
    return muat_model(path)


def table_view(name, command):
    """Shows a CSV as a table and returns it, or explains how to create it."""
    df = load(name)
    if df is None:
        st.info(f'No data yet. Run `{command}`.')
    else:
        st.dataframe(df, hide_index=True)
    return df


def chart(title, name, command, x, y, note=''):
    st.subheader(title)
    if note:
        st.caption(note)
    df = load(name)
    if df is None:
        st.info(f'No data yet. Run `{command}`.')
        return
    st.bar_chart(df, x=x, y=y, horizontal=True)
    with st.expander('View data'):
        st.dataframe(df, hide_index=True)


def mermaid(code):
    """Draws a Mermaid diagram (the library is loaded from a CDN)."""
    safe = code.replace('&', '&amp;').replace('<', '&lt;')
    components.html(
        f'<pre class="mermaid" style="background:#fff">{safe}</pre>'
        '<script src="https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"></script>'
        '<script>mermaid.initialize({startOnLoad:true})</script>', height=480, scrolling=True)


def sections(text):
    """Splits a document at level-2 headings, ignoring headings inside code blocks."""
    parts, title, fenced = {}, 'Introduction', False
    for line in text.split('\n'):
        if line.startswith('```'):
            fenced = not fenced
        if not fenced and line.startswith('## '):
            title = line[3:].strip()
        parts.setdefault(title, []).append(line)
    return {k: '\n'.join(v) for k, v in parts.items()}


def render(text):
    """Markdown with local images and Mermaid diagrams."""
    pattern = r'(!\[[^\]]*\]\([^)]+\)|```mermaid\n.*?```)'
    for part in re.split(pattern, text, flags=re.S):
        image = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', part)
        if image:
            path = (DOCS / image[2]).resolve()
            if path.exists():
                st.image(str(path))
            else:
                st.warning(f'Missing image: {path.name}. Run `python -m merah_biru.grafik_laporan`.')
        elif part.startswith('```mermaid'):
            mermaid(part[len('```mermaid\n'):-3])
        elif part.strip():
            # links between .md files do not work inside the app
            part = re.sub(r'\[([^\]]+)\]\((?!http)[^)]+\)', r'\1', part)
            st.markdown(part.replace('[!NOTE]', '**Note**').replace('[!WARNING]', '**Warning**'),
                        unsafe_allow_html=False)


def document(name):
    path = DOCS / name
    if not path.exists():
        st.info(f'`docs/{name}` was not found.')
        return
    text = path.read_text(encoding='utf-8')
    text = '\n'.join(l for l in text.split('\n') if not l.startswith('[←'))
    parts = sections(text)
    choice = st.selectbox('Section', ['Full document', *parts], key=name)
    st.caption('This document is written in Indonesian.')
    st.download_button('Download .md', path.read_bytes(), file_name=name)
    st.divider()
    render(text if choice == 'Full document' else parts[choice])


# --- Pages ---
def overview():
    st.title('Red-Blue Card Tournament')
    st.caption('A bluffing card game with a Q-Learning agent playing against rule-based opponents.')
    profiles = load('laporan_profil.csv')
    if profiles is None:
        st.info(f'No data yet. Run `{SIMULATE}`.')
        return
    ai = profiles[profiles['Profile'] == 'Learning AI'].iloc[0]
    others = profiles[profiles['Profile'] != 'Learning AI']
    best = others.loc[others['Win rate (%)'].idxmax()]
    a, b, c, d = st.columns(4)
    a.metric('AI win rate', f"{ai['Win rate (%)']:.1f}%", border=True)
    b.metric(f"Next best: {best['Profile']}", f"{best['Win rate (%)']:.1f}%", border=True)
    c.metric('Random chance per seat', '12.5%', border=True)
    d.metric('AI avg rounds survived', f"{ai['Avg rounds survived']:.1f}", border=True)
    chart('Win rate by profile', 'laporan_profil.csv', SIMULATE, 'Profile', 'Win rate (%)',
          'Measured during training, with exploration and bluffing active.')


def performance():
    st.title('Performance')
    training, evaluation, bluffing = st.tabs(['Training', 'Evaluation', 'Bluffing'])
    with training:
        history = load('riwayat_training.csv')
        if history is None:
            st.info(f'No data yet. Run `{SIMULATE}`.')
        else:
            history = history.rename(columns={'turnamen': 'Tournament', 'eksplorasi': 'Exploration rate'})
            left, right = st.columns(2)
            left.subheader('AI win rate per batch')
            left.line_chart(history, x='Tournament', y='Win rate (%)')
            right.subheader('Exploration decay')
            right.line_chart(history, x='Tournament', y='Exploration rate')
    with evaluation:
        path = RESULTS / 'evaluasi.csv'
        if path.exists():
            data = pd.read_csv(path).rename(columns={
                'skenario': 'Scenario', 'strategi': 'Strategy',
                'koin_per_ronde': 'Coins per round', 'margin_95': '95% margin'})
            data['Strategy'] = data['Strategy'].replace(
                {'Selalu call': 'Always call', 'Selalu fold': 'Always fold'})
            st.bar_chart(data, x='Scenario', y='Coins per round', color='Strategy',
                         stack=False, horizontal=True)
            st.dataframe(data, hide_index=True)
        else:
            st.info('No data yet. Run `python main.py evaluasi`.')
    with bluffing:
        chart('Bluff value by profile', 'laporan_bluffing.csv', SIMULATE,
              'Profile', 'Bluff value (coins)',
              'Average coins when bluffing minus average coins when folding.')


def agents():
    st.title('Agents and experiments')
    compare, tuning, experiments = st.tabs(['Agent comparison', 'DQN tuning', 'Experiments'])
    with compare:
        chart('Coins per round by agent', 'banding_agen.csv', 'python main.py agen banding --seed 5',
              'Agent', 'Coins per round')
    with tuning:
        chart('Multi-seed test', 'banding_seed.csv', 'python main.py tala', 'Agent', 'Coins per round')
        chart('Validation', 'tuning_dqn.csv', 'python main.py tala',
              'Configuration', 'Validation coins per round')
    with experiments:
        choices = {'Joker Bomb rule': ('bom_joker', 'bom'), 'Head-to-head win rate (%)': ('duel', 'duel'),
                   'New opponents': ('lawan_baru', 'lawan'), 'Starting coins': ('modal_awal', 'modal'),
                   'Learning rate': ('learning_rate', 'laju')}
        name, key = choices[st.selectbox('Experiment', list(choices))]
        table_view(f'eksperimen/{name}.csv', f'python main.py eksperimen {key}')


def q_table():
    st.title('Q-table explorer')
    path = Path(MODEL_AI_PATH)
    model = load_model(str(path), path.stat().st_mtime) if path.exists() else None
    if model is None or not model.q_table:
        st.info(f'No compatible model. Run `{SIMULATE}`.')
    else:
        rows = []
        for state, q in model.q_table.items():
            strength, coins, price, opponents = state.split('_')[:4]
            visits = model.keputusan_per_state[state]
            tried = [a for a in q if visits[a]]     # untried actions keep a meaningless 0.0
            if not tried:
                continue
            rows.append({
                'Strength': STATE_WORDS[strength], 'Coins': STATE_WORDS[coins],
                'Price': STATE_WORDS[price], 'Opponents': {'L1': '1', 'L23': '2-3', 'L4': '4+'}[opponents],
                'Best action': max(tried, key=q.get).replace('raise_kecil', 'small raise')
                                 .replace('raise_pot', 'pot raise').replace('all_in', 'all-in'),
                'Best Q': round(max(q[a] for a in tried), 1),
                'Samples': sum(visits.values())})
        table = pd.DataFrame(rows)
        for col, column in zip(st.columns(4), ['Strength', 'Coins', 'Price', 'Opponents']):
            chosen = col.multiselect(column, sorted(table[column].unique()))
            if chosen:
                table = table[table[column].isin(chosen)]
        st.caption('Only actions tried at least once are ranked.')
        st.dataframe(table, hide_index=True)


def games():
    st.title('Recorded games')
    logs = sorted((ROOT / 'simulasi').glob('simulasi_*.txt'), reverse=True)
    if not logs:
        st.info('No games yet. Run `python main.py tonton`.')
        return
    log = st.selectbox('Game', logs, format_func=lambda p: p.stem)
    image = log.with_suffix('.png')
    if image.exists():
        st.image(str(image))
    st.caption('The game log is written in Indonesian.')
    st.code(log.read_text(encoding='utf-8'), language=None, height=500)


def doc_page(title, name):
    def page():
        st.title(title)
        document(name)
    return page


st.set_page_config(page_title='Red-Blue Card Tournament', page_icon='🃏', layout='wide')
page = st.navigation({
    'Dashboard': [
        st.Page(overview, title='Overview', url_path='overview', default=True),
        st.Page(performance, title='Performance', url_path='performance'),
        st.Page(agents, title='Agents & experiments', url_path='agents'),
        st.Page(q_table, title='Q-table', url_path='q-table'),
        st.Page(games, title='Games', url_path='games'),
    ],
    'Documentation': [
        st.Page(doc_page(title, name), title=title, url_path=name[:-3].lower())
        for title, name in [('Results report', 'HASIL.md'), ('Analysis', 'ANALISIS.md'),
                            ('User guide', 'PANDUAN.md'), ('Technical notes', 'TEKNIS.md')]
    ],
})
page.run()
