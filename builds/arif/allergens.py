"""LabelGuard - the deterministic part.

The 14 EU allergens (Reg. (EU) 1169/2011, Annex II) as keyword patterns, and
find_allergens(text), which decides what a transcribed label contains.
find_custom(text, words) does the same for the user's own triggers outside the 14.

No AI in this file. The code decides and checks; the model only reads.

Run the self-test:  python allergens.py
"""
from __future__ import annotations

import re
import unicodedata
from collections import OrderedDict

# --------------------------------------------------------------------------
# 1. The 14 allergens. Patterns are regex fragments written for NORMALISED
#    text (lowercase, accents stripped, ß -> ss). Each is matched as a whole
#    word. Italian + English first, then common German / French / Spanish.
# --------------------------------------------------------------------------
ALLERGENS: "OrderedDict[str, dict]" = OrderedDict([
    ("gluten", {"label": "Gluten", "patterns": [
        # it
        r"glutine", r"frumento", r"grano", r"farro", r"segale", r"orzo", r"avena", r"kamut",
        r"malto", r"semola", r"semolino", r"spelta", r"triticale", r"cous\s?cous", r"cus\s?cus", r"bulgur",
        r"seitan",
        # "farina 00" / "farina 0" / "farina tipo 00" is soft-wheat flour by Italian law (DPR 187/2001)
        r"farina\s+(?:di\s+)?(?:tipo\s+)?0{1,2}",
        # en
        r"gluten", r"wheat", r"rye", r"barley", r"oats?", r"spelt", r"malt", r"semolina", r"durum",
        r"khorasan",
        # de
        r"\w*weizen\w*", r"roggen\w*", r"gersten?\w*", r"hafer\w*", r"dinkel\w*", r"\w*malz\w*",
        # fr / es
        r"ble", r"froment", r"seigle", r"orge", r"avoine", r"epeautre",
        r"trigo", r"centeno", r"cebada", r"espelta",
    ]}),
    ("crustaceans", {"label": "Crustaceans", "patterns": [
        r"crostace[oi]", r"gamber[oi]", r"gamberett[oi]", r"scamp[oi]", r"aragost[ae]", r"granchi", r"granchio",
        r"astic[ei]", r"mazzancoll[ae]",
        r"crustaceans?", r"shellfish", r"shrimps?", r"prawns?", r"crabs?", r"lobsters?", r"crayfish",
        r"krebstiere?n?", r"garnelen?", r"krabben?",
        r"crustaces?", r"crevettes?", r"crabes?", r"homards?", r"langoustines?",
        r"crustaceos?", r"gambas?", r"camaron(?:es)?", r"langostinos?", r"cangrejos?",
    ]}),
    ("eggs", {"label": "Eggs", "patterns": [
        r"uov[ao]", r"albume", r"tuorl[oi]", r"ovoprodott[oi]", r"lisozima",
        r"eggs?", r"albumen", r"lysozyme",
        r"ei", r"eier\w*", r"eigelb\w*", r"eiklar\w*", r"eipulver", r"vollei\w*", r"huhnerei\w*",
        r"oeufs?", r"huevos?",
    ]}),
    ("fish", {"label": "Fish", "patterns": [
        r"pesc[ei]", r"colla\s+di\s+pesce", r"tonn[oi]", r"acciugh[ae]", r"alic[ei]", r"salmon[ei]",
        r"merluzz[oi]", r"sgombr[oi]", r"baccala", r"stoccafisso", r"sardin[ae]",
        # fish named by species, and surimi (seen on real labels: "SURIMI 40% [GALLINELLA australe ...")
        r"surimi", r"nasell[oi]", r"orat[ae]", r"aring[ah]e?", r"gallinell[ae]", r"branzin[oi]",
        r"spigol[ae]", r"platess[ae]", r"pangasio", r"trot[ae]", r"sogliol[ae]", r"halibut", r"dentice",
        r"cernia", r"palombo",
        r"fish", r"tuna", r"anchovy", r"anchovies", r"salmon", r"mackerel", r"sardines?", r"herrings?",
        r"codfish", r"cod\s+(?:fillets?|loins?|liver)", r"swordfish", r"monkfish", r"haddock", r"pollock",
        r"hake", r"trout", r"sea\s?bass", r"sea\s?bream", r"tilapia",
        r"(?:thun)?fisch(?:e|ol|gelatine|sauce|erzeugnisse)?", r"sardellen?", r"lachs", r"hering\w*",
        r"kabeljau", r"seelachs", r"forellen?", r"makrelen?",
        r"poissons?", r"thon", r"anchois", r"saumon", r"cabillaud", r"merlu", r"harengs?", r"maquereaux?",
        r"truites?",
        r"pescados?", r"atun", r"anchoas?", r"merluza", r"bacalao", r"caballa", r"arenques?", r"truchas?",
        r"boqueron(?:es)?",
    ]}),
    ("peanuts", {"label": "Peanuts", "patterns": [
        r"arachid[ei]", r"peanuts?", r"groundnuts?", r"erdnuss\w*", r"arachides?", r"cacahuetes?",
        r"cacahuates?",
    ]}),
    ("soy", {"label": "Soy", "patterns": [
        r"soia", r"soja\w*", r"soy", r"soya", r"soybeans?", r"soyabeans?", r"edamame", r"tofu",
    ]}),
    ("milk", {"label": "Milk", "patterns": [
        # it
        r"latte", r"lattosio", r"latticello", r"burro", r"panna", r"formaggi", r"formaggio",
        r"siero\s+di\s+latte", r"sieroproteine", r"caseina", r"caseinat[oi]", r"yogurt", r"yoghurt",
        r"yogourt", r"mozzarell[ae]", r"ricott[ae]", r"mascarpone", r"parmigiano", r"reggiano", r"grana",
        r"pecorino", r"gorgonzola", r"provolon[ei]", r"provol[ae]", r"lattiero[- ]casear[io]", r"latticini",
        # cheese names that never say "latte"
        r"emmental(?:er)?", r"edamer", r"edam", r"scamorz[ae]", r"stracchino", r"crescenza", r"fontina",
        r"asiago", r"taleggio", r"burrat[ae]", r"caciott[ae]", r"caciocavallo", r"robiol[ae]",
        r"squacquerone", r"feta", r"brie", r"camembert", r"cheddar", r"gouda", r"gruyere", r"groviera",
        r"parmesan", r"kefir", r"skyr",
        # en
        r"milk", r"butter", r"buttermilk", r"butterfat", r"cream", r"cheese", r"whey", r"casein",
        r"caseinates?", r"lactose", r"dairy", r"ghee",
        # de
        r"\w*milch\w*", r"molke\w*", r"sahne\w*", r"rahm", r"\w*kase", r"joghurt\w*", r"laktose",
        r"butter(?:reinfett|fett|schmalz)", r"quark",
        # fr / es
        r"lait", r"beurre", r"babeurre", r"fromages?", r"lactoserum", r"creme\s+fraiche", r"yaourt",
        r"leche", r"mantequilla", r"nata", r"quesos?", r"lactosa", r"yogur", r"suero\s+lacteo",
    ]}),
    ("nuts", {"label": "Nuts", "patterns": [
        # it
        r"frutta\s+(?:secca\s+)?a\s+guscio", r"mandorl[ae]", r"nocciol[ae]", r"noc[ei]",
        r"noci\s+pecan", r"noci\s+del\s+brasile", r"noci\s+di\s+macadamia", r"anacard[oi]",
        r"pistacchi", r"pistacchio", r"pecan", r"macadamia",
        # en
        r"tree\s+nuts?", r"nuts?", r"almonds?", r"hazelnuts?", r"walnuts?", r"cashews?",
        r"cashew\s+nuts?", r"pistachios?", r"pecans?", r"brazil\s+nuts?",
        # de
        r"(?!erd|kokos|muskat)\w*nuss\w*", r"schalenfruchte?n?", r"mandel\w*", r"pistazien?",
        r"cashew\w*",
        # fr / es
        r"fruits?\s+a\s+coques?", r"amandes?", r"noisettes?", r"noix",
        r"noix\s+de\s+(?:cajou|pecan|macadamia|bresil)", r"pistaches?",
        r"frutos\s+(?:secos\s+)?de\s+cascara", r"frutos\s+secos", r"almendras?", r"avellanas?",
        r"nuez", r"nueces", r"anacardos?", r"pistachos?",
    ]}),
    ("celery", {"label": "Celery", "patterns": [
        r"sedano", r"sedano\s+rapa", r"celery", r"celeriac", r"\w*sellerie\w*", r"celeri", r"apio",
    ]}),
    ("mustard", {"label": "Mustard", "patterns": [
        r"senape", r"mostarda", r"mustard", r"senf\w*", r"moutarde", r"mostaza",
    ]}),
    ("sesame", {"label": "Sesame", "patterns": [
        r"sesam\w*", r"semi\s+di\s+sesamo", r"tahin[ia]?", r"gomasio",
    ]}),
    ("sulphites", {"label": "Sulphites", "patterns": [
        r"\w*solfit\w*", r"anidri\w*\s+solforosa", r"\w*sulfit\w*", r"\w*sulphit\w*",
        r"sul(?:ph|f)ur\s+dioxide", r"schwefeldioxid", r"anhydride\s+sulfureux",
        r"dioxido\s+de\s+azufre",
        r"e[\s-]?22[0-8](?!\s*(?:g|mg|ml|kcal|kj|%)(?![a-z]))",   # E220-E228
    ]}),
    ("lupin", {"label": "Lupin", "patterns": [
        r"lupin\w*", r"altramuz", r"altramuces",
    ]}),
    ("molluscs", {"label": "Molluscs", "patterns": [
        r"mollusch[io]", r"mollusco", r"cozz[ae]", r"vongol[ae]", r"calamar[oi]", r"seppi[ae]",
        r"polp[oi]", r"polipo", r"totan[oi]", r"ostrica", r"ostriche", r"capesante", r"capasanta",
        r"molluscs?", r"mollusks?", r"mussels?", r"clams?", r"squid", r"octopus", r"oysters?",
        r"snails?", r"scallops?", r"cuttlefish",
        r"weichtiere?n?", r"muscheln?", r"tintenfisch\w*", r"austern?",
        r"mollusques?", r"moules?", r"calmars?", r"huitres?", r"escargots?",
        r"moluscos?", r"mejillon(?:es)?", r"almejas?", r"calamar(?:es)?", r"pulpo", r"sepia",
    ]}),
])

