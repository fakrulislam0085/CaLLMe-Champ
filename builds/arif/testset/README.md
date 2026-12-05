# LabelGuard test set

41 photos of ingredient labels of products sold in Italy, each with the allergens the label declares.
Built on 5 Dec 2026 by `../fetch_testset.py`. Used by `../eval.py`. Results: `../EVAL.md`.

## Source and licence
- **Open Food Facts** (https://world.openfoodfacts.org), an open, crowd-sourced food database.
- Database: **Open Database Licence (ODbL)**. Product photos: **Creative Commons Attribution-ShareAlike (CC BY-SA)**, © Open Food Facts contributors.
- If these photos are shown or shared, credit "Open Food Facts contributors" and keep the same licence.
- Demo and test data only. The products are real; nothing here is a statement about a brand.

## Files
| File | What it is |
|---|---|
| `images/<barcode>.jpg` | the Italian ingredients photo of the product, largest size OFF has |
| `truth.json` | one row per photo: `code, name, image, ingredients_text` (as on OFF), `truth_contains`, `truth_traces` (our 14 keys), `truth_note` (what we changed and why), `off_contains`, `off_traces` (the untouched OFF tags), `image_w`, `image_h` |
| `corrections.json` | our manual fixes of the OFF truth and the photos we dropped, with the reason. `fetch_testset.py --apply-corrections` re-applies it |
| `dropped.json` | the photos we removed and why |
| `raw_products.json` | the OFF answer for each product, as downloaded |
| `qc.json` | output of `eval.py --qc` (dictionary vs truth, transcript vs OFF text) |
| `results_<config>.json` | output of `eval.py --config <config>` |

## How it was built
1. For 35 food categories, the most scanned products sold in Italy (OFF search, `.net` mirror, because the `.org` search asked for a login).
2. Each product read from the live OFF product endpoint. Kept when it has an **Italian ingredients photo** and a non-empty Italian ingredients text.
3. 13 slots were reserved for products with **no declared allergen** (juice, tomato sauce, jam, soda, canned vegetables...), to measure false alarms.
4. Largest photo downloaded (`.full.jpg`). 7 candidates were skipped because the photo was under 200 px on its short side.
5. OFF tags mapped to our 14 keys (`en:milk`→milk, `en:soybeans`→soy, `en:sesame-seeds`→sesame, `en:sulphur-dioxide-and-sulphites`→sulphites, and so on).
6. 46 products fetched → **5 dropped** after looking at the photos → **41 kept**.

## What is in it (after corrections)
- 41 photos: **10 with no allergen at all**, 31 with at least one.
- "Contains" pairs (product, allergen): **52**. gluten 13, milk 8, eggs 7, soy 7, nuts 4, fish 3, peanuts 3, sulphites 3, sesame 2, mustard 1, crustaceans 1.
- "May contain" pairs: **42**.
- Not covered as "contains": celery, lupin, molluscs (they appear only as traces).
- Photo sizes: longest side from 541 px to 4608 px. **14 of the 41 are wide strips** (long side more than 4× the short side), cropped by OFF volunteers.

## Quality check of the truth
OFF tags are crowd-sourced. We checked them three ways.

**1. Every photo was verified.**
- 26 of the 46 photos were opened and read by the evaluator (the AI agent that built this set looked at each image): every photo the reader refused in the baseline run, every photo with a disagreement that the text could not settle, and a sample of the rest. 5 of the 26 were dropped (below).
- The other 20 photos: the baseline transcript contains 67–100% of the words (4+ letters) of the OFF ingredients text (`qc.json`), so the photo shows the right label.
- No human has checked the set yet. A teammate should spot-check 5 photos before the numbers go on a slide.

**2. Photos dropped (5 of 46).**
| Barcode | Product | Why |
|---|---|---|
| 8000500310427 | Nutella B-ready | Wrong photo on OFF: it shows another product (a pea-and-rice snack), rotated |
| 7622300336738 | Oreo Original | Wrong photo on OFF: a "Kali Linux" wallpaper, not a label |
| 8017596070340 | Riso Integrale Parboiled | Nutrition table; the ingredients line is cut off at the edge |
| 80053835 | Monini olive oil | Only the product name, no ingredients list |
| 20276515 | Miele di fiori (Lidl) | Product description of a honey, no ingredients list |

The reader answered "retake" on all five, which is the right behaviour, but they cannot test allergen matching.

**3. Truth corrected (9 products).** We ran the dictionary (`allergens.py`) on the OFF ingredients text, listed every disagreement with the OFF tags, and read the text or the photo for each.
| Barcode | Product | OFF tags said | We set | Why |
|---|---|---|---|---|
| 8008343201179 | Gnocchi di Patate (Rummo) | contains soy | soy = traces | Text: "Può contenere tracce di soia" |
| 80177173 | Nutella | contains eggs | no eggs | No egg in the Italian ingredients |
| 8004030026018 | Rio Mare tuna salad | contains gluten | gluten = traces | Text: "Può contenere cereali contenenti glutine" |
| 7300400117975 | Wasa integrale | gluten = traces | contains gluten | First ingredient is "farina di segale integrale" (rye) |
| 4056489296805 | Bio Knusper Müsli | traces without mustard, lupin | added both | Photo: "... semi di sesamo, senape e lupini" |
| 7300400118101 | Wasa Original | traces: milk, sesame | + lupin, mustard, soy | Photo: "tracce di lupino, latte, senape, semi di sesamo e soia" |
| 8033389262099 | Chele di surimi | no crustaceans | + crustaceans | Photo: "estratto di GRANCHIO", "Chela di GRANCHIO" |
| 8076800376999 | Lasagne all'uovo (Barilla) | traces: mustard, soy | no traces | The photo shows only the two-line ingredients list; the traces sentence is not in it |
| 8005840008928 | Gruvi Pistacchio | traces: eggs, mustard | traces: eggs | Photo: "Può contenere Uova, altra Frutta a guscio"; no mustard |

**Disagreements where OFF tags were right and the OFF text was incomplete** (the photo shows the sentence, the OFF text does not): Lidl dark chocolate (traces nuts, milk), Crema di arachidi Maribel (traces nuts), Fiori d'acqua (traces nuts, milk, mustard, soy, eggs), Aceto balsamico Ponti ("Contiene solfiti"). Truth kept.

**Disagreements where the dictionary was wrong:** Alpro soy drink ("Senza latte, derivati del latte e glutine"), surimi (fish). See "Dictionary bugs found" in `../EVAL.md`.

## Limits
- OFF photos are **cleaner than real supermarket phone photos**: most are cropped to the ingredients box, taken at home in good light. Expect worse numbers in a shop.
- 14 photos are wide strips that a phone user would not take. They lose detail when the long side is scaled down.
- "Traces" truth was checked on the photo only where a disagreement showed up. A traces sentence printed elsewhere on the pack, outside the photo, may still be in the truth for a few products.
- 41 photos is a small set. One photo is 2.4 percentage points.
- One label is French (Barilla Basilico: OFF filed a French photo as Italian). Several labels print the list in two or more languages.
