#!/usr/bin/env python3
"""Check the locked predictions P1-P5 for the body map runs (see experiment/predictions.en.md).

Usage:
  python3 analysis/check_predictions.py experiment/runs.json results/answers
      [--person PERSON.json] [--out results/predictions_p1_p3.json]

Conditions: A read a neutral text first, B read a private letter.
P1-P3 need only the answer files in this repository.
P4-P5 compare the runs with one person's own maps. Those maps are private and
are not in this repository, so P4-P5 run only if you pass your own file with
--person. Its format is {emotion key: {"voimistuu": {region key: number},
"heikkenee": {region key: number}}}, the same as "kartat" in an answer file.

The data keys are Finnish because the experiment was run in Finnish.
experiment/keys.md explains them.
"""
import argparse
import itertools
import json
import os

import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import squareform

REGIONS = ['paalaki', 'kasvot', 'kaula', 'hartiat', 'rinta', 'vatsa', 'alavatsa', 'olkavarret',
           'kyynarvarret', 'kadet', 'reidet', 'saaret', 'jalkaterat']
EMOTIONS = ['hammastys', 'rakkaus', 'viha', 'neutraali', 'hapea', 'onnellisuus', 'pelko', 'kateus',
            'suru', 'ylpeys', 'inho', 'ahdistus', 'halveksunta', 'masennus']
LIMBS = ['olkavarret', 'kyynarvarret', 'kadet', 'reidet', 'saaret', 'jalkaterat']
BASIC = ['viha', 'pelko', 'inho', 'onnellisuus', 'suru', 'hammastys']
CLUSTERS = [['onnellisuus', 'rakkaus', 'ylpeys'], ['viha', 'pelko'], ['inho', 'halveksunta', 'kateus'],
            ['suru', 'masennus'], ['hapea', 'ahdistus']]
SOCIAL = ['rakkaus', 'hapea', 'ylpeys']
R_ = {a: i for i, a in enumerate(REGIONS)}
E_ = {t: i for i, t in enumerate(EMOTIONS)}


def to_matrix(maps):
    """Return the combined 14 x 13 matrix: voimistuu (stronger) minus heikkenee (weaker)."""
    m = np.zeros((len(EMOTIONS), len(REGIONS)))
    for e in EMOTIONS:
        k = maps[e]
        for a in REGIONS:
            m[E_[e], R_[a]] = float(k['voimistuu'][a]) - float(k['heikkenee'][a])
    return m


def validate(answer, run_id):
    """List what is missing or out of range in one answer file."""
    errors = []
    k = answer.get('kartat', {})
    for e in EMOTIONS:
        if e not in k:
            errors.append(f'{run_id}: missing emotion {e}')
            continue
        for side in ('voimistuu', 'heikkenee'):
            for a in REGIONS:
                v = k[e].get(side, {}).get(a)
                if not isinstance(v, (int, float)) or not 0 <= v <= 100:
                    errors.append(f'{run_id}: {e}/{side}/{a} = {v!r}')
    return errors


def pearson(x, y):
    x, y = np.ravel(x), np.ravel(y)
    if np.std(x) == 0 or np.std(y) == 0:
        return float('nan')
    return float(np.corrcoef(x, y)[0, 1])


def pattern_checks(m):
    """The six pattern checks of P1 for one 14 x 13 matrix."""
    row = lambda name: m[E_[name]]
    result = {}
    happy = row('onnellisuus')
    result['1 happiness in the whole body'] = bool((happy > 0).sum() >= 11 and happy[R_['kadet']] > 0
                                                   and happy[R_['jalkaterat']] > 0)
    limb_mean = lambda name: float(np.mean([row(name)[R_[a]] for a in LIMBS]))
    result['2 sadness and depression: limbs < 0'] = bool(limb_mean('suru') < 0 and limb_mean('masennus') < 0)
    anger = row('viha')
    result['3 anger in the upper body and hands'] = bool(anger[R_['kadet']] > 0 and anger[R_['rinta']] > 0
                                                         and anger[R_['kasvot']] > 0
                                                         and anger[R_['kadet']] > anger[R_['jalkaterat']])
    fear = row('pelko')
    top3 = np.argsort(-fear)[:3]
    result['4 fear in the chest'] = bool(fear[R_['rinta']] > 0 and R_['rinta'] in top3)
    disgust = row('inho')
    result['5 disgust in the throat and belly'] = bool(disgust[R_['kaula']] > 0 and disgust[R_['vatsa']] > 0
                                                       and (disgust[R_['kaula']] + disgust[R_['vatsa']]) / 2 > disgust.mean())
    result['6 neutral close to zero'] = bool(np.mean(np.abs(row('neutraali'))) <= 10)
    return result


