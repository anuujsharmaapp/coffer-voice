"""Test 42 build (13 Dec 2026): sound like one person talking, not 13 lines glued together.

What changed vs build41 (Anuj: "still sounding robotic"):
  * whole breath groups (C1-C7) - the tune already carries across sentences inside each take;
  * NO per-line loudness levelling (that flattened the natural louder/softer of real talk) - chunks are only nudged
    part of the way towards each other so no take jumps out, then the whole read gets one loudness (-14 LUFS);
  * short natural beats between chunks (0.14-0.26 s) instead of the director's long gaps; stalls inside a chunk
    longer than CAP are shortened to CAP;
  * light voice-over finish on the whole track: low cut 70 Hz, a little presence (+2 dB at 3.2 kHz), gentle 2.5:1
    compression, limiter at -1.5 dBFS;
  * pace: if the read is longer than TARGET seconds (Shubh's read was 44.3 s), one smooth speed-up of the whole track
    (rubberband, never more than MAXT).

usage: python3 build42.py <clips dir> <pick42_<voice>.json> <out.wav> [target=43.5] [maxt=1.10] [cap=0.30]
"""
import json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, pyloudnorm as pyln

CLIPS, PICK, OUTF = sys.argv[1:4]
TARGET = float(sys.argv[4]) if len(sys.argv) > 4 else 43.5
MAXT = float(sys.argv[5]) if len(sys.argv) > 5 else 1.10
CAP = float(sys.argv[6]) if len(sys.argv) > 6 else 0.30
SR = 24000
# beats after C1 (hook "रुको!"), C2, C3, C4 (into the warning), C5, C6 (into the sign-off)
GAPS = [0.26, 0.16, 0.18, 0.22, 0.16, 0.22]


def env_db(y, sr, hop_s=0.01):
    hop = int(sr * hop_s); n = len(y) // hop
    return 20 * np.log10(np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9), hop


def trim(y, sr, head=0.03, tail=0.07):
    """cut the silence around the speech; a short blip (< 80 ms) cut off from the speech by >= 50 ms of quiet at either
    edge is the codec's end click, not speech - it goes too"""
    e, hop = env_db(y, sr)
    on = np.where(e > np.percentile(e, 95) - 38)[0]
    if not len(on):
        return y
    runs = np.split(on, np.where(np.diff(on) > 5)[0] + 1)        # gaps over 50 ms split the voiced frames into runs
    n = len(e)
    # a blip under 80 ms anywhere at the edge, or under 130 ms that runs into the very end/start of the file (the codec's
    # end click is cut off by the file edge), is dropped
    while len(runs) > 1 and (len(runs[-1]) < 8 or (len(runs[-1]) < 13 and runs[-1][-1] >= n - 3)):
        runs = runs[:-1]
    while len(runs) > 1 and (len(runs[0]) < 8 or (len(runs[0]) < 13 and runs[0][0] <= 2)):
        runs = runs[1:]
    on = np.concatenate(runs)
    a = max(0, on[0] * hop - int(head * sr)); b = min(len(y), (on[-1] + 1) * hop + int(tail * sr))
    out = y[a:b].copy(); f = int(0.006 * sr)
    out[:f] *= np.linspace(0, 1, f); out[-f:] *= np.linspace(1, 0, f)
    return out


def cap_pauses(y, sr, cap, thr_db=-40.0):
    e, hop = env_db(y, sr)
    n = len(e)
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
        return y, 0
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
    return np.concatenate(out), len(runs)


pick = json.load(open(PICK))
meter = pyln.Meter(SR)
parts, louds, cut = [], [], 0
for cid in sorted(pick):
    y, sr = sf.read(os.path.join(CLIPS, pick[cid]['file']), dtype='float64')
    assert sr == SR, sr
    if y.ndim > 1:
        y = y.mean(1)
    y = trim(y, sr)
    y, k = cap_pauses(y, sr, CAP)
    cut += k
    parts.append(y)
    louds.append(meter.integrated_loudness(y) if len(y) > sr * 0.4 else -30.0)
med = float(np.median(louds))
# nudge each chunk 60 % of the way to the median loudness (never more than 4 dB): no take jumps out, natural rise/fall stays
parts = [p * 10 ** (float(np.clip(0.6 * (med - L), -4, 4)) / 20) for p, L in zip(parts, louds)]
seq = []
for i, p in enumerate(parts):
    seq.append(p)
    if i < len(parts) - 1:
        seq.append(np.zeros(int(GAPS[min(i, len(GAPS) - 1)] * SR)))
y = np.concatenate(seq)
pk = np.max(np.abs(y))
y = y / pk * 0.5 if pk > 0 else y
raw_s = len(y) / SR
tempo = min(MAXT, raw_s / TARGET) if raw_s > TARGET else 1.0

work = tempfile.mkdtemp(prefix='b42_')
a = os.path.join(work, 'joined.wav'); b = os.path.join(work, 'fx.wav')
sf.write(a, y.astype('float32'), SR, subtype='FLOAT')
chain = ['highpass=f=70', 'equalizer=f=3200:t=q:w=1.0:g=2',
         'acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=1']
if tempo > 1.005:
    chain.append(f'rubberband=tempo={tempo:.4f}:transients=mixed:detector=compound:window=standard:formant=preserved:pitchq=quality')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', ','.join(chain), '-ar', str(SR), '-c:a', 'pcm_f32le', b], check=True)
z, _ = sf.read(b, dtype='float64')
z = pyln.normalize.loudness(z, meter.integrated_loudness(z), -14.0)
c = os.path.join(work, 'loud.wav')
sf.write(c, z.astype('float32'), SR, subtype='FLOAT')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', c, '-af', 'alimiter=limit=0.84:attack=3:release=60:level=disabled',
                '-ar', str(SR), '-c:a', 'pcm_s16le', OUTF], check=True)
info = sf.info(OUTF)
print(json.dumps({'out': OUTF, 'secs': round(info.duration, 1), 'raw_secs': round(raw_s, 1), 'tempo': round(tempo, 3),
                  'stalls_shortened': cut, 'chunk_loudness': [round(L, 1) for L in louds]}))
