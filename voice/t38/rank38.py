"""Rank the Test 38 configs per voice: slips first (fewer is better), then liveliness (movement), then closeness to the target
length (~10% faster than Test 37). Picks S01 vs S01b and S04 vs S04b per config by read-back score."""
import json, re, collections
S = json.load(open('scores38.json'))
live = {}
for line in open('lively.txt'):
    m = re.match(r'(\S+)\s+dur\s+([\d.]+)s\s+range\s+([\d.]+) st\s+move\s+([\d.]+)', line)
    if m:
        live[m.group(1)] = (float(m.group(2)), float(m.group(3)), float(m.group(4)))
TARGET = {'ratan': 41.5, 'shubh': 40.7, 'mohit': 45.7}
cfgs = collections.defaultdict(dict)
for f, (sc, slips, heard) in S.items():
    m = re.match(r'sarvam_v4flash-(.+)_(S\d\d b?)\.wav'.replace(' ', ''), f)
    cfgs[m.group(1)][m.group(2)] = (sc, slips, heard)
rows = []
for cfg, L in cfgs.items():
    swap, total, slips = {}, 0.0, []
    for i in range(1, 14):
        sid = f'S{i:02d}'
        cands = [(L[sid][0], sid)] if sid in L else []
        if sid + 'b' in L:
            cands.append((L[sid + 'b'][0] + (0.001 if sid == 'S04' else -0.001), sid + 'b'))
        best = max(cands)[1]
        if best != sid:
            swap[sid] = best
        total += L[best][0]
        slips += [f'{sid}:{s}' for s in L[best][1]]
    spk = cfg.split('_')[0]
    dur, rng, mv = live.get(cfg, (0, 0, 0))
    rows.append((spk, len(slips), -mv, abs(dur - TARGET[spk]), cfg, round(total / 13, 3), slips, swap, dur, rng, mv))
json.dump([r[4:] for r in rows], open('rank38.json', 'w'), ensure_ascii=False, indent=0)
for spk in ('ratan', 'mohit', 'shubh'):
    print(f'===== {spk}')
    for r in sorted(x for x in rows if x[0] == spk)[:8]:
        print(f'  slips {r[1]}  move {r[10]:.2f} range {r[9]:.1f} dur {r[8]:.1f}s  {r[4]:38s} {r[6]}  swap={r[7]}')
