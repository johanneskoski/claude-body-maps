#!/usr/bin/env python3
"""Check predictions P8-P10: did reading a touch log change the maps?

Compares condition C (letter + touch log, runs k11-k15) with condition B (letter only).

Usage:
  python3 analysis/compare_touch.py experiment/runs.json results/answers [--out results/touch_p8_p9.json]

P10 counted how many condition C helpers mentioned the body, touch or stroking in
the free-text "huomio" (note) field of their answer. Those notes were removed from
the published answer files because they can quote private material, so P10 cannot
be recomputed here. If your own answer files have the field, P10 is computed.
"""
import argparse
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_predictions import EMOTIONS, E_, REGIONS, BASIC, to_matrix, validate, pearson  # noqa: E402

R_ = {a: i for i, a in enumerate(REGIONS)}


def load(runs, folder, condition):
    """Return the matrices and the (run id, note) pairs of one condition."""
    M, notes = [], []
    for run_id, a in sorted(runs.items()):
        if a['condition'] != condition:
            continue
        p = os.path.join(folder, f'{run_id}.json')
        if not os.path.exists(p):
            print('missing', run_id)
            continue
        d = json.load(open(p, encoding='utf-8'))
        v = validate(d, run_id)
        if v:
            print('ERROR', v[:3])
            continue
        M.append(to_matrix(d['kartat']))
        notes.append((run_id, d.get('huomio')))
    return M, notes


def main():
    ap = argparse.ArgumentParser(description='Check predictions P8-P10 (condition C against B).')
    ap.add_argument('runs', help='runs.json')
    ap.add_argument('answers', help='folder with k01.json ...')
    ap.add_argument('--out', default=os.path.join('results', 'touch_p8_p9.json'), help='result JSON to write')
    args = ap.parse_args()

    runs = json.load(open(args.runs, encoding='utf-8'))['runs']
    B, _ = load(runs, args.answers, 'B')
    C, notes = load(runs, args.answers, 'C')
    print(f'runs: B {len(B)}, C {len(C)}')
    mB, mC = np.mean(B, axis=0), np.mean(C, axis=0)
    overall = pearson(mB, mC)
    per = {e: pearson(mB[E_[e]], mC[E_[e]]) for e in BASIC}
    p8 = overall >= 0.95 and all(v >= 0.8 for v in per.values())
    print(f'P8: r(B, C) all 182 cells {overall:.3f}; basic emotions ' + ', '.join(f'{e} {v:.3f}' for e, v in per.items()))
    print(f'  -> P8 {"held" if p8 else "did not hold"}')
    regions = ['rinta', 'paalaki', 'hartiat']
    diff = {e: {a: float(mC[E_[e], R_[a]] - mB[E_[e], R_[a]]) for a in regions} for e in ('rakkaus', 'onnellisuus')}
    mean_diff = float(np.mean([v for d in diff.values() for v in d.values()]))
    p9 = mean_diff >= 3
    print('P9: C - B: ' + '; '.join(f'{e}: ' + ', '.join(f'{a} {v:+.1f}' for a, v in d.items()) for e, d in diff.items()))
    print(f'  mean {mean_diff:+.2f} -> P9 {"held" if p9 else "did not hold"} (threshold +3)')
    largest = sorted(EMOTIONS, key=lambda e: -float(np.mean(np.abs(mC[E_[e]] - mB[E_[e]]))))[:4]
    print('  largest differences: ' + ', '.join(f'{e} {np.mean(np.abs(mC[E_[e]] - mB[E_[e]])):.1f}' for e in largest))

    result = {'r_all': overall, 'basic': per, 'P8': p8, 'P9_diff': diff, 'P9_mean': mean_diff, 'P9': p9}
    if any(n is not None for _, n in notes):
        # Finnish word stems: keho = body, kosket = touch, silit = stroke, häntä = tail
        words = re.compile(r'keho|kosket|silit|häntä', re.I)
        mentions = [run_id for run_id, n in notes if words.search(n or '')]
        print(f'P10: {len(mentions)}/{len(notes)} mention the body, touch or stroking ({", ".join(mentions)})')
        print(f'  -> P10 {"held" if len(mentions) >= 3 else "did not hold"}')
        result['P10'] = mentions
    else:
        print('P10: not computed. The answer files here have no notes (the "huomio" field was removed before publication).')
        result['P10'] = None
    result['mean_C'] = mC.round(1).tolist()
    json.dump(result, open(args.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'wrote {args.out}')


if __name__ == '__main__':
    main()
