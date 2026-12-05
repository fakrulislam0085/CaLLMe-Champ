r"""SafePlate - step 1: live bite / sip counter with a pacing rule.

YOLO11n-pose finds the wrists and the nose. Plain code decides:
  - wrist comes near the mouth for 0.3-4 s, then leaves  -> one "event"
  - a bottle or cup near that wrist during the event     -> SIP, otherwise BITE
  - a new bite less than MIN_GAP_S after the last one    -> "too fast" warning
  - BITES_PER_SIP bites without a sip                     -> drink reminder

Run (from the hack folder):
  .venv-focoos\Scripts\python.exe hack_day\safeplate\bite_test.py
Self-test of the rules, no camera:
  .venv-focoos\Scripts\python.exe hack_day\safeplate\bite_test.py --selftest
"""
import os
import sys
import time

os.environ["POLARS_SKIP_CPU_CHECK"] = "1"  # needed on Snapdragon, before gradio/ultralytics

# --- rules (a therapist would set these; example values for the demo) ---
NEAR = 0.8           # wrist-to-nose distance, in shoulder widths, that counts as "at the mouth"
MIN_EVENT_S = 0.0    # a fast bite can show in one frame only, so no minimum
MAX_EVENT_S = 4.0    # longer = resting the chin on the hand, not eating
MIN_GAP_S = 15       # wait at least this long between two bites
BITES_PER_SIP = 3    # remind to drink after this many bites without a sip
END_GAP_S = 0.7      # the event ends only after the hand/cup is away this long (boxes flicker)
NEED_UTENSIL = False # set by the meal mode in the app: True = spoon/fork meal, False = finger food
MIN_BELOW_NOSE = 0.15  # a bite: the wrist is BELOW the nose by at least this many shoulder widths
                       # (hand at the forehead/eyes keeps the wrist at nose level or higher)


class Meal:
    """Keeps the counts for one meal. No camera here, so it can be tested alone."""

    def __init__(self):
        self.bites, self.sips, self.too_fast = 0, 0, 0
        self.last_bite = None          # time of the last bite
        self.bites_since_sip = 0
        self.near_since = None         # when the wrist arrived at the mouth
        self.last_near = None          # last frame the wrist/cup was at the mouth
        self.saw_drink = False         # bottle/cup near the wrist during this event
        self.saw_utensil = False       # spoon/fork near the mouth during this event
        self.message = "Start eating"

    def update(self, now, near, holding_drink, holding_utensil=False):
        """Call once per frame. near: wrist at the mouth? holding_drink / holding_utensil: seen there?"""
        if near:
            if self.near_since is None:
                self.near_since, self.saw_drink, self.saw_utensil = now, False, False
            self.last_near = now
            self.saw_drink |= holding_drink
            self.saw_utensil |= holding_utensil
            return
        if self.near_since is None or now - self.last_near < END_GAP_S:
            return                     # nothing going on, or only a short flicker
        duration, self.near_since = self.last_near - self.near_since, None   # the event is over
        if not MIN_EVENT_S <= duration <= MAX_EVENT_S:
            return
        if self.saw_drink:
            self.sips += 1
            self.bites_since_sip = 0
            self.message = "Sip - good"
            return
        if NEED_UTENSIL and not self.saw_utensil:
            self.message = "Hand at face, no spoon - not counted"
            return
        if self.last_bite is not None and now - self.last_bite < MIN_GAP_S:
            self.too_fast += 1
            self.message = "TOO FAST - chew and swallow first"
        else:
            self.message = "Bite"
        self.bites += 1
        self.bites_since_sip += 1
        self.last_bite = now
        if self.bites_since_sip >= BITES_PER_SIP:
            self.message += " - time for a sip of water"

    def wait_left(self, now):
        """Seconds until the next bite is OK (0 = OK now)."""
        return 0 if self.last_bite is None else max(0, MIN_GAP_S - (now - self.last_bite))


def selftest():
    m = Meal()
    def gesture(start, length=1.0, drink=False):       # wrist at the mouth from start for `length` s
        m.update(start, True, drink)
        m.update(start + length, True, drink)
        m.update(start + length + 1, False, False)       # away for 1 s > END_GAP_S -> event ends
    m.update(-10, True, True); m.update(-9.8, False, False); m.update(-9.6, True, True)   # flicker
    m.update(-9, True, True); m.update(-8, False, False)
    assert m.sips == 1, m.sips                         # one sip, not two
    m = Meal()
    gesture(0)                         # bite 1
    gesture(5)                         # bite 2, only 5 s later -> too fast
    assert (m.bites, m.too_fast) == (2, 1), (m.bites, m.too_fast)
    gesture(30)                        # bite 3 -> drink reminder
    assert "sip" in m.message, m.message
    gesture(40, drink=True)            # sip resets the reminder
    assert (m.sips, m.bites_since_sip) == (1, 0)
    gesture(60, length=8)              # chin resting 8 s -> ignored
    assert m.bites == 3, m.bites
    m.update(80, True, False); m.update(81, False, False)   # fast bite seen in one frame only
    assert m.bites == 4, m.bites
    print("selftest OK")