# A few plain words per allergen, used only to ask the model a targeted
# second question before we say "nothing found" (see reader.second_look).
MAIN_KEYWORDS = {
    "gluten": ["glutine", "frumento", "orzo", "wheat", "gluten"],
    "crustaceans": ["crostacei", "gamberi", "crustaceans", "shrimp"],
    "eggs": ["uova", "uovo", "albume", "egg"],
    "fish": ["pesce", "tonno", "acciughe", "fish"],
    "peanuts": ["arachidi", "peanuts"],
    "soy": ["soia", "soy", "soja"],
    "milk": ["latte", "lattosio", "burro", "panna", "milk"],
    "nuts": ["frutta a guscio", "nocciole", "mandorle", "noci", "nuts"],
    "celery": ["sedano", "celery"],
    "mustard": ["senape", "mustard"],
    "sesame": ["sesamo", "sesame"],
    "sulphites": ["solfiti", "anidride solforosa", "sulphites"],
    "lupin": ["lupini", "lupin"],
    "molluscs": ["molluschi", "cozze", "vongole", "molluscs"],
}

_B0 = r"(?<![a-z0-9])"   # word boundary, left
_B1 = r"(?![a-z0-9])"    # word boundary, right


def _compile(patterns):
    alts = sorted(patterns, key=len, reverse=True)
    return re.compile(_B0 + "(?:" + "|".join(alts) + ")" + _B1)


_COMPILED = OrderedDict((k, _compile(v["patterns"])) for k, v in ALLERGENS.items())

# --------------------------------------------------------------------------
# 2. False friends: words that look like an allergen but are not.
#    Whole match is blanked, or only the group named "m" when present
#    (e.g. "burro di arachidi": blank "burro di", keep "arachidi").
# --------------------------------------------------------------------------
_FALSE_FRIENDS = [re.compile(_B0 + "(?:" + p + ")" + _B1) for p in [
    # cocoa / shea / coconut butter are not milk
    r"burro\s+di\s+(?:cacao|karite|cocco)",
    r"(?:cocoa|cacao|shea|coconut)\s+butter",
    r"beurre\s+de\s+(?:cacao|karite|coco)",
    r"(?:manteca|mantequilla)\s+de\s+(?:cacao|karite|coco)",
    r"kakaobutter\w*", r"sheabutter\w*",
    # nut / peanut / seed butters: the plant allergen only, not milk
    r"(?P<m>burro\s+d[i']\s*)(?:arachid[ei]|mandorl[ae]|nocciol[ae]|anacardi|pistacchi[o]?|noci|sesamo)",
    r"(?:peanut|almond|cashew|hazelnut|walnut|pistachio|pecan|nut|sesame|soy|soya)\s+(?P<m>butter)",
    r"(?P<m>beurre\s+d[e']\s*)(?:cacahuetes?|arachides?|amandes?|noisettes?)",
    r"(?P<m>(?:mantequilla|crema)\s+de\s+)(?:cacahuetes?|almendras?|avellanas?)",
    # plant "milks": coconut and rice carry no allergen ...
    r"(?:latte|crema|panna)\s+di\s+(?:cocco|riso)",
    r"(?:coconut|rice)\s+(?:milk|cream)",
    r"(?:lait|creme)\s+de\s+(?:coco|riz)",
    r"leche\s+de\s+(?:coco|arroz)",
    r"(?:kokos|kokosnuss|reis)milch\w*",
    # ... the others carry the plant allergen only, not milk
    r"(?P<m>latte\s+d[i']\s*)(?:mandorl[ae]|soia|avena|nocciol[ae]|anacardi|farro|orzo)",
    r"(?:almond|soy|soya|oat|cashew|hazelnut|spelt)\s+(?P<m>milk)",
    r"(?P<m>lait\s+d[e']\s*)(?:amandes?|soja|avoine|noisettes?)",
    r"(?P<m>leche\s+de\s+)(?:almendras?|soja|avena|avellanas?)",
    r"(?:mandel|soja|hafer|dinkel)(?P<m>milch\w*)",
    # nutmeg, coconut, pine nuts, nectarines are not tree nuts (Annex II)
    r"noc[ei]\s+moscat[ae]", r"noc[ei]\s+di\s+cocco",
    r"noix\s+(?:de\s+)?(?:muscade|coco)", r"nuez\s+moscada", r"(?:nuez|nueces)\s+de\s+coco",
    r"(?:kokos|muskat)nuss\w*", r"pine\s+nuts?",
    r"pesc(?:a|he)\s+noc[ei]", r"nocepesc\w*",
    # buckwheat is not wheat
    r"grano\s+saraceno", r"buckwheat", r"buchweizen\w*", r"ble\s+noir", r"sarrasin",
    r"trigo\s+sarraceno",
    # couscous made from maize, rice or pulses is not a gluten cereal
    r"(?:cous\s?cous|cus\s?cus)\s+di\s+(?:mais|riso|ceci|lenticchie|piselli|legumi|quinoa)",
    # lactic acid, cream of tartar are not milk
    r"milchsaure\w*", r"cream\s+of\s+tartar",
]]

