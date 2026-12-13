"""Maya 2 Native (Maya Research, Apache-2.0, github.com/MayaResearch/maya2-native) on a GitHub CPU runner.

The release's own engine is CUDA-graph only; this runs the SAME model with the release's plain-PyTorch building
blocks (scripts/s2_serve_controls.py: prompt_from_example, depth_generate; maya3.prompt: named voices) and the
engine's own sampler settings (maya3/engine.py EngineConfig: cb0 temp 0.9, top-k 64, presence penalty 0.8 over the
last 12 frames, controlled stop; depth temp 0.7, top-k 64, all 32 codebooks). fp32 on CPU, no CUDA.

The voices are the release's built-in synthetic personas (voices/voices.json) - nobody's voice is copied.

usage: python voice/gen_m2.py <maya2-native dir> <voice name> <style> <outdir> "<line ids, comma>" [seeds] [cb0 temp]
reads voice/m2_jobs.json {lines:[{id, <style>: text}], seeds:[...], sampling:{...}}; style = any text key of a line
(mix, dev, mixT, devT ...). A cb0 temperature given on the command line (Test 42) is put in the file names (-t105).
Inline style cues such as [excited] are the release's own (maya3/guards.py STYLE_TAGS); they are left out of the
expected-length estimate.
"""
import collections
import json
import os
import re
import sys
import time

import numpy as np
import soundfile as sf
import torch


