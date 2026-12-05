r"""SafePlate - live pacing coach + plate check (Gradio app).

Live part: YOLO11n-pose (wrists, nose, shoulders) + YOLO11n (cup/spoon, 1 frame in 3) -> safeplate.vision -> Obs
-> safeplate.pacing.Meal (a state machine: no models, no wall clock). No language model runs in the camera loop.
The numbers are ESTIMATED hand-to-mouth / cup-to-mouth gestures, not swallows and not proof of eating.

Run:   python bite_test.py               # http://127.0.0.1:7860 (SAFEPLATE_PORT to change)
Test:  python bite_test.py --selftest    # pacing + geometry tests, no camera, no models
"""
import atexit
import collections
import inspect
import os
import shutil
import sys
import tempfile
import threading
import time

os.environ["POLARS_SKIP_CPU_CHECK"] = "1"  # needed on Snapdragon, before gradio/ultralytics
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# --- care-plan values (a therapist would set these; EXAMPLE values for the demo) ---
MIN_GAP_S = 15       # suggested minimum time between two bites
BITES_PER_SIP = 3    # drink reminder after this many gestures without a cup gesture (0 = off)


def selftest():
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromNames(["safeplate.tests.test_pacing", "safeplate.tests.test_vision",
                                                           "safeplate.tests.test_render"])
    res = unittest.TextTestRunner(verbosity=0).run(suite)
    if not res.wasSuccessful():
        sys.exit(1)
    print("selftest OK")


if __name__ == "__main__" and "--selftest" in sys.argv:
    selftest()
    sys.exit()

if os.environ.get("SAFEPLATE_ALLOW_NET") != "1":   # offline proof: block + log outside hosts
    import offline_guard  # noqa: E402
    offline_guard.install("app")

# Gradio keeps uploaded photos in its cache: put it in a private folder that is deleted on exit
_TMP = tempfile.mkdtemp(prefix="safeplate_")
os.environ.setdefault("GRADIO_TEMP_DIR", _TMP)
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
atexit.register(shutil.rmtree, _TMP, ignore_errors=True)

import gradio as gr  # noqa: E402

import plate  # noqa: E402
import speak  # noqa: E402  (offline voice)
from safeplate import render  # noqa: E402
from safeplate.pacing import Meal, PacingConfig  # noqa: E402
from safeplate.vision import FrameState, Perception, PerceptionUnavailable  # noqa: E402

SPEAK = True
SAY_FAST = "Slow down. Chew and swallow first."
SAY_SIP = "Time for a sip of your drink."
speak.warm([SAY_FAST, SAY_SIP])


def set_speak(on):
    global SPEAK
    SPEAK = bool(on)


# --- shared models (loaded on first Start, never downloaded) and per-meal sessions -----------------------
_PERC, _PERC_ERR, _PERC_LOCK = None, None, threading.Lock()


def get_perception():
    """-> (Perception or None, error text or None). A missing weight file is a status message, not a crash."""
    global _PERC, _PERC_ERR
    with _PERC_LOCK:
        if _PERC is None and _PERC_ERR is None:
            try:
                import numpy as np
                p = Perception().load()
                p.observe(np.zeros((240, 320, 3), np.uint8), time.monotonic(), FrameState(), draw=False)   # warm-up
                p.calls = {"pose": 0, "det": 0}
                _PERC = p
            except PerceptionUnavailable as e:
                _PERC_ERR = str(e)
            except Exception as e:   # ultralytics/torch problem: same, a message
                _PERC_ERR = f"Tracking could not start ({type(e).__name__}: {e})"
        return _PERC, _PERC_ERR


class Session:
    """Everything that belongs to ONE meal in ONE browser tab."""

    def __init__(self, mode):
        self.cfg = PacingConfig(min_gap_s=MIN_GAP_S, sip_after_bites=BITES_PER_SIP,
                                require_utensil=mode.startswith("Spoon"))
        self.meal, self.fs = Meal(self.cfg), FrameState()
        self.state = "idle"            # idle | running | paused | ended
        self.lat = collections.deque(maxlen=300)
        self.frames = 0
        self.sip_spoken = False
        self.error = None