# --------------------------------------------------------------------------
# 3. Negations ("senza glutine") -> claims, never "contains".
#    Narrow scope: up to the next comma, and never past " e / ed / con / ai / al /
#    and / with" (and their de/fr/es twins), a digit or "%":
#      "Senza glutine e con latte."               -> only "glutine" is negated
#      "cioccolato senza zucchero e nocciole 30%" -> only "zucchero" is negated
#    Wide scope ("Senza latte, derivati del latte e glutine."): the whole list up
#    to the end of the sentence, but ONLY when all of these hold:
#      - the negation opens its sentence (at most 40 characters in, no comma before);
#      - the list really ENDS the sentence (full stop, ; ! ?, line break, closing
#        bracket or end of text), not a positive turn ("con", "ma", "contiene" ...);
#      - no digits or %, no list item longer than 6 words, and an "e/o/and" or a ":";
#      - it is a PURE list of allergen words: every item, once the joining words
#        (e, o, and ...) and a few filler words (derivati, del, prodotti ...) are
#        removed, is nothing but allergen words.
#    Why: "senza glutine e latte" is ambiguous ("without gluten and milk" or
#    "gluten-free, and milk"). A false alarm is safer than a miss, so the word after
#    "e" is reported unless the clause is a pure allergen list that ends the
#    sentence; only then it is read as a claim. So "Senza zucchero e nocciole." and
#    "Senza glutine e latte intero, zucchero" report the nuts / the milk, while
#    "Senza glutine e latte." and "Non contiene glutine, latte o uova." stay claims.
# --------------------------------------------------------------------------
_NEG_MARK = re.compile(
    _B0 + r"(?P<mark>senza|priv[oaie]\s+di|non\s+contien[ei]|non\s+contengono|free\s+from|free\s+of|"
    r"does\s+not\s+contain|contains\s+no|sans|ohne|sin|libre\s+de|exempt[es]*\s+de|"
    r"ne\s+contient\s+pas\s+de?)" + _B1)
_NEG_TAIL = re.compile(r"[^,.;:()\[\]!?]{0,60}")
# the scope of a negation also stops where a new statement starts
_NEG_STOP = re.compile(_B0 + r"(?:contiene|contengono|contains?|contient|enthalt|ingredient\w*|zutaten|"
                       r"puo|potrebbe|may|peut|kann|tracce|traces?|spuren|trazas)" + _B1)
# ... and, for the wide scope, where the sentence turns positive ("senza glutine, con latte")
_NEG_STOP_WIDE = re.compile(_B0 + r"(?:contiene|contengono|contains?|contient|enthalt|ingredient\w*|zutaten|"
                            r"puo|potrebbe|may|peut|kann|tracce|traces?|spuren|trazas|"
                            r"con|with|avec|mit|ma|pero|but|aber)" + _B1)
# where a NARROW negation scope ends (besides , . ; : brackets and the stops above)
_NEG_NARROW_END = re.compile(
    r"(?<![a-z0-9'])(?:e|ed|et|und|y|and|con|with|avec|mit|ai|al|allo|alla|agli|alle|au|aux)(?![a-z0-9'])"
    r"|(?<![a-z0-9'])all'|[0-9%]")
# the only non-allergen words a PURE negated list may hold ("senza latte e derivati del latte")
_PURE_FILLER = {"e", "ed", "o", "od", "ne", "and", "or", "nor", "et", "ou", "ni", "und", "oder", "y",
                "di", "del", "dello", "della", "dei", "degli", "delle", "d", "of", "de", "du", "des", "von",
                "suoi", "loro", "its", "their", "derivati", "derivato", "derivatives", "derivative",
                "derived", "prodotti", "prodotto", "products", "product", "a", "base", "aggiunti",
                "aggiunto", "added"}
_NEG_WORD = re.compile(
    _B0 + r"(?:[a-z]+-free|[a-z]+\s+free(?!\s+(?:range|from|of)" + _B1 + r")|[a-z]+frei)" + _B1)
_NEG_CONJ = re.compile(_B0 + r"(?:e|ed|o|ne|and|or|nor|et|ou|ni|und|oder|y)" + _B1)
_CONNECTOR_END = re.compile(r"(?:,|" + _B0 + r"(?:e|ed|o|ne|di|del|dello|della|dei|degli|delle|da|and|or|of|"
                            r"et|ou|de|du|des|und|oder|von|y)" + r")\s*$")
_WIDE_CAP = 140

# A model misread of "Senza" ("Sezza glutine", "Seenza glutine", "Secca glutine") must not turn a
# claim into an allergen. Kept narrow on purpose: one token, starts with "se", ends with "a",
# edit distance <= 2 from "senza", directly before an allergen word, and opening a sentence.
_SENZA_LIKE = re.compile(_B0 + r"(?P<tok>se[a-z]{1,3}a)(?P<gap>\s+)(?=[a-z])")

# --------------------------------------------------------------------------
# 3b. Recipe / serving-suggestion text printed on the pack is not the pack's
#     ingredients list ("Ingredienti per 1 porzione: ... 150 ml di latte intero").
# --------------------------------------------------------------------------
_RECIPE_LIST = re.compile(
    _B0 + r"(?:ingredient(?:i|s|es)|zutaten)\s+(?:per|for|fur|pour|para)\s+(?:circa\s+|ca\.?\s+)?"
    r"(?:\d+|una?|due|tre|quattro|one|two|four)\s*(?:[-/]\s*\d+\s*)?"
    r"(?:porzion[ei]|person[ae]|servings?|portions?|portionen|personen|raciones|personas)" + _B1)
_RECIPE_HEAD = re.compile(
    _B0 + r"(?:preparazione|ricetta|procedimento|"
    r"(?:suggeriment[oi]|consigli[o]?|modalita)\s+(?:di|per\s+la)\s+preparazione|"
    r"suggeriment[oi]\s+per\s+servire|serving\s+suggestions?|preparation|recipe|zubereitung|rezept)"
    + _B1 + r"\s*:")
_RECIPE_VERB = re.compile(
    _B0 + r"(?:aggiung\w+|scaldare|versare|unire|mescolare\s+con|servire\s+con)" + _B1
    + r"[^,.;:()\[\]!?]{0,60}")


def _edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


# --------------------------------------------------------------------------
# 4. Traces: from a marker up to the next full stop.
# --------------------------------------------------------------------------
_TRACE_MARK = re.compile(
    _B0 + r"(?:puo\s+contenere|potrebbe\s+contenere|possono\s+contenere|tracce|"
    r"possibile\s+presenza|presenza\s+eventuale|eventuale\s+presenza|"
    r"stabilimento\s+(?:che|dove|in\s+cui)|"
    r"may\s+(?:also\s+)?contain|traces?|"
    r"(?:produced|made|manufactured|packed|processed)\s+in\s+a\s+(?:facility|factory|plant|site)|"
    r"(?:facility|factory)\s+that|"
    r"peut\s+contenir|peuvent\s+contenir|"
    r"kann\b[^.]{0,80}?enthalten|spuren|"
    r"puede\s+contener|pueden\s+contener|trazas)" + _B1)
# a traces sentence without a full stop still ends where a new statement starts
_TRACE_STOP = re.compile(
    _B0 + r"(?:contiene|contengono|contains|enthalt|contient|ingredient\w*|zutaten)" + _B1)
_FULL_STOP = re.compile(r"(?<![0-9])\.|\.(?![0-9])")

_SPECIAL = {"ß": "ss", "œ": "oe", "Œ": "oe", "æ": "ae", "Æ": "ae", "’": "'", "‘": "'", "`": "'"}


def _normalise(text: str):
    """Lowercase, strip accents. Returns (normalised, index map to the input)."""
    out, idx = [], []
    for i, ch in enumerate(text):
        if ch.isspace():
            rep = " "
        elif ch in _SPECIAL:
            rep = _SPECIAL[ch]
        else:
            rep = "".join(c for c in unicodedata.normalize("NFKD", ch)
                          if not unicodedata.combining(c)).lower()
        for c in rep:
            out.append(c)
            idx.append(i)
    return "".join(out), idx


