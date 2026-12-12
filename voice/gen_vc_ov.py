"""Voice conversion with OpenVoice V2's tone colour converter (MyShell, MIT) - 12 Dec 2026, Test 34c.
Chatterbox VC re-speaks a take from its speech tokens, and Hindi words lost sounds on the way (the Hindi read-back dropped
from ~0.9 to ~0.6). OpenVoice changes only the colour of the voice on the take's own spectrum, so the words and accent should
stay as the take said them.

usage: python voice/gen_vc_ov.py <clips dir> <file name regex> <target ref wav> <out dir> <checkpoints dir>"""
import os
import re
import sys
import time

import torch
from openvoice.api import ToneColorConverter


def main():
    src, pattern, ref, out, ck = sys.argv[1:6]
    os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 4)
    conv = ToneColorConverter(os.path.join(ck, 'converter', 'config.json'), device='cpu')
    conv.load_ckpt(os.path.join(ck, 'converter', 'checkpoint.pth'))
    tgt = conv.extract_se([ref])
    tag = os.path.splitext(os.path.basename(ref))[0]
    for f in sorted(os.listdir(src)):
        if not f.endswith('.wav') or not re.search(pattern, f):
            continue
        t = time.time()
        p = os.path.join(src, f)
        se = conv.extract_se([p])
        name = f[:-4] + f'_ov-{tag}.wav'
        conv.convert(audio_src_path=p, src_se=se, tgt_se=tgt, output_path=os.path.join(out, name), tau=0.3)
        print(f'{name} in {time.time() - t:.0f} s', flush=True)


if __name__ == '__main__':
    main()
