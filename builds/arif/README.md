# LabelGuard

Offline allergen label checker. Tick your allergens once, photograph a food package's
ingredient label, and the laptop tells you, on screen and aloud, whether one of them is on it.
**Nothing leaves the laptop**: the model runs locally, and the app works with Wi-Fi off.

Hackathon prototype (CaLLMe Champ, Health track) by Token Mafia.

## The rule we built it on

**The code decides and checks. The AI only reads.**
The vision-language model copies the label word for word. It is never asked "is this safe?".
Plain, testable code does the matching against the 14 EU allergens (Reg. (EU) 1169/2011, Annex II).

## How to run

1. Open **LM Studio**, load the model **`qwen3-vl-4b-instruct`**, and start the local server
   (Developer tab, port 1234). The app calls `http://127.0.0.1:1234/v1/chat/completions`.
2. Install the two Python packages (Python 3.12):
   `pip install -r requirements.txt`
3. Run the app:
   `python app.py`
4. Open **http://127.0.0.1:7860** in the browser. You can now turn Wi-Fi off.

Other entry points:

- `python allergens.py` runs the matcher's self-test (364 asserts, no model needed).
- `python allergens.py "farina di frumento, burro di cacao"` matches a text you type.
- `python check.py label.jpg milk nuts` runs the whole pipeline on one photo and prints JSON.
- `python eval.py` measures it on the photo test set in `testset/`.

Settings (optional environment variables): `LABELGUARD_LM_URL`, `LABELGUARD_MODEL`, `LABELGUARD_TIMEOUT`.

## The pipeline in 5 lines

1. **Photo in** (`reader.py`): downscaled so the longest side is at most 896 px, JPEG, sent to the local model only.
2. **The model reads** (`reader.py`): Qwen3-VL 4B copies the ingredient list and allergen statement word for word, as JSON `{readable, text}`, temperature 0.
3. **The code decides** (`allergens.py`): keyword matching for the 14 EU allergens in Italian, English, German, French and Spanish, with false friends (`burro di cacao` is not milk), negations (`senza glutine`) and "may contain" sentences handled in code.
4. **The code doubts** (`check.py`): unreadable, too short, cut off or not an ingredient list means **retake the photo**; before saying "none found", a second, targeted question goes to the model.
5. **Verdict out** (`app.py`, `speak.py`): a large card with a word and a symbol (never colour alone), spoken by Windows' built-in offline voice, with the seconds, model calls and tokens shown.

## The four answers

| Status | On screen | When |
|---|---|---|
| `contains` | ✖ NOT SAFE FOR YOU | one of your allergens is an ingredient |
| `traces` | ⚠ MAY CONTAIN TRACES | it only appears in a "may contain" sentence |
| `none_found` | ○ None of your allergens found (for the text it could read) | nothing matched, after the second look. It never says "safe" |
| `retake` | ↻ CAN'T READ IT | the read failed, was cut off, or does not look like an ingredient list |

## My other triggers (outside the EU 14)

The law only makes labels highlight 14 allergens. Someone allergic to aubergine or kiwi gets no
bold print. Type those words in **My other triggers** (comma separated). The code matches them the
same way; 16 common ones (aubergine, tomato, kiwi, strawberry, peach, apple, banana, garlic, onion,
corn, pork, beef, chicken, honey, cocoa, coconut) come with a built-in multilingual synonym table,
so `eggplant` finds `melanzane`. A word outside the table is matched as typed, with singular and
plural, but it is **not translated**: type it in the language of the labels you buy.

## Files

- `allergens.py`: the 14 allergens, the extra-trigger table, `find_allergens()`, `find_custom()`, self-test.
- `reader.py`: `read_label()` and `second_look()`, the only two places a model is called.
- `check.py`: `verdict()` (pure code) and `check_photo()` (the whole pipeline).
- `speak.py`: `speak_to_wav()`, offline speech through Windows System.Speech. No extra packages.
- `app.py`: the Gradio screen. System fonts only, analytics off, bound to 127.0.0.1.
- `eval.py`, `testset/`: the measurement on real label photos.

## Honest limits

- **This is a prototype, not a medical device.** Do not rely on it alone for a serious allergy.
- **Misses are possible.** The model can skip or misread a word, and the keyword list cannot know
  every ingredient name, brand name or language. "None found" means "none found in what I could
  read", never "safe".
- A photo that shows only part of the ingredient list can only be checked for that part.
- Tested on **41** photos of real Italian labels (Open Food Facts; details in `EVAL.md`). At 896 px
  the reader refused 10 of 41 (retake). On the 31 it answered, recall is 100% (36/36) and precision
  100% (36/36), **after fixes found on these same 41 photos (before the fixes: 97.2%)**, so this is
  not an independent measure. Not tested on curved, glossy or very small print beyond that set.
- Languages covered by the keyword list: Italian and English best, then German, French and Spanish.
  Other languages are not covered.
- Keyword matching leans towards warning: a few harmless words can raise a false alarm.
- Custom triggers outside the built-in table are not translated (see above).
- Speech uses the Windows built-in English voice, so it runs on Windows only. The rest is portable.
- The page is Gradio's: its HTML template carries two harmless hints to outside hosts (a font
  `preconnect` and an iframe-resizer script). No font or data is requested from them by this app,
  and with Wi-Fi off they simply do nothing.
