"""Test 41 build with pace (13 Dec 2026): Anuj's standing ask - "keep the pace and excitement", "Shubh faster is best".
Same picks as pick41.py; pauses inside a line longer than CAP are brought down to CAP (the director's "..." beats stay, just
shorter), the director's gaps are scaled, and the whole read gets one light speed-up (atempo, <= 1.06x).

usage: python3 build41.py <clips dir> <pick41_<voice-style>.json> <out.wav> [cap=0.26] [gap_scale=0.85] [tempo=1.05]
"""
import json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, pyloudnorm as pyln

CLIPS, PICK, OUTF = sys.argv[1:4]
CAP = float(sys.argv[4]) if len(sys.argv) > 4 else 0.26
GSCALE = float(sys.argv[5]) if len(sys.argv) > 5 else 0.85
FTEMPO = float(sys.argv[6]) if len(sys.argv) > 6 else 1.05
TOOLS = '/home/claude/content-generator/reel-kit/v8/tools'
GAPS = [0.30, 0.34, 0.28, 0.36, 0.32, 0.20, 0.42, 0.26, 0.40, 0.24, 0.42, 0.34]   # the director's beats (pick41.py)
TEMPO = {'L03': 1.05, 'L06': 1.05}


def cap_pauses(y, sr, cap, thr_db=-40.0):
    """every silence inside the line longer than `cap` s becomes `cap` s (half kept each side, 10 ms fades)"""
    hop = int(sr * 0.01); n = len(y) // hop
    if n < 3:
        return y
    e = 20 * np.log10(np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    sil = e < (np.percentile(e, 95) + thr_db)
    runs, i = [], 0
    while i < n:
        if sil[i]:
            j = i
            while j < n and sil[j]:
                j += 1
            if i > 0 and j < n and (j - i) * 0.01 > cap:
                runs.append((i, j))
            i = j
        else:
            i += 1
    if not runs:
        return y
    out, last, keep, fade = [], 0, int(cap * sr / 2), int(0.01 * sr)
    for a, b in runs:
        a, b = a * hop, b * hop
        seg = y[last:a + keep].copy()
        if len(seg) > fade:
            seg[-fade:] *= np.linspace(1, 0, fade)
        out.append(seg)
        last = b - keep
    out.append(y[last:].copy())
    for k in range(1, len(out)):
        if len(out[k]) > fade:
            out[k][:fade] *= np.linspace(0, 1, fade)
    return np.concatenate(out)


pick = json.load(open(PICK))
work = tempfile.mkdtemp(prefix='b41_')
parts = []
for i, lid in enumerate(sorted(pick), 1):
    src = os.path.join(CLIPS, pick[lid]['file'])
    tr = os.path.join(work, f'{i:02d}_t.wav')
    subprocess.run([sys.executable, f'{TOOLS}/trimtail.py', src, tr], check=True, capture_output=True)
    y, sr = sf.read(tr, dtype='float64')
    if y.ndim > 1:
        y = y.mean(1)
    y = cap_pauses(y, sr, CAP)
    sf.write(tr, y.astype('float32'), sr)
    sp = tr
    if TEMPO.get(lid, 1.0) > 1.005:
        sp = os.path.join(work, f'{i:02d}_s.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tr, '-filter:a', f'atempo={TEMPO[lid]}', sp], check=True)
    y, sr = sf.read(sp, dtype='float64')
    if y.ndim > 1:
        y = y.mean(1)
    pk = np.max(np.abs(y))
    if pk > 0:
        y = y / pk * 0.5                     # headroom first, so loudness matching never pushes a loud take over 1.0
    y = pyln.normalize.loudness(y, pyln.Meter(sr).integrated_loudness(y), -16.0)
    pk = np.max(np.abs(y))
    if pk > 0.89:
        y *= 0.89 / pk
    n = os.path.join(work, f'{i:02d}_n.wav'); sf.write(n, y.astype('float32'), sr); parts.append(n)
gaps = ','.join(f'{g * GSCALE:.2f}' for g in GAPS)
joined = os.path.join(work, 'joined.wav')
subprocess.run([sys.executable, f'{TOOLS}/humanize.py', '--natural', f'--gaps={gaps}', joined] + parts, check=True,
               capture_output=True)
if FTEMPO > 1.005:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', joined, '-filter:a', f'atempo={FTEMPO}', OUTF], check=True)
else:
    subprocess.run(['cp', joined, OUTF], check=True)
print(f'{OUTF}: {sf.info(OUTF).duration:.1f} s (cap {CAP}s, gaps x{GSCALE}, tempo x{FTEMPO})')
