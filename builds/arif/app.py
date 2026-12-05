"""LabelGuard - offline allergen label checker (hackathon prototype).

Run:  python app.py      then open http://127.0.0.1:7860
Works with Wi-Fi off: local model (LM Studio), local fonts, no analytics.
"""
from __future__ import annotations

import html
import os
import re

# keep Gradio from phoning home, and keep local calls off any system proxy
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
os.environ.setdefault("no_proxy", "127.0.0.1,localhost")

import gradio as gr  # noqa: E402

from allergens import ALLERGENS  # noqa: E402
from check import check_photo, label_of  # noqa: E402
from reader import DEFAULT_MODEL, LM_URL  # noqa: E402
from speak import _DIR as TTS_DIR  # noqa: E402
from speak import speak_to_wav  # noqa: E402

DEFAULT_PROFILE = ["milk", "nuts", "gluten"]
CHOICES = [(v["label"], k) for k, v in ALLERGENS.items()]

SYMBOLS = {"contains": "✖", "traces": "⚠", "none_found": "○", "retake": "↻",
           "idle": "", "busy": "…"}

CSS = """
/* ---- page: light, centred, scales up on big screens ---- */
footer { display: none !important; }
body, gradio-app, .gradio-container { background: #F4F2EC !important; }
.gradio-container { max-width: none !important; width: 100% !important; margin: 0 auto !important;
                    padding: 28px 32px 48px !important; color: #14171C;
                    font-family: "Segoe UI", system-ui, -apple-system, Arial, sans-serif; }
.gradio-container .main, .gradio-container .wrap, .gradio-container .contain { max-width: none !important; }
#lg-wrap { width: min(1480px, 100%); margin: 0 auto !important; gap: 40px !important; align-items: flex-start; }

/* ---- header ---- */
#lg-head { width: min(1480px, 100%); margin: 0 auto 22px auto !important; padding: 0 !important; border: none !important;
           background: transparent !important; overflow: visible !important; }
#lg-head * { overflow: visible !important; }
.lg-header h1 { font-size: 44px; line-height: 1.2; font-weight: 800; letter-spacing: -0.02em; margin: 0; color: #14171C; }
.lg-header p { font-size: 20px; line-height: 1.4; margin: 4px 0 0 0; color: #3D4450; }
.lg-step, .lg-step * { overflow: visible !important; }
.lg-step p { font-size: 15px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
             color: #5A6170; margin: 0 0 2px 0; }

/* ---- left column: profile + photo ---- */
#lg-left > .form, #lg-left .block { border-color: #D8D3C6 !important; }
#lg-allergens, #lg-custom, #lg-photo, #lg-speak { background: #FFFFFF !important; border: 1px solid #D8D3C6 !important;
             border-radius: 12px !important; box-shadow: none !important; }
#lg-allergens .wrap { gap: 10px !important; }
#lg-allergens label { background: #F4F2EC !important; border: 1.5px solid #C9C3B4 !important; border-radius: 999px !important;
             padding: 8px 16px !important; color: #14171C !important; }
#lg-allergens label.selected, #lg-allergens label:has(input:checked) { background: #14171C !important; border-color: #14171C !important; }
#lg-allergens label.selected span, #lg-allergens label:has(input:checked) span { color: #FFFFFF !important; }
#lg-allergens label span { font-size: 18px; font-weight: 600; color: #14171C; }
#lg-allergens span[data-testid="block-info"], #lg-custom span[data-testid="block-info"] { font-size: 16px !important; color: #3D4450 !important; font-weight: 600; }
#lg-custom textarea, #lg-custom input { font-size: 19px; background: #FFFFFF !important; color: #14171C !important;
             border: 1.5px solid #C9C3B4 !important; border-radius: 8px !important; }
#lg-saved p { font-size: 15px; margin: -2px 0 8px 2px; color: #2F6B3A; font-weight: 600; }
#lg-custom-help p { font-size: 16px; margin: 0 0 6px 2px; color: #5A6170; }
#lg-speak label span { font-size: 17px; color: #14171C; }
#lg-check { font-size: 24px !important; font-weight: 700 !important; min-height: 76px; border-radius: 12px !important;
            background: #14171C !important; color: #FFFFFF !important; border: none !important; }
#lg-check:hover { background: #2B3140 !important; }

/* ---- right column ---- */
#lg-numbers p { font-size: 17px; font-variant-numeric: tabular-nums; color: #3D4450; margin: 2px 2px; }
#lg-transcript textarea { font-size: 18px; line-height: 1.5; background: #FFFFFF !important; color: #14171C !important; }
#lg-note p { font-size: 15px; color: #5A6170; }
#lg-audio { background: #FFFFFF !important; border: 1px solid #D8D3C6 !important; border-radius: 12px !important; }

#lg-verdict { padding: 0 !important; border: none !important; background: transparent !important; }
#lg-verdict > *, #lg-verdict .html-container, #lg-verdict .prose { padding: 0 !important; margin: 0 !important; }
#lg-audio { min-height: 0 !important; }
#lg-audio .empty { min-height: 56px !important; height: 56px !important; }

#lg-photo img { width: 100% !important; height: 100% !important; object-fit: contain !important; }
.lg-busy .lg-line { font-weight: 600; }

/* ---- verdict card: a full-width band says the state in words + a symbol ---- */
.lg-card { border-radius: 16px; overflow: hidden; background: #FFFFFF; color: #14171C; min-height: 300px;
           border: 2px solid #14171C; font-family: "Segoe UI", system-ui, -apple-system, Arial, sans-serif; }
.lg-card .lg-band { display: flex; align-items: center; gap: 18px; padding: 22px 28px; }
.lg-card .lg-symbol { font-size: 54px; line-height: 1; font-weight: 800; min-width: 54px; text-align: center; }
.lg-card .lg-word { font-size: 40px; line-height: 1.1; font-weight: 800; letter-spacing: -0.01em; }
.lg-card .lg-body { padding: 22px 28px 26px 28px; }
.lg-card .lg-line { font-size: 26px; line-height: 1.4; margin: 0 0 12px 0; color: #14171C; }
.lg-card .lg-line b, .lg-card .lg-small b { font-weight: 700; color: inherit !important; }
.lg-card .lg-small { font-size: 19px; line-height: 1.45; margin-top: 10px; color: #3D4450; }
.lg-card .lg-ev { color: #3D4450; font-weight: 400; }

.lg-contains { border-color: #8E1409; }
.lg-contains .lg-band { background: #8E1409; color: #FFFFFF; }
.lg-traces { border-color: #6B4A00; border-style: dashed; }
.lg-traces .lg-band { background: #F6C445; color: #2E2000; }
.lg-none_found { border-color: #1F3A57; }
.lg-none_found .lg-band { background: #1F3A57; color: #FFFFFF; }
.lg-retake { border-color: #4A4A4A; border-style: dotted; border-width: 3px; }
.lg-retake .lg-band { background: #E4E1D8; color: #14171C; }
.lg-idle, .lg-busy { border: 2px dashed #B9B3A4; background: #FBFAF6; display: flex; align-items: center; justify-content: center; }
.lg-idle .lg-body, .lg-busy .lg-body { text-align: center; padding: 40px; }
.lg-idle .lg-line, .lg-busy .lg-line { color: #3D4450; margin: 0; font-size: 24px; }

/* Gradio's own text colour must not override the band text */
.lg-contains .lg-band, .lg-contains .lg-band *, .lg-none_found .lg-band, .lg-none_found .lg-band * { color: #FFFFFF !important; }
.lg-traces .lg-band, .lg-traces .lg-band * { color: #2E2000 !important; }
.lg-retake .lg-band, .lg-retake .lg-band * { color: #14171C !important; }
"""


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def _listing(d: dict) -> str:
    """milk (latte, burro), nuts (nocciole)"""
    parts = []
    for k, words in d.items():
        ev = ", ".join(_e(w) for w in words[:4])
        parts.append(f"<b>{_e(label_of(k))}</b> <span class='lg-ev'>({ev})</span>")
    return ", ".join(parts)


