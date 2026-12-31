"""
Trains the main AI several times and compares the results.

    python retrain.py                              3 runs, 80,000 tournaments
    python retrain.py --runs 5 --tournaments 20000

Output: retraining/<time>/run_1, run_2, ... and retraining/<time>/comparison.csv
The results/ folder and model/ai_model.pkl are restored afterwards.
"""
import argparse
import csv
import os
import re
import shutil
import statistics as st
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
RESULTS_DIR_PATH, MODEL = ROOT_DIR / 'results', ROOT_DIR / 'model' / 'ai_model.pkl'
# two-sided 95% t values for degrees of freedom 1..9
T95 = (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26)


def run(log, *cli_args):
    """Runs main.py; output is saved to the log and returned."""
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'MPLBACKEND': 'Agg'}
    with open(log, 'w', encoding='utf-8') as f:
        code = subprocess.run([sys.executable, 'main.py', *cli_args], cwd=ROOT_DIR, env=env,
                              stdout=f, stderr=subprocess.STDOUT).returncode
    if code:
        raise SystemExit(f'Command {cli_args[0]} failed, see {log}')
    return log.read_text(encoding='utf-8')


def read_csv_rows(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def size_value(folder, evaluation_text):
    """Key figures from one run."""
    data = {}
    profile = {b['profile']: b for b in read_csv_rows(folder / 'results' / 'profile_report.csv')}
    ai = profile['Learning_AI']
    for name, column in (('Win rate training (%)', 'win_rate_percent'),
                        ('Rounds survived', 'avg_rounds_survived'),
                        ('Fold (%)', 'fold_percent'), ('Call (%)', 'call_percent'),
                        ('Raise (%)', 'raise_percent')):
        data[name] = float(ai[column])

    history = folder / 'results' / 'training_history.csv'
    if history.exists():
        is_last = [float(b['win_rate_percent']) for b in read_csv_rows(history)
                 if b['win_rate_percent'] != 'nan'][-10:]
        if is_last:
            data['Win rate, last 10 batches (%)'] = st.mean(is_last)

    scenario = None
    for rows in evaluation_text.splitlines():
        heading = re.match(r'=== (.+) ===', rows.strip())
        if heading:
            scenario = heading.group(1)
        profit = re.match(r'AI\s*:\s*([+-][\d.]+)', rows.strip())
        if profit and scenario:
            data[f'Evaluation: {scenario} (coins/round)'] = float(profit.group(1))
    return data


def compare_runs(everything, path):
    column = [f'run_{i}' for i in range(1, len(everything) + 1)]
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['measure', *column, 'mean', 'std_dev', 'margin_95'])
        print('\n' + f"{'Measure':<52}" + ''.join(f'{k:>9}' for k in column) + '     mean ± 95%')
        for name in everything[0]:
            x = [d[name] for d in everything if name in d]
            if len(x) != len(everything):
                continue
            mean_value = st.mean(x)
            sd = st.stdev(x) if len(x) > 1 else 0.0
            margin = T95[len(x) - 2] * sd / len(x) ** 0.5 if len(x) > 1 else 0.0
            w.writerow([name, *x, round(mean_value, 2), round(sd, 2), round(margin, 2)])
            print(f'{name:<52}' + ''.join(f'{v:>9.2f}' for v in x) + f'{mean_value:>9.2f} ± {margin:.2f}')
    print(f'\n✓ {path}')


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--runs', type=int, default=3, choices=range(2, 11))
    p.add_argument('--tournaments', type=int, default=80000)
    p.add_argument('--rounds', type=int, default=20000, help='evaluation rounds per scenario')
    a = p.parse_args()
    if not (ROOT_DIR / 'main.py').exists():
        raise SystemExit('Put this script in the project root (the same folder as main.py).')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    parent_dir = ROOT_DIR / 'retraining' / datetime.now().strftime('%Y%m%d_%H%M%S')
    original = parent_dir / '_original'
    original.mkdir(parents=True)
    if RESULTS_DIR_PATH.exists():
        shutil.copytree(RESULTS_DIR_PATH, original / 'results')
    if MODEL.exists():
        shutil.copy2(MODEL, original / 'ai_model.pkl')

    everything = []
    try:
        for i in range(1, a.runs + 1):
            folder = parent_dir / f'run_{i}'
            folder.mkdir()
            started = time.time()
            print(f'[{i}/{a.runs}] training {a.tournaments:,} tournaments...', flush=True)
            # empty it so old files are not copied; the RESULTS.md images are kept
            RESULTS_DIR_PATH.mkdir(exist_ok=True)
            for content in RESULTS_DIR_PATH.iterdir():
                if content.name != 'reports':
                    shutil.rmtree(content) if content.is_dir() else content.unlink()
            run(folder / 'train.log', 'train', '--tournaments', str(a.tournaments), '--no-show')
            print(f'[{i}/{a.runs}] evaluating...', flush=True)
            text_value = run(folder / 'evaluate.log', 'evaluate', '--rounds', str(a.rounds))
            shutil.copy2(MODEL, folder / 'ai_model.pkl')
            shutil.copytree(RESULTS_DIR_PATH, folder / 'results', ignore=shutil.ignore_patterns('reports'))
            everything.append(size_value(folder, text_value))
            print(f'[{i}/{a.runs}] finished in {(time.time() - started) / 60:.1f} minutes', flush=True)
    finally:
        # restore the original results and model, even if stopped part-way
        if (original / 'results').exists():
            shutil.rmtree(RESULTS_DIR_PATH, ignore_errors=True)
            shutil.copytree(original / 'results', RESULTS_DIR_PATH)
        if (original / 'ai_model.pkl').exists():
            shutil.copy2(original / 'ai_model.pkl', MODEL)
        if everything:
            compare_runs(everything, parent_dir / 'comparison.csv')


if __name__ == '__main__':
    main()
