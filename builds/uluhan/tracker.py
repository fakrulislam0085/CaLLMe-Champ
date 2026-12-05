"""REACH tracker: camera, YOLO target lock, MediaPipe fingertip, deterministic guidance, state machine.

Real-time path only: no LLM/VLM calls here. Semantic acquisition (VLM) lives in app.py and only
produces a candidate index; this engine never blocks on it.
"""
from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).parent
YOLO_W = HERE / "models" / "yolo11n.pt"
HAND_W = HERE / "models" / "hand_landmarker.task"

# --- states -----------------------------------------------------------------
IDLE, ACQUIRING, AMBIGUOUS, GUIDING, OCCLUDED, ALIGNED, LOST, PAUSED = (
    "IDLE", "ACQUIRING", "AMBIGUOUS", "GUIDING", "OCCLUDED", "ALIGNED", "LOST", "PAUSED")

# Demo classes (COCO ids that YOLO11n actually supports)
DEMO_CLASSES = ["cup", "bottle", "cell phone", "book", "bowl", "mouse", "remote", "scissors", "banana", "apple", "orange"]


@dataclass
class Config:
    source: object = 0                 # camera index or video path
    width: int = 640
    height: int = 480
    imgsz: int = 320                   # 640 for baseline
    det_every: int = 1                 # detection cadence (frames)
    conf: float = 0.30
    device: str = "cpu"
    mirror: bool = True                # laptop webcam facing the user: flip so image-right == user-right
    forward_is_up: bool = True         # image-up == "forward" (away from user)
    align_radius: float = 0.06         # normalised distance (fraction of frame width) for alignment
    align_frames: int = 8              # consecutive frames inside radius before ALIGNED
    hand_lost_s: float = 0.25          # hand missing this long -> LOST (audio stops immediately on first miss)
    occl_memory_s: float = 2.0         # last-known target memory
    reacq_iou: float = 0.30            # reacquisition must overlap the last reliable box this much
    miss_grace_s: float = 0.3          # bridge single-frame detector flicker with the last verified box (bounded)
    max_box_age_s: float = 0.5         # never guide from a verified box older than this (detector stalled/failed)
    stale_frame_s: float = 0.5         # no new camera frame for this long -> LOST + silence
    smooth_alpha: float = 0.5          # EMA on fingertip (reset on loss)
    dir_hyst: float = 1.35             # dominant axis must exceed the other by this factor to flip direction