def _card(state: str, word: str, lines=(), small=()) -> str:
    body = "".join(f"<div class='lg-line'>{line}</div>" for line in lines if line)
    body += "".join(f"<div class='lg-small'>{line}</div>" for line in small if line)
    band = ""
    if word:
        band = (f"<div class='lg-band'><div class='lg-symbol' aria-hidden='true'>{SYMBOLS.get(state, '')}</div>"
                f"<div class='lg-word'>{_e(word)}</div></div>")
    return (f"<div class='lg-card lg-{state}' role='status' aria-live='assertive'>{band}"
            f"<div class='lg-body'>{body}</div></div>")


IDLE_CARD = _card("idle", "", lines=["Your verdict appears here.", ], small=["Tick what you must avoid, then add a photo of the ingredients. It is checked straight away."])


def render_card(res: dict) -> str:
    status = res["status"]
    other = ""
    if res.get("other"):
        other = ("Also on the label, not in your list: "
                 + ", ".join(_e(ALLERGENS[k]["label"].lower()) for k in res["other"]))
    if status == "contains":
        lines = ["Contains: " + _listing(res["hits"])]
        if res["traces"]:
            lines.append("May also contain traces of: " + _listing(res["traces"]))
        return _card(status, "NOT SAFE FOR YOU", lines, [other])
    if status == "traces":
        return _card(status, "MAY CONTAIN TRACES",
                     ["Traces of: " + _listing(res["traces"]),
                      "It is not an ingredient, but the maker warns it may be there."], [other])
    if status == "none_found":
        return _card(status, "None of your allergens found",
                     ["That is for the text I could read on this photo.",
                      "It is not a guarantee: check the label yourself if in doubt."], [other])
    why = res["reasons"][0] if res.get("reasons") else ""
    return _card("retake", "CAN'T READ IT",
                 ["Take a closer photo of the ingredients: fill the frame, hold still, avoid glare."],
                 [_e(why)])


