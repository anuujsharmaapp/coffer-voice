"""Test 38 finalists: for each persona+pace, the cleanest take of every line (mix38.json picks), with the retakes (run 48992558331,
read back separately) tried on any line that still had a slip. Writes final38.json {key: [13 files]} and prints what is left."""
import json, re, sys
sys.argv = ['x']
exec(open('/home/claude/t38/score38.py').read().split("if __name__ == '__main__':")[0])
IGN = re.compile(r'^(pay|december->डिसंबर)$')
real = lambda sl: [s for s in sl if not IGN.match(s)]
S = json.load(open('/home/claude/t38/scores38.json'))
MIX = json.load(open('/home/claude/t38/mix38.json'))
RT = {l['id']: l['text'] for l in json.load(open('/home/claude/coffer-voice/voice/sarvam_retake_t38.json'))['lines']}
RB = {}
for f in ('rb_r1.json', 'rb_r2.json'):
    try:
        RB.update(json.load(open('/home/claude/t38/' + f)))
    except FileNotFoundError:
        pass
final = {}
for key, picks in MIX.items():
    persona, pace = key.rsplit('-', 1)
    files, left = [], []
    for i in range(1, 14):
        sid = f'S{i:02d}'
        f0 = picks[sid]
        sl0 = real(S[f0][1])
        best = (len(sl0), 0, f0, sl0)
        if sl0:
            for rid, text in RT.items():
                if rid.split('-')[0].rstrip('bcL') != sid:
                    continue
                f = f'sarvam_v4flash-{persona}-{pace}-t60_{rid}.wav'
                if f in RB:
                    sc, sl, _ = score(text, RB[f]) + (None,)
                    sl = real(sl)
                    best = min(best, (len(sl), 1, f, sl))
        files.append(best[2])
        left += [f'{sid}:{s}' for s in best[3]]
    final[key] = files
    print(f'{key:32s} slips left {len(left)} {left}')
json.dump(final, open('/home/claude/t38/final38.json', 'w'), indent=0)