def start(mode, sess):
    perc, err = get_perception()
    sess = Session(mode)
    if err:
        sess.error = err
        return sess, render_live(sess), "", gr.update()
    sess.state = "running"
    return sess, render_live(sess), "", gr.update()


def render_live(sess):
    if sess is None:
        return render.live_html(None, "idle", time.monotonic())
    if sess.error:
        return (f'<div class="sp-banner sp-alert" role="status">Tracking unavailable<small>{sess.error}</small></div>')
    return render.live_html(sess.meal, sess.state, time.monotonic())


def pause_resume(sess):
    if sess is None or sess.state not in ("running", "paused"):
        return sess, render_live(sess)
    now = time.monotonic()
    if sess.state == "running":
        sess.meal.pause(now)
        sess.state = "paused"
    else:
        sess.meal.resume(now)
        sess.state = "running"
    return sess, render_live(sess)


def end_meal(sess):
    if sess is None:
        return sess, render_live(sess), render.summary_html(None)
    sess.meal.tick(time.monotonic())
    sess.state = "ended"
    return sess, render_live(sess), render.summary_html(sess.meal)


def process(frame, sess, show_overlay):
    """One camera frame. Only does work while a meal is running; always uses the newest frame."""
    if frame is None or sess is None or sess.state != "running" or _PERC is None:
        return gr.update(), gr.update(), sess
    t0 = time.monotonic()
    obs, img = _PERC.observe(frame, t0, sess.fs, draw=bool(show_overlay))
    before = sess.meal.too_fast
    sess.meal.update(obs)
    sess.frames += 1
    p = sess.meal.pacing(t0)
    if SPEAK and sess.meal.too_fast > before:
        speak.say(SAY_FAST)
    due = p.get("sip_reminder_due", False)
    if SPEAK and due and not sess.sip_spoken:
        speak.say(SAY_SIP)
    sess.sip_spoken = due
    sess.lat.append(time.monotonic() - t0)
    return (img if img is not None else gr.update()), render.live_html(sess.meal, sess.state, time.monotonic()), sess


def tick(sess):
    """Timer, 1 per second: notices a stalled or disconnected camera even when no frames arrive."""
    if sess is None or sess.state != "running":
        return gr.update(), gr.update()
    sess.meal.tick(time.monotonic())
    return render.live_html(sess.meal, sess.state, time.monotonic()), diagnostics(sess)


def diagnostics(sess):
    lat = sorted(sess.lat) if sess else []
    q = (lambda f: round(lat[min(len(lat) - 1, int(f * len(lat)))] * 1000, 1)) if lat else (lambda f: None)
    return {"frames_processed": sess.frames if sess else 0, "latency_ms_p50": q(0.5), "latency_ms_p95": q(0.95),
            "model_calls": dict(_PERC.calls) if _PERC else {},
            "tracking_quality_now": sess.meal.quality if sess else None,
            "events_log_last5": sess.meal.events[-5:] if sess else []}


def check_plate(path):
    """Generator. Never raises: every model problem becomes an explicit state card (see safeplate.render)."""
    if path is None:
        yield render.plate_html({"error": "cannot open the photo (no photo given)"})
        return
    yield render.plate_working(plate.OLLAMA_MODEL if plate.pick_backend() == "ollama" else plate.LM_VLM)
    try:
        res = plate.check(path)
    except Exception as e:   # plate.check never raises; belt and braces
        res = {"error": f"unexpected error ({type(e).__name__})", "rows": []}
    st = render.plate_status(res)
    if SPEAK:
        speak.say({render.REVIEW_REQUIRED: "Review needed. Please check each food against your care plan.",
                   render.INCOMPLETE: "Some information is missing. Please review each food.",
                   render.CONFLICTING: "The photo reading is inconsistent. Please review each food."}.get(
                       st, "I can't check this plate. Please take the photo again."))
    load = f" (incl. {res['load_seconds']:.0f} s model loading)" if res.get("load_seconds") else ""
    stats = "" if res.get("error") else f"Plate read: {plate.stats_line(res)}{load}. The checks come from code, not from the model."
    yield render.plate_html(res, stats)


def theme_kwargs():
    t = gr.themes.Soft(primary_hue="blue", radius_size="lg",
                       font=["system-ui", "Segoe UI", "sans-serif"], font_mono=["ui-monospace", "Consolas", "monospace"])
    return {"theme": t, "css": render.CSS, "js": FIT_JS}