def main():
    root, voice_name, style, outdir, ids = sys.argv[1:6]
    os.makedirs(outdir, exist_ok=True)
    sys.path[:0] = [root, os.path.join(root, "scripts")]
    torch.set_num_threads(os.cpu_count() or 4)
    jobs = json.load(open("voice/m2_jobs.json"))
    seeds = [int(s) for s in sys.argv[6].split(",")] if len(sys.argv) > 6 and sys.argv[6] else jobs["seeds"]
    sp = {"cb0_temp": 0.9, "cb0_top_k": 64, "cb0_rep": 0.8, "cb0_rep_win": 12, "temp": 0.7, "top_k": 64, "q": 32}
    sp.update(jobs.get("sampling", {}))
    ttag = ""
    if len(sys.argv) > 7 and sys.argv[7].strip():
        sp["cb0_temp"] = float(sys.argv[7])
        ttag = f"-t{int(round(sp['cb0_temp'] * 100)):03d}"
    print("sampling", sp, flush=True)
    want = [x.strip() for x in ids.split(",") if x.strip()]
    lines = [l for l in jobs["lines"] if l["id"] in want]

    from maya3.hub import resolve
    from maya3.prompt import DEFAULT_BUILDER, MODES, VoiceRegistry, load_named_voices
    from scripts import s2_serve_controls as S
    from transformers import MimiModel
    from tts.data.packing_v2 import PackerV2
    from tts.model.load_s3 import load_model_for_eval
    from tts.tokens import AEOS_CLASS

    t0 = time.time()
    r = resolve("maya-research/maya2-native")
    print("resolved", {k: str(v)[-60:] for k, v in r.items()}, f"{time.time() - t0:.0f}s", flush=True)
    mcfg = {"model": {"backbone": str(r["backbone_dir"]), "attn": "sdpa"}, "data": {"max_tokens": 8192}}
    model, prov = load_model_for_eval(str(r["ckpt"]), device="cpu", dtype=torch.float32, cfg=mcfg,
                                      config=os.path.join(root, "configs/s3_fresh_v1.yaml"), amortize_frac=1.0,
                                      require_anchor=True, verbose=False)
    model.depth.float()
    model.eval()
    packer = PackerV2(model.backbone.tokenizer, model.backbone.token_ids, max_tokens=8192)
    prior = S.load_prior(os.path.join(root, "configs/text_frames_prior.json"))
    mimi = MimiModel.from_pretrained(str(r["mimi_dir"])).eval()
    reg = VoiceRegistry()
    names = load_named_voices(reg, r["voices_json"]) if r.get("voices_json") else []
    print(f"loaded in {time.time() - t0:.0f}s; params {prov['n_params'] / 1e9:.2f}B; voices {names}", flush=True)
    voice = reg.get(voice_name)
    use_icl, use_mem = MODES[voice.mode]
    builder = voice.builder or DEFAULT_BUILDER
    voice.prefix = builder.prefix(packer, voice)
    voice.spk_refs = (np.asarray(voice.ecapa, np.float32).reshape(1, 192) if voice.ecapa is not None
                      else np.zeros((1, 192), np.float32))
    with torch.inference_mode():
        mem = model.depth.spk_memory(torch.as_tensor(voice.spk_refs)[None], "ecapa",
                                     null_mask=torch.tensor([not use_mem]))
    rmask = torch.ones(1, 1, dtype=torch.bool)
    print("voice", voice.id, voice.mode, {k: voice.meta.get(k) for k in ("gender", "age", "style", "langs")}, flush=True)

    report = []
    for line in lines:
        text = line[style]
        ef, er = S.expected_frames(prior, "hi", len(re.sub(r"\[[a-z _]+\]\s*", "", text)))
        cap = min(1500, int(2.0 * (ef + er) + 40))
        minimum = max(4, int(0.5 * ef))
        for seed in seeds:
            torch.manual_seed(seed)
            t1 = time.time()
            with torch.inference_mode():
                ex = builder.example(packer, voice, text, "hi")
                prompt, n = S.prompt_from_example(ex, model, "cpu", torch.float32, 32)
                hid, past = model.backbone(prompt, use_cache=True)
                h = hid[:, -1]
                hist = collections.deque(maxlen=sp["cb0_rep_win"])
                hz, reason, frames = 0.0, "cap", []
                for t in range(cap):
                    logits = model.backbone.cb0_logits(h).float()[0] / sp["cb0_temp"]
                    if sp["cb0_rep"] > 0 and hist:
                        seen = torch.tensor(sorted(set(c for c in hist if c != AEOS_CLASS)), dtype=torch.long)
                        if seen.numel():
                            logits[seen] -= sp["cb0_rep"]
                    kth = logits.topk(sp["cb0_top_k"]).values[-1]
                    logits = logits.masked_fill(logits < kth, -float("inf"))
                    probs = logits.softmax(-1)
                    pa = float(probs[AEOS_CLASS])
                    if t >= minimum:
                        hz = 1 - (1 - hz) * (1 - pa)
                        if int(probs.argmax()) == AEOS_CLASS:
                            reason = "aeos_argmax"; break
                        if pa >= 0.35:
                            reason = "aeos_tau"; break
                        if hz >= 0.6:
                            reason = "aeos_hazard"; break
                    q = probs.clone()
                    q[AEOS_CLASS] = 0
                    q = q / q.sum()
                    cb0 = int(torch.multinomial(q, 1))
                    hist.append(cb0)
                    frame = S.depth_generate(model.depth, h.float(), torch.tensor([cb0]), mem, sp["q"], sp["temp"],
                                             sp["top_k"], 0.0, rmask)[0]
                    frames.append(frame)
                    fb = model.audio_in.frames(frame[None, :], frame.shape[0])
                    hid, past = model.backbone(fb[None].to(prompt.dtype), past_key_values=past, use_cache=True)
                    h = hid[:, -1]
                    if t == 9:
                        print(f"  {line['id']} s{seed}: {(time.time() - t1) / 10:.2f}s per frame (first 10)", flush=True)
                codes = torch.stack(frames, -1)
                wav = mimi.decode(codes[None].long())[0][0, 0].float().numpy()
            fn = f"{outdir}/m2_{voice.id.lower()}-{style}{ttag}_{line['id']}_s{seed}.wav"
            sf.write(fn, wav, 24000, subtype="FLOAT")   # float: a loud decode is never clipped here (peak is set in the build)
            rec = {"file": os.path.basename(fn), "voice": voice.id, "style": style, "cb0_temp": sp["cb0_temp"], "id": line["id"], "seed": seed,
                   "text": text, "frames": len(frames), "exp_frames": round(ef, 1), "cap": cap, "stop": reason,
                   "audio_s": round(len(wav) / 24000, 2), "peak": round(float(np.abs(wav).max()), 3), "secs": round(time.time() - t1, 1)}
            report.append(rec)
            print(json.dumps(rec, ensure_ascii=False), flush=True)
    json.dump(report, open(f"{outdir}/m2_{voice.id.lower()}-{style}{ttag}_{ids.replace(',', '-')}_s{'-'.join(map(str, seeds))}.json", "w"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