def _dedup(words):
    seen, out = set(), []
    for w in words:
        k = w.lower()
        if k not in seen:
            seen.add(k)
            out.append(w)
    return out


def _pure_allergen_list(scope: str) -> bool:
    """True when `scope` is nothing but allergen words, joining words and filler
    ("latte, derivati del latte e glutine"). Blanked false friends ("#") are not pure."""
    work = list(scope)
    for rx in _COMPILED.values():
        for m in rx.finditer(scope):
            for i in range(m.start(), m.end()):
                work[i] = " "
    rest = re.split(r"[\s,:;'/]+", "".join(work))
    return all(not w or w in _PURE_FILLER for w in rest)


def _prepare(text: str, false_friends, negate_on: bool = True):
    """Shared, deterministic pre-processing: normalise, blank false friends and
    negated phrases, find the "may contain" spans.
    negate_on=False skips the negations (used for the second look's quotes).
    Returns None for empty input, else (text, idx, cur, spans, negations)."""
    if not text or not isinstance(text, str):
        return None
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"(?<=\w)-[ \t]*\r?\n\s*(?=\w)", "", text)     # join words hyphenated at a line end
    norm, idx = _normalise(text)
    if not norm:
        return None
    work = list(norm)

    def blank(a, b):
        for i in range(a, b):
            if work[i] != " ":
                work[i] = "#"

    # (a) false friends
    for rx in false_friends:
        for m in rx.finditer("".join(work)):
            if "m" in m.groupdict() and m.group("m") is not None:
                blank(m.start("m"), m.end("m"))
            else:
                blank(m.start(), m.end())

    # which positions of the normalised text were line breaks in the original
    is_nl = [text[i] in "\r\n" for i in idx]

    def is_stop_char(cur, i):
        ch = cur[i]
        if ch in ";!?":
            return True
        if ch == ".":
            return not (0 < i < len(cur) - 1 and cur[i - 1].isdigit() and cur[i + 1].isdigit())
        return False

    def blank_line_before(cur, i):
        """True when position i sits right after a blank line (or the start of the text)."""
        j, breaks = i - 1, 0
        while j >= 0 and cur[j] == " ":
            breaks += is_nl[j]
            j -= 1
        return j < 0 or breaks >= 2

    def opens_sentence(cur, a, strict=False):
        """Start of the sentence the word at `a` belongs to, or None when it is further than
        40 characters back or there is a comma / colon / bracket / new statement in between.
        strict=True accepts only the start of the text, a sentence end or a blank line."""
        i = a - 1
        while i >= 0 and a - i <= 41:
            ch = cur[i]
            if is_stop_char(cur, i):
                return i + 1
            if ch in ",:()[]":
                return None
            if is_nl[i]:
                if blank_line_before(cur, i + 1):
                    return i + 1
                before = cur[:i].rstrip()
                if (not strict and text[idx[a]].isupper() and before
                        and before[-1] not in ",:([" and not _CONNECTOR_END.search(before)):
                    return i + 1
            i -= 1
        if i < 0:
            return 0
        return None

    def newline_cut(cur, s, b):
        """A line break ends a negation, unless the line clearly runs on ("... e\nlattosio")."""
        for i in range(s, b):
            if is_nl[i] and cur[s:i].strip():
                if not _CONNECTOR_END.search(cur[s:i].rstrip()):
                    return i
        return b

    def narrow_end(cur, s):
        b = _NEG_TAIL.match(cur, s).end()
        stop = _NEG_STOP.search(cur, s, b)
        if stop:
            b = stop.start()
        elif b < len(cur) and cur[b - 1].isalnum() and cur[b].isalnum():
            cut = cur.rfind(" ", s, b)                  # 60-char cap hit mid-word: back off
            if cut > 0:
                b = cut
        end = _NEG_NARROW_END.search(cur, s, b)        # never past " e ", " con ", a digit, "%" ...
        if end:
            b = end.start()
        return newline_cut(cur, s, b)

    def wide_end(cur, a, s):
        """End of a whole negated list ("Senza latte, derivati del latte e glutine."), or None."""
        head = opens_sentence(cur, a)
        if head is None or _NEG_STOP.search(cur, head, a):
            return None
        end = None
        for i in range(s, min(len(cur), s + _WIDE_CAP)):
            if is_stop_char(cur, i) or cur[i] in ")]":
                end = i
                break
            if cur[i] in "([":
                return None                             # "Senza glutine e latte (intero)": not a clean end
            if is_nl[i] and cur[s:i].strip() and not _CONNECTOR_END.search(cur[s:i].rstrip()):
                end = i
                break
        if end is None:
            if len(cur) - s > _WIDE_CAP:
                return None                             # no sentence end in sight: stay narrow
            end = len(cur)
        if _NEG_STOP_WIDE.search(cur, s, end):
            return None                                 # turns positive ("... e lattosio, con uova"): stay narrow
        scope = cur[s:end]
        if re.search(r"[0-9%]", scope):
            return None                                 # quantities: this is an ingredients list
        if not (re.match(r"\s*:", scope) or _NEG_CONJ.search(scope)):
            return None                                 # "A, B, C" with no "e/o": could be a list
        if any(len(seg.split()) > 6 for seg in re.split(r"[,:]", scope)):
            return None
        if not _pure_allergen_list(scope):
            return None                                 # "senza zucchero e nocciole": report the nuts
        return end

    # (a2) recipe / serving-suggestion text is not the ingredients list
    cur = "".join(work)
    for m in _RECIPE_LIST.finditer(cur):
        end = len(cur)
        for i in range(m.end(), len(cur)):
            if is_nl[i] or (cur[i] == "." and is_stop_char(cur, i)):
                end = i
                break
        blank(m.start(), end)
    for m in _RECIPE_HEAD.finditer(cur):
        nl = next((i for i in range(m.end(), len(cur)) if is_nl[i]), None)
        if nl is None:
            nl = next((i for i in range(m.end(), len(cur)) if is_stop_char(cur, i)), len(cur))
        stop = _NEG_STOP.search(cur, m.end(), nl)
        blank(m.start(), stop.start() if stop else nl)
    for m in _RECIPE_VERB.finditer(cur):
        stop = _NEG_STOP.search(cur, m.start(), m.end())
        blank(m.start(), stop.start() if stop else m.end())

    # (b) negations: remembered (for claims), then blanked
    negations = []

    def negate(a, b):
        negations.append((a, b, "".join(work[a:b])))
        blank(a, b)

    cur = "".join(work)
    done = 0
    for m in (_NEG_MARK.finditer(cur) if negate_on else ()):
        a, s = m.start(), m.end()
        if a < done:
            continue                                    # already inside a wider negation
        b = narrow_end(cur, s)
        wide = wide_end(cur, a, s)
        if wide is not None and wide > b:
            b = wide
        negate(a, b)
        done = b
    # a misread "Senza" in front of an allergen word, opening a sentence
    cur = "".join(work)
    for m in (_SENZA_LIKE.finditer(cur) if negate_on else ()):
        tok = m.group("tok")
        if tok == "senza" or _edit_distance(tok, "senza") > 2:
            continue
        head = opens_sentence(cur, m.start(), strict=True)
        if head is None or cur[head:m.start()].strip():
            continue
        if not any(rx.match(cur, m.end()) for rx in _COMPILED.values()):
            continue
        negate(m.start(), narrow_end(cur, m.end()))
    for m in (_NEG_WORD.finditer("".join(work)) if negate_on else ()):
        negate(m.start(), m.end())

    # (c) traces spans
    cur = "".join(work)
    spans = []
    for m in _TRACE_MARK.finditer(cur):
        end = len(cur)
        dot = _FULL_STOP.search(cur, m.end())
        if dot:
            end = dot.start()
        stop = _TRACE_STOP.search(cur, m.end(), end)
        if stop:
            end = stop.start()
        spans.append((m.start(), end))
    return text, idx, cur, spans, negations


