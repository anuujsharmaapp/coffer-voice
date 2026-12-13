"""Test 43 finish (13 Dec 2026): a Gemini whole read is already one person talking - only polish it.
  * cut the silence at both ends and the codec's edge click (build42.trim);
  * shorten only stalls longer than CAP inside the read (build42.cap_pauses) - Gemini's own phrasing stays;
  * optional one smooth speed-up of the whole read to TARGET seconds (rubberband, at most MAXT; 0 = keep its own pace);
  * the build42 voice-over finish: low cut 70 Hz, +2 dB at 3.2 kHz, gentle 2.5:1 compression, -14 LUFS, limiter -1.5 dBFS.
usage: python3 finish43.py <in.wav> <out.wav> [target_s=0] [maxt=1.08] [cap=0.45]
"""
import json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, pyloudnorm as pyln

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 't42'))
src = open(os.path.join(os.path.dirname(__file__), '..', 't42', 'build42.py')).read()
ns = {}
exec(src.split("pick = json.load")[0].replace("CLIPS, PICK, OUTF = sys.argv[1:4]", "CLIPS=PICK=OUTF=''"), ns)
trim, cap_pauses = ns['trim'], ns['cap_pauses']

INF, OUTF = sys.argv[1:3]
TARGET = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
MAXT = float(sys.argv[4]) if len(sys.argv) > 4 else 1.08
CAP = float(sys.argv[5]) if len(sys.argv) > 5 else 0.45

y, sr = sf.read(INF, dtype='float64')
if y.ndim > 1:
    y = y.mean(1)
y = trim(y, sr)
y, cut = cap_pauses(y, sr, CAP)
raw = len(y) / sr
tempo = min(MAXT, raw / TARGET) if TARGET and raw > TARGET else 1.0
work = tempfile.mkdtemp(prefix='f43_')
a, b, c = (os.path.join(work, n) for n in ('in.wav', 'fx.wav', 'loud.wav'))
sf.write(a, (y / max(1e-9, np.abs(y).max()) * 0.5).astype('float32'), sr, subtype='FLOAT')
chain = ['highpass=f=70', 'equalizer=f=3200:t=q:w=1.0:g=2', 'acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=1']
if tempo > 1.005:
    chain.append(f'rubberband=tempo={tempo:.4f}:transients=mixed:detector=compound:window=standard:formant=preserved:pitchq=quality')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', ','.join(chain), '-ar', str(sr), '-c:a', 'pcm_f32le', b], check=True)
z, _ = sf.read(b, dtype='float64')
meter = pyln.Meter(sr)
z = pyln.normalize.loudness(z, meter.integrated_loudness(z), -14.0)
sf.write(c, z.astype('float32'), sr, subtype='FLOAT')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', c, '-af', 'alimiter=limit=0.84:attack=3:release=60:level=disabled',
                '-ar', str(sr), '-c:a', 'pcm_s16le', OUTF], check=True)
print(json.dumps({'out': OUTF, 'secs': round(sf.info(OUTF).duration, 1), 'raw_secs': round(raw, 1), 'tempo': round(tempo, 3),
                  'stalls_shortened': cut}))
