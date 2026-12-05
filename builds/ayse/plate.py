r"""SafePlate - step 2: check the plate against the therapist's list before the meal.

Gemma 3 4B (VLM, in Ollama) only NAMES the foods and their texture.
Plain code decides, using the therapist's list below.
Qwen 2.5 3B (LM Studio) only turns the decision into a kind sentence.

Self-test of the rules, no models:
  .venv-focoos\Scripts\python.exe hack_day\safeplate\plate.py --selftest
Try on a photo:
  .venv-focoos\Scripts\python.exe hack_day\safeplate\plate.py path\to\plate.jpg
"""
import base64
import json
import re
import sys
import time
import urllib.request

OLLAMA = "http://127.0.0.1:11434/api/chat"
VLM = "gemma3:4b"
LLM_URL = "http://127.0.0.1:1235/v1/chat/completions"   # LM Studio (teammates: port 1234). 127.0.0.1, not localhost: ~2 s faster
LLM = "qwen2.5-3b-instruct"

# --- the therapist's list (example for a "soft & bite-sized" diet; a real therapist edits this) ---
# keyword in the food name -> (why it is risky, what to have instead)
AVOID = {
    "nut": ("hard pieces, easy to choke on", "smooth nut butter"),
    "peanut": ("hard pieces, easy to choke on", "smooth peanut butter"),
    "almond": ("hard pieces, easy to choke on", "smooth almond butter"),
    "cracker": ("dry and crumbly", "soft bread without crust"),
    "crisp": ("dry and crunchy", "mashed potato"),
    "chip": ("dry and crunchy", "mashed potato"),
    "toast": ("dry and crunchy", "soft bread without crust"),
    "popcorn": ("dry pieces that scatter in the mouth", "a soft dessert"),
    "rice": ("loose grains are hard to control", "risotto or rice pudding"),
    "cereal": ("mixed solid and thin liquid", "porridge"),
    "carrot": ("hard when raw", "cooked soft carrot"),
    "celery": ("stringy", "cooked soft vegetables"),
    "steak": ("tough to chew", "minced meat in sauce"),
    "candy": ("hard, can block the airway", "a soft dessert"),
}
RISKY_TEXTURES = {"hard", "crunchy", "dry", "stringy"}   # not on the list, but needs a check

READ_PROMPT = (
    "List only the FOOD and DRINKS you can see on this plate or table, one entry per different food. "
    "Name what you actually see (e.g. \"penne pasta\", \"chicken pieces\"), do not guess the dish name. "
    "Ignore everything that is not eaten or drunk (paper, phones, cutlery, furniture). "
    'Answer only JSON: {"foods": [{"name": "...", "texture": "...", "pieces_in_thin_liquid": false}]}. '
    "texture: one of soft, firm, hard, crunchy, dry, stringy, liquid. A creamy sauce does not make food hard. "
    "pieces_in_thin_liquid: true only for solid pieces floating in a thin liquid, like cereal in milk "
    "or a soup with chunks. "
    "If there is no food, answer {\"foods\": []}."
)