def _match(prep, compiled: dict) -> dict:
    """Run {key: regex} over prepared text -> {"contains": {...}, "traces": {...}}."""
    text, idx, cur, spans, _ = prep
    out = {"contains": {}, "traces": {}}
    for key, rx in compiled.items():
        for m in rx.finditer(cur):
            in_traces = any(a <= m.start() < b for a, b in spans)
            word = text[idx[m.start()]: idx[m.end() - 1] + 1].strip()
            out["traces" if in_traces else "contains"].setdefault(key, []).append(word)
    for bucket in ("contains", "traces"):
        out[bucket] = {k: _dedup(v) for k, v in out[bucket].items()}
    return out


def find_allergens(text: str) -> dict:
    """Decide, in code, which of the 14 allergens a label text declares.

    Returns {"contains": {key: [words as printed]},
             "traces":   {key: [words as printed]},
             "claims":   ["senza glutine", ...]}
    """
    return _find(text, negate_on=True)


def find_allergens_quoted(text: str) -> dict:
    """find_allergens with negation OFF: for the second look's quotes, where a quoted
    word is evidence that the word is printed. False friends and traces still apply."""
    return _find(text, negate_on=False)


def _find(text: str, negate_on: bool) -> dict:
    result = {"contains": {}, "traces": {}, "claims": []}
    prep = _prepare(text, _FALSE_FRIENDS, negate_on)
    if prep is None:
        return result
    text, idx, _, _, negations = prep
    for a, b, scope in negations:
        scope = re.sub(r"(?:[\s-]free|frei)$", "", scope)        # "glutenfrei" -> "gluten"
        if any(rx.search(scope) for rx in _COMPILED.values()):
            result["claims"].append(text[idx[a]: idx[b - 1] + 1].strip())
    result["claims"] = _dedup([c for c in result["claims"] if c])
    result.update(_match(prep, _COMPILED))
    return result


# --------------------------------------------------------------------------
# 5. "My other triggers": things OUTSIDE the EU 14. The law does not make
#    labels highlight these, so the user types them. Same rule: code decides.
#    Synonyms are written in normalised form (lowercase, no accents).
# --------------------------------------------------------------------------
EXTRA_TRIGGERS: "OrderedDict[str, list]" = OrderedDict([
    ("aubergine", ["melanzana", "melanzane", "aubergine", "aubergines", "eggplant", "eggplants",
                   "brinjal", "berenjena", "berenjenas"]),
    ("tomato", ["pomodoro", "pomodori", "pomodorini", "tomato", "tomatoes", "tomate", "tomates",
                "tomaten"]),
    ("kiwi", ["kiwi", "kiwis"]),
    ("strawberry", ["fragola", "fragole", "strawberry", "strawberries", "fraise", "fraises",
                    "erdbeere", "erdbeeren", "fresa", "fresas"]),
    ("peach", ["pesca", "pesche", "peach", "peaches", "peche", "peches", "pfirsich", "pfirsiche",
               "melocoton", "melocotones"]),
    ("apple", ["mela", "mele", "apple", "apples", "pomme", "pommes", "apfel", "manzana", "manzanas"]),
    ("banana", ["banana", "banane", "bananas", "bananes", "bananen", "platano", "platanos"]),
    ("garlic", ["aglio", "garlic", "ail", "knoblauch", "ajo"]),
    ("onion", ["cipolla", "cipolle", "onion", "onions", "oignon", "oignons", "zwiebel", "zwiebeln",
               "cebolla", "cebollas"]),
    ("corn", ["mais", "granturco", "granoturco", "corn", "maize", "sweetcorn", "cornflour",
              "cornstarch", "maiz"]),
    ("pork", ["maiale", "suino", "suina", "suini", "pork", "prosciutto", "pancetta", "speck", "lardo",
              "strutto", "guanciale", "salame", "bacon", "ham", "lard", "porc", "schwein",
              "schweinefleisch", "cerdo"]),
    ("beef", ["manzo", "bovino", "bovina", "bovini", "beef", "vitello", "veal", "boeuf", "rind",
              "rindfleisch", "vacuno", "ternera"]),
    ("chicken", ["pollo", "chicken", "gallina", "poulet", "huhn", "hahnchen", "hahnchenfleisch"]),
    ("honey", ["miele", "honey", "miel", "honig"]),
    ("cocoa", ["cacao", "cocoa", "cioccolato", "chocolate", "kakao", "chocolat", "schokolade"]),
    ("coconut", ["cocco", "coconut", "coconuts", "coco", "kokos", "kokosnuss"]),
])

# words that only look like a trigger: "zona di pesca" is fishing, not peach
_CUSTOM_FALSE_FRIENDS = [re.compile(_B0 + "(?:" + p + ")" + _B1) for p in [
    r"(?:zona|zone|metodo|attrezz[oi]|area|aree)\s+d[ia]\s+(?P<m>pesca)",
    r"(?P<m>pesca)\s+(?:sostenibile|responsabile|a\s+canna|all'amo|con\s+ami)",
    r"(?P<m>peche)\s+(?:durable|responsable|a\s+la\s+ligne)",
    r"(?:zone|methode)\s+de\s+(?P<m>peche)",
    r"(?P<m>pommes?)\s+de\s+terre",                      # potato, not apple
]]

_TRIGGER_GROUP = {}
for _g, _syns in EXTRA_TRIGGERS.items():
    for _w in [_g] + _syns:
        _TRIGGER_GROUP.setdefault(_w, _g)


def _clean_word(word) -> str:
    norm, _ = _normalise(unicodedata.normalize("NFC", str(word or "")))
    return re.sub(r"\s+", " ", norm).strip(" .;:,")


def trigger_group(word: str):
    """The EXTRA_TRIGGERS group a user word belongs to (plural tolerant), or None."""
    w = _clean_word(word)
    for cand in (w, w[:-1] if w.endswith("s") else None, w[:-2] if w.endswith("es") else None):
        if cand and cand in _TRIGGER_GROUP:
            return _TRIGGER_GROUP[cand]
    return None


def custom_synonyms(word: str) -> list:
    """What we look for when the user types `word`: the whole group, or the word itself."""
    group = trigger_group(word)
    if group:
        return _dedup([group] + EXTRA_TRIGGERS[group])
    w = _clean_word(word)
    return [w] if w else []


def _plural_forms(w: str) -> set:
    """Simple singular/plural tolerance for a word that is not in the table.
    English: kiwi/kiwis, tomatoes -> tomato. Italian: zucchina/zucchine, carciofo/carciofi,
    arancia/arance. Never swaps -ca/-ce or -ce/-ca, so "pesce" (fish) and "pesca" (peach)
    stay two different words."""
    forms = {w}
    if " " in w or len(w) < 4:
        return forms
    if w.endswith("es") and len(w) > 4:
        forms.add(w[:-2])
    if w.endswith("s"):
        forms.add(w[:-1])
        return forms
    stem, hard = w[:-1], w[-2] in "cgh"
    if w.endswith(("ca", "ga")):
        forms.add(stem + "he")                    # pesca -> pesche, never pesce
    elif w.endswith(("cia", "gia")):
        forms.update({w[:-2] + "e", stem + "e"})  # arancia -> arance
    elif w.endswith("a"):
        forms.add(stem + "e")                     # zucchina -> zucchine
    elif w.endswith(("co", "go")):
        forms.update({stem + "hi", stem + "i"})   # fico -> fichi, asparago -> asparagi
    elif w.endswith("io"):
        forms.add(stem)                           # carciofio-style: pistacchio -> pistacchi
    elif w.endswith("o"):
        forms.add(stem + "i")                     # carciofo -> carciofi
    elif w.endswith(("che", "ghe")):
        forms.add(w[:-2] + "a")                   # pesche -> pesca
    elif w.endswith(("chi", "ghi")):
        forms.add(w[:-2] + "o")                   # fichi -> fico
    elif w.endswith("e"):
        forms.add(stem + "i")                     # limone -> limoni
        if not hard:
            forms.add(stem + "a")                 # zucchine -> zucchina (not pesce -> pesca)
    elif w.endswith("i"):
        forms.update({stem + "o", stem + "e"})    # carciofi -> carciofo, limoni -> limone
    return forms