def render_numbers(res: dict) -> str:
    read = res.get("read") or {}
    size = read.get("image_size")
    size_txt = f"{size[0]}×{size[1]} px" if size else f"max {read.get('max_side', '?')} px"
    calls = res.get("model_calls", 0)
    return (f"**{res.get('total_seconds', 0):.1f} s** · {calls} model call{'s' if calls != 1 else ''} · "
            f"{res.get('tokens_in', 0)} tokens in / {res.get('tokens_out', 0)} out · "
            f"image {size_txt} · {read.get('model', DEFAULT_MODEL)} · on this laptop")


def render_reasons(res: dict) -> str:
    lines = [f"- {r}" for r in res.get("reasons", [])]
    second = res.get("second")
    if second and not second.get("error"):
        quotes = ", ".join(f'"{q}"' for q in second.get("found") or []) or "nothing"
        lines.append(f"- Second look ({second.get('seconds', 0):.1f} s) quoted: {quotes}")
    if (res.get("read") or {}).get("truncated"):
        lines.append("- The read was cut off before the end of the label.")
    return "**Why**\n\n" + ("\n".join(lines) if lines else "- (no reasons recorded)")


PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state", "profile.json")


def load_profile():
    """The saved allergens and other triggers (stays on this laptop)."""
    import json
    try:
        with open(PROFILE_PATH, encoding="utf-8") as f:
            d = json.load(f)
        allergens = [k for k in d.get("allergens", []) if k in ALLERGENS]
        return allergens, str(d.get("custom", ""))[:300]
    except Exception:
        return DEFAULT_PROFILE, ""


def save_profile(profile, custom_raw=""):
    import json
    import time
    try:
        os.makedirs(os.path.dirname(PROFILE_PATH), exist_ok=True)
        with open(PROFILE_PATH, "w", encoding="utf-8") as f:
            json.dump({"allergens": list(profile or []), "custom": str(custom_raw or "").strip()[:300]}, f,
                      ensure_ascii=False, indent=1)
        return "Saved on this laptop ✓ " + time.strftime("%H:%M:%S")
    except Exception as exc:
        return f"Could not save: {exc}"


def parse_custom(raw) -> list:
    """ "eggplant, kiwi" -> ["eggplant", "kiwi"] (commas, semicolons or new lines)."""
    return [w.strip() for w in re.split(r"[,;\n\r]+", str(raw or "")) if w.strip()][:20]


