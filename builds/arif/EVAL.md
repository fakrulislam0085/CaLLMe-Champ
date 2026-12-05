# LabelGuard: measured results (evidence sheet)

5 Dec 2026, 12:15–12:46 on Arif's laptop clock. Scripts: `eval.py`, `fetch_testset.py`. Data: `testset/`.
Every number below was measured in these runs or computed from the saved rows. Nothing is estimated.

> **Read this first: accuracy numbers are solid, latency numbers are provisional.**
> Arif was testing the live app on the same model and GPU while these runs were going. Every latency below was measured **under contention**, none with the app idle. Tokens, recall, precision, misses, false alarms and retakes are not affected by that. A clean latency pass of `base_4b_full` + `4b_896` needs about **12 minutes** with nobody else using the model.

## Device and software
- **Laptop:** Samsung 960QHA, Intel Core Ultra 7 256V (8 cores), 16 GB RAM (15.5 GiB) shared by CPU and the built-in Intel Arc 140V GPU. No separate graphics card. Windows 11 Home 10.0.26300. Plugged in, "Samsung mode" power plan.
- **Free RAM during the runs:** 0.37–0.49 GB (read three times). The laptop was close to full: LM Studio, the app and other programs were open.
- **Runtime:** LM Studio local server on 127.0.0.1:1234, llama.cpp Vulkan engine 2.86.0, context 8192, temperature 0, `max_tokens` 500.
- **Models (files on disk):**
  - `qwen3-vl-4b-instruct`: Q4_K_M 2.50 GB + vision part (mmproj F16) 0.84 GB = **3.33 GB**
  - `qwen3-vl-2b-instruct`: Q4_K_M 1.11 GB + vision part 0.82 GB = **1.93 GB**
- **Code under test** (as of the final re-score): `allergens.py` sha1 `78c80c26a906`, `reader.py` `fef3b1fb5c4f`, `check.py` `6b517ab77134`.

## Test set
- **41 photos** of ingredient labels of products sold in Italy, from Open Food Facts (ODbL; photos CC BY-SA). 10 have no allergen, 31 have at least one. **52 "contains" pairs** (product, allergen) and 42 "may contain" pairs.
- 46 were fetched; 5 were dropped after looking at them (two wrong photos on OFF, three with no ingredients list). The truth of 9 products was corrected. Details: `testset/README.md`.
- **Limits:** OFF photos are cleaner than phone photos taken in a shop. 14 of the 41 are wide strips nobody would shoot with a phone. Truth is crowd-sourced, corrected by us where noted, and not yet checked by a human. 41 photos is small: one photo is 2.4 points.

## How it was measured
- Per photo: `reader.read_label` (one model call) → `allergens.find_allergens` → `check.verdict` with all 14 allergens ticked, no second look.
- One warm-up call per config, not counted. One photo at a time.
- **Recall** = found "contains" pairs ÷ true "contains" pairs, on the photos the app answered. **Precision** = found pairs that are true ÷ all found pairs.
- **Retake** = the app says "can't read it" and gives no verdict. A retake is safe but useless. Allergens on a retake photo are counted as "not answered", not as missed.
- **Missed (silent)** = the label contains the allergen and the app did not mention it at all. This is the dangerous error.

## Results (41 photos)
| Config | Image long side | Seconds median | Seconds p90 | Seconds median, answered photos | Prompt tokens | Completion tokens | Recall | Precision | Missed allergens | False alarms | Retake rate | Latency measured |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `base_4b_full` (baseline) | 1600 | 7.18 | 21.56 | 9.51 | 1070 | 121 | 97.1% (34/35) | 89.5% (34/38) | 1 | 4 | 29.3% (12/41) | under contention, 4 other requests |
| **`4b_896`** | 896 | 4.71 | 12.37 | 6.12 | 454 | 129 | 97.2% (35/36) → **100% (36/36)** after fixes found on these same 41 photos (before the fixes: 97.2%) | 89.7% (35/39) → **100% (36/36)** after fixes | 1 → **0** after fixes | 4 → **0** after fixes | 24.4% (10/41) | under contention, 1 other request |
| `4b_640` | 640 | 2.69 | 8.12 | 5.21 | 308 | 86 | 100% (24/24) | 92.3% (24/26) | 0 | 2 | 43.9% (18/41) | under contention, 1 other request |
| `4b_448` | 448 | 1.45 | 6.94 | 3.83 | 226 | 61 | 88.9% (16/18) | 84.2% (16/19) | 2 | 3 | 58.5% (24/41) | under contention, 1 other request |
| `2b_896` | 896 | failed | failed | failed | failed | failed | failed | failed | failed | failed | failed | run crashed, see below |
| `4b_896_double` | 896 | not run | | | | | | | | | | |

