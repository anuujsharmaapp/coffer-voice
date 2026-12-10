"""Render video/jobs.json on a free ZeroGPU Space and copy each clip to <out>/<id>.mp4 with a report.
COFFER's own free 'Higgsfield' (10 Dec 2026). jobs.json "space" picks the model:
  Lightricks/LTX-2-3            /generate_video (input_image optional, prompt, duration, enhance_prompt, seed, randomize_seed,
                                 height, width) - LTX-2.3 22B, video + sound
  Lightricks/ltx-video-distilled /text_to_video  - the small LTX-Video (test 1)"""
import json, os, shutil, sys, time
from gradio_client import Client

out = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(out, exist_ok=True)
jobs = json.load(open("video/jobs.json"))
tok = os.environ.get("HF_TOKEN") or None
try:
    c = Client(jobs["space"], token=tok, verbose=False)
except TypeError:
    c = Client(jobs["space"], hf_token=tok, verbose=False)
report = []
for j in jobs["clips"]:
    t = time.time()
    r = {"id": j["id"]}
    try:
        if jobs["space"] == "Lightricks/LTX-2-3":
            res = c.predict(input_image=None, prompt=j["prompt"], duration=j.get("secs", 4), enhance_prompt=False,
                            seed=j.get("seed", 1210), randomize_seed=False, height=j.get("h", 1536), width=j.get("w", 1024),
                            api_name="/generate_video")
            vid = res[0]
        else:
            res = c.predict(prompt=j["prompt"], negative_prompt=jobs["negative"], input_image_filepath=None, input_video_filepath=None,
                            height_ui=j.get("h", 704), width_ui=j.get("w", 512), mode="text-to-video", duration_ui=j.get("secs", 4),
                            ui_frames_to_use=9, seed_ui=j.get("seed", 1210), randomize_seed=False, ui_guidance_scale=1,
                            improve_texture_flag=j.get("hq", True), api_name="/text_to_video")
            vid = res[0]["video"] if isinstance(res[0], dict) else res[0]
        dst = os.path.join(out, f"{j['id']}.mp4")
        shutil.copy(vid, dst)
        r.update(ok=True, secs=round(time.time() - t, 1), bytes=os.path.getsize(dst))
    except Exception as e:
        r.update(ok=False, error=f"{type(e).__name__}: {str(e)[:300]}", secs=round(time.time() - t, 1))
    print(json.dumps(r), flush=True)
    report.append(r)
json.dump(report, open(os.path.join(out, "report.json"), "w"), indent=1)