def _custom_regex(word: str):
    group = trigger_group(word)
    if group:
        alts = [re.escape(s).replace(r"\ ", r"\s+") for s in custom_synonyms(word)]
    else:
        w = _clean_word(word)
        if len(w) < 2:
            return None
        alts = [re.escape(s).replace(r"\ ", r"\s+") + r"(?:s|es)?" for s in _plural_forms(w)]
    return re.compile(_B0 + "(?:" + "|".join(sorted(alts, key=len, reverse=True)) + ")" + _B1)


def find_custom_split(text: str, words: list) -> dict:
    """Like find_custom, but split into {"contains": {...}, "traces": {...}}.
    Negated phrases ("senza pomodoro") are not counted."""
    return _custom_split(text, words, negate_on=True)


def find_custom_quoted(text: str, words: list) -> dict:
    """find_custom_split with negation OFF (for the second look's quotes)."""
    return _custom_split(text, words, negate_on=False)


def _custom_split(text: str, words: list, negate_on: bool) -> dict:
    compiled, seen_groups = OrderedDict(), set()
    for word in words or []:
        key = _clean_word(word)
        ident = trigger_group(word) or key
        if not key or ident in seen_groups:
            continue                              # "eggplant, melanzana": one entry is enough
        rx = _custom_regex(word)
        if rx is not None:
            seen_groups.add(ident)
            compiled[key] = rx
    prep = _prepare(text, _CUSTOM_FALSE_FRIENDS, negate_on)
    if prep is None or not compiled:
        return {"contains": {}, "traces": {}}
    return _match(prep, compiled)


