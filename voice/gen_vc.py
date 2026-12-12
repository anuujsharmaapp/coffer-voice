"""Voice conversion to voice B's sound (12 Dec 2026, Test 34): Chatterbox VC (Resemble AI, MIT) re-voices a take - the words,
accent and rhythm stay the take's own, the sound of the voice becomes the target clip's (S3Gen). Used to put natural Hinglish
from Veena into voice B.

usage: python voice/gen_vc.py <clips dir> <file name regex> <target ref wav> <out dir>"""
import os
import re
import sys
import time

import torch
import torchaudio as ta
from chatterbox.vc import ChatterboxVC


def main():
    src, pattern, ref, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 4)
    vc = ChatterboxVC.from_pretrained("cpu")
    tag = os.path.splitext(os.path.basename(ref))[0]
    for f in sorted(os.listdir(src)):
        if not f.endswith(".wav") or not re.search(pattern, f):
            continue
        t = time.time()
        wav = vc.generate(audio=os.path.join(src, f), target_voice_path=ref)
        name = f[:-4] + f"_vc-{tag}.wav"
        ta.save(os.path.join(out, name), wav, vc.sr)
        print(f"{name}: {wav.shape[-1] / vc.sr:.1f} s in {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
