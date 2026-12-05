"""Tests for the VLM connector with a MOCK OpenAI-compatible server and synthetic crops.
These validate parsing/validation/fallback logic only. They are NOT evidence of VLM accuracy or latency."""
import json, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
import numpy as np
import vlm

MODE = {"models": ["qwen3-vl-4b"], "answer": '{"candidate_id": 1, "description": "blue mug", "ambiguous": false}', "delay": 0}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, o): b = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._send({"data": [{"id": m} for m in MODE["models"]]})
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"])); time.sleep(MODE["delay"])
        self._send({"choices": [{"message": {"content": MODE["answer"]}}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

srv = HTTPServer(("127.0.0.1", 18234), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
EP = ["http://127.0.0.1:18234"]

def col(bgr): im = np.zeros((100, 100, 3), np.uint8); im[:] = bgr; return im
frame = np.zeros((200, 600, 3), np.uint8)
frame[50:150, 50:150] = (200, 60, 20)    # BGR blue
frame[50:150, 250:350] = (240, 240, 240) # white
frame[50:150, 450:550] = (30, 30, 220)   # red
cands = [{"box": [50, 50, 150, 150]}, {"box": [250, 50, 350, 150]}, {"box": [450, 50, 550, 150]}]
res = []
def t(name, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + name, d)

# heuristic (no model)
for phrase, exp in [("the blue one", 0), ("white cup", 1), ("the red mug", 2), ("the leftmost", 0), ("rightmost one", 2),
                    ("the second one", 1), ("candidate number 2", 2)]:
    i, info = vlm.pick_heuristic(frame, cands, phrase); t(f"heuristic '{phrase}' -> {exp}", i == exp, str(info.get("candidate_colors", info.get("reason"))))
i, info = vlm.pick_heuristic(frame, cands, "the green one"); t("heuristic abstains: no green candidate", i is None, info.get("error"))
i, info = vlm.pick_heuristic(frame, cands, "the nice one"); t("heuristic abstains: unknown phrase", i is None, info.get("error"))
two = [cands[0], dict(cands[0])]; two[1]["box"] = [51, 50, 151, 150]
i, info = vlm.pick_heuristic(frame, two, "the blue one"); t("heuristic abstains: two blue candidates", i is None, info.get("error"))
i, info = vlm.pick_heuristic(frame, cands, "candidate number 9"); t("heuristic abstains: number out of range", i is None, info.get("error"))

# VLM connector against mock
i, info = vlm.pick_vlm(frame, cands, "blue mug", EP); t("VLM valid answer accepted", i == 1 and info["ok"], str(info.get("usage")))
MODE["answer"] = '{"candidate_id": 7, "description": "x", "ambiguous": false}'
i, info = vlm.pick_vlm(frame, cands, "x", EP); t("VLM out-of-range id rejected", i is None, info.get("error"))
MODE["answer"] = '{"candidate_id": 1, "description": "x", "ambiguous": true}'
i, info = vlm.pick_vlm(frame, cands, "x", EP); t("VLM ambiguous=true -> no auto-select", i is None, info.get("error"))
MODE["answer"] = 'I think it is the second one.'
i, info = vlm.pick_vlm(frame, cands, "x", EP); t("VLM non-JSON rejected", i is None, info.get("error"))
MODE["answer"] = '{"candidate_id": true, "ambiguous": false}'
i, info = vlm.pick_vlm(frame, cands, "x", EP); t("VLM boolean id rejected", i is None, info.get("error"))
MODE["answer"] = '{"candidate_id": 0, "description": "ok"}'
i, info = vlm.pick_vlm(frame, cands, "x", EP); t("VLM missing ambiguous flag rejected", i is None, info.get("error"))
MODE.update(models=["qwen2.5-3b-instruct"], answer='{"candidate_id":1,"ambiguous":false}')
i, info = vlm.pick_vlm(frame, cands, "x", EP); t("text-only model is NOT used as a VLM", i is None, info.get("error"))
MODE.update(models=["qwen3-vl-4b"], delay=1.5)
i, info = vlm.pick_vlm(frame, cands, "x", EP, timeout=0.5); t("VLM timeout handled", i is None and "Timeout" in (info.get("error") or ""), info.get("error")[:60])
MODE["delay"] = 0
i, info = vlm.pick_vlm(frame, cands, "x", ["http://127.0.0.1:1"]); t("server down handled", i is None, info.get("error"))
i, info = vlm.pick_vlm(frame, cands[:1], "x", EP); t("single candidate: VLM not used", i is None, info.get("error"))

# choose(): fall back to heuristic when no VLM
vlm.ENDPOINTS[:] = ["http://127.0.0.1:1"]
i, info = vlm.choose(frame, cands, "the red one"); t("choose(): VLM down -> heuristic picks, labelled", i == 2 and info["method"].startswith("heuristic") and info.get("vlm_attempt"), info["method"])
i, info = vlm.choose(frame, cands, "the nice one"); t("choose(): both abstain -> manual", i is None)
print(f"{sum(res)}/{len(res)} passed")
json.dump({"note": "MOCK server + synthetic crops; logic only, not VLM accuracy/latency", "passed": sum(res), "total": len(res)}, open("evidence/vlm_logic_tests.json", "w"))