def run_check(img, profile, custom_raw="", speak_on=True):
    profile = list(profile or [])
    custom = parse_custom(custom_raw)
    if profile or custom:
        save_profile(profile, custom_raw)          # so the list is kept even if the box never lost focus
    if img is None:
        yield (IDLE_CARD, None, "", "", "")
        return
    if not profile and not custom:
        yield (_card("idle", "", ["Tick at least one allergen in <b>My allergens</b>, "
                                  "or type one in <b>My other triggers</b>, first."]),
               None, "", "", "")
        return
    yield (_card("busy", "", ["Reading the label on this laptop…"]), None, "", "", "")
    try:
        res = check_photo(img, profile, custom=custom)
    except Exception as exc:                      # never show a stack trace to the user
        res = {"status": "retake", "title": "CAN'T READ IT",
               "spoken": "Something went wrong. Please try again.",
               "hits": {}, "traces": {}, "other": [], "claims": [],
               "reasons": [f"Internal error: {type(exc).__name__}: {exc}"],
               "read": {}, "second": None, "total_seconds": 0, "tokens_in": 0, "tokens_out": 0,
               "model_calls": 0}
    card = render_card(res)
    numbers = render_numbers(res)
    transcript = (res.get("read") or {}).get("text", "") or "(nothing was read)"
    reasons = render_reasons(res)
    yield card, None, numbers, transcript, reasons          # verdict on screen first
    if not speak_on:
        return
    wav = speak_to_wav(res.get("spoken", ""))                # then the voice (~1 s)
    yield card, wav, numbers, transcript, reasons


FORCE_LIGHT_JS = """
() => {
  const u = new URL(window.location.href);
  if (u.searchParams.get('__theme') !== 'light') { u.searchParams.set('__theme', 'light'); window.location.replace(u.href); return; }
  const fit = () => {
    const z = Math.max(1, Math.min(window.innerWidth / 1560, window.innerHeight / 940, 2.6));
    document.body.style.zoom = z.toFixed(3);
  };
  fit(); window.addEventListener('resize', fit);
}
"""


