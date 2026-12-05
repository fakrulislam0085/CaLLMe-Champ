r"""SafePlate - measure the plate check (pattern from Arif's LabelGuard eval.py).

Runs the VLM step of the plate check N times per photo for one backend and image size, then prints
median / p90 seconds, tokens in / out, and the peak memory of the model server, and writes a JSON
file to evidence\. Only the reading step is timed (the same call the app makes); the rules are run
too so the verdicts are recorded.

  python measure_plate.py --backend lmstudio --side 896 --runs 3 --label "Arif's laptop" photo1.jpg photo2.jpg
  python measure_plate.py --backend ollama   --side 448 --runs 3 --label "Ayse's laptop" photo1.jpg

Peak memory: psutil RSS summed over the model-server processes (LM Studio / llama / ollama),
sampled every 0.5 s while the runs go. On a GPU or iGPU some model memory may not show in RSS.
"""
import argparse
import json
import os
import statistics
import threading
import time

import plate

SERVER_NAMES = ("lm studio", "lms", "llama", "ollama")


class PeakMem:
    def __init__(self):
        self.peak, self._stop = 0, threading.Event()

    def _sample(self):
        import psutil
        while not self._stop.is_set():
            total = 0
            for p in psutil.process_iter(["name"]):
                try:
                    if any(k in (p.info["name"] or "").lower() for k in SERVER_NAMES):
                        total += p.memory_info().rss
                except Exception:
                    pass
            self.peak = max(self.peak, total)
            self._stop.wait(0.5)

    def __enter__(self):
        self._t = threading.Thread(target=self._sample, daemon=True)
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop.set()
        self._t.join(2)


def p90(xs):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(round(0.9 * (len(xs) - 1))))], 2) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--backend", default=None, help="ollama | lmstudio (default: SAFEPLATE_VLM / auto)")
    ap.add_argument("--side", type=int, default=plate.IMG_SIDE)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--label", default="", help="device and conditions, e.g. \"Arif's laptop, contended\"")
    a = ap.parse_args()
    backend = plate.pick_backend(a.backend)
    calls = []
    with PeakMem() as mem:
        for run in range(a.runs):
            for ph in a.photos:
                r = plate.read_plate(ph, backend=backend, max_side=a.side)
                rows = plate.decide(r["foods"]) if not r["error"] else []
                calls.append({"photo": os.path.basename(ph), "run": run + 1, "seconds": r["seconds"],
                              "prompt_tokens": r["prompt_tokens"], "completion_tokens": r["completion_tokens"],
                              "image_size": r["image_size"], "error": r["error"],
                              "load_seconds": r.get("load_seconds"),
                              "verdicts": [[n, v] for n, v, _, _ in rows]})
                print(f"  {os.path.basename(ph)} run {run + 1}: {r['seconds']:.1f} s, "
                      f"{r['prompt_tokens']} in / {r['completion_tokens']} out, "
                      f"{r['error'] or [v for _, v in calls[-1]['verdicts']]}")
    ok = [c for c in calls if not c["error"]]
    secs = [c["seconds"] for c in ok]
    summary = {
        "label": a.label, "backend": backend, "model": r["model"], "max_side": a.side, "runs": a.runs,
        "photos": [os.path.basename(p) for p in a.photos], "calls": len(calls), "errors": len(calls) - len(ok),
        "seconds_median": round(statistics.median(secs), 2) if secs else None, "seconds_p90": p90(secs),
        "prompt_tokens_median": statistics.median([c["prompt_tokens"] for c in ok]) if ok else None,
        "completion_tokens_median": statistics.median([c["completion_tokens"] for c in ok]) if ok else None,
        "peak_model_server_rss_mb": round(mem.peak / 2**20) if mem.peak else None,
        "measured_at": time.strftime("%Y-%m-%d %H:%M"),
        "how": "plate.read_plate per photo, wall-clock seconds incl. image encoding and HTTP; tokens from the "
               "server's usage fields; RSS = psutil sum over model-server processes, 0.5 s sampling.",
    }
    os.makedirs(os.path.join(plate.os.path.dirname(os.path.abspath(__file__)), "evidence"), exist_ok=True)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidence",
                       f"measure_plate_{backend}_{a.side}px_{time.strftime('%H%M%S')}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "calls": calls}, f, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("->", out)


if __name__ == "__main__":
    main()
