# SafePlate · a local pacing coach for people with swallowing difficulties

**Track:** Health (CaLLMe Champ, 5 Dec 2026) · **Status:** working prototype, built in one day · **Runs:** fully offline on a laptop CPU

## Who it is for
People with **dysphagia** (swallowing difficulty) who eat at home, often alone:
- after a **stroke**, with **Parkinson's disease**, **dementia**, **MS** or **ALS**, after **head and neck cancer** treatment, or in old age;
- and the **family carers** and **speech and language therapists (SLTs)** who look after them.

**The moment it helps:** every meal at home, when the therapist is not there.

## The problem
After a diagnosis, the therapist gives simple rules: take small bites, **wait until you have swallowed before the next bite**, sip water regularly, and avoid risky foods (dry, crumbly, hard, stringy, or solid pieces in thin liquid).
At home these rules are easy to forget, especially when hungry, tired or alone. Eating too fast raises the risk of food going into the airway (**aspiration**), which can lead to choking or a lung infection (**aspiration pneumonia**).
**Today** people have a printed sheet of rules and, at best, a carer sitting at the table.

## What SafePlate does
1. **Check the plate (before the meal).** Take a photo. A vision-language model names each food and its texture. **Code** compares it with the therapist's list and says *Avoid*, *Ask first* or *OK*, with a safer alternative.
2. **Eat (during the meal).** The webcam watches the hand and the mouth. **Code** counts bites and sips and applies the therapist's pacing rules: "slow down, swallow first, next bite in 12 s", "time for a sip of water".
3. **After the meal**, the counts (bites, sips, bites that were too fast) can be shown to the carer or the therapist.

## How it works: each model does the one job it is good at
| Step | Model / method | Why this one |
|---|---|---|
| Name foods and texture on the plate | **Gemma 3 4B** (vision-language model, Ollama) | Reads any food without training; runs once per meal, so its slowness is acceptable |
| Find the wrists, nose and shoulders, live | **YOLO11n-pose** (17 body keypoints) | Fast enough for live video on a CPU |
| Find a cup, bottle, spoon or fork at the mouth | **YOLO11n** (COCO classes 39, 41, 42, 44 only) | Only 4 of 80 classes, and run on 1 frame in 3 |
| **Decide**: bite or sip, too fast, avoid or OK | **Plain Python rules** (`Meal` class, `plate.decide`) | Health decisions must be predictable and testable, not guessed by a model |
| Turn a decision into a kind sentence | **Qwen 2.5 3B** (LM Studio) | Only called when there is something to warn about |

**Design rule: the models perceive, the code decides, the small LLM only explains.**
We learned it the hard way today: in our first test Qwen *invented* advice ("moisten your food with water"). Since then it only rewrites facts the code gives it, with an example answer, and when nothing is risky the code writes the message and the LLM is not called at all.

## Why it must run locally
- **Privacy:** a camera watching a vulnerable person eat at home. Video and health data never leave the laptop; nothing is recorded.
- **Latency:** "slow down" is only useful *before* the next bite, not after a round trip to a server.
- **Cost and availability:** a meal is 20–40 minutes of video, three times a day. Streaming that to a cloud model would be expensive and would stop when the Wi-Fi does.

## Efficiency, measured today on our laptop
ASUS Zenbook A14, Snapdragon X (Windows on ARM), 16 GB RAM, **CPU only, no GPU**, plugged in.

| What | Measured |
|---|---|
| YOLO11n detection alone (640 px, benchmark) | 70 ms · 14.2 FPS · 489 MB RAM |
| YOLO11n-pose alone (640 px, benchmark) | 71 ms · 14.0 FPS · 475 MB RAM |
| SafePlate live loop (pose every frame + detector 1 frame in 3, 320 px) | ~14–16 FPS on a test image |
| Gemma 3 4B, one plate photo (resized to 896 px) | ~53–64 s |
| Qwen 2.5 3B, one warning sentence | 2.5–8.7 s (first call includes loading) |
| On battery instead of plugged in | YOLO drops from 14.2 to 4.6 FPS |

**Optimisations and their cost:** 320 px input for live video (faster, smaller objects harder to see); the cup/spoon detector on 1 frame in 3 (a short flicker can be missed, so the code remembers a cup for 1 s); Gemma once per meal, not per frame; the LLM skipped when there is nothing to say.

## Edge cases: how wrong or uncertain outputs are handled
- **Gemma returns broken JSON** → no guess; the app asks for a new photo.
- **A food is not on the therapist's list but looks hard, dry or stringy** → *Ask first*, never *OK*.
- **Detection boxes flicker** → an event ends only after 0.7 s without the hand or cup at the mouth, so one sip is not counted six times.
- **Other people in the frame** → only the biggest (closest) person is tracked.
- **Resting the chin on the hand** (> 4 s) → not a bite. **Hand at the forehead or eyes** → not a bite (the wrist must be below the nose).
- **Known limit:** the pose model sees wrists, not fingers, so in *finger-food* mode touching the nose can count as a bite. In *spoon/fork* mode a bite needs a spoon or fork at the mouth, which removes this.
- **What we do not claim:** SafePlate cannot see swallowing and does not prevent choking. It reminds people of their therapist's pacing rules. The food list and the timings are example values that a therapist would set.

## What is original
Today's help sits outside the meal: a printed sheet, a therapy session, a carer if one is free. SafePlate works **during the meal**, on the person's own laptop or tablet, and turns the therapist's rules into live, private reminders. The same rules are written as code, so a therapist can read and change them, and every decision can be explained.

## Run it
```
cd C:\Users\aysen\Desktop\hack
.venv-focoos\Scripts\python.exe hack_day\safeplate\bite_test.py            # the app (http://127.0.0.1:7860)
.venv-focoos\Scripts\python.exe hack_day\safeplate\bite_test.py --selftest # pacing rules, no camera
.venv-focoos\Scripts\python.exe hack_day\safeplate\plate.py --selftest     # plate rules, no models
```
Needs: Ollama with `gemma3:4b`, LM Studio serving `qwen2.5-3b-instruct` on port 1235 (teammates: 1234, set `LLM_URL` in `plate.py`), `yolo11n.pt` and `yolo11n-pose.pt` in `hack_day/`.

## Files
- `bite_test.py`: the app (Gradio UI) and the live pacing rules (`Meal` class)
- `plate.py`: the plate check (Gemma → rules → Qwen) and the therapist's food list (`AVOID`)