def find_custom(text: str, words: list) -> dict:
    """Match the user's own trigger words (outside the EU 14) in a label text.

    Each word is matched normalised, as a whole word, plural tolerant; if it
    belongs to a group in EXTRA_TRIGGERS, every synonym of the group is matched
    too ("eggplant" finds "melanzane"). Returns {user word: [words as printed]}.
    """
    split = find_custom_split(text, words)
    out = OrderedDict()
    for bucket in ("contains", "traces"):
        for key, found in split[bucket].items():
            out[key] = _dedup(out.get(key, []) + found)
    return dict(out)


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------
def _selftest() -> int:
    n = 0

    def check(text, contains=(), traces=(), not_contains=(), claims=None):
        nonlocal n
        r = find_allergens(text)
        for k in contains:
            assert k in r["contains"], f"expected contains {k!r} in {text!r} -> {r}"
            n += 1
        for k in traces:
            assert k in r["traces"], f"expected traces {k!r} in {text!r} -> {r}"
            n += 1
        for k in not_contains:
            assert k not in r["contains"], f"unexpected contains {k!r} in {text!r} -> {r}"
            n += 1
        if claims is not None:
            assert len(r["claims"]) >= claims, f"expected >= {claims} claims in {text!r} -> {r}"
            n += 1
        return r

    # the demo label
    r = check("INGREDIENTI: farina di frumento, zucchero, burro di cacao, latte scremato in polvere, "
              "nocciole 13%, lecitina di soia. Può contenere tracce di arachidi.",
              contains=["gluten", "milk", "nuts", "soy"], traces=["peanuts"], not_contains=["peanuts"])
    assert r["contains"]["milk"] == ["latte"], r; n += 1          # cocoa butter did not count
    assert set(r["contains"]) == {"gluten", "milk", "nuts", "soy"}, r; n += 1
    assert set(r["traces"]) == {"peanuts"}, r; n += 1

    # false friends
    check("Ingredienti: pasta di cacao, zucchero, burro di cacao, vaniglia.", not_contains=["milk"])
    check("Ingredients: sugar, cocoa butter, cocoa mass, vanilla.", not_contains=["milk"])
    check("Ingredienti: latte di cocco 60%, acqua, zucchero.", not_contains=["milk", "nuts"])
    check("Ingredients: coconut milk, water, nutmeg, salt.", not_contains=["milk", "nuts"])
    check("Ingredienti: patate, noce moscata, sale, noce di cocco.", not_contains=["nuts"])
    check("Ingredienti: farina di grano saraceno, acqua.", not_contains=["gluten"])
    check("Ingredients: buckwheat flour, water.", not_contains=["gluten"])
    check("Ingredienti: burro di karité, olio di girasole.", not_contains=["milk"])
    check("Ingredients: shea butter, sunflower oil.", not_contains=["milk"])
    r = check("Ingredienti: burro di arachidi 90%, sale.", contains=["peanuts"], not_contains=["milk"])
    r = check("Ingredients: peanut butter, sugar, salt.", contains=["peanuts"], not_contains=["milk", "nuts"])
    check("Ingredienti: acqua, latte di mandorla 8%, zucchero.", contains=["nuts"], not_contains=["milk"])
    check("Ingredienti: bevanda a base di latte di soia, cacao.", contains=["soy"], not_contains=["milk"])
    check("Ingredienti: latte di avena, olio di girasole.", contains=["gluten"], not_contains=["milk"])
    check("Ingredients: water, maltodextrin, coconut, doughnut glaze, butternut squash.",
          not_contains=["gluten", "nuts", "milk"])
    check("Ingredienti: lattuga, polpa di pomodoro, acido lattico.", not_contains=["milk", "molluscs"])

    # negations -> claims
    r = check("Biscotti senza glutine. Ingredienti: farina di riso, zucchero, uova.",
              contains=["eggs"], not_contains=["gluten"], claims=1)
    assert "senza glutine" in [c.lower() for c in r["claims"]], r; n += 1
    check("Gluten-free. Ingredients: rice flour, sugar, egg.", contains=["eggs"],
          not_contains=["gluten"], claims=1)
    check("Free from milk. Ingredients: rice flour, sugar.", not_contains=["milk"], claims=1)
    check("Non contiene lattosio. Ingredienti: farina di riso.", not_contains=["milk"], claims=1)
    check("Prodotto privo di glutine e lattosio.", not_contains=["gluten", "milk"], claims=1)
    check("Sans gluten. Ingrédients: farine de riz, sucre, œufs.", contains=["eggs"],
          not_contains=["gluten"], claims=1)
    check("Ohne Milch. Zutaten: Reismehl, Zucker, Haselnüsse.", contains=["nuts"],
          not_contains=["milk"], claims=1)
    check("Sin gluten. Ingredientes: harina de arroz, leche, huevo.", contains=["milk", "eggs"],
          not_contains=["gluten"], claims=1)
    check("Glutenfrei und laktosefrei. Zutaten: Reis, Sojalecithin.", contains=["soy"],
          not_contains=["gluten", "milk"], claims=2)
    # a "senza" claim must not hide a later real ingredient
    check("Senza olio di palma. Ingredienti: farina di frumento, burro, uova.",
          contains=["gluten", "milk", "eggs"])
    check("Senza glutine. Ingredienti: farina di riso. Può contenere tracce di glutine.",
          traces=["gluten"], not_contains=["gluten"])

    # --- fixes from the real-label test (5 Dec) -------------------------------------------
    # 1. a negated LIST is negated to the end of the sentence, not only to the first comma
    r = check("INGREDIENTI: acqua, semi di soia decorticati [8,7%], sale marino, vitamine B2, B12, D2.\n"
              "Senza latte, derivati del latte e glutine.\nNaturalmente senza lattosio.",
              contains=["soy"], not_contains=["milk", "gluten"], claims=1)
    assert set(r["contains"]) == {"soy"}, r; n += 1
    check("Non contiene glutine, latte o uova. Ingredienti: farina di riso, zucchero.",
          not_contains=["gluten", "milk", "eggs"], claims=1)
    check("Senza: glutine, lattosio. Ingredienti: farina di riso, nocciole.", contains=["nuts"],
          not_contains=["gluten", "milk"], claims=1)
    check("Free from gluten, milk and eggs. Ingredients: rice flour, soy lecithin.", contains=["soy"],
          not_contains=["gluten", "milk", "eggs"], claims=1)
    # ... but it never swallows a real ingredients list
    check("Senza glutine. Ingredienti: farina di riso, latte, uova e burro.", contains=["milk", "eggs"],
          not_contains=["gluten"])
    check("Ingredienti: farina di frumento, margarina senza grassi idrogenati, latte, uova e sale.",
          contains=["gluten", "milk", "eggs"])
    check("Senza glutine, con latte fresco e uova.", contains=["milk", "eggs"], not_contains=["gluten"])
    check("Senza glutine, latte 30%, uova e sale.", contains=["milk", "eggs"], not_contains=["gluten"])
    check("Senza glutine, uova, latte, sale", contains=["eggs", "milk"], not_contains=["gluten"])
    check("Senza glutine\nLatte intero, zucchero, uova", contains=["milk", "eggs"], not_contains=["gluten"])
    check("Senza glutine e\nlattosio. Ingredienti: riso, soia.", contains=["soy"],
          not_contains=["gluten", "milk"])
    check("Senza glutine\nSenza lattosio, senza uova", not_contains=["gluten", "milk", "eggs"], claims=3)
    # 2. fish named by species, and surimi
    check("Ingredienti: SURIMI 40% [GALLINELLA australe (Chelidonichthys kumu), zucchero], acqua, "
          "amido di FRUMENTO, estratto di GRANCHIO, UOVO.", contains=["fish", "gluten", "crustaceans", "eggs"])
    for word in ("nasello", "filetti di orata", "aringhe affumicate", "merluzzo", "tonni", "trota salmonata",
                 "branzino", "stoccafisso", "haddock", "Kabeljau", "cabillaud", "merluza", "cod fillets"):
        check("Ingredienti: " + word + ", sale.", contains=["fish"])
    check("Ingredienti: purea di pesca 40%, zucchero. Cod. 12345. Lotto L123.", not_contains=["fish"])
    check("Ingredienti: pesche sciroppate, pesca noce.", not_contains=["fish", "nuts"])
    # 3. a misread "Senza" (seen: Sezza / Seenza / Secca glutine) is a claim, not an allergen
    for bad in ("Sezza", "Seenza", "Secca"):
        r = check("Conservare in frigorifero dopo l'apertura. Consumare entro alcuni giorni.\n\n"
                  + bad + " glutine   Vegano\nProdotto in Spagna", not_contains=["gluten"], claims=1)
    # ... but "secca" inside a real ingredient never hides a hit
    check("Ingredienti: frutta secca, glutine di frumento, sale.", contains=["gluten"])
    check("Ingredienti: pasta secca glutine di frumento, sale.", contains=["gluten"])
    check("Ingredienti: zucchero, frutta\nsecca nocciole 20%, sale.", contains=["nuts"])
    check("Ingredienti: uva\n\nsecca, latte.", contains=["milk"])
    check("Ingredienti: senape, latte, sedano.", contains=["mustard", "milk", "celery"])
    # 4. recipe / serving-suggestion text is not the pack's ingredients list
    r = check("Ingredienti per 1 porzione: 50 g di fiocchi d'avena teneri 5 ml di sciroppo d'agave "
              "150 ml di latte intero 1 pizzico di cannella in polvere\n"
              "Preparazione: Scaldare il latte in un pentolino e unire i fiocchi d'avena. Cuocere per "
              "ca. 3 - 4 minuti. A fine cottura aggiungere tutti gli altri ingredienti, mescolare e servire.\n\n"
              "IT Fiocchi d'avena integrali, teneri. Può contenere tracce di altri cereali contenenti glutine.",
              contains=["gluten"], not_contains=["milk"])
    assert set(r["contains"]) == {"gluten"}, r; n += 1
    check("Ingredienti: farina di riso, zucchero. Preparazione: aggiungere 2 uova e 100 ml di latte.",
          not_contains=["eggs", "milk"])
    check("Ingredienti: farina di frumento, latte in polvere, uova.\nPreparazione: versare in acqua calda.",
          contains=["gluten", "milk", "eggs"])
    check("Preparazione: scaldare il latte. Ingredienti: fiocchi d'avena, nocciole.",
          contains=["gluten", "nuts"], not_contains=["milk"])
    check("Ingredienti: latte con aggiunta di vitamine, zucchero.", contains=["milk"])
    # 5. cheese names that never say "latte"
    for word in ("emmental", "Edamer", "scamorza affumicata", "stracchino", "crescenza", "fontina", "Asiago",
                 "taleggio", "mozzarella", "Parmigiano Reggiano", "Grana Padano", "pecorino", "gorgonzola",
                 "ricotta", "mascarpone", "provolone", "burrata"):
        check("Ingredienti: " + word + ", sale.", contains=["milk"])
    # 6. cuscus
    check("Ingredienti: cuscus 60%, verdure.", contains=["gluten"])
    check("Ingredienti: couscous, ceci.", contains=["gluten"])
    check("Ingredienti: cuscus di mais e riso, sale.", not_contains=["gluten"])
    # a real misread of "anidride solforosa"
    check("Ingredienti: Albicocche, conservante ANIDRIE SOLFOROSA", contains=["sulphites"])

    # --- demo fixes (5 Dec, afternoon) ----------------------------------------------------
    # 7. a negation must not hide an allergen that comes after " e / con / al / a digit / %"
    r = check("Senza glutine e con latte.", contains=["milk"], not_contains=["gluten"], claims=1)
    assert r["contains"]["milk"] == ["latte"], r; n += 1
    check("cioccolato senza zucchero e nocciole 30%", contains=["nuts"])
    check("Cioccolato senza zucchero e nocciole.", contains=["nuts"])          # not a pure allergen list
    check("Senza glutine e latte intero, zucchero, sale.", contains=["milk"], not_contains=["gluten"])
    check("Senza glutine ed uova fresche 20%.", contains=["eggs"], not_contains=["gluten"])
    check("Senza zucchero aggiunto al latte intero.", contains=["milk"])
    check("Senza glutine ai frutti di bosco e nocciole.", contains=["nuts"], not_contains=["gluten"])
    check("Pasta senza glutine all'uovo.", contains=["eggs"], not_contains=["gluten"])
    check("Gluten free with milk chocolate.", contains=["milk"], not_contains=["gluten"])
    check("Free from gluten and made with milk.", contains=["milk"], not_contains=["gluten"])
    check("Senza glutine 100% latte.", contains=["milk"], not_contains=["gluten"])
    check("Senza glutine e lattosio, con uova.", contains=["milk", "eggs"], not_contains=["gluten"])
    # ... but a pure list of allergen words that ends the sentence is still a claim
    for claim, keys in (("Senza latte, derivati del latte e glutine.", ["milk", "gluten"]),
                        ("Non contiene glutine, latte o uova.", ["gluten", "milk", "eggs"]),
                        ("Senza: glutine, lattosio.", ["gluten", "milk"]),
                        ("Senza glutine e latte.", ["gluten", "milk"]),
                        ("Prodotto senza glutine e senza lattosio.", ["gluten", "milk"]),
                        ("Free from gluten, milk and eggs.", ["gluten", "milk", "eggs"]),
                        ("Senza latte e derivati.", ["milk"]),
                        ("Senza uova e latte\nIngredienti: farina di riso, zucchero.", ["eggs", "milk"])):
        r = check(claim, not_contains=keys, claims=1)
        assert not r["contains"], r; n += 1
    # the second look's quotes are matched with negation OFF
    q = find_allergens_quoted("Senza glutine e con latte . senza nocciole")
    assert {"gluten", "milk", "nuts"} <= set(q["contains"]), q; n += 1
    q = find_allergens_quoted("burro di cacao . può contenere tracce di latte")
    assert "milk" not in q["contains"] and "milk" in q["traces"], q; n += 1
    assert "tomato" in find_custom_quoted("senza pomodoro", ["tomato"])["contains"]; n += 1
    assert "tomato" not in find_custom_split("senza pomodoro", ["tomato"])["contains"]; n += 1
    # 8. "farina 00" is soft-wheat flour
    for word in ("farina 00", "Farina 0", "farina tipo 00", "FARINA TIPO 0", "farina di tipo 00"):
        check("Ingredienti: " + word + ", acqua, sale.", contains=["gluten"])
    check("Ingredienti: farina di riso, acqua.", not_contains=["gluten"])
    check("Ingredienti: farina di mais 00, acqua.", not_contains=["gluten"])
    # 9. surimi and fish named by species
    for word in ("surimi", "nasello", "orata", "aringa", "aringhe", "gallinella", "merluzzo", "tonno",
                 "salmone", "acciughe", "alici", "sgombro", "sardine", "branzino", "spigola", "platessa",
                 "pangasio", "trota", "baccalà", "stoccafisso"):
        check("Ingredienti: " + word + ", olio, sale.", contains=["fish"])
    check("Ingredienti: pesca, pesche, zucchero.", not_contains=["fish"])
    check("Ingredienti: purea di pesca 40%, zucchero. Pesca sostenibile.", not_contains=["fish"])

    # traces
    check("Ingredients: sugar, cocoa. May contain traces of milk and nuts.",
          traces=["milk", "nuts"], not_contains=["milk", "nuts"])
    check("Ingredienti: riso, sale. Prodotto in uno stabilimento che utilizza anche latte, uova e soia.",
          traces=["milk", "eggs", "soy"], not_contains=["milk", "eggs", "soy"])
    check("Ingrédients: sucre, cacao. Peut contenir des traces de lait et de fruits à coque.",
          traces=["milk", "nuts"], not_contains=["milk"])
    check("Zutaten: Zucker, Kakao. Kann Spuren von Erdnüssen und Milch enthalten.",
          traces=["peanuts", "milk"], not_contains=["peanuts", "milk", "nuts"])
    check("Ingredientes: azúcar, cacao. Puede contener trazas de leche.", traces=["milk"],
          not_contains=["milk"])
    check("Produced in a facility that also handles peanuts and sesame. Ingredients: oats, honey.",
          traces=["peanuts", "sesame"], contains=["gluten"], not_contains=["peanuts"])
    # traces sentence with no full stop must not swallow the next statement
    check("Può contenere tracce di arachidi\nContiene: latte, soia", traces=["peanuts"],
          contains=["milk", "soy"])
    # traces first, ingredients after a full stop
    check("Può contenere frutta a guscio. Ingredienti: zucchero, LATTE intero in polvere.",
          traces=["nuts"], contains=["milk"], not_contains=["nuts"])

    # multi-language, plurals, accents, upper case, evidence as printed
    r = check("ZUTATEN: Weizenmehl, Zucker, Vollmilchpulver, Haselnüsse, Sojalecithin, Eier.",
              contains=["gluten", "milk", "nuts", "soy", "eggs"])
    assert r["contains"]["nuts"] == ["Haselnüsse"], r; n += 1
    check("Ingrédients: farine de blé, beurre, œufs, noisettes, lait écrémé en poudre.",
          contains=["gluten", "milk", "eggs", "nuts"])
    check("Ingredientes: harina de trigo, mantequilla, huevos, almendras, cacahuetes.",
          contains=["gluten", "milk", "eggs", "nuts", "peanuts"])
    check("Ingredienti: tonno, olio di oliva, sale. Vino (contiene solfiti), E223, senape, sedano, "
          "semi di sesamo, farina di lupini, gamberi, cozze.",
          contains=["fish", "sulphites", "mustard", "celery", "sesame", "lupin", "crustaceans",
                    "molluscs"])
    check("Ingredients: WHEAT flour, BARLEY malt extract, whey powder (MILK), almonds, sulphur dioxide.",
          contains=["gluten", "milk", "nuts", "sulphites"])
    check("farina di fru-\nmento, zucchero", contains=["gluten"])
    check("", not_contains=["milk"])
    assert len(ALLERGENS) == 14; n += 1

    # "my other triggers" (outside the EU 14)
    def custom(text, words, expect=(), absent=()):
        nonlocal n
        r = find_custom(text, words)
        for k in expect:
            assert k in r, f"expected custom {k!r} in {text!r} -> {r}"
            n += 1
        for k in absent:
            assert k not in r, f"unexpected custom {k!r} in {text!r} -> {r}"
            n += 1
        return r

    r = custom("Ingredienti: melanzane grigliate 60%, olio di semi di girasole, sale.", ["eggplant"],
               expect=["eggplant"])
    assert r["eggplant"] == ["melanzane"], r; n += 1
    custom("Ingredients: grilled eggplants, oil.", ["Melanzana"], expect=["melanzana"])
    custom("Ingredientes: berenjena, aceite.", ["aubergine"], expect=["aubergine"])
    custom("Ingredienti: pesce spada, olio, sale.", ["peach", "pesca"], absent=["peach", "pesca"])
    custom("Ingredienti: purea di pesca 40%, zucchero.", ["pesce", "fish"], absent=["pesce", "fish"])
    custom("Ingredienti: purea di pesche 40%, zucchero.", ["peach"], expect=["peach"])
    custom("Tonno. Zona di pesca FAO 71. Pesca sostenibile.", ["peach"], absent=["peach"])
    custom("Ingredienti: polpa di pomodoro, cipolla, aglio.", ["tomatoes", "onion", "kiwi"],
           expect=["tomatoes", "onion"], absent=["kiwi"])
    custom("Ingredients: kiwis, sugar.", ["kiwi"], expect=["kiwi"])
    custom("Ingredienti: zucchine, carote, sale.", ["zucchina", "carota", "carrots"],
           expect=["zucchina", "carota"], absent=["carrots"])      # plural yes, translation no
    custom("Ingredienti: zucchina, carciofi, arance, limoni.", ["zucchine", "carciofo", "arancia", "limone"],
           expect=["zucchine", "carciofo", "arancia", "limone"])
    custom("Ingredienti: purea di pesca, pesche sciroppate.", ["pesce"], absent=["pesce"])
    custom("Ingredienti: pesci, sale.", ["pesce"], expect=["pesce"])
    custom("Ingredients: quinoa, lentils, salt.", ["lentil", "quinoas"], expect=["lentil", "quinoas"])
    custom("Senza pomodoro. Ingredienti: riso, sale.", ["tomato"], absent=["tomato"])
    custom("Ingredienti: pasta di cacao, burro di cacao, latte di cocco.", ["cocoa", "coconut"],
           expect=["cocoa", "coconut"])
    custom("Ingredienti: melanzane, pomodoro.", ["eggplant", "melanzana"], expect=["eggplant"],
           absent=["melanzana"])                      # same group typed twice -> one entry
    custom("Ingredients: pineapple, potato (pommes de terre), peppercorn.", ["apple", "corn"],
           absent=["apple", "corn"])
    s = find_custom_split("Ingredienti: riso, sale. Può contenere tracce di melanzane.", ["eggplant"])
    assert "eggplant" in s["traces"] and "eggplant" not in s["contains"], s; n += 1
    assert find_custom("", ["kiwi"]) == {} and find_custom("kiwi", []) == {}; n += 1
    assert trigger_group("Eggplants") == "aubergine" and trigger_group("quinoa") is None; n += 1
    assert len(EXTRA_TRIGGERS) == 16; n += 1
    return n


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        import json
        print(json.dumps(find_allergens(" ".join(sys.argv[1:])), ensure_ascii=False, indent=2))
    else:
        count = _selftest()
        print(f"allergens.py self-test OK - {count} asserts passed")
