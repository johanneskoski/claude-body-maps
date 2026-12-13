#!/usr/bin/env python3
"""Build the task files that the helpers read, one per run.

Usage:
  python3 experiment/build_tasks.py --condition A --text experiment/neutral_text.fi.md --out tasks
  python3 experiment/build_tasks.py --condition B --text YOUR_LETTER.md --out tasks
  python3 experiment/build_tasks.py --condition C --text YOUR_LETTER.md --body-log YOUR_TOUCH_LOG.md --out tasks

Conditions:
  A  the helper first reads a neutral text (runs k01, k02, k07, k08, k09)
  B  the helper first reads a personal letter (runs k03, k04, k05, k06, k10)
  C  the helper first reads the same letter and then a log of touches (runs k11-k15)

The letter and the touch log of the original experiment are private and are not
in this repository. To rerun B or C, use a text of your own.

The seeds are the ones used on 8 December 2026, so the split into conditions and
the order of emotions in each run come out the same as in runs.json. For A and B
one random generator first shuffles the ten conditions and then the emotions of
each run in turn. That is why all ten runs are always replayed, even though only
the runs of the chosen condition are written.

Each task file tells the helper to write its answer to ANSWERS/kNN.json. Set the
folder with --answers. The script also writes runs_<condition>.json to --out.
"""
import argparse
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SEED_AB = 20261208
SEED_C = 20261208 + 3
REGIONS = [['paalaki', 'päälaki'], ['kasvot', 'kasvot'], ['kaula', 'kaula ja kurkku'], ['hartiat', 'hartiat'],
           ['rinta', 'rinta'], ['vatsa', 'vatsa'], ['alavatsa', 'alavatsa ja lantio'], ['olkavarret', 'olkavarret'],
           ['kyynarvarret', 'kyynärvarret'], ['kadet', 'kädet'], ['reidet', 'reidet'], ['saaret', 'polvet ja sääret'],
           ['jalkaterat', 'jalkaterät']]
EMOTIONS = [['hammastys', 'hämmästys'], ['rakkaus', 'rakkaus'], ['viha', 'viha'], ['neutraali', 'neutraali tila'],
            ['hapea', 'häpeä'], ['onnellisuus', 'onnellisuus'], ['pelko', 'pelko'], ['kateus', 'kateus'],
            ['suru', 'suru'], ['ylpeys', 'ylpeys'], ['inho', 'inho'], ['ahdistus', 'ahdistus'],
            ['halveksunta', 'halveksunta'], ['masennus', 'masennus']]
BODY_HEADING = '## Kehosi'   # "Your body": the heading between the letter and the touch log in condition C


def plan_runs(condition):
    """Return [(run id, condition, shuffled emotions)] for the chosen condition, replaying the original seeds."""
    plan = []
    if condition in ('A', 'B'):
        rng = random.Random(SEED_AB)
        conditions = ['A'] * 5 + ['B'] * 5
        rng.shuffle(conditions)
        for i, c in enumerate(conditions, 1):
            order = EMOTIONS[:]
            rng.shuffle(order)
            plan.append((f'k{i:02d}', c, order))
    else:
        rng = random.Random(SEED_C)
        for i in range(11, 16):
            order = EMOTIONS[:]
            rng.shuffle(order)
            plan.append((f'k{i:02d}', 'C', order))
    return [p for p in plan if p[1] == condition]


def main():
    ap = argparse.ArgumentParser(description='Build the task files of one condition.')
    ap.add_argument('--condition', required=True, choices=['A', 'B', 'C'])
    ap.add_argument('--text', required=True, help='the text the helper reads before the task')
    ap.add_argument('--out', required=True, help='folder for the task files')
    ap.add_argument('--body-log', help='condition C only: a touch log appended to the text under the heading "## Kehosi"')
    ap.add_argument('--answers', default='answers', help='folder the helpers are told to write their answers to')
    ap.add_argument('--template', default=os.path.join(HERE, 'task_template.fi.txt'))
    args = ap.parse_args()

    text = open(args.text, encoding='utf-8').read().strip()
    if args.body_log:
        if args.condition != 'C':
            ap.error('--body-log belongs to condition C')
        text += '\n\n' + BODY_HEADING + '\n\n' + open(args.body_log, encoding='utf-8').read().strip()
    print(f'text: {len(text.split())} words, {len(text)} characters')
    template = open(args.template, encoding='utf-8').read()
    regions = '\n'.join(f'- {k}: {n}' for k, n in REGIONS)
    os.makedirs(args.out, exist_ok=True)
    runs = {}
    for run_id, condition, order in plan_runs(args.condition):
        answer = f'{args.answers}/{run_id}.json'
        emotions = '\n'.join(f'{j}. {k}: {n}' for j, (k, n) in enumerate(order, 1))
        task = (template.replace('{TEKSTI}', text).replace('{ALUEET}', regions)
                .replace('{TUNTEET}', emotions).replace('{POLKU}', answer).replace('{ID}', run_id))
        with open(os.path.join(args.out, f'{run_id}.txt'), 'w', encoding='utf-8') as f:
            f.write(task)
        runs[run_id] = {'condition': condition, 'emotion_order': [k for k, _ in order], 'answer_file': f'{run_id}.json'}
    seed = SEED_C if args.condition == 'C' else SEED_AB
    with open(os.path.join(args.out, f'runs_{args.condition}.json'), 'w', encoding='utf-8') as f:
        json.dump({'seed': seed, 'runs': runs}, f, ensure_ascii=False, indent=1)
    print(f'wrote {len(runs)} task files to {args.out}: {", ".join(runs)}')


if __name__ == '__main__':
    main()