- **After fixes** (the `4b_896` row): `eval.py --rescore` on the same saved transcripts, no new model call, after the dictionary bugs listed below were fixed (`allergens.py` sha1 `b4aed741c3e9`, `check.py` `8eefae01b651`). The fixes were found on these same 41 photos, so the "after" numbers are not an independent measure. The other rows keep their original numbers; rescored the same way they read: `base_4b_full` 100% (35/35), 100% precision, 0 missed, 0 false alarms; `4b_640` 100% (24/24), 100%, 0, 0; `4b_448` 94.4% (17/18), 94.4% (17/18), 1 missed (soy, a garbled Lidl chocolate read), 1 false alarm (milk, the label says traces). Retakes and latency do not change with a rescore.
- All four use `qwen3-vl-4b-instruct` and the same prompt. Tokens are means per photo.
- "Other requests" = chat requests the LM Studio server logged during the run that were not ours (the app being tested). They were few but long, up to about 25 s each.
- **Peak RAM: not measured.** The memory of the LM Studio processes read 2.1 to 6.9 GB for the same model depending on how recently it had been loaded, so it does not compare configs. **GPU memory** of the LM Studio processes (Windows counter, taken from the same 16 GB): 5.48–5.52 GB in all four configs. Image size does not change memory.
- Every missed allergen in the table was silent (not mentioned at all).
- If a retake counted as "not found", recall would be 65.4% / 67.3% / 46.2% / 30.8% for the four configs.
- **The plain median flatters small images:** a retake answer is short (13–20 tokens, 1–3 s). Use the "answered photos" column and the paired numbers below.

## Baseline vs ours
Saving of each config against `base_4b_full`. "Paired" uses only the photos both configs answered.

| Config | Median seconds, all photos | Median seconds, paired | Prompt tokens | Tokens per photo | Same "contains" answer (paired) | What it cost |
|---|---|---|---|---|---|---|
| `4b_896` | −2.47 s (−34.4%) | 9.47 → 5.99 s, −3.49 s (−36.8%), 27 photos | −616 (−57.6%) | 1191 → 583, −608 (−51.0%) | 27 of 27 | nothing measurable: same misses, same false alarms, 10 retakes vs 12 |
| `4b_640` | −4.49 s (−62.5%) | 7.18 → 5.21 s, −1.97 s (−27.4%), 23 photos | −762 (−71.3%) | 1191 → 394, −797 (−66.9%) | 23 of 23 | 18 retakes vs 12: it refuses 6 more photos |
| `4b_448` | −5.73 s (−79.8%) | 7.04 → 3.83 s, −3.21 s (−45.5%), 17 photos | −844 (−78.9%) | 1191 → 286, −905 (−76.0%) | 15 of 17 | 24 retakes vs 12, and 2 allergens missed through misreading |

**Recommended for the demo: `4b_896`.** It gives the same allergen answer as the big-image baseline on every photo both answered, has the fewest retakes, and uses about half the tokens and about a third less time. Smaller images are faster only because they refuse more photos, and at 448 the model starts misreading words.

The latency percentages are provisional until the clean pass. The token saving (−57.6% prompt tokens) is exact.

## Finding 1: the reader refuses labels a person can read
- At 896 px the reader answered "can't read" on **10 of 41** photos; at 1600 px on 12. All of them are legible: 11 were opened and checked by eye (the Fage yogurt list is partly cut off), and the other 3 (Parmigiano, Pesto Rosso, Heinz mustard) were read correctly by the same model in another run.
- 7 of the 10 carry allergens: Kinder Bueno, Fage yogurt, Parmigiano, Barilla Pesto Rosso, Carrefour peanuts, Caviro wine, Sammontana Gruvi.
- **Which photos are refused changes with image size and between runs.** Pesto Rosso was read at 1600 and refused at 896; Pesto Calabrese the other way round. Two baseline runs on the same photos disagreed on 1 of 41 (Heinz mustard).
- Possible cause, **not tested**: the answer format asks for `readable` before `text`, so the model must decide before it has copied anything. A test with the order swapped was prepared and cancelled to free the GPU.
- Some refused photos are wide strips (Kinder Bueno 4073×614, Gruvi 4228×587): scaled to 896 px wide they are about 130 px high.

## Finding 2: errors in the recommended config (`4b_896`)
**Missed allergen (1):**
| Product | Allergen | Transcript | Cause |
|---|---|---|---|
| Chele di surimi (8033389262099) | fish | "SURIMI 40% [GALLINELLA australe (Chelidonichthys kumu), zucchero..." | **Dictionary.** The model read it correctly. "surimi" and the fish name "gallinella" are not in the fish list. |

**False alarms (4):**
| Product | Allergen | Transcript | Cause |
|---|---|---|---|
| Alpro soy drink (5411188115496) | milk | "Senza latte, derivati del latte e glutine." | **Dictionary.** "Senza" covers only up to the first comma. |
| Alpro soy drink (5411188115496) | gluten | same sentence | **Dictionary**, same bug. |
| Hero jam (8000080004358) | gluten | "Secca glutine Vegano" | **Model misread** "Senza glutine", printed in a handwriting font. The baseline run read "Sezza", an earlier test "Seenza". |
| Crownfield oat flakes (20003166) | milk | "150 ml di latte intero" | **Neither.** The pack prints a porridge recipe ("Ingredienti per 1 porzione"). The model copied it faithfully. |

