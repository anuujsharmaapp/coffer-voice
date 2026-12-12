"""Voice conversion with Seed-VC (github.com/Plachtaa/seed-vc, GPL-3.0 code - we only run it, the audio is ours) - 12 Dec 2026, Test 34d.
Why: Veena (Maya Research, Apache-2.0) says Hinglish the way Indian speakers do - English words English, Hindi words Hindi - but its
voices are high (197-246 Hz) and Anuj turned them down on 9 Dec. Voice B is the voice he called perfect. Chatterbox VC re-speaks a take
from its own speech tokens and Hindi sounds got lost on the way; Seed-VC reads the take with the Whisper encoder (which knows Hindi)
and draws it again in the target voice, so the words and the way they are said should survive.

usage: python voice/gen_vc_seed.py <seed-vc dir> <clips dir> <file name regex> <target ref wav> <out dir> [diffusion steps]"""
import argparse
import os
import re
import sys
import time


def main():
    seed, src = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    pattern = sys.argv[3]
    ref, out = os.path.abspath(sys.argv[4]), os.path.abspath(sys.argv[5])
    steps = int(sys.argv[6]) if len(sys.argv) > 6 else 30
    os.chdir(seed)
    sys.path.insert(0, seed)
    sys.argv = sys.argv[:1]
    import torch
    torch.set_num_threads(os.cpu_count() or 4)
    import inference as sv
    cache = {}
    load = sv.load_models

    def load_once(args):
        if 'models' not in cache:
            cache['models'] = load(args)
        return cache['models']

    sv.load_models = load_once
    os.makedirs(out, exist_ok=True)
    tag = os.path.splitext(os.path.basename(ref))[0]
    for f in sorted(os.listdir(src)):
        if not f.endswith('.wav') or not re.search(pattern, f):
            continue
        t = time.time()
        args = argparse.Namespace(source=os.path.join(src, f), target=ref, output=out, diffusion_steps=steps,
                                  length_adjust=1.0, inference_cfg_rate=0.7, f0_condition=False, auto_f0_adjust=False,
                                  semi_tone_shift=0, checkpoint=None, config=None, fp16=False)
        sv.main(args)
        made = os.path.join(out, f'vc_{f[:-4]}_{tag}_1.0_{steps}_0.7.wav')
        name = f[:-4] + f'_sv-{tag}.wav'
        os.replace(made, os.path.join(out, name))
        print(f'{name} in {time.time() - t:.0f} s', flush=True)


if __name__ == '__main__':
    main()
