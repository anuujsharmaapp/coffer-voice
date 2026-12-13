"""A second listener for Hinglish takes (13 Dec 2026, Test 43): Gemini hears each take and says, word by word, what sounded
wrong, unclear, missing or added against the intended script. Whisper (voice/readback.py) is the first listener; it often
mishears fast Hinglish (final d / t, 'kholo' / 'khodo'), so a word is called a slip only when the second listener agrees.

usage: python voice/listen_gemini.py <wav dir> <file regex> <script.txt> <out.json>
Key from GEMINI_API_KEY only (never printed). Picks the strongest listening model the key may use
(gemini-3.8-flash, else a flash-lite) from GET /v1beta/models. Standard library only.
"""
import base64, json, os, re, sys, time, urllib.error, urllib.request

BASE = "https://generativelanguage.googleapis.com/v1beta"
PREFER = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"x-goog-api-key": os.environ.get("GEMINI_API_KEY", ""), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        t = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(t)
        except Exception:
            return e.code, {"error": {"message": t[:500]}}


def main():
    src, pat, script_f, outp = sys.argv[1:5]
    if not os.environ.get("GEMINI_API_KEY"):
        print("::notice::GEMINI_API_KEY is not set"); return
    script = open(script_f).read().strip()
    st, r = call("GET", "/models?pageSize=200")
    names = [m.get("name", "").split("/")[-1] for m in r.get("models", [])
             if "generateContent" in (m.get("supportedGenerationMethods") or [])] if st == 200 else []
    model = next((p for p in PREFER if p in names), None) or next((n for n in names if "flash" in n and "tts" not in n
                                                                    and "image" not in n and "live" not in n), None)
    print("listening model:", model)
    if not model:
        print("::warning::no listening model found"); return
    prompt = ("You are a strict Hindi-English (Hinglish) pronunciation checker for an Instagram reel voice-over.\n"
              "1) Write EXACTLY what the speaker says, word for word: Hindi words in Devanagari, English words in Latin script. "
              "Do not correct or tidy anything - if a word is said wrongly or unclearly, write it the way it sounds.\n"
              "2) Compare with the intended script below and list every word that sounds wrong, unclear, swallowed, missing "
              "or added (for example a final 'd' that sounds like 't', 'Axis' heard as 'Access', 'Lenovo' as 'Linovo').\n"
              "3) Rate how human and natural the delivery sounds (1-10) and how exciting / convincing it is (1-10), one line why.\n"
              "Answer only JSON: {\"heard\": \"...\", \"slips\": [{\"script\": \"...\", \"heard_as\": \"...\", \"severity\": "
              "\"clear|minor|serious\"}], \"human\": n, \"exciting\": n, \"why\": \"...\"}\n\nIntended script:\n" + script)
    res = {"model": model}
    for f in sorted(os.listdir(src)):
        if not f.endswith(".wav") or not re.search(pat, f):
            continue
        data = base64.b64encode(open(os.path.join(src, f), "rb").read()).decode()
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}, {"inline_data": {"mime_type": "audio/wav", "data": data}}]}],
                "generationConfig": {"temperature": 0, "response_mime_type": "application/json"}}
        for attempt in range(3):
            st, r = call("POST", f"/models/{model}:generateContent", body)
            if st != 429:
                break
            time.sleep(30)
        txt = ""
        try:
            txt = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
            res[f] = json.loads(txt)
        except Exception:
            res[f] = {"status": st, "raw": (txt or json.dumps(r)[:800])}
        print(f, json.dumps(res[f], ensure_ascii=False)[:600], flush=True)
        time.sleep(13)
    json.dump(res, open(outp, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