- Traces: 40 of 40 "may contain" pairs found on the answered photos, no false trace alarms.
- Of the 10 products with no allergen, 1 got a false alarm (the Hero jam) and 3 got a retake.
- One answer hit the 500-token limit (Calvé mayonnaise, 22 s): the model copied the nutrition table too. Long transcripts drive the p90.

**At 448 px the errors become model misreads:** "ANIDRIE SOLFOROSA" for "anidride solforosa" (sulphites missed on dried apricots), and a garbled Lidl dark chocolate label (soy missed, milk falsely reported from a cut-off "burro").

## Finding 3: the 2B model
- `2b_896` **failed.** We unloaded the 4B and loaded the 2B. A request from the app re-loaded the 4B within seconds, so both models were in memory. After 16 photos the LM Studio server crashed (HTTP 400 "terminated", then connection refused). We restarted the server and re-loaded the 4B. A second attempt was cancelled so as not to disturb the app again.
- **Both models together do not fit on this laptop** next to the app: that is what the crash shows.
- The 16 photos before the crash are too few and were measured with both models loaded. For the record only: 14 answered, 2 retakes, 11 of 11 contained allergens found, 5 false alarms on one product (Rana ravioli: the 2B lost the "Può contenere" marker, so five trace allergens were reported as contained), median 6.64 s. On the 11 photos both answered, the 4B took 5.99 s and the 2B 7.30 s. Do not quote these.
- The 2B answered 3 photos the 4B refused at 896 (Skipper juice, Barilla Basilico, Kinder Bueno), all correctly.

## Dictionary bugs found (for the builder of `allergens.py`)
**Status:** 1 to 6 are fixed and covered by the self-test (364 asserts). Also fixed since: a negation no longer hides an allergen after " e / con / al / a digit / %" (`Senza glutine e con latte.` → milk; `cioccolato senza zucchero e nocciole 30%` → nuts), and `farina 00` / `farina 0` / `farina tipo 00` count as gluten. 7 is unchanged (still reported as milk).

Seen on real labels in the test set:
1. **Negation stops at the first comma.** `Senza latte, derivati del latte e glutine.` → contains milk, gluten (wrong: it is a "free from" claim). Same bug: `Non contiene glutine, latte o uova.` → contains milk, eggs. `Senza: glutine, lattosio.` → contains gluten, milk.
2. **Fish named only by species or as surimi is missed.** `SURIMI 40% [GALLINELLA australe (Chelidonichthys kumu), zucchero, polifosfati: E452]` → no fish. Also not matched: `nasello`, `orata`, `aringhe`. Matched: `merluzzo`, `sgombro`, `tonno`, `pesce`. This is the dangerous direction.
3. **A misread "Senza" turns a claim into an allergen.** `Sezza glutine`, `Seenza glutine`, `Secca glutine` (three different misreads of the same label) → contains gluten. A tolerant match on "senza" would fix it.
4. **Recipe text on the pack is treated as ingredients.** `Ingredienti per 1 porzione: 50 g di fiocchi d'avena teneri ... 150 ml di latte intero` → contains milk.

Found by probing, not seen on a test label:
5. Cheese names without the word "latte" give no milk: `emmental, edamer, scamorza, stracchino, crescenza, fontina, asiago, taleggio`.
6. `cuscus` is not matched as gluten (`cous cous` and `couscous` are).
7. `a ridotto contenuto di lattosio` → contains milk. Probably right to keep, noted for a decision.

## What was not measured
- **Latency with the app idle.** All latencies here are under contention.
- **Peak RAM** per config (the reading is not reliable, see above).
- **The 2B model** on the full set, and its memory saving. Only the file sizes are known: 1.93 GB vs 3.33 GB.
- **The second look** (`4b_896_double`): its cost in seconds and tokens, and whether it changes a verdict.
- **The cause of the refusals** (the answer-format test was not run).
- Real phone photos in a shop, bad light, curved packs, non-Italian labels (one French label is in the set).
- Celery, lupin and molluscs as "contains" (they appear only as traces in this set).
- Energy use and battery. Other laptops.
- Run-to-run spread beyond two baseline runs (medians 8.07 s with 10 other requests, 7.18 s with 4).

## Run it again
```
cd "D:\Token Mafia\2026-12-05 CaLLMe Champ\builds\arif"
..\..\prep\.venv\Scripts\python.exe eval.py --config base_4b_full   # about 7 min
..\..\prep\.venv\Scripts\python.exe eval.py --config 4b_896         # about 4.5 min
..\..\prep\.venv\Scripts\python.exe eval.py --report                # the tables above
..\..\prep\.venv\Scripts\python.exe eval.py --details 4b_896        # every miss, false alarm and retake
..\..\prep\.venv\Scripts\python.exe eval.py --rescore --report      # after a dictionary fix: no model call
```
Each run prints how many requests from other programs the server saw. For a clean latency number that count must be 0.
First-run files that were replaced are kept in `testset/runs_superseded/`.
