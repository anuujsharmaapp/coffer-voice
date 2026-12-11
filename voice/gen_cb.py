"""Test 21: speak voice/cb_jobs.json with Chatterbox (Resemble AI, MIT) on CPU.

usage: python voice/gen_cb.py <ref key> <variant key> <out dir> [<line id prefixes, comma separated>]

The voice comes from a 10-second clip of one of OUR OWN synthetic voices (voice/ref/*.wav, made by Maya1 from a text
description) - never a real person's recording. Each line is spoken once per seed; every clip and its settings are
written to <out>/cb_<ref><variant>_<line>_s<seed>.wav and <out>/cb_<ref><variant>.json.
"""
import json
import os
import random
import sys
import time

import numpy as np
import torch
import torchaudio as ta
from chatterbox.tts import ChatterboxTTS


def main():
    ref_key, var_key, out = sys.argv[1], sys.argv[2], sys.argv[3]
    only = [x for x in (sys.argv[4].split(",") if len(sys.argv) > 4 else []) if x]
    jobs = json.load(open("voice/cb_jobs.json"))
    ref = jobs["refs"][ref_key]
    v = jobs["variants"][var_key]
    os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 4)
    t0 = time.time()
    model = ChatterboxTTS.from_pretrained(device="cpu")
    print(f"model loaded in {time.time() - t0:.0f} s; ref {ref}; variant {var_key} {v}", flush=True)
    rows = []
    for seed in jobs["seeds"]:
        for line in jobs["lines"]:
            if only and not any(line["id"].startswith(o) for o in only):
                continue
            torch.manual_seed(seed)
            random.seed(seed)
            np.random.seed(seed)
            t = time.time()
            wav = model.generate(
                line["text"],
                audio_prompt_path=ref,
                exaggeration=v["exaggeration"],
                cfg_weight=v["cfg_weight"],
                temperature=v["temperature"],
            )
            name = f"cb_{ref_key}{var_key}_{line['id']}_s{seed}.wav"
            ta.save(os.path.join(out, name), wav, model.sr)
            secs = wav.shape[-1] / model.sr
            took = time.time() - t
            rows.append({"file": name, "line": line["id"], "seed": seed, "ref": ref_key, "variant": var_key,
                         "settings": v, "seconds": round(secs, 2), "took": round(took, 1)})
            print(f"{name}: {secs:.1f} s of speech in {took:.0f} s", flush=True)
    json.dump(rows, open(os.path.join(out, f"cb_{ref_key}{var_key}.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