if __name__ == "__main__" and "--selftest" in sys.argv:
    selftest()
    sys.exit()

import cv2
import gradio as gr
import numpy as np
from ultralytics import YOLO

HERE = os.path.dirname(os.path.abspath(__file__))
def weights(name):
    """Use a local copy next to this folder if there is one, else let ultralytics download it once."""
    local = os.path.join(HERE, "..", name)
    return local if os.path.exists(local) else name


pose = YOLO(weights("yolo11n-pose.pt"))
det = YOLO(weights("yolo11n.pt"))
DRINKS = [39, 41]    # COCO class ids: 39 bottle, 41 cup
UTENSILS = [42, 44]  # 42 fork, 44 spoon
IMG = 320            # smaller = faster
meal = Meal()


def wrist_info(frame_bgr):
    """Returns (closest wrist-to-nose distance in shoulder widths, that wrist's xy, nose xy,
    shoulder width in px, annotated frame). Only the biggest person = the one at the camera."""
    r = pose(frame_bgr, imgsz=IMG, verbose=False)[0]
    if r.keypoints is None or len(r.keypoints) == 0 or r.keypoints.conf is None:
        return None, None, None, None, frame_bgr.copy()
    x1, y1, x2, y2 = r.boxes.xyxy.numpy().T
    me = int(np.argmax((x2 - x1) * (y2 - y1)))   # people behind you are smaller
    img = r[me:me + 1].plot(boxes=False)          # draw only you
    xy, conf = r.keypoints.xy[me].numpy(), r.keypoints.conf[me].numpy()
    nose, l_sh, r_sh, l_wr, r_wr = 0, 5, 6, 9, 10                       # COCO keypoint indexes
    if conf[nose] < 0.5 or conf[l_sh] < 0.5 or conf[r_sh] < 0.5:
        return None, None, None, None, img
    shoulder_w = np.linalg.norm(xy[l_sh] - xy[r_sh]) or 1.0
    best = None
    for w in (l_wr, r_wr):
        if (xy[w][1] - xy[nose][1]) / shoulder_w < MIN_BELOW_NOSE:
            continue         # wrist not below the nose (image y grows downwards): forehead, eyes, hair
        if conf[w] >= 0.3:   # shortcut: low threshold because the wrist is often half hidden at the mouth
            d = np.linalg.norm(xy[w] - xy[nose]) / shoulder_w
            if best is None or d < best[0]:
                best = (d, xy[w])
    if best is None:
        return None, None, xy[nose], shoulder_w, img
    return best[0], best[1], xy[nose], shoulder_w, img


DET_EVERY = 3        # run the cup/bottle detector on 1 frame in 3, keep its boxes in between
_frame_no, _boxes = 0, []
last_drink = 0.0     # last time a cup/bottle was seen at the mouth


def drink_at_mouth(frame_bgr, points, shoulder_w, img):
    """(cup/bottle at the mouth or wrist?, spoon/fork there?). Draws every box it finds."""
    global _frame_no, _boxes
    if _frame_no % DET_EVERY == 0:   # cups move slowly, the hand fast: give the time to pose
        r = det(frame_bgr, imgsz=IMG, classes=DRINKS + UTENSILS, conf=0.25, verbose=False)[0]
        _boxes = list(zip(r.boxes.xyxy.numpy(), r.boxes.cls.numpy()))
    _frame_no += 1
    drink = utensil = False
    for (x1, y1, x2, y2), c in _boxes:
        cv2.rectangle(img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 160, 255), 3)
        cv2.putText(img, det.names[int(c)], (int(x1), int(y1) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 160, 255), 2)
        close = any(p is not None and shoulder_w and
                    np.hypot(p[0] - np.clip(p[0], x1, x2), p[1] - np.clip(p[1], y1, y2)) < 1.0 * shoulder_w
                    for p in points)   # the box reaches the mouth/wrist area
        if int(c) in DRINKS:
            drink |= close
        else:
            utensil |= close
    return drink, utensil


