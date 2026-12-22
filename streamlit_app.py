"""
Streamlit dashboard (English).

    pip install -r requirements.txt
    streamlit run streamlit_app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

from merah_biru.dashboard import baca
from merah_biru.konfigurasi import MODEL_AI_PATH
from merah_biru.penyimpanan import muat_model

ROOT = Path(__file__).parent
RESULTS = ROOT / 'hasil'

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


def show(title, name, command, x=None, y=None):
    st.subheader(title)
    df = load(name)
    if df is None:
        st.info(f'No data yet. Run `{command}`.')
        return
    if x:
        st.bar_chart(df, x=x, y=y, horizontal=True)
    st.dataframe(df, hide_index=True)


@st.cache_resource
def load_model(path, modified):
    """`modified` is only there to refresh the cache when the file changes."""
    return muat_model(path)


st.set_page_config(page_title='Red-Blue Card Tournament', layout='wide')
st.title('Red-Blue Card Tournament')
overview, training, bluffing, agents, experiments, qtable, god = st.tabs(
    ['Overview', 'Training', 'Bluffing', 'Agents', 'Experiments', 'Q-table', 'God Mode'])

SIMULATE = 'python main.py latih --turnamen 80000 --no-show'

with overview:
    profiles = load('laporan_profil.csv')
    if profiles is None:
        st.info(f'No data yet. Run `{SIMULATE}`.')
    else:
        ai = profiles[profiles['Profile'] == 'Learning AI'].iloc[0]
        a, b, c = st.columns(3)
        a.metric('AI win rate', f"{ai['Win rate (%)']:.1f}%")
        b.metric('Random chance per seat', '12.5%')
        c.metric('AI avg rounds survived', f"{ai['Avg rounds survived']:.1f}")
        st.bar_chart(profiles, x='Profile', y='Win rate (%)', horizontal=True)
        st.dataframe(profiles, hide_index=True)

with training:
    history = load('riwayat_training.csv')
    if history is None:
        st.info(f'No data yet. Run `{SIMULATE}`.')
    else:
        history = history.rename(columns={'turnamen': 'Tournament', 'eksplorasi': 'Exploration rate'})
        st.subheader('AI win rate per batch')
        st.line_chart(history, x='Tournament', y='Win rate (%)')
        st.subheader('Exploration decay')
        st.line_chart(history, x='Tournament', y='Exploration rate')

with bluffing:
    st.caption('Bluff value = average coins when bluffing minus average coins when folding.')
    show('Bluffing by profile', 'laporan_bluffing.csv', SIMULATE, 'Profile', 'Bluff value (coins)')

with agents:
    show('Agent comparison', 'banding_agen.csv', 'python main.py agen banding',
         'Agent', 'Coins per round')
    show('Multi-seed test', 'banding_seed.csv', 'python main.py tala', 'Agent', 'Coins per round')
    show('DQN tuning (validation)', 'tuning_dqn.csv', 'python main.py tala',
         'Configuration', 'Validation coins per round')

with experiments:
    for title, name, key in [
            ('Joker Bomb rule', 'bom_joker', 'bom'), ('Head-to-head win rate (%)', 'duel', 'duel'),
            ('New opponents', 'lawan_baru', 'lawan'), ('Starting coins', 'modal_awal', 'modal'),
            ('Learning rate', 'learning_rate', 'laju')]:
        show(title, f'eksperimen/{name}.csv', f'python main.py eksperimen {key}')

with qtable:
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

with god:
    logs = sorted((ROOT / 'simulasi').glob('simulasi_*.txt'), reverse=True)
    if not logs:
        st.info('No games yet. Run `python main.py tonton`.')
    else:
        log = st.selectbox('Game', logs, format_func=lambda p: p.stem)
        chart = log.with_suffix('.png')
        if chart.exists():
            st.image(str(chart))
        st.caption('The game log is written in Indonesian.')
        st.code(log.read_text(encoding='utf-8'), language=None, height=500)
