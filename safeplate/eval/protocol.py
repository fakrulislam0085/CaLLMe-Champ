"""Staged evaluation protocol: 20 hand-to-mouth gestures, 10 cup-to-mouth gestures, 10 decoy hand-to-face movements,
5 intentional tracking interruptions, in a seeded random order, with ground-truth timestamps.

`staged_session(seed)` returns SIMULATED per-frame observations (a stand-in for a detector) plus the ground truth.
Noise is injected on purpose (frame drops inside gestures, spurious single near-mouth frames, jittered durations) so
the result is not a foregone conclusion. It is still a simulation of the decision logic: it says nothing about
detector accuracy. The same annotation format is used for real recordings (`gesture_eval.py --video --truth`).

Truth JSON:  {"fps": 10, "events": [{"t": 12.3, "cls": "hand"|"cup"}], "decoys": [{"t": 40.1, "kind": "..."}],
              "interruptions": [{"t_start": 55.0, "t_end": 57.4}], "meta": {...}}
t = time (s) the movement reaches the mouth. An interrupted gesture is NOT in "events": it should not be counted.
"""
from __future__ import annotations

import random

from safeplate.pacing import NO_PERSON, OK

T0 = 100.0
N_HAND, N_CUP, N_DECOY, N_INTERRUPT = 20, 10, 10, 5
DECOY_KINDS = ("brief_touch", "forehead_scratch", "chin_rest", "brief_touch", "hair")


def staged_session(seed: int = 1, fps: int = 10, noise: bool = True):
    rng = random.Random(seed)
    items = ([("hand", None)] * N_HAND + [("cup", None)] * N_CUP + [("decoy", rng.choice(DECOY_KINDS)) for _ in range(N_DECOY)]
             + [("interrupt", None)] * N_INTERRUPT)
    rng.shuffle(items)
    dt = 1.0 / fps
    t, frames = T0, []
    truth = {"fps": fps, "events": [], "decoys": [], "interruptions": [], "meta": {"seed": seed, "noise": noise, "simulated": True}}

    def add(secs, near=False, drink=False, quality=OK, jitter=True):
        nonlocal t
        n = max(1, round(secs * fps))
        for i in range(n):
            nr, dr = near, drink
            if noise and jitter:
                if near and rng.random() < 0.05:        # detector flicker inside a movement
                    nr, dr = False, False
                if (not near) and quality == OK and rng.random() < 0.004:   # spurious single near-mouth frame
                    nr = True
            frames.append((t, quality, nr, dr))
            t += dt

    add(2.0)                                   # settle: lets the engine arm
    for cls, kind in items:
        gap = rng.uniform(4.0, 24.0)           # some intervals below the 15 s demonstration setting, some above
        add(gap)
        if cls == "hand":
            truth["events"].append({"t": round(t, 3), "cls": "hand"})
            add(rng.uniform(0.9, 1.8), near=True)
        elif cls == "cup":
            truth["events"].append({"t": round(t, 3), "cls": "cup"})
            add(rng.uniform(1.4, 2.4), near=True, drink=True)
        elif cls == "decoy":
            truth["decoys"].append({"t": round(t, 3), "kind": kind})
            if kind == "brief_touch":
                add(0.1, near=True, jitter=False)          # one frame
            elif kind == "chin_rest":
                add(rng.uniform(5.0, 8.0), near=True, jitter=False)
            # forehead_scratch / hair: wrist is above the nose -> the detector reports "not near": nothing to feed
            else:
                add(rng.uniform(0.8, 1.5), near=False, jitter=False)
        else:                                       # interruption: a gesture starts, tracking drops, view returns
            t_start = t
            add(rng.uniform(0.4, 0.8), near=True, jitter=False)
            add(rng.uniform(1.5, 3.0), quality=NO_PERSON, jitter=False)
            truth["interruptions"].append({"t_start": round(t_start, 3), "t_end": round(t, 3)})
        add(1.2)                                   # hand away: lets events end
    add(2.0)
    return frames, truth