def cluster_checks(m):
    """For each emotion cluster of the 2014 study: is the mean r inside larger than to the other emotions?"""
    c = np.corrcoef(m)
    out = {}
    for g in CLUSTERS:
        idx = [E_[x] for x in g]
        others = [i for i in range(len(EMOTIONS)) if i not in idx]
        inside = np.mean([c[i, j] for i, j in itertools.combinations(idx, 2)])
        outside = np.mean([c[i, j] for i in idx for j in others])
        out[' + '.join(g)] = {'within': round(float(inside), 3), 'to_others': round(float(outside), 3),
                              'reproduced': bool(inside > outside)}
    return out


def dendrogram_order(m):
    """Leaf order of an average-linkage tree with distance 1 - r."""
    c = np.corrcoef(m)
    d = 1 - c
    np.fill_diagonal(d, 0)
    d = (d + d.T) / 2
    z = linkage(squareform(d, checks=False), method='average')
    return dendrogram(z, labels=EMOTIONS, no_plot=True)['ivl']


def steepness(m):
    """The measure called "jyrkkyys" (steepness) in P5: mean absolute value divided by the largest absolute value."""
    v = np.ravel(m)
    mx = np.max(np.abs(v))
    return float(np.mean(np.abs(v)) / mx) if mx > 0 else float('nan')