# --- camera ------------------------------------------------------------------
class Camera:
    """Latest-frame buffer in its own thread; obsolete frames are overwritten (no queue)."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.cap = None
        self.lock = threading.Lock()
        self.frame = None
        self.ts = 0.0
        self.seq = 0
        self.running = False
        self.error = None
        self.is_file = isinstance(cfg.source, str)

    def push(self, rgb):
        """Browser-webcam source: frames pushed from the Gradio stream callback (latest-frame slot)."""
        f = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        if self.cfg.mirror:
            f = cv2.flip(f, 1)
        with self.lock:
            self.frame, self.ts, self.seq = f, time.monotonic(), self.seq + 1

    def start(self):
        src = self.cfg.source
        if src == "browser":
            self.running = True
            return self
        self.cap = cv2.VideoCapture(src, cv2.CAP_AVFOUNDATION) if isinstance(src, int) else cv2.VideoCapture(src)
        if not self.cap.isOpened():
            self.error = "camera not available (check macOS camera permission / index)"
            raise RuntimeError(self.error)
        if isinstance(src, int):
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cfg.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cfg.height)
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _loop(self):
        fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        while self.running:
            ok, f = self.cap.read()
            if not ok:
                if self.is_file:  # loop video files
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                self.error = "camera disconnected"
                self.running = False
                break
            if self.cfg.mirror:
                f = cv2.flip(f, 1)
            with self.lock:
                self.frame, self.ts, self.seq = f, time.monotonic(), self.seq + 1
            if self.is_file:
                time.sleep(1 / fps)

    def read(self):
        with self.lock:
            return self.frame, self.ts, self.seq

    def stop(self):
        self.running = False
        time.sleep(0.05)
        if self.cap is not None:
            self.cap.release()


# --- perception --------------------------------------------------------------
class Detector:
    def __init__(self, cfg: Config):
        from ultralytics import YOLO
        self.cfg = cfg
        self.model = YOLO(str(YOLO_W) if YOLO_W.exists() else "yolo11n.pt")
        self.names = self.model.names
        self.model.predict(np.zeros((240, 320, 3), np.uint8), imgsz=cfg.imgsz, device=cfg.device, verbose=False)  # warm-up

    def detect(self, frame, classes=None, imgsz=None):
        r = self.model.predict(frame, imgsz=imgsz or self.cfg.imgsz, conf=self.cfg.conf, device=self.cfg.device, verbose=False)[0]
        out = []
        for b, c, s in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy()):
            name = self.names[int(c)]
            if classes is None or name in classes:
                out.append({"box": [float(v) for v in b], "cls": name, "conf": float(s)})
        return out


class HandTracker:
    """MediaPipe HandLandmarker (tasks API), index fingertip = landmark 8."""
    name = "mediapipe-hand-landmarker/index-fingertip(lm8)"

    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mpp
        from mediapipe.tasks.python import vision
        self.mp = mp
        opts = vision.HandLandmarkerOptions(
            base_options=mpp.BaseOptions(model_asset_path=str(HAND_W)),
            running_mode=vision.RunningMode.VIDEO, num_hands=1,
            min_hand_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.lm = vision.HandLandmarker.create_from_options(opts)
        self._t0 = time.monotonic()
        self._last_ms = -1

    def fingertip(self, frame_bgr):
        """returns (x,y) normalised [0,1] or None"""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
        ms = int((time.monotonic() - self._t0) * 1000)
        ms = max(ms, self._last_ms + 1)
        self._last_ms = ms
        res = self.lm.detect_for_video(img, ms)
        if not res.hand_landmarks:
            return None
        p = res.hand_landmarks[0][8]
        return (float(p.x), float(p.y))


# --- geometry ----------------------------------------------------------------
def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def target_point(box):
    """Reference point: box centre. (Honest note: a bbox centre is not a grasp point.)"""
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


@dataclass
class Guidance:
    valid: bool = False
    dx: float = 0.0      # +right (user frame), normalised by frame width
    dy: float = 0.0      # +forward (user frame), normalised by frame width
    dist: float = 0.0
    direction: str = "none"
    proximity: float = 0.0
    ts: float = 0.0


class Engine:
    def __init__(self, cfg: Config | None = None, audio=None, detector=None, hand=None):
        self.cfg = cfg or Config()
        self.audio = audio
        self.cam = Camera(self.cfg)
        self.det = detector or Detector(self.cfg)
        self.hand = hand or HandTracker()
        self.lock = threading.RLock()
        self.state = IDLE
        self.reason = "select a target"
        self.target_cls = None
        self.cands = []            # candidates for ACQUIRING/AMBIGUOUS
        self.cands_frame = None
        self.box = None            # last reliable target box (pixels)
        self.box_ts = 0.0
        self.box_verified = False
        self.tip = None            # smoothed fingertip px
        self.tip_ts = 0.0
        self.align_n = 0
        self.miss_t = None
        self.direction = "none"
        self.g = Guidance()
        from concurrent.futures import ThreadPoolExecutor
        self._pool = ThreadPoolExecutor(max_workers=1)
        self.want_acquire = False
        self.seen = []
        self.last_acq = 0.0
        self.running = False
        self.overlay = None
        self.stats = {"det_ms": deque(maxlen=300), "hand_ms": deque(maxlen=300), "e2e_ms": deque(maxlen=300),
                      "frame_ms": deque(maxlen=300)}
        self.counters = {"frames": 0, "det_calls": 0, "loss_events": 0, "dropped_frames": 0,
                         "ambiguity_events": 0, "stale_frame_events": 0, "stale_box_events": 0}
        self.log = []              # (t, state) transitions for tests

    # ---- control API (thread-safe) ----
    def select_target(self, cls):
        with self.lock:
            self.target_cls, self.box, self.box_verified, self.cands = cls, None, False, []
            self._set(ACQUIRING, f"looking for '{cls}'")
            self.want_acquire = True
            self._audio_off()

    def confirm_candidate(self, idx):
        with self.lock:
            if self.state != AMBIGUOUS or not (0 <= idx < len(self.cands)):
                return False
            self._lock_on(self.cands[idx])
            return True

    def start(self):
        with self.lock:
            if self.box is None or not self.box_verified:
                return False
            self.align_n = 0
            self._set(GUIDING, "guiding")
            return True

    def pause(self):
        with self.lock:
            if self.state in (GUIDING, OCCLUDED, ALIGNED, LOST):
                self._set(PAUSED, "paused")
                self._audio_off()

    def stop(self):
        with self.lock:
            self.box, self.box_verified, self.target_cls, self.cands = None, False, None, []
            self._set(IDLE, "stopped")
            self._audio_off()

    def status_text(self):
        with self.lock:
            t = self.target_cls or "none"
            g = self.g
            if self.state == GUIDING and g.valid:
                return f"{g.direction}, {'close' if g.proximity > 0.6 else 'far'}"
            return f"{self.state}: {self.reason} (target: {t})"

    # ---- internals ----
    def _set(self, st, reason=""):
        if st != self.state:
            self.log.append((time.monotonic(), st))
            if st == LOST:
                self.counters["loss_events"] += 1
        self.state, self.reason = st, reason

    def _audio_off(self):
        self.g = Guidance()
        if self.audio:
            self.audio.set_mode("off")

    def _lock_on(self, cand):
        self.box, self.box_ts, self.box_verified = cand["box"], time.monotonic(), True
        self.cands = []
        self._set(PAUSED, f"locked on {cand['cls']} — press Start")

    def begin(self):
        self.cam.start()
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def shutdown(self):
        self.running = False
        time.sleep(0.1)
        self._pool.shutdown(wait=False)
        self._audio_off()
        self.cam.stop()

    def _timed_detect(self, frame, cls):
        td = time.perf_counter()
        d = self.det.detect(frame, classes={cls})
        self.stats["det_ms"].append((time.perf_counter() - td) * 1000)
        self.counters["det_calls"] += 1
        return d

    def _acquire(self, frame):
        alld = self.det.detect(frame)
        self.counters["det_calls"] += 1
        dets = [d for d in alld if d["cls"] == self.target_cls]
        dets.sort(key=lambda d: -d["conf"])
        self.seen = alld
        self.last_acq = time.monotonic()
        with self.lock:
            self.cands = dets
            self.cands_frame = frame.copy()
            if not dets:
                seen = ", ".join(sorted({f"{d['cls']} {d['conf']:.2f}" for d in alld})) or "nothing"
                self._set(ACQUIRING, f"no '{self.target_cls}' yet (YOLO sees: {seen}) - retrying")
            elif len(dets) == 1:
                self._lock_on(dets[0])
            else:
                self._set(AMBIGUOUS, f"{len(dets)} candidates — choose a number")

    def _associate(self, dets):
        """Match detections of target class to last reliable box. Returns (det|None, ambiguous)."""
        scored = []
        for d in dets:
            sc = iou(d["box"], self.box)
            cx, cy = target_point(d["box"]); bx, by = target_point(self.box)
            if sc < 0.05:  # allow small moves via centre distance
                dist = math.hypot(cx - bx, cy - by) / max(1, self.box[2] - self.box[0])
                sc = max(sc, 0.3 - 0.1 * dist) if dist < 1.0 else sc
            scored.append((sc, d))
        scored.sort(key=lambda t: -t[0])
        if not scored or scored[0][0] < self.cfg.reacq_iou * 0.5:
            return None, False
        if len(scored) > 1 and scored[1][0] > 0.5 * scored[0][0] and scored[1][0] > self.cfg.reacq_iou * 0.5:
            return None, True
        return scored[0][1], False

    def _loop(self):
        cfg, last_seq, n = self.cfg, -1, 0
        last_new = time.monotonic()
        while self.running:
            frame, ts, seq = self.cam.read()
            if frame is None or seq == last_seq:
                if time.monotonic() - last_new > cfg.stale_frame_s:
                    self._on_stall()
                time.sleep(0.002); continue
            last_new = time.monotonic()
            if last_seq >= 0 and seq - last_seq > 1:
                self.counters["dropped_frames"] += seq - last_seq - 1
            last_seq = seq
            t0 = time.perf_counter()
            H, W = frame.shape[:2]
            # Detector and hand landmarker run concurrently (both release the GIL in native code).
            with self.lock:
                st0, cls0, has_box = self.state, self.target_cls, self.box is not None
            fut = None
            if st0 in (GUIDING, OCCLUDED, ALIGNED, LOST) and cls0 and has_box and n % cfg.det_every == 0:
                fut = self._pool.submit(self._timed_detect, frame, cls0)
            th = time.perf_counter()
            tip = self.hand.fingertip(frame)
            self.stats["hand_ms"].append((time.perf_counter() - th) * 1000)
            dets_now = None
            if fut is not None:
                try:
                    dets_now = fut.result(timeout=2.0)   # always joined before anything else touches the model
                except Exception:
                    dets_now = None
            with self.lock:
                st = self.state
                want_acq = self.want_acquire
            if st == ACQUIRING and not want_acq and time.monotonic() - self.last_acq > 0.6:
                want_acq = True
            if want_acq:
                self.want_acquire = False
                self._acquire(frame)
            elif st in (GUIDING, OCCLUDED, ALIGNED, LOST) and self.target_cls and self.box is not None:
                if dets_now is not None and cls0 == self.target_cls:
                    self._step(frame, ts, tip, dets_now, W, H)
                elif fut is None and n % cfg.det_every == 0:   # state changed mid-iteration: detect synchronously
                    d = self._timed_detect(frame, self.target_cls)
                    self._step(frame, ts, tip, d, W, H)
                else:
                    self._step(frame, ts, tip, None, W, H)
            n += 1
            self.counters["frames"] += 1
            self.stats["frame_ms"].append((time.perf_counter() - t0) * 1000)
            self.stats["e2e_ms"].append((time.monotonic() - ts) * 1000)
            self._draw(frame, tip, W, H)

    def _on_stall(self):
        """No fresh camera frame: silence immediately and stop guiding (never keep pulsing on stale data)."""
        with self.lock:
            if self.state in (GUIDING, OCCLUDED, ALIGNED):
                self._audio_off()
                self.tip, self.align_n = None, 0
                self.counters["stale_frame_events"] += 1
                self._set(LOST, "camera frames stale or disconnected" + (f" ({self.cam.error})" if self.cam.error else ""))

    def _step(self, frame, ts, tip, dets, W, H):
        cfg, now = self.cfg, time.monotonic()
        with self.lock:
            if self.state not in (GUIDING, OCCLUDED, ALIGNED, LOST) or self.box is None or self.want_acquire:
                return  # stale in-flight step after stop/pause/select: never overwrite state
            # --- hand ---
            if tip is None:
                if self.miss_t is None:
                    self.miss_t = now
                    self._audio_off()                       # immediate silence on first missing hand frame
                if now - self.miss_t >= cfg.hand_lost_s:    # only declare LOST after a sustained dropout
                    self.tip = None
                    self.align_n = 0
                    if self.state != LOST:
                        self._set(LOST, "hand not visible")
                return                                      # short flicker: hold state, no guidance, no stale cue
            self.miss_t = None
            px = (tip[0] * W, tip[1] * H)
            self.tip = px if self.tip is None else (cfg.smooth_alpha * px[0] + (1 - cfg.smooth_alpha) * self.tip[0],
                                                    cfg.smooth_alpha * px[1] + (1 - cfg.smooth_alpha) * self.tip[1])
            # --- target identity ---
            if dets is not None:
                match, ambiguous = self._associate(dets)
                if ambiguous:
                    self.counters["ambiguity_events"] += 1
                    self._audio_off(); self._set(LOST, "ambiguous target — reselect"); self.align_n = 0
                    return
                if match is not None:
                    self.box, self.box_ts, self.box_verified = match["box"], now, True
                elif now - self.box_ts < cfg.miss_grace_s:
                    pass  # detector flicker: bounded bridge using last verified box (<= miss_grace_s old)
                else:
                    age = now - self.box_ts
                    bx = self.box
                    pad = 0.5 * max(bx[2] - bx[0], bx[3] - bx[1])
                    hand_over = (bx[0] - pad <= self.tip[0] <= bx[2] + pad) and (bx[1] - pad <= self.tip[1] <= bx[3] + pad)
                    self.box_verified = False
                    if hand_over and age < cfg.occl_memory_s:
                        self._audio_off()
                        self._set(OCCLUDED, f"target hidden near hand (last seen {age:.1f}s ago, inferred)")
                        self.align_n = 0
                        return
                    self._audio_off()
                    self._set(LOST, "target not visible")
                    self.align_n = 0
                    return
            elif not self.box_verified:
                return  # between detections while unverified: no guidance
            elif now - self.box_ts > cfg.max_box_age_s:
                # no fresh detection for too long (detector failed/stalled): never guide from an old box
                self._audio_off(); self.box_verified = False; self.align_n = 0
                self.counters["stale_box_events"] += 1
                self._set(LOST, "target observation too old (detector stalled?)")
                return
            # --- guidance (only with verified target + hand) ---
            tx, ty = target_point(self.box)
            ex, ey = tx - self.tip[0], ty - self.tip[1]
            dxn, dyn = ex / W, (-ey if cfg.forward_is_up else ey) / W   # +dy = forward
            dist = math.hypot(dxn, dyn)
            ax, ay = abs(dxn), abs(dyn)
            cand = ("right" if dxn > 0 else "left") if ax >= ay else ("forward" if dyn > 0 else "back")
            if self.direction in ("left", "right") and cand in ("forward", "back"):
                if ay < ax * cfg.dir_hyst: cand = self.direction
            elif self.direction in ("forward", "back") and cand in ("left", "right"):
                if ax < ay * cfg.dir_hyst: cand = self.direction
            self.direction = cand
            prox = float(np.clip(1 - dist / 0.5, 0, 1))
            self.g = Guidance(True, dxn, dyn, dist, cand, prox, now)
            bw, bh = self.box[2] - self.box[0], self.box[3] - self.box[1]
            in_core = abs(self.tip[0] - tx) < 0.3 * bw and abs(self.tip[1] - ty) < 0.3 * bh   # fingertip over central 60% of box
            inside = dist < cfg.align_radius or in_core
            self.align_n = self.align_n + 1 if inside else 0
            if self.align_n >= cfg.align_frames:
                if self.state != ALIGNED:
                    self._set(ALIGNED, "projected alignment (not verified contact)")
                    if self.audio: self.audio.set_mode("aligned")
                return
            if self.state in (LOST, OCCLUDED) or (self.state == ALIGNED and not inside):
                self._set(GUIDING, "guiding")
            if self.state == GUIDING and self.audio:
                self.audio.set_guidance(dxn, dyn, prox, cand)

    def _draw(self, frame, tip, W, H):
        v = frame.copy()
        with self.lock:
            st, box, verified, cands = self.state, self.box, self.box_verified, list(self.cands)
            g, tp = self.g, self.tip
        if st == ACQUIRING:
            for d in list(self.seen):
                b = [int(x) for x in d["box"]]
                cv2.rectangle(v, b[:2], b[2:], (160, 160, 160), 1)
                cv2.putText(v, f"{d['cls']} {d['conf']:.2f}", (b[0], max(12, b[1] - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        for i, c in enumerate(cands):
            b = [int(x) for x in c["box"]]
            cv2.rectangle(v, b[:2], b[2:], (0, 200, 255), 2)
            cv2.putText(v, str(i), (b[0] + 4, b[1] + 26), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 200, 255), 2)
        if box is not None:
            b = [int(x) for x in box]
            col = (0, 255, 0) if verified else (0, 165, 255)
            cv2.rectangle(v, b[:2], b[2:], col, 3 if verified else 1)
            tx, ty = map(int, target_point(box)); cv2.circle(v, (tx, ty), 5, col, -1)
        if tp is not None:
            cv2.circle(v, (int(tp[0]), int(tp[1])), 9, (255, 0, 255), -1)
            if box is not None and g.valid and st in (GUIDING, ALIGNED):
                cv2.arrowedLine(v, (int(tp[0]), int(tp[1])), tuple(map(int, target_point(box))), (255, 255, 0), 3)
        cv2.rectangle(v, (0, 0), (W, 34), (0, 0, 0), -1)
        cv2.putText(v, f"{st} | {g.direction if g.valid else '-'} | {self.reason[:50]}", (8, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        self.overlay = v

    def summary(self):
        def pct(a, p):
            return float(np.percentile(a, p)) if len(a) else None
        s = {}
        for k, d in self.stats.items():
            s[k] = {"n": len(d), "p50": pct(d, 50), "p95": pct(d, 95)}
        s["counters"] = dict(self.counters)
        return s
