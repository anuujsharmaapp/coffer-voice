"""Voice conversion with kNN-VC (github.com/bshall/knn-vc, MIT) - 12 Dec 2026, Test 34e.
Chatterbox VC, OpenVoice and Seed-VC all turned some Hindi sounds into others on the way to voice B (the Hindi read-back heard
"likha" as "nikha", "kholo" as "khulo"). kNN-VC does not re-draw the voice from a model's memory: every 20 ms of the take is
swapped for the closest-sounding 20 ms pieces of voice B itself (WavLM features), out of a pool of ~12 minutes of voice B speaking
Hinglish and English (branch pool-b). With Hindi in the pool, Hindi sounds should find Hindi sounds.

usage: python voice/gen_knn.py <knn-vc dir> <pool dir> <clips dir> <file name regex> <out dir> [topk]"""
import glob
import os
import re
import sys
import time

import torch
import torchaudio


def main():
    knn_dir, pool_dir, src, pattern, out = sys.argv[1:6]
    topk = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    sys.path.insert(0, os.path.abspath(knn_dir))
    torch.set_num_threads(os.cpu_count() or 4)
    from hubconf import knn_vc
    model = knn_vc(pretrained=True, prematched=True, device='cpu')
    pool = sorted(glob.glob(os.path.join(pool_dir, '*.flac')))
    t = time.time()
    with torch.inference_mode():
        matching = model.get_matching_set(pool)
    print(f'pool: {len(pool)} files, {matching.shape[0]} frames in {time.time() - t:.0f} s', flush=True)
    os.makedirs(out, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.endswith('.wav') or not re.search(pattern, f):
            continue
        t = time.time()
        with torch.inference_mode():
            q = model.get_features(os.path.join(src, f))
            wav = model.match(q, matching, topk=topk)
        name = f[:-4] + f'_kn-b{topk}.wav'
        torchaudio.save(os.path.join(out, name), wav[None].cpu(), 16000)
        print(f'{name} in {time.time() - t:.1f} s', flush=True)


if __name__ == '__main__':
    main()
