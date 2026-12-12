"""Liveliness of a voice take: pitch range (semitones, 5th-95th pct of voiced F0) and movement (mean |change| in
semitones between voiced 10 ms frames, x10 = per 100 ms), plus voiced share and pauses > 0.25 s. Same measure for every take."""
import sys, numpy as np, parselmouth
for p in sys.argv[1:]:
    s = parselmouth.Sound(p)
    pi = s.to_pitch_ac(time_step=0.01, pitch_floor=70, pitch_ceiling=400)
    f = pi.selected_array['frequency']
    v = f > 0
    st = 12 * np.log2(f[v] / 100.0)
    rng = np.percentile(st, 95) - np.percentile(st, 5)
    d = np.abs(np.diff(12 * np.log2(np.where(v, f, np.nan) / 100.0)))
    mv = np.nanmean(d) * 10
    # pauses: runs of unvoiced+quiet frames
    it = s.to_intensity(time_step=0.01)
    db = np.array([it.get_value(t) or 0 for t in pi.xs()])
    quiet = db < (np.nanmax(db) - 35)
    runs, n = [], 0
    for q in quiet:
        if q: n += 1
        else:
            if n: runs.append(n); n = 0
    pauses = [r / 100 for r in runs if r >= 25]
    print(f'{p.split("/")[-1]:52s} dur {s.duration:5.1f}s  range {rng:4.1f} st  move {mv:5.2f}  median {np.median(st):4.1f} st  pauses>0.25s {len(pauses):2d} (avg {np.mean(pauses) if pauses else 0:.2f}s)')
