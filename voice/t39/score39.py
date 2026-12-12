"""Test 38 (12 Dec 2026): score every Sarvam take of the Lenovo lines from the Hindi read-back. A word counts when it comes back as
itself in English letters OR as its Devanagari spelling (Whisper writes clean English words either way); a near miss that changes
the word (card->cart, Axis->Access, code->kood, mahine->mene) is a slip.
usage: python3 score38.py <jobs.json> <rb.json> [...]  -> scores38.json {file: [score, slips]}"""
import json, re, sys, unicodedata
from rapidfuzz.distance import Levenshtein
DEVA = re.compile(r'[ऀ-ॣ०-ॿ]+')
LAT = re.compile(r"[A-Za-z][A-Za-z'.-]*")
NUM = {'five thousand': ['5000', '5,000', 'फाइव थाउजेंड'], 'thirty first': ['31st', '31', 'thirty first'],
       'coffer dot gold': ['coffer.gold', 'coffer dot gold', 'कॉफर डॉट गोल्ड', 'कोफर.gold', 'कॉफर.gold']}
# English words of the script and the Devanagari spellings Whisper uses for them (any of these = the word was said right)
EN = {'axis': ['एक्सिस', 'ऐक्सिस', 'अक्सिस'], 'bank': ['बैंक'], 'card': ['कार्ड', 'कारड'], 'lenovo': ['लेनोवो', 'लिनोवो', 'लेनोवा'],
      'laptop': ['लैपटॉप', 'लैप्टॉप', 'लाप्टॉप', 'लैप्टाप', 'लापटॉप', 'लैपटाप', 'लेपटॉप'], 'second': ['सेकंड', 'सेकेंड', 'सेकण्ड'],
      'rupees': ['रुपीज', 'रुपए', 'रुपये', 'रुपे', 'रूपीज'], 'offer': ['ऑफर', 'ओफर', 'आफर', 'अफर'], 'offers': ['ऑफर्स', 'ओफर्स', 'आफर्स'],
      'terms': ['टर्म्स'], 'store': ['स्टोर'], 'extra': ['एक्स्ट्रा', 'एक्स्ट्रा', 'एक्सट्रा', 'एक्स्टा'], 'off': ['ऑफ', 'ओफ', 'आफ', 'अफ'],
      'debit': ['डेबिट'], 'page': ['पेज'], 'link': ['लिंक'], 'site': ['साइट', 'साईट'], 'cart': ['कार्ट'], 'checkout': ['चेकआउट', 'चेकाउट', 'चेक आउट'],
      'code': ['कोड'], 'legion': ['लीजन', 'लीजियन', 'लीजिन', 'लिजन'], 'yoga': ['योगा', 'योग'], 'thinkpad': ['थिंकपैड', 'थिंक पैड'],
      'upi': ['यूपीआई', 'यूपी आई', 'यू पी आई'], 'credit': ['क्रेडिट'], 'pay': ['पे'], 'december': ['दिसंबर', 'डिसेंबर', 'दिसम्बर'],
      'exact': ['एग्जैक्ट', 'एग्जेक्ट', 'एक्जैक्ट'], 'words': ['वर्ड्स', 'वर्ड्ज'], 'plan': ['प्लान', 'प्लैन'], 'online': ['ऑनलाइन', 'ओनलाइन', 'आनलाइन']}
D2E = {}
def dn(t):
    t = unicodedata.normalize('NFC', t)
    for a, b in (('़', ''), ('ँ', 'ं'), ('‌', ''), ('‍', ''), ('ऑ', 'आ'), ('ॉ', 'ा'), ('ौ', 'ा'), ('्', ''), ('ृ', 'र')):
        t = t.replace(a, b)
    return t
for e, ds in EN.items():
    for d in ds:
        D2E[dn(d).replace(' ', '')] = e
def units(text):
    t = text.lower()
    for a, b in (('फ़ाइव थाउज़ेंड', 'five thousand'), ('थर्टी फ़र्स्ट', 'thirty first'), ('कॉफ़र डॉट गोल्ड', 'coffer dot gold'), ('aksis', 'axis')):
        t = t.replace(a, b)
    u = []
    for ph in ('five thousand', 'thirty first', 'coffer dot gold'):
        if ph in t:
            u.append(('num', ph)); t = t.replace(ph, ' ')
    for w in re.findall(r"[a-z][a-z'-]*|[ऀ-ॣ०-ॿ]+", t):
        if DEVA.fullmatch(w):
            k = dn(w)
            u.append(('en', D2E[k]) if k in D2E else ('hi', k))
        else:
            u.append(('en', w))
    return u
def score(text, heard):
    hl = heard.lower()
    lat = [w.strip(".'-,").lower() for w in LAT.findall(heard)]
    dev = [dn(w) for w in DEVA.findall(heard)]
    # join two-word Devanagari spellings (चेक आउट, थिंक पैड, यूपी आई) for lookup
    dev2 = dev + [dev[i] + dev[i + 1] for i in range(len(dev) - 1)]
    heard_en = set(lat) | {D2E[d] for d in dev2 if d in D2E}
    ok, slips = 0, []
    U = units(text)
    for kind, w in U:
        if kind == 'num':
            if any(x.replace(' ', '') in hl.replace(' ', '') for x in NUM[w]):
                ok += 1
            else:
                slips.append(w)
        elif kind == 'en':
            if w in heard_en or (w == 'thinkpad' and 'think' in lat):
                ok += 1
            else:
                near = [x for x in lat if Levenshtein.normalized_distance(w, x) <= 0.5] + [d for d in dev if any(Levenshtein.normalized_distance(dn(f), d) <= 0.34 for f in EN.get(w, []))]
                slips.append(f'{w}->{near[0]}' if near else w)
        else:
            if w in dev or any(Levenshtein.normalized_distance(w, x) <= 0.2 for x in dev):
                ok += 1
            else:
                near = [x for x in dev if Levenshtein.normalized_distance(w, x) <= 0.5]
                slips.append(f'{w}->{near[0]}' if near else w)
    return round(ok / max(1, len(U)), 3), slips
if __name__ == '__main__':
    T = {l['id']: l['text'] for l in json.load(open(sys.argv[1]))['lines']}
    RB = {}
    for f in sys.argv[2:]:
        RB.update(json.load(open(f)))
    out = {}
    for f, h in RB.items():
        m = re.search(r'_(S\d\d[b]?)\.wav$', f)
        if m and m.group(1) in T:
            out[f] = score(T[m.group(1)], h) + (h,)
    json.dump(out, open('scores38.json', 'w'), ensure_ascii=False, indent=0)
    print(len(out), 'takes scored')
