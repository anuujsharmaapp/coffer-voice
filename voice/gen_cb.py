"""Test 21: speak voice/cb_jobs.json with Chatterbox (Resemble AI, MIT) on CPU.

usage: python voice/gen_cb.py <ref key> <variant key> <out dir> [<line id prefixes, comma separated>] [<accent ref key>]

ACCENT (11 Dec 2026, Anuj 8:25 PM "Remove the South Indian accent convert it into north Indian ... the voice is perfect"):
with an accent ref key, the words, accent and rhythm are steered by that clip (Chatterbox's T3 conditioning: its speaker
embedding and first 6 s of speech tokens) while the sound of the voice stays the ref's (S3Gen's reference) - the same
split Chatterbox's own voice conversion uses. Accent clips are our own synthetic voices too (Maya1 / Veena), never a person.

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
from chatterbox.tts import ChatterboxTTS, Conditionals


def main():
    ref_key, var_key, out = sys.argv[1], sys.argv[2], sys.argv[3]
    only = [x for x in (sys.argv[4].split(",") if len(sys.argv) > 4 else []) if x]
    acc_key = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else None
    jobs = json.load(open("voice/cb_jobs.json"))
    ref = jobs["refs"][ref_key]
    acc = jobs["refs"][acc_key] if acc_key else None
    v = jobs["variants"][var_key]
    os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 4)
    t0 = time.time()
    model = ChatterboxTTS.from_pretrained(device="cpu")
    print(f"model loaded in {time.time() - t0:.0f} s; ref {ref}; accent {acc}; variant {var_key} {v}", flush=True)
    tag = f"{ref_key}{var_key}" + (f"-{acc_key}" if acc_key else "")
    if acc:
        model.prepare_conditionals(acc, exaggeration=v["exaggeration"])
        t3_acc = model.conds.t3
        model.prepare_conditionals(ref, exaggeration=v["exaggeration"])
        model.conds = Conditionals(t3_acc, model.conds.gen)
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
                audio_prompt_path=None if acc else ref,
                exaggeration=v["exaggeration"],
                cfg_weight=v["cfg_weight"],
                temperature=v["temperature"],
            )
            name = f"cb_{tag}_{line['id']}_s{seed}.wav"
            ta.save(os.path.join(out, name), wav, model.sr)
            secs = wav.shape[-1] / model.sr
            took = time.time() - t
            rows.append({"file": name, "line": line["id"], "seed": seed, "ref": ref_key, "accent": acc_key, "variant": var_key,
                         "settings": v, "seconds": round(secs, 2), "took": round(took, 1)})
            print(f"{name}: {secs:.1f} s of speech in {took:.0f} s", flush=True)
    json.dump(rows, open(os.path.join(out, f"cb_{tag}.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
