"""Gemini 3.8 Flash TTS for COFFER reels (Test 43, 13 Dec 2026).

Why: Anuj 13 Dec 2:53 PM - "Do a deep research on all the sounds in sarvam and every other way you can ... put all of that
into our voices. Make sure it becomes completley human". Research (project doc claude/research-voice-2026-12-13.md): the
free open Indian models all sound robotic or South Indian; Gemini 3.8 Flash TTS ranks first in blind listening tests
(VoiceArena, Hume's quality index, Artificial Analysis), speaks Hindi, and its Voice design makes a NEW voice from a
written description (accent, age, timbre) - a voice that is COFFER's own, copied from nobody. Free tier: 10 requests a
day (3 a minute); paid tier ~$9 per 1M audio tokens (~Rs 0.85 for a 45 s read).

usage: python voice/gen_gemini.py <jobs.json> <outdir>
The key comes only from the environment (GEMINI_API_KEY, a GitHub secret) and is never printed or written.
Standard library only.

jobs.json:
  model, list_voices (bool), gap_s (seconds between requests; free tier = 3 a minute), max_requests (stay under 10 a day),
  designs: [{name, display_name, gender, language_code, input, voice_id?}]   (voice_id set = reuse, no new request)
  takes:   [{id, text, style, voices: ["design:<name>" | "prebuilt:<Name>" | "voice_<id>"], n}]
writes <outdir>/gem_<voice>_<take>_<k>.wav, design_<name>.wav (the design's own sample), designs.json, voices_india.json,
report.json (every request: what, status, seconds, error words - never the key).
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://generativelanguage.googleapis.com/v1beta"


def call(method, path, body=None, timeout=300):
    key = os.environ.get("GEMINI_API_KEY", "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}"), time.time() - t
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(txt), time.time() - t
        except Exception:
            return e.code, {"error": {"message": txt[:600]}}, time.time() - t
    except Exception as e:  # network
        return 0, {"error": {"message": f"{type(e).__name__}: {str(e)[:300]}"}}, time.time() - t


def find_audio(obj):
    """last base64 audio blob in a response: a dict typed 'audio' with data, or one with an audio mime type"""
    found = []

    def walk(o):
        if isinstance(o, dict):
            mt = str(o.get("mime_type") or o.get("mimeType") or "")
            if isinstance(o.get("data"), str) and (o.get("type") == "audio" or mt.startswith("audio")):
                found.append(o["data"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(obj)
    return base64.b64decode(found[-1]) if found else None


def find_voice_id(obj):
    if isinstance(obj, dict):
        v = obj.get("id") or obj.get("name")
        if isinstance(v, str) and "voice_" in v:
            return v.split("/")[-1]
        for x in obj.values():
            r = find_voice_id(x)
            if r:
                return r
    elif isinstance(obj, list):
        for x in obj:
            r = find_voice_id(x)
            if r:
                return r
    return None


def err_words(resp):
    e = resp.get("error") if isinstance(resp, dict) else None
    if isinstance(e, dict):
        return (e.get("status", "") + " " + str(e.get("message", ""))).strip()[:400]
    return ""


def main():
    jobs = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if not os.environ.get("GEMINI_API_KEY"):
        print("::notice::GEMINI_API_KEY is not set yet - nothing made (Anuj adds it as a coffer-voice secret)")
        return
    model = jobs.get("model", "gemini-3.8-flash-tts")
    gap = float(jobs.get("gap_s", 22))
    budget = int(jobs.get("max_requests", 9))
    report, used, last = [], 0, 0.0
    stop = False

    def wait_turn():
        nonlocal last
        d = gap - (time.time() - last)
        if last and d > 0:
            time.sleep(d)
        last = time.time()

    # 1. the library: any Hindi / Indian regional voices Google already offers (listing is not a speech request)
    if jobs.get("list_voices"):
        allv, tok = [], ""
        for _ in range(10):
            st, r, s = call("GET", "/voices?pageSize=200" + (f"&pageToken={tok}" if tok else ""))
            report.append({"what": "list voices", "status": st, "secs": round(s, 1), "error": err_words(r)})
            if st != 200:
                break
            allv += r.get("voices", []) if isinstance(r, dict) else []
            tok = r.get("nextPageToken", "") if isinstance(r, dict) else ""
            if not tok:
                break
        keep = [v for v in allv if any(w in json.dumps(v, ensure_ascii=False).lower()
                                       for w in ("hi-in", "hindi", "india", "delhi", "punjab", "en-in"))]
        json.dump({"count_all": len(allv), "india": keep}, open(f"{out}/voices_india.json", "w"), ensure_ascii=False, indent=1)
        print(f"library: {len(allv)} voices, {len(keep)} Indian/Hindi")

    # 2. designed voices - COFFER's own (store=true keeps them a year; 200 a project)
    ids = {}
    for d in jobs.get("designs", []):
        if d.get("voice_id"):
            ids[d["name"]] = d["voice_id"]
            continue
        if used >= budget or stop:
            break
        wait_turn()
        body = {"store": True, "voice": {"model": model, "type": "prompted", "display_name": d["display_name"],
                                         "gender": d.get("gender", "male"), "language_code": d.get("language_code", "hi-IN"),
                                         "prompted": {"input": d["input"]}}}
        st, r, s = call("POST", "/voices", body)
        used += 1
        vid = find_voice_id(r) if st == 200 else None
        rep = {"what": f"design {d['name']}", "status": st, "secs": round(s, 1), "voice_id": vid, "error": err_words(r)}
        report.append(rep)
        print(json.dumps(rep, ensure_ascii=False), flush=True)
        if vid:
            ids[d["name"]] = vid
            a = find_audio(r)
            if a:
                open(f"{out}/design_{d['name']}.wav", "wb").write(a)
        if st == 429:
            stop = True
    json.dump({"model": model, "ids": ids, "designs": jobs.get("designs", [])},
              open(f"{out}/designs.json", "w"), ensure_ascii=False, indent=1)

    # 3. speak each take with each voice
    for tk in jobs.get("takes", []):
        for vkey in tk["voices"]:
            if vkey.startswith("design:"):
                voice = ids.get(vkey.split(":", 1)[1])
                if not voice:
                    continue
            elif vkey.startswith("prebuilt:"):
                voice = vkey.split(":", 1)[1]
            else:
                voice = vkey
            for k in range(1, int(tk.get("n", 1)) + 1):
                if used >= budget or stop:
                    break
                wait_turn()
                content = {"type": "text", "text": tk["text"]}
                if tk.get("style"):
                    content["annotations"] = [{"type": "speech_metadata", "style": tk["style"]}]
                body = {"model": model, "input": [{"type": "user_input", "content": [content]}],
                        "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voice}]}}
                st, r, s = call("POST", "/interactions", body)
                used += 1
                a = find_audio(r) if st == 200 else None
                name = vkey.replace(":", "-").replace("/", "-").lower()
                fn = f"{out}/gem_{name}_{tk['id']}_{k}.wav"
                if a:
                    open(fn, "wb").write(a)
                rep = {"what": f"speak {tk['id']} {vkey} #{k}", "status": st, "secs": round(s, 1),
                       "file": os.path.basename(fn) if a else None, "bytes": len(a) if a else 0, "error": err_words(r)}
                report.append(rep)
                print(json.dumps(rep, ensure_ascii=False), flush=True)
                if st == 429:
                    stop = True
    json.dump({"used_requests": used, "budget": budget, "report": report}, open(f"{out}/report.json", "w"),
              ensure_ascii=False, indent=1)
    print(f"requests used: {used} of {budget}")


if __name__ == "__main__":
    main()