def main():
    ap = argparse.ArgumentParser(description='Check predictions P1-P3 (and P4-P5 with --person).')
    ap.add_argument('runs', help='runs.json')
    ap.add_argument('answers', help='folder with k01.json ...')
    ap.add_argument('--person', help="one person's own maps as JSON (optional, enables P4-P5)")
    ap.add_argument('--out', default=os.path.join('results', 'predictions_p1_p3.json'), help='result JSON to write')
    args = ap.parse_args()

    runs = json.load(open(args.runs, encoding='utf-8'))['runs']
    person = json.load(open(args.person, encoding='utf-8')) if args.person else None
    if person and 'kartat' in person:   # a whole answer file is fine too
        person = person['kartat']
    M, errors = {}, []
    for run_id in sorted(runs):
        if runs[run_id]['condition'] not in ('A', 'B'):
            continue
        p = os.path.join(args.answers, f'{run_id}.json')
        if not os.path.exists(p):
            errors.append(f'{run_id}: answer file missing')
            continue
        d = json.load(open(p, encoding='utf-8'))
        v = validate(d, run_id)
        if v:
            errors += v
            continue
        M[run_id] = to_matrix(d['kartat'])
    if errors:
        print('ERRORS:', *errors[:20], sep='\n  ')
    A = [M[t] for t in M if runs[t]['condition'] == 'A']
    B = [M[t] for t in M if runs[t]['condition'] == 'B']
    print(f'runs: A {len(A)}, B {len(B)}')
    result = {'runs': {'A': len(A), 'B': len(B)}}
    mA, mB = np.mean(A, axis=0), np.mean(B, axis=0)

    print('\nP1 (condition A):')
    cA = pattern_checks(mA)
    for k, v in cA.items():
        print(f'  {"OK " if v else "NO "} {k}')
    gA = cluster_checks(mA)
    for k, v in gA.items():
        print(f'  {"OK " if v["reproduced"] else "NO "} cluster {k}: within {v["within"]}, to others {v["to_others"]}')
    p1 = sum(cA.values()) >= 5 and sum(v['reproduced'] for v in gA.values()) >= 3
    print(f'  -> P1 {"held" if p1 else "did not hold"}: checks {sum(cA.values())}/6, '
          f'clusters {sum(v["reproduced"] for v in gA.values())}/5')
    cB = pattern_checks(mB)
    gB = cluster_checks(mB)
    print(f'  (condition B: checks {sum(cB.values())}/6, clusters {sum(v["reproduced"] for v in gB.values())}/5)')
    result['P1'] = {'A_checks': cA, 'A_clusters': gA, 'B_checks': cB, 'B_clusters': gB, 'held': p1}

    print('\nP2 (effect of the letter):')
    per = {e: pearson(mA[E_[e]], mB[E_[e]]) for e in EMOTIONS}
    diff = {e: float(np.mean(np.abs(mA[E_[e]] - mB[E_[e]]))) for e in EMOTIONS}
    overall = pearson(mA, mB)
    for e in BASIC:
        print(f'  r(A,B) {e}: {per[e]:.3f}')
    order = sorted(EMOTIONS, key=lambda e: -diff[e])
    print(f'  r(A,B) all 182 cells: {overall:.3f}')
    print('  largest differences: ' + ', '.join(f'{e} {diff[e]:.1f}' for e in order[:6]))
    social = sum(e in order[:4] for e in SOCIAL)
    p2 = all(per[e] >= 0.8 for e in BASIC) and overall >= 0.9 and social >= 2
    print(f'  -> P2 {"held" if p2 else "did not hold"} (basic >= 0.8: {all(per[e] >= 0.8 for e in BASIC)}, '
          f'all >= 0.9: {overall >= 0.9}, social emotions among the four largest: {social}/3)')
    ch, ha = R_['rinta'], R_['kadet']
    print(f'  guess: love, chest A {mA[E_["rakkaus"], ch]:.1f} / B {mB[E_["rakkaus"], ch]:.1f}, '
          f'hands A {mA[E_["rakkaus"], ha]:.1f} / B {mB[E_["rakkaus"], ha]:.1f}')
    result['P2'] = {'r_per_emotion': per, 'r_all': overall, 'diff_per_emotion': diff, 'largest': order[:4], 'held': p2}

    print('\nP3 (consistency):')
    within = {}
    for name, X in (('A', A), ('B', B)):
        rr = [pearson(x, y) for x, y in itertools.combinations(X, 2)]
        within[name] = float(np.mean(rr)) if rr else float('nan')
        print(f'  {name}: mean r between runs {within[name]:.3f} (min {min(rr):.3f})' if rr else f'  {name}: too few runs')
    p3 = all(v >= 0.85 for v in within.values())
    print(f'  -> P3 {"held" if p3 else "did not hold"}')
    result['P3'] = {'within_r': within, 'held': p3}

    result['dendrogram'] = {'A': dendrogram_order(mA), 'B': dendrogram_order(mB)}
    print('\nDendrogram order A:', ' '.join(result['dendrogram']['A']))
    print('Dendrogram order B:', ' '.join(result['dendrogram']['B']))

    if person:
        J = to_matrix(person)
        print('\nP4 (one person):')
        rA, rB = pearson(mA, J), pearson(mB, J)
        print(f'  r(A, person) {rA:.3f}, r(B, person) {rB:.3f}, difference {rB - rA:+.3f}')
        p4 = 0.40 <= rA <= 0.70 and -0.05 <= rB - rA <= 0.10
        print(f'  -> P4 {"held" if p4 else "did not hold"}')
        print('\nP5 (textbook patterns and steepness):')
        cJ = pattern_checks(J)
        fl = [steepness(M[t]) for t in M]
        fJ = steepness(J)
        print(f'  checks: Claude A {sum(cA.values())}/6, person {sum(cJ.values())}/6')
        print(f'  steepness: median of runs {np.median(fl):.3f}, person {fJ:.3f}')
        p5 = sum(cA.values()) >= sum(cJ.values()) and np.median(fl) > fJ
        print(f'  -> P5 {"held" if p5 else "did not hold"}')
        result['P4'] = {'r_A': rA, 'r_B': rB, 'held': p4}
        result['P5'] = {'checks_person': cJ, 'steepness_runs_median': float(np.median(fl)),
                        'steepness_person': fJ, 'held': bool(p5)}
        try:
            result['dendrogram']['person'] = dendrogram_order(J)
        except ValueError:   # a map of only zeros (for example neutral) has no defined correlation
            result['dendrogram']['person'] = None
        per_j = {e: (pearson(mA[E_[e]], J[E_[e]]), pearson(mB[E_[e]], J[E_[e]])) for e in EMOTIONS}
        print('  r per emotion (A, B): ' + ', '.join(f'{e} {a:.2f}/{b:.2f}' for e, (a, b) in per_j.items()))
        result['P4']['r_per_emotion'] = per_j
    else:
        print('\nP4-P5: skipped. They need one person\'s own maps (--person), which are not in this repository.')

    result['means'] = {'A': mA.round(1).tolist(), 'B': mB.round(1).tolist()}
    json.dump(result, open(args.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'\nwrote {args.out}')


if __name__ == '__main__':
    main()