# Light theme, and scale the whole page to big screens and projectors (same fix as Arif's LabelGuard).
FIT_JS = """
() => {
  document.body.classList.remove('dark');
  const u = new URL(window.location.href);
  if (u.searchParams.get('__theme') !== 'light') { u.searchParams.set('__theme', 'light'); window.location.replace(u.href); return; }
  const fit = () => {
    const z = Math.max(1, Math.min(window.innerWidth / 1300, window.innerHeight / 900, 2.6));
    document.body.style.zoom = z.toFixed(3);
  };
  fit(); window.addEventListener('resize', fit);
}
"""


_KW = theme_kwargs()
_BLOCKS_TAKES_THEME = "theme" in inspect.signature(gr.Blocks.__init__).parameters   # Gradio 5: yes, 6: moved to launch()

with gr.Blocks(title="SafePlate", analytics_enabled=False, delete_cache=(120, 900),
               **(_KW if _BLOCKS_TAKES_THEME else {})) as demo:
    sess_state = gr.State(None)
    gr.Markdown("# SafePlate\n**An experimental meal-observation and pacing-support aid for people with swallowing "
                "difficulties and their carers.** It runs on this computer; the camera image is not sent anywhere or saved.")
    gr.HTML('<div class="sp-banner sp-muted">SafePlate cannot see swallowing, cannot tell whether food was eaten, and does not '
            "judge whether food is suitable. Counts are camera-based estimates. It does not replace your care plan or clinician.</div>")
    speak_box = gr.Checkbox(value=True, label="Speak reminders (offline voice)")
    with gr.Tab("1 · Before the meal"):
        with gr.Row(equal_height=True):
            with gr.Column():
                photo = gr.Image(sources=["webcam", "upload"], type="filepath", height=320, label="Photo of the plate")
                check_btn = gr.Button("Look at my plate", variant="primary")
            plate_card = gr.HTML('<div class="sp-banner sp-muted">The model\'s observations will appear here, '
                                 "to be reviewed against your care plan.</div>")
        check_btn.click(check_plate, photo, plate_card)
        speak_box.change(set_speak, speak_box, None)
    with gr.Tab("2 · During the meal"):
        with gr.Row():
            mode = gr.Radio(["Spoon / fork", "Hands (finger food)"], value="Hands (finger food)", label="This meal is eaten with", scale=3)
            overlay = gr.Checkbox(value=True, label="Show tracking overlay", scale=1)
        with gr.Row():
            start_btn = gr.Button("Start meal", variant="primary")
            pause_btn = gr.Button("Pause / resume")
            end_btn = gr.Button("End meal and show summary")
        with gr.Row(equal_height=True):
            cam = gr.Image(sources=["webcam"], type="numpy", streaming=True, height=320, label="Camera")
            out = gr.Image(height=320, label="What the tracker sees (only you, never saved)")
        status = gr.HTML(render.live_html(None, "idle", 0))
    with gr.Tab("3 · After the meal"):
        summary = gr.HTML(render.summary_html(None))
    with gr.Accordion("Developer diagnostics (measured live)", open=False):
        diag = gr.JSON(label="Per-frame latency, model calls, tracking state")
    with gr.Tab("About"):
        # the README's diagram line is for GitHub; the in-app Markdown cannot load the local image
        gr.Markdown("\n".join(l for l in open(os.path.join(HERE, "README.md"), encoding="utf-8").read().splitlines()
                              if not l.startswith("![")) if os.path.exists(os.path.join(HERE, "README.md")) else "")

    start_btn.click(start, [mode, sess_state], [sess_state, status, summary, out])
    pause_btn.click(pause_resume, sess_state, [sess_state, status])
    end_btn.click(end_meal, sess_state, [sess_state, status, summary])
    cam.stream(process, [cam, sess_state, overlay], [out, status, sess_state], stream_every=0.1, time_limit=None,
               concurrency_limit=1, concurrency_id="infer", show_progress="hidden")
    gr.Timer(1.0).tick(tick, sess_state, [status, diag])

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=int(os.environ.get("SAFEPLATE_PORT", "7860")), share=False,
                show_error=False, **({} if _BLOCKS_TAKES_THEME else _KW))