def process(frame):
    if frame is None:
        return None, ""
    start = time.time()
    bgr = frame[..., ::-1]                      # Gradio gives RGB, YOLO expects BGR
    d, wrist_xy, nose_xy, shoulder_w, img = wrist_info(bgr)
    global last_drink
    now = time.time()
    drinking, spoon = drink_at_mouth(bgr, [nose_xy, wrist_xy], shoulder_w, img)
    if drinking:
        last_drink = now
    drink_recent = now - last_drink < 1.0   # the cup box flickers: remember it for 1 s
    near = (d is not None and d < NEAR) or drinking   # a cup at the mouth hides the wrist: count it too
    meal.update(now, near, drink_recent, spoon)
    cup_seen = any(int(c) in DRINKS for _, c in _boxes)
    fps = 1 / (time.time() - start)
    wait = meal.wait_left(time.time())
    colour = (0, 0, 255) if "FAST" in meal.message else (237, 58, 124)
    lines = [f"{fps:.0f} FPS   wrist-mouth: {'-' if d is None else f'{d:.2f}'} (near < {NEAR})   "
             f"cup seen: {'yes' if cup_seen else 'no'}{' AT MOUTH' if drinking else ''}",
             f"bites {meal.bites}  sips {meal.sips}  too fast {meal.too_fast}",
             f"next bite: {'OK' if wait == 0 else f'wait {wait:.0f} s'}",
             meal.message]
    cv2.putText(img, lines[0], (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, 2)   # debug line on the video
    return img[..., ::-1].copy(), meal_card(wait)


def meal_card(wait):
    """The meal status as a framed Markdown card: big numbers first, then the one thing to do now."""
    if "FAST" in meal.message:
        now_line = f"### 🛑 Slow down: chew and swallow first · next bite in **{wait:.0f} s**"
    elif "sip" in meal.message.lower() and "Sip - good" not in meal.message:
        now_line = "### 💧 Time for a sip of water"
    elif wait > 0:
        now_line = f"### ⏳ Next bite in **{wait:.0f} s**"
    else:
        now_line = "### ✅ Ready for the next bite"
    return (f"{now_line}\n\n"
            f"| 🍽️ Bites | 💧 Sips | 🛑 Too fast |\n|:-:|:-:|:-:|\n"
            f"| **{meal.bites}** | **{meal.sips}** | **{meal.too_fast}** |\n\n"
            f"Last event: {meal.message}")


def reset(mode):
    global meal, NEED_UTENSIL
    NEED_UTENSIL = mode.startswith("Spoon")
    meal = Meal()
    return f"### ✅ New meal started\n\nEating with: **{mode}**. Start the camera on the left."


sys.path.insert(0, HERE)   # gradio's reload mode does not add this folder by itself
import plate  # noqa: E402


BADGE = {"AVOID": "🔴 **Avoid**", "CHECK": "🟡 **Ask first**", "OK": "🟢 OK"}


def check_plate(path):
    """Generator: shows a 'working' message first, because Gemma takes about a minute on this CPU."""
    if path is None:
        yield "Take or upload a photo of the plate first."
        return
    yield "### ⏳ Gemma is looking at the plate…\n\nThis takes about a minute on a laptop CPU, with no internet."
    foods, s_vlm, err = plate.read_plate(path)
    if err:
        yield f"### ⚠️ Could not read the plate\n\n{err}. Take the photo again, closer and in good light."
        return
    rows = plate.decide(foods)
    text, s_llm = plate.explain(rows)
    table = "| Food | Therapist's list | Why | Instead |\n|---|---|---|---|\n" + "\n".join(
        f"| {n} | {BADGE[v]} | {why} | {alt} |" for n, v, why, alt in rows)
    yield (f"### {text}\n\n{table if rows else ''}\n\n"
           f"<small>Gemma 3 4B read the plate in {s_vlm:.0f} s · "
           f"Qwen 2.5 3B wrote the sentence in {s_llm:.1f} s · the verdicts come from code, not from the models</small>")


THEME = gr.themes.Soft(primary_hue="violet", radius_size="lg",
                       font=["Plus Jakarta Sans", "ui-sans-serif", "system-ui", "sans-serif"]).set(
    block_info_text_color="#4B5563")   # readable hint text on a light projector too
CSS = ".card {min-height: 230px} .card table {width: 100%}"

with gr.Blocks(title="SafePlate", theme=THEME, css=CSS) as demo:
    gr.Markdown("# 🍽️ SafePlate\n**A pacing coach for people with swallowing difficulties (dysphagia), "
                "after a stroke or with Parkinson's.** It reminds them of their therapist's rules at every meal "
                "at home. Everything runs on this laptop: the camera image never leaves it.")
    with gr.Tab("1 · Check the plate"):
        with gr.Row(equal_height=True):
            with gr.Column():
                photo = gr.Image(sources=["webcam", "upload"], type="filepath", height=320,
                                 label="Photo of the plate")
                check_btn = gr.Button("Check my plate", variant="primary")
            plate_card = gr.Markdown("The therapist's verdict for each food will appear here.",
                                     container=True, padding=True, elem_classes="card")
        check_btn.click(check_plate, photo, plate_card)
    with gr.Tab("2 · Eat"):
        with gr.Row():
            mode = gr.Radio(["Spoon / fork", "Hands (finger food)"], value="Hands (finger food)",
                            label="This meal is eaten with", scale=3)
            new_btn = gr.Button("New meal", scale=1)
        with gr.Row(equal_height=True):
            cam = gr.Image(sources=["webcam"], type="numpy", streaming=True, height=320, label="Camera")
            out = gr.Image(height=320, label="What the model sees (only you, never saved)")
        status = gr.Markdown("### Press the camera button, then eat as usual.\n\n"
                             "Bring food to your mouth for a bite, a cup or bottle for a sip.",
                             container=True, padding=True)
        new_btn.click(reset, mode, status)
        mode.change(reset, mode, status)
        cam.stream(process, cam, [out, status], stream_every=0.1, time_limit=600)
    with gr.Tab("3 · Why SafePlate"):
        gr.Markdown(open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
                    if os.path.exists(os.path.join(HERE, "README.md")) else "")

if __name__ == "__main__":
    demo.launch()
