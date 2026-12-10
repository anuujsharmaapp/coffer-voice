"""Print the API of free ZeroGPU video Spaces (no generation, no GPU used). Test 1 of COFFER's own free 'Higgsfield'
(10 Dec 2026; Anuj 5:16 PM: "ensure the GitHub things come after lovable")."""
import json, os, sys
from gradio_client import Client

SPACES = sys.argv[1:] or ["zerogpu-aoti/wan2-2-fp8da-aoti", "Lightricks/ltx-video-distilled", "zerogpu-aoti/wan2-2-fp8da-aoti-faster"]
tok = os.environ.get("HF_TOKEN") or None
for s in SPACES:
    print(f"===== {s}", flush=True)
    try:
        try:
            c = Client(s, token=tok, verbose=False)
        except TypeError:
            c = Client(s, hf_token=tok, verbose=False)
        api = c.view_api(return_format="dict", print_info=False)
        for name, ep in (api.get("named_endpoints") or {}).items():
            ps = [(p.get("parameter_name") or p.get("label"), p.get("python_type", {}).get("type"), p.get("parameter_default")) for p in ep.get("parameters", [])]
            rs = [r.get("python_type", {}).get("type") for r in ep.get("returns", [])]
            print(f"  {name}: params={json.dumps(ps, default=str)[:900]} returns={rs}", flush=True)
    except Exception as e:
        print(f"  error: {type(e).__name__}: {str(e)[:300]}", flush=True)
