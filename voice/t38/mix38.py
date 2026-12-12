"""Best line per slot for one persona + pace, across temperatures (0.6 / 0.9) and spellings (S01/S01b, S04/S04b). Fewest slips wins;
'pay' (Whisper writes the Hindi 'pe' as 'par') and december->डिसंबर are not counted as slips. Tie: temperature 0.6."""
import json, re, sys
S = json.load(open('scores38.json'))
IGN = re.compile(r'^(pay|december->डिसंबर)$')
def real(sl):
    return [s for s in sl if not IGN.match(s)]
out = {}
for key in sys.argv[1:]:
    persona, pace = key.rsplit('-', 1)
    picks, left = {}, []
    for i in range(1, 14):
        sid = f'S{i:02d}'
        c = []
        for t in ('t60', 't90'):
            for v in (sid, sid + 'b'):
                f = f'sarvam_v4flash-{persona}-{pace}-{t}_{v}.wav'
                if f in S:
                    c.append((len(real(S[f][1])), 0 if t == 't60' else 1, 0 if v == sid else 1, f, real(S[f][1])))
        best = min(c)
        picks[sid] = best[3]
        left += [f'{sid}:{s}' for s in best[4]]
    out[key] = picks
    print(f'{key:34s} slips left {len(left)} {left}')
json.dump(out, open('mix38.json', 'w'), indent=0)
