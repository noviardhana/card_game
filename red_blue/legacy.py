"""Loads models saved before the code was translated into English."""
MODULES = ('merah_biru.agen.q_learning', 'merah_biru.agen.dqn', 'merah_biru.agen.model_lawan',
           '__main__', 'simulasi_turnamen')
CLASSES = {'AgenML': ('q_learning', 'MLAgent'), 'AgenDQN': ('dqn', 'DQNAgent'),
           'AgenModelLawan': ('opponent_model', 'OpponentModelAgent')}
ATTRIBUTES = {
    'nama': 'name', 'versi': 'version', 'beku': 'frozen', 'total_keputusan': 'total_decisions',
    'keputusan_per_state': 'decisions_per_state', 'reward_per_aksi': 'reward_per_action',
    'bobot': 'weights', 'langkah': 'step_count', 'memori': 'memory', 'ukuran_memori': 'memory_size',
    'posisi': 'write_pos', 'latih_tiap': 'train_every', 'sinkron_tiap': 'sync_every',
    'amatan': 'observations',
}
ACTIONS = {'raise_kecil': 'small_raise', 'raise_pot': 'pot_raise'}
STATE_PARTS = {
    'SangatLemah': 'VeryWeak', 'Lemah': 'Weak', 'Sedang': 'Medium', 'Kuat': 'Strong',
    'SangatKuat': 'VeryStrong', 'Sedikit': 'Low', 'Cukup': 'Moderate', 'Banyak': 'High',
    'Murah': 'Cheap', 'Wajar': 'Fair', 'Mahal': 'Expensive', 'Asing': 'Unknown',
    'Pasif': 'Passive', 'Agresif': 'Aggressive',
}


def _translate_state(state):
    return '_'.join(STATE_PARTS.get(part, part) for part in state.split('_'))


def _translate_table(table):
    return {_translate_state(state): {ACTIONS.get(a, a): v for a, v in row.items()}
            for state, row in table.items()}


def upgrade(agent):
    """Renames attributes, states and actions of an old model in place."""
    data = agent.__dict__
    if 'nama' not in data:
        return agent
    for old, new in ATTRIBUTES.items():
        if old in data:
            data[new] = data.pop(old)
    data['q_table'] = _translate_table(data['q_table'])
    data['decisions_per_state'] = _translate_table(data['decisions_per_state'])
    data['reward_per_action'] = {ACTIONS.get(a, a): v for a, v in data['reward_per_action'].items()}
    return agent
