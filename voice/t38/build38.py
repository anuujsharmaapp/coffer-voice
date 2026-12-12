"""Test 38: join one config's 13 Lenovo lines into a reel voice. usage: build38.py <config e.g. ratan_hi_sports-p120-t60> <out.wav>
[S01=S01b,S04=S04b] - trim each clip to its words, -16 LUFS per part (peak <= 0.89), humanize --natural with the F7 gaps x0.9
(Anuj 8:45 PM: "Just a little speed up is needed")."""
import os, subprocess, sys
import numpy as np, soundfile as sf, pyloudnorm as pyln
T = '/home/claude/content-generator/reel-kit/v8/tools'
GAPS = '0.32,0.40,0.30,0.36,0.40,0.27,0.40,0.30,0.40,0.27,0.40,0.36'
cfg, out = sys.argv[1], sys.argv[2]
SWAP = dict(x.split('=') for x in sys.argv[3].split(',')) if len(sys.argv) > 3 and sys.argv[3] else {}
wd = f'/tmp/t38-{cfg}'; os.makedirs(wd, exist_ok=True); os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
parts = []
for i in range(1, 14):
    sid = f'S{i:02d}'
    src = f'/home/claude/t38/lines/sarvam_v4flash-{cfg}_{SWAP.get(sid, sid)}.wav'
    tr = f'{wd}/{sid}_t.wav'
    subprocess.run([sys.executable, f'{T}/trimtail.py', src, tr], check=True)
    y, sr = sf.read(tr, dtype='float64')
    m = pyln.Meter(sr)
    y = pyln.normalize.loudness(y, m.integrated_loudness(y), -16.0)
    pk = np.max(np.abs(y))
    if pk > 0.89:
        y *= 0.89 / pk
    n = f'{wd}/{sid}_n.wav'; sf.write(n, y.astype('float32'), sr); parts.append(n)
subprocess.run([sys.executable, f'{T}/humanize.py', '--natural', f'--gaps={GAPS}', out] + parts, check=True, capture_output=True)
print(out, round(sf.info(out).duration, 1))
