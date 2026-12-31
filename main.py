"""
Single entry point. Usage: python main.py <command> [options]

  train        AI training and reports (--tournaments, --resume, --no-show)
  evaluate     AI strength across six scenarios
  analyse      Q-table analysis menu
  watch        tournament with every card visible
  experiment   bomb, duel, opponent, stake, rate
  agent        DQN, opponent modelling, multi-agent, compare
  tune         DQN tuning
  dashboard    web dashboard (--serve)

Help for each command: python main.py <command> --help
"""
import importlib
import sys

COMMANDS = {
    'train': ('tournament', 'main'), 'evaluate': ('evaluation', 'main'),
    'analyse': ('analysis', 'main'), 'watch': ('god_mode', 'main'),
    'experiment': ('experiments', 'main'), 'agent': ('advanced', 'main_agent'),
    'tune': ('advanced', 'main_tuning'), 'dashboard': ('dashboard', 'main'),
}

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(0 if sys.argv[1:] in ([], ['-h'], ['--help']) else 2)
    modul, func = COMMANDS[sys.argv[1]]
    sys.argv = [f'main.py {sys.argv[1]}'] + sys.argv[2:]
    getattr(importlib.import_module(f'red_blue.{modul}'), func)()