def build() -> gr.Blocks:
    theme = gr.themes.Base(
        primary_hue=gr.themes.colors.slate,
        neutral_hue=gr.themes.colors.stone,
        text_size=gr.themes.sizes.text_lg,
        radius_size=gr.themes.sizes.radius_md,
        font=["Segoe UI", "system-ui", "-apple-system", "Arial", "sans-serif"],       # system fonts only
        font_mono=["Consolas", "ui-monospace", "Courier New", "monospace"],
    )
    with gr.Blocks(title="LabelGuard", theme=theme, css=CSS, analytics_enabled=False, fill_width=True,
                   js=FORCE_LIGHT_JS) as demo:
        gr.HTML("<div class='lg-header'><h1>LabelGuard</h1>"
                "<p>Photograph a food label. It tells you, out loud, if it has what you must avoid. "
                "Everything runs on this laptop: nothing is sent anywhere.</p></div>", elem_id="lg-head")
        with gr.Row(equal_height=False, elem_id="lg-wrap"):
            with gr.Column(scale=5, min_width=420, elem_id="lg-left"):
                gr.Markdown("1 · What I must avoid", elem_classes="lg-step")
                profile = gr.CheckboxGroup(choices=CHOICES, value=DEFAULT_PROFILE,
                                           label="The 14 allergens EU law makes labels highlight",
                                           elem_id="lg-allergens")
                custom = gr.Textbox(label="My other triggers (the law does not highlight these)",
                                    placeholder="e.g. eggplant, kiwi", lines=1, max_lines=2,
                                    elem_id="lg-custom")
                gr.Markdown("Separate with commas. Common ones are also matched in Italian, "
                            "e.g. eggplant finds melanzane.", elem_id="lg-custom-help")
                saved_note = gr.Markdown("Your list is saved on this laptop and comes back next time.",
                                         elem_id="lg-saved")
                gr.Markdown("2 · The label: upload a photo, or use the webcam and press the round button", elem_classes="lg-step")
                # mirror=False: a mirrored webcam photo has mirrored text, which cannot be read
                image = gr.Image(sources=["upload", "webcam"], type="pil", label="Photo of the ingredients",
                                 height=280, elem_id="lg-photo",
                                 webcam_options=gr.WebcamOptions(
                                     mirror=False,
                                     constraints={"video": {"width": {"ideal": 1920}, "height": {"ideal": 1080}}}))
                speak_on = gr.Checkbox(label="Say the verdict aloud", value=True, elem_id="lg-speak")
                button = gr.Button("Check this label", variant="primary", size="lg", elem_id="lg-check")
            with gr.Column(scale=6, min_width=480, elem_id="lg-right"):
                gr.Markdown("3 · Verdict", elem_classes="lg-step")
                card = gr.HTML(IDLE_CARD, elem_id="lg-verdict")
                numbers = gr.Markdown("", elem_id="lg-numbers")
                with gr.Accordion("What I read on the label", open=False):
                    transcript = gr.Textbox(label="Transcript, word for word from the photo", lines=7,
                                            interactive=False, elem_id="lg-transcript")
                    reasons = gr.Markdown("")
                audio = gr.Audio(label="Spoken verdict (replay)", autoplay=True, interactive=False,
                                 type="filepath", show_download_button=False, elem_id="lg-audio")
                gr.Markdown("Prototype, not a medical device. It can miss things: when in doubt, "
                            "read the label yourself or ask.", elem_id="lg-note")
        outs = [card, audio, numbers, transcript, reasons]
        ins = [image, profile, custom, speak_on]
        def _busy():
            return (_card("busy", "", ["Reading the label on this laptop…"], ["Usually 5 to 12 seconds."]),
                    gr.update(interactive=False))

        def _ready():
            return gr.update(interactive=True)
        # One upload = one check. A new photo (uploaded OR taken with the webcam) is checked straight
        # away; the button only re-checks when pressed. Both triggers share ONE listener, so Gradio's
        # trigger_mode="always_last" applies to both: while a check runs, a second trigger is not
        # started in parallel, only the latest one runs after it (a newer photo is never skipped).
        # The button is also greyed out while a check runs, so pressing it right after an upload
        # cannot queue a duplicate check; concurrency_limit=1 keeps the model to one check at a time.
        # The "Reading…" card appears at once (not queued). No inputs on purpose: with queue=False
        # the photo is not always sent along.
        gr.on([image.change, button.click], _busy, outputs=[card, button], queue=False,
              show_progress="hidden")
        gr.on([image.change, button.click], run_check, inputs=ins, outputs=outs, show_progress="hidden",
              trigger_mode="always_last", concurrency_limit=1, concurrency_id="labelguard_check").then(
            _ready, outputs=button, queue=False, show_progress="hidden")   # .then runs even after an error
        # the profile is saved whenever it changes, and loaded when the page opens
        profile.input(save_profile, inputs=[profile, custom], outputs=saved_note, show_progress="hidden")
        custom.blur(save_profile, inputs=[profile, custom], outputs=saved_note, show_progress="hidden")
        custom.submit(save_profile, inputs=[profile, custom], outputs=saved_note, show_progress="hidden")
        button.click(save_profile, inputs=[profile, custom], outputs=saved_note, show_progress="hidden")
        demo.load(load_profile, outputs=[profile, custom], show_progress="hidden")
    return demo


def _server_hint() -> None:
    import json
    import urllib.request
    url = LM_URL.rsplit("/chat/completions", 1)[0] + "/models"
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=3) as r:
            ids = [m.get("id") for m in json.loads(r.read().decode("utf-8")).get("data", [])]
        state = "is listed" if DEFAULT_MODEL in ids else f"is NOT listed (found: {ids})"
        print(f"[LabelGuard] local model server OK - {DEFAULT_MODEL} {state}")
    except Exception as exc:
        print(f"[LabelGuard] WARNING: no model server at {url} ({exc}). "
              "Start LM Studio's server and load the model; the app will say CAN'T READ IT until then.")


if __name__ == "__main__":
    _server_hint()
    build().launch(server_name="127.0.0.1", server_port=7860, share=False, show_api=False,
                   allowed_paths=[TTS_DIR])
