"""REACH Gradio app (local, 127.0.0.1 only). Run:  .venv/bin/python app.py [--source 0|video.mp4] [--imgsz 320]"""
from __future__ import annotations

import argparse
import html
import json
import os
import time

import cv2
import gradio as gr
import psutil

import vlm
from audio_cursor import AudioCursor
from tracker import AMBIGUOUS, DEMO_CLASSES, Config, Engine



def build(engine: Engine, audio: AudioCursor):
    proc = psutil.Process()
    head = """<script>
document.addEventListener('keydown',e=>{const t=e.target;
 if(t&&['INPUT','TEXTAREA','SELECT'].includes(t.tagName)||(t&&t.isContentEditable))return;
 if(e.code==='Space'){e.preventDefault();document.querySelector('#btn-start')?.click();}
 if(e.code==='Escape'){document.querySelector('#btn-pause')?.click();}
 if(e.key==='r'){document.querySelector('#btn-repeat')?.click();}});
</script>"""
    css = """
.gradio-container{background:#05070a!important;color:#fff!important;max-width:1280px!important}
#banner{border-radius:18px;padding:18px 24px;font-size:2.2rem;font-weight:800;letter-spacing:.02em;line-height:1.2;border:4px solid #fff}
#banner small{display:block;font-size:1.05rem;font-weight:500;opacity:.9;margin-top:6px}
.st-IDLE{background:#1c2430;color:#fff}.st-ACQUIRING{background:#4a3b00;color:#ffe066;border-color:#ffe066!important}
.st-AMBIGUOUS{background:#4a3b00;color:#ffe066;border-color:#ffe066!important}.st-PAUSED{background:#17304d;color:#9cd0ff;border-color:#9cd0ff!important}
.st-GUIDING{background:#06351c;color:#6dffa3;border-color:#6dffa3!important}.st-ALIGNED{background:#0d5a2a;color:#fff;border-color:#fff!important}
.st-OCCLUDED{background:#4d2a00;color:#ffb347;border-color:#ffb347!important}.st-LOST{background:#4d0b0b;color:#ff8a8a;border-color:#ff8a8a!important}
button{font-size:1.15rem!important;min-height:52px!important;font-weight:700!important}
button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:4px solid #ffd400!important;outline-offset:2px}
#footer-note{opacity:.8;font-size:.95rem}
"""
    with gr.Blocks(title="REACH") as demo:
        gr.Markdown("# REACH — the audio cursor for the physical world\nRuns fully on this computer. "
                    "Space = start/resume, Esc = pause, R = repeat status. Projected alignment only — not verified contact.")
        banner = gr.HTML(elem_id="banner")
        with gr.Row():
            with gr.Column(scale=3):
                img = gr.Image(label="Camera (judge view)", interactive=False, format="jpeg")
                if engine.cfg.source == "browser":
                    cam = gr.Image(sources=["webcam"], streaming=True, label="Browser webcam input", type="numpy", height=200)
                    cam.stream(lambda f: engine.cam.push(f) if f is not None else None, cam, None, show_progress="hidden", stream_every=0.05, concurrency_limit=1)
                status = gr.Textbox(label="Status", interactive=False, elem_id="status")
            with gr.Column(scale=2):
                cls = gr.Dropdown(DEMO_CLASSES, value="cup", label="Target object class")
                req = gr.Textbox(label="Optional description (for VLM disambiguation)", placeholder="the blue mug with the white handle")
                b_sel = gr.Button("1. Select target", elem_id="btn-select")
                cand = gr.Number(value=0, precision=0, label="Candidate number (when ambiguous)")
                b_conf = gr.Button("Confirm candidate", elem_id="btn-confirm")
                b_vlm = gr.Button("Choose by description (local VLM if running, else phrase match)", elem_id="btn-vlm")
                b_start = gr.Button("2. Start / resume guidance (Space)", variant="primary", elem_id="btn-start")
                b_pause = gr.Button("Pause (Esc)", elem_id="btn-pause")
                b_stop = gr.Button("Stop", elem_id="btn-stop")
                b_rep = gr.Button("Repeat status (R)", elem_id="btn-repeat")
                msg = gr.Textbox(label="Messages", interactive=False)
        with gr.Accordion("Developer diagnostics", open=False):
            diag = gr.JSON(label="Measured telemetry (live)")
        local = gr.Markdown(elem_id="footer-note", value="Local execution: YOLO11n + MediaPipe + audio on-device; network only used for optional local LM Studio at 127.0.0.1.")

        def select(c):
            engine.select_target(c); return f"Looking for {c}…"

        def confirm(i):
            return "Locked. Press Start." if engine.confirm_candidate(int(i)) else "Nothing to confirm."

        def vlm_choose(request, c):
            if engine.state != AMBIGUOUS:
                return "Description matching is only used when several candidates are found."
            idx, info = vlm.choose(engine.cands_frame, engine.cands, request or c)
            how = info.get("method", "?")
            if idx is None:
                return f"No automatic choice ({info.get('error') or info.get('vlm_attempt')}). Choose a candidate number manually."
            engine.confirm_candidate(idx)
            extra = f", model {info['model']}, tokens {info.get('usage')}" if info.get("model") else " (model-free phrase/colour match, not a VLM)"
            return f"Chose candidate {idx} via {how} in {info['latency_s']}s{extra}. Please confirm visually before Start."

        def start():
            ok = engine.start(); audio.say("Guiding") if ok else None
            return "Guidance started." if ok else "Select and lock a target first."

        def pause():
            engine.pause(); return "Paused."

        def stop():
            engine.stop(); return "Stopped."

        def repeat():
            t = engine.status_text(); audio.say(t, cooldown=0); return t

        b_sel.click(select, cls, msg); b_conf.click(confirm, cand, msg); b_vlm.click(vlm_choose, [req, cls], msg)
        b_start.click(start, None, msg); b_pause.click(pause, None, msg); b_stop.click(stop, None, msg)
        b_rep.click(repeat, None, msg)

        def tick():
            f = engine.overlay
            s = engine.summary()
            d = {"state": engine.state, "hand_impl": engine.hand.name, "imgsz": engine.cfg.imgsz,
                 "rss_mb_process": round(proc.memory_info().rss / 1e6), "audio": audio.stats(), **s}
            st = engine.state
            big = {"IDLE": "Select a target", "ACQUIRING": "Looking for target…", "AMBIGUOUS": "Several matches — choose one",
                   "PAUSED": "Ready — press Start", "GUIDING": (engine.g.direction.upper() if engine.g.valid else "GUIDING"),
                   "ALIGNED": "ALIGNED (projected)", "OCCLUDED": "Target hidden — last known only",
                   "LOST": "TRACKING LOST — guidance stopped"}.get(st, st)
            sub = html.escape(engine.reason)
            bn = (f'<div class="st-{st}" role="status" aria-live="polite" style="border-radius:14px;padding:10px 14px;'
                  f'font-size:2.4rem;font-weight:800;line-height:1.15">{html.escape(big)}'
                  f'<div style="font-size:1.1rem;font-weight:500;margin-top:6px;opacity:.95">{sub}</div></div>')
            return (None if f is None else cv2.cvtColor(f, cv2.COLOR_BGR2RGB)), engine.status_text(), d, bn

        t = gr.Timer(0.1)
        t.tick(tick, None, [img, status, diag, banner])
    demo._reach_head, demo._reach_css = head, css
    return demo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0"); ap.add_argument("--imgsz", type=int, default=320)
    ap.add_argument("--no-mirror", action="store_true"); ap.add_argument("--port", type=int, default=7860)
    a = ap.parse_args()
    src = int(a.source) if a.source.isdigit() else a.source
    isfile = isinstance(src, str) and src != "browser"
    cfg = Config(source=src, imgsz=a.imgsz, mirror=not a.no_mirror and not isfile)
    audio = AudioCursor()
    engine = Engine(cfg, audio=audio).begin()
    try:
        d = build(engine, audio)
        d.launch(server_name="127.0.0.1", server_port=a.port, share=False, head=d._reach_head, css=d._reach_css)
    finally:
        out = {"note": "LIVE session telemetry (real camera, real hand, real audio)", "imgsz": cfg.imgsz, "source": str(src),
               "hand_impl": engine.hand.name, "peak_rss_mb_process": round(psutil.Process().memory_info().rss / 1e6),
               "engine": engine.summary(), "audio": audio.stats(), "state_log": [s for _, s in engine.log]}
        os.makedirs("evidence", exist_ok=True)
        fn = f"evidence/live_{time.strftime('%H%M%S')}.json"
        json.dump(out, open(fn, "w"), indent=1); print("wrote", fn)
        engine.shutdown(); audio.close()


if __name__ == "__main__":
    main()