def post(url, body, timeout=180):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def read_plate(image_path):
    """Gemma names the foods. Returns (list of {name, texture}, seconds, error or None)."""
    import cv2   # only here, so the self-test needs no OpenCV
    pic = cv2.imread(image_path)
    scale = 896 / max(pic.shape[:2])   # Gemma works at ~896 px anyway: sending more only costs time
    if scale < 1:
        pic = cv2.resize(pic, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    img = base64.b64encode(cv2.imencode(".jpg", pic)[1].tobytes()).decode()
    t = time.time()
    r = post(OLLAMA, {"model": VLM, "stream": False, "format": "json", "options": {"temperature": 0},
                      "messages": [{"role": "user", "content": READ_PROMPT, "images": [img]}]})
    seconds = time.time() - t
    try:
        foods = json.loads(r["message"]["content"])["foods"]
        foods = [{"name": str(x["name"]).lower().strip(), "texture": str(x.get("texture", "")).lower().strip(),
                  "mixed": x.get("pieces_in_thin_liquid") is True}
                 for x in foods if x.get("name")]
        return foods, seconds, None
    except (KeyError, TypeError, ValueError) as e:   # the model broke the JSON: say so, never guess
        return [], seconds, f"could not read the model's answer ({e})"


def decide(foods):
    """The rules. Returns rows (food, verdict, reason, instead). verdict: AVOID / CHECK / OK."""
    rows = []
    for f in foods:
        # match at the start of a word: "nuts" and "peanut" yes, "donut" no
        hit = next((k for k in AVOID if re.search(rf"\b{k}", f["name"])), None)
        if hit:
            why, instead = AVOID[hit]
            rows.append((f["name"], "AVOID", why, instead))
        elif f.get("mixed"):   # thin liquid + solid pieces: a known swallowing risk
            rows.append((f["name"], "AVOID", "solid pieces in thin liquid", "a smooth soup or thickened liquid"))
        elif f["texture"] in RISKY_TEXTURES:
            rows.append((f["name"], "CHECK", f"looks {f['texture']}, not on the therapist's list", "ask your therapist"))
        else:
            rows.append((f["name"], "OK", f"looks {f['texture'] or 'unknown'}", ""))
    return rows


def explain(rows):
    """Qwen writes 1-2 kind sentences from the decision. Falls back to plain text if LM Studio is off."""
    if not rows:
        return "No food found. Take the photo again, closer to the plate.", 0.0
    risky = [r for r in rows if r[1] != "OK"]
    if not risky:   # nothing to warn about: code writes it, the model is not even called
        return "Everything on your plate is on your therapist's list. Enjoy your meal, slowly.", 0.0
    facts = "; ".join(f"{n}: {v}, {why}, instead: {alt}" for n, v, why, alt in risky)
    plain = "Careful: " + facts
    t = time.time()
    try:
        r = post(LLM_URL, {"model": LLM, "temperature": 0.3, "max_tokens": 80, "messages": [
            {"role": "system", "content": "You talk to a person with swallowing difficulties before a meal. "
             "Rewrite the facts as 1-2 short, kind sentences. Say ONLY what is in the facts: "
             "which food to leave and what to have instead. Never add tips, foods, numbers or advice of your own."},
            {"role": "user", "content": "crackers: AVOID, dry and crumbly, instead: soft bread without crust"},
            {"role": "assistant", "content": "Please leave the crackers today, they are dry and crumbly. "
             "Soft bread without crust is a safer choice."},
            {"role": "user", "content": facts}]}, timeout=30)
        return r["choices"][0]["message"]["content"].strip(), time.time() - t
    except Exception:   # LM Studio off: the decision is still shown by code
        return plain, time.time() - t


def selftest():
    rows = decide([{"name": "crackers", "texture": "dry"}, {"name": "tomato soup", "texture": "liquid"},
                   {"name": "apple", "texture": "hard"}, {"name": "mashed potato", "texture": "soft"}])
    assert [r[1] for r in rows] == ["AVOID", "OK", "CHECK", "OK"], rows
    assert rows[0][3] == "soft bread without crust"
    assert decide([]) == []
    assert decide([{"name": "donut", "texture": "soft"}])[0][1] == "OK"       # "nut" inside a word: no match
    assert decide([{"name": "mixed nuts", "texture": "hard"}])[0][1] == "AVOID"
    assert decide([{"name": "penne pasta", "texture": "soft"}])[0][1] == "OK"
    assert decide([{"name": "vegetable soup", "texture": "liquid", "mixed": True}])[0][1] == "AVOID"
    print("selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        foods, s1, err = read_plate(sys.argv[1])
        print(f"Gemma ({s1:.1f} s):", err or foods)
        rows = decide(foods)
        for row in rows:
            print(row)
        text, s2 = explain(rows)
        print(f"Qwen ({s2:.1f} s):", text)
