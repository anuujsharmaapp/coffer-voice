"""build_final.py <out.wav> <13 clip files> - Test 38 finalist voice: trim, -16 LUFS per part, humanize --natural, F7 gaps x0.9."""
import os, subprocess, sys
import numpy as np, soundfile as sf, pyloudnorm as pyln
T = '/home/claude/content-generator/reel-kit/v8/tools'
GAPS = '0.32,0.40,0.30,0.36,0.40,0.27,0.40,0.30,0.40,0.27,0.40,0.36'
out, srcs = sys.argv[1], sys.argv[2:]
assert len(srcs) == 13
wd = '/tmp/t38f-' + os.path.basename(out).split('.')[0]; os.makedirs(wd, exist_ok=True)
parts = []
for i, src in enumerate(srcs, 1):
    tr = f'{wd}/{i:02d}_t.wav'
    subprocess.run([sys.executable, f'{T}/trimtail.py', '/home/claude/t38/lines/' + src, tr], check=True)
    y, sr = sf.read(tr, dtype='float64')
    m = pyln.Meter(sr)
    y = pyln.normalize.loudness(y, m.integrated_loudness(y), -16.0)
    pk = np.max(np.abs(y))
    if pk > 0.89:
        y *= 0.89 / pk
    n = f'{wd}/{i:02d}_n.wav'; sf.write(n, y.astype('float32'), sr); parts.append(n)
subprocess.run([sys.executable, f'{T}/humanize.py', '--natural', f'--gaps={GAPS}', out] + parts, check=True, capture_output=True)
print(out, round(sf.info(out).duration, 1))
