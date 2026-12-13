#!/usr/bin/env python3
"""Check predictions P6-P7: Claude's body maps against the open human dataset.

Human data: Volynets et al. 2019, Zenodo record 2645846, CC BY 4.0.
See analysis/human_data/README.md for how to get the two input files.

Usage:
  python3 analysis/compare_humans.py HUMANS.npz pheno.csv experiment/runs.json results/answers
      [--person PERSON.json] [--out results/humans_p6_p7.json] [--save-average results/human_average.npy]

HUMANS.npz comes from human_data/extract_maps.py. It holds "ids" and "kartat"
(maps: N x 14 x 13, emotions in the order of pheno.csv, mean value of each region
of the emBODY silhouette, divided into the same 13 regions as in our task).
People who completed at least 10 emotions are included (as in Volynets et al.).
Each person's maps are scaled by that person's largest absolute value, so that
everyone weighs the same in the average.

The result JSON holds only averages and percentiles, never one person's maps.
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_predictions import (EMOTIONS, E_, to_matrix, pattern_checks, cluster_checks,  # noqa: E402
                               dendrogram_order, pearson)

PHENO = ['Anger', 'Fear', 'Disgust', 'Happiness', 'Sadness', 'Surprise', 'Neutral', 'Anxiety', 'Love',
         'Depression', 'Contempt', 'Pride', 'Shame', 'Envy']
OUR_KEY = {'Anger': 'viha', 'Fear': 'pelko', 'Disgust': 'inho', 'Happiness': 'onnellisuus', 'Sadness': 'suru',
           'Surprise': 'hammastys', 'Neutral': 'neutraali', 'Anxiety': 'ahdistus', 'Love': 'rakkaus',
           'Depression': 'masennus', 'Contempt': 'halveksunta', 'Pride': 'ylpeys', 'Shame': 'hapea', 'Envy': 'kateus'}
ORDER = [PHENO.index(next(p for p, v in OUR_KEY.items() if v == e)) for e in EMOTIONS]


def pearson_nan(x, y):
    ok = ~(np.isnan(x) | np.isnan(y))
    return pearson(x[ok], y[ok]) if ok.sum() > 2 else float('nan')


def main():
    ap = argparse.ArgumentParser(description='Check predictions P6-P7 against the human dataset.')
    ap.add_argument('humans', help='HUMANS.npz from human_data/extract_maps.py')
    ap.add_argument('pheno', help='pheno.csv from the Zenodo record')
    ap.add_argument('runs', help='runs.json')
    ap.add_argument('answers', help='folder with k01.json ...')
    ap.add_argument('--person', help="one person's own maps as JSON (optional)")
    ap.add_argument('--out', default=os.path.join('results', 'humans_p6_p7.json'), help='result JSON to write')
    ap.add_argument('--save-average', default=os.path.join('results', 'human_average.npy'),
                    help='where to save the 14 x 13 human average')
    args = ap.parse_args()

    d = np.load(args.humans)
    ids, K = d['ids'], d['kartat'][:, ORDER, :]                 # N x 14 x 13 in our emotion order
    ph = {int(row['subjID']): row for row in csv.DictReader(open(args.pheno, encoding='utf-8'))}
    all_runs = json.load(open(args.runs, encoding='utf-8'))['runs']
    runs = {t: a for t, a in all_runs.items() if a['condition'] in ('A', 'B')}
    person = json.load(open(args.person, encoding='utf-8')) if args.person else None
    if person and 'kartat' in person:   # a whole answer file is fine too
        person = person['kartat']

    def number(s):
        try:
            return float(s)
        except (TypeError, ValueError):
            return 0.0
    # An emotion counts as done when its drawing time in pheno.csv is above zero.
    done = np.array([[number(ph.get(int(i), {}).get(next(p for p, v in OUR_KEY.items() if v == e) + '.ms')) > 0
                      for e in EMOTIONS] for i in ids])
    X = K.copy()
    X[~done] = np.nan
    mx = np.nanmax(np.abs(X).reshape(len(X), -1), axis=1)
    included = (done.sum(1) >= 10) & (mx > 0)
    X = X[included] / mx[included, None, None]
    n = len(X)
    print(f'people in the dataset {len(ids)}, included {n} (at least 10 emotions and something colored)')

    total = np.nansum(X, axis=0)
    count = np.sum(~np.isnan(X), axis=0)
    H = total / count                                           # human average, 14 x 13
    raw = np.nanmean(np.where(np.isnan(X), np.nan, K[included]), axis=0)

    M = {}
    for run_id in runs:
        p = os.path.join(args.answers, f'{run_id}.json')
        M[run_id] = to_matrix(json.load(open(p, encoding='utf-8'))['kartat'])
    A = np.mean([M[t] for t in M if runs[t]['condition'] == 'A'], axis=0)
    B = np.mean([M[t] for t in M if runs[t]['condition'] == 'B'], axis=0)

    result = {'people': int(n)}
    rA, rB = pearson(A, H), pearson(B, H)
    print(f'\nP6: r(Claude A, humans) = {rA:.3f}, r(Claude B, humans) = {rB:.3f}  (unscaled average: {pearson(A, raw):.3f})')
    print(f'  -> P6 {"held" if rA >= 0.80 else "did not hold"} (threshold 0.80, guess 0.88)')
    per = {e: (pearson(A[E_[e]], H[E_[e]]), pearson(B[E_[e]], H[E_[e]])) for e in EMOTIONS}
    print('  per emotion (A/B): ' + ', '.join(f'{e} {a:.2f}/{b:.2f}' for e, (a, b) in per.items()))
    result['P6'] = {'r_A': rA, 'r_B': rB, 'r_A_unscaled': pearson(A, raw), 'per_emotion': per, 'held': rA >= 0.80}

    # Each person against the average of everyone else (leave one out).
    single = []
    for i in range(n):
        loo = (total - np.nan_to_num(X[i])) / (count - (~np.isnan(X[i])))
        single.append(pearson_nan(X[i].ravel(), loo.ravel()))
    single = np.array(single)
    single = single[~np.isnan(single)]
    pct = lambda v: float((single < v).mean() * 100)
    print(f'\nP7: r of single people with the average of the others: median {np.median(single):.3f}, '
          f'75th percentile {np.percentile(single, 75):.3f}, 90th percentile {np.percentile(single, 90):.3f}, '
          f'max {single.max():.3f}, n {len(single)}')
    print(f'  Claude A (mean of runs) r {rA:.3f} is at percentile {pct(rA):.1f} of the people; Claude B at {pct(rB):.1f}.')
    run_r = {t: pearson(M[t], H) for t in sorted(M)}
    print('  single runs: ' + ', '.join(f'{t}({runs[t]["condition"]}) {v:.3f} -> {pct(v):.0f}.' for t, v in run_r.items()))
    p7 = pct(rA) > 75
    print(f'  -> P7 {"held" if p7 else "did not hold"} (threshold 75th percentile, guess above the 90th)')
    result['P7'] = {'median': float(np.median(single)), 'p75': float(np.percentile(single, 75)),
                    'p90': float(np.percentile(single, 90)), 'percentile_A': pct(rA), 'percentile_B': pct(rB),
                    'runs': {t: [v, pct(v)] for t, v in run_r.items()}, 'held': bool(p7)}

    cH = pattern_checks(H * 100)   # same 0-100 scale as our maps (share of each person's maximum)
    gH = cluster_checks(H)
    print(f'\nHuman average, pattern checks of P1 {sum(cH.values())}/6: ' +
          ', '.join(k for k, v in cH.items() if not v) + (' (all passed)' if all(cH.values()) else ' did not pass'))
    print('  clusters: ' + ', '.join(f'{k} {"OK" if v["reproduced"] else "NO"}' for k, v in gH.items()))
    print('  dendrogram: ' + ' '.join(dendrogram_order(H)))
    result['humans_checks'] = cH
    result['humans_clusters'] = gH
    result['humans_average'] = (H * 100).round(1).tolist()

    if person:
        J = to_matrix(person)
        rJ = pearson(J, H)
        print(f'\nOne person: r(person, humans) {rJ:.3f}, at percentile {pct(rJ):.1f} of the people')
        print(f'  r(person, Claude A) {pearson(J, A):.3f}, r(person, Claude B) {pearson(J, B):.3f}')
        result['person'] = {'r_humans': rJ, 'percentile': pct(rJ), 'r_A': pearson(J, A), 'r_B': pearson(J, B)}

    result['P7']['max'] = float(single.max())
    json.dump(result, open(args.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    np.save(args.save_average, H)
    print(f'\nwrote {args.out} and {args.save_average}')


if __name__ == '__main__':
    main()
