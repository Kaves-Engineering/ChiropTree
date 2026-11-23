"""Build data/chiroptera_foraging.json: how each bat hunts, and in what space.

Two traits, after the bat-guild scheme of Denzinger & Schnitzler (2013,
Front. Physiol. 4:164, doi:10.3389/fphys.2013.00164):

  Hunting strategy (foraging mode)
    haw  aerial hawking      catches flying prey in the air
    trw  trawling            takes prey from or just above the water surface
    gle  gleaning            picks prey off leaves, branches, walls or the ground
    per  perch hunting       waits on a perch and sallies out after passing prey
                             (fly-catching; flutter detection)
    hov  hovering at plants  hovers at flowers or fruit to feed
    lnd  landing at plants   lands on the plant to feed on fruit or flowers

  Foraging space (habitat)
    ope  open space          high and far from vegetation and the ground
    edg  edge space          along vegetation edges, in gaps, low over water
    nar  narrow space        inside clutter, close to vegetation or the ground

A species can have several of each. Each code carries a level: 2 = typical,
1 = possible but not usual (AfroBaT's own scale, which the HMW text is read onto).

Sources, in order of preference:

1. AfroBaT (Cosentino, Castiello & Maiorano 2023, Sci. Data 10:623,
   doi:10.1038/s41597-023-02472-w), the pre-imputation tables (trophic traits
   were never imputed). CC0, figshare 10.6084/m9.figshare.23587260.v1, into
   data/raw/afrobat/:
       curl -L -o "AfroBaT pre-imputation dataset.zip" https://ndownloader.figshare.com/files/41975886
       unzip "AfroBaT pre-imputation dataset.zip"
   feeding_strategy:  Hawking->haw  Trawling->trw  Gleaning->gle
                      Flycatching->per  Hovering->hov  Perching->lnd
   foraging_habitat:  Open->ope  Clutter_Edge->edg  Clutter->nar
   ("Perching" is coded only for fruit bats, so it is landing to feed, not
   perch hunting; perch hunting is AfroBaT's "Flycatching".)

2. Handbook of the Mammals of the World vol. 9 (Wilson & Mittermeier 2019),
   the "Food and Feeding" paragraph of each species account, from the Plazi
   treatments data/size/fetch_hmw.py caches. AfroBaT's main reference is the
   same handbook. The paragraph is free text, so it is read sentence by
   sentence with the patterns below, and every code keeps the sentence it was
   read from, so a reader can check it on the card and at Plazi. A sentence
   that hedges ("probably", "likely") marks its codes "h"; one that reasons from
   other species or from wing shape ("as do other long-fingered bats", "based
   on wing morphology") marks them "i"; a clause that says "sometimes",
   "occasionally" or "also" sets the level to 1; a clause with "not" or "never"
   is skipped. READ_AS overrides the patterns for sentences checked by hand.

Nothing is filled in from the genus: foraging differs between close relatives
(Myotis hawks, gleans and trawls), so a species no source describes stays out.
A name that has since been split gives its codes to every daughter, as diet does.

Run: uv run data/build_foraging.py
"""
import csv
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "size"))
from call_import_lib import SPLIT_ASSIGNMENTS  # noqa: E402
from import_hmw import MANIFEST, PLAZI, account_name, resolve_account, text_of  # noqa: E402
from size_lib import SizeResolver, norm, sha256  # noqa: E402

OUT = HERE / "chiroptera_foraging.json"
TAXONOMY = HERE / "chiroptera_taxonomy.json"
AFROBAT = HERE / "raw" / "afrobat" / "AfroBaT pre-imputation dataset"
AFROBAT_FILES = {
    "AfroBaT_feeding_strategy.csv": "2dfacf394d4297617091ac305f664b5290b20550f08e375f1cd53046de7e2f16",
    "AfroBaT_foraging_habitat.csv": "5401c6be1f8206bf2f19f858082ea65a8905c838ddb070da7da9ed92736a98c5",
}
AFROBAT_COLUMNS = {
    "AfroBaT_feeding_strategy.csv": ("m", {"Hawking": "haw", "Trawling": "trw", "Gleaning": "gle",
                                           "Flycatching": "per", "Hovering": "hov", "Perching": "lnd"}),
    "AfroBaT_foraging_habitat.csv": ("h", {"Open": "ope", "Clutter_Edge": "edg", "Clutter": "nar"}),
}

# AfroBaT names MDD v2.5 does not resolve on its own
AFROBAT_NAMES = {
    "Macronycteris commersoni": "Macronycteris commersonii",  # spelling
    "Rhinolophus rhodesiae": "Rhinolophus swinnyi",  # MDD ranks rhodesiae as a subspecies of R. swinnyi
}

MODES = {
    "haw": "Aerial hawking", "trw": "Trawling", "gle": "Gleaning", "per": "Perch hunting",
    "hov": "Hovering at plants", "lnd": "Landing at plants",
}
SPACES = {"ope": "Open space", "edg": "Edge space", "nar": "Narrow space"}
MODE_NOTES = {
    "haw": "catches flying prey in the air",
    "trw": "takes prey from or just above the water surface",
    "gle": "picks prey off leaves, branches, walls or the ground",
    "per": "waits on a perch and sallies out after passing prey",
    "hov": "hovers at flowers or fruit to feed",
    "lnd": "lands on the plant to feed on fruit or flowers",
}
SPACE_NOTES = {
    "ope": "high and far from vegetation and the ground",
    "edg": "along vegetation edges, in gaps, low over water",
    "nar": "inside clutter, close to vegetation or the ground",
}

# ------------------------------------------------------------ HMW text rules
# Each pattern is tried on every clause of the Food and Feeding paragraph.
GROUND_OR_PLANT = (r"(?:leaves|leaf surfaces?|foliage|vegetation|branches|twigs|bark|tree ?trunks?|trunks|"
                   r"walls?|cave walls|ceilings?|rocks?|ground|soil|substrates?|surfaces? of (?:leaves|plants|vegetation))")
MODE_PATTERNS = {
    "haw": [r"hawk(?![- ]?moths?)", r"\baerial(?:ly)?[- ](?:insectivor|forag|feed|pursuit|captur|hunt|predat|insect|tactic)",
            r"\baerially\b", r"\baerial (?:and|or) (?:[\w-]+ )?(?:glean|substrate)",
            r"\b(?:captur|catch|caught|tak|taken|seiz|eat|pursu|hunt|snatch)\w*\s+(?:[\w,]+\s+){0,6}?"
            r"(?:in flight|on the wing|in (?:the )?(?:open )?air|in mid-?air|while flying|during flight)",
            r"\bin[- ]flight (?:captur|feed|forag)", r"\bforag\w* on the wing"],
    "trw": [r"trawl", r"\bgaff", r"(?:from|off|at|near|skim\w*) (?:the )?(?:surface of (?:the )?(?:water|streams?|rivers?|ponds?|lakes?|pools?)"
            r"|water(?:'s|’s)? surface)", r"\b(?:catch|captur|tak|eat|feed)\w* (?:on )?(?:small )?fish\b",
            r"\bfishing bats?\b"],
    "gle": [r"glean", r"\b(?:pick\w*|pluck\w*|snatch\w*|tak(?:es?|ing|en)\b(?! off)|captur\w*|seiz\w*|grab\w*)\s+(?:[\w,]+\s+){0,6}?"
            r"(?:from|off) (?:the )?(?:[\w-]+ ){0,2}" + GROUND_OR_PLANT,
            r"\b(?:land|alight)\w* (?:on|to take|to capture)\s+(?:[\w,]+\s+){0,3}?(?:prey|insects?|arthropods?|spiders?)",
            r"\b(?:captur|catch|tak)\w* (?:[\w]+ ){0,2}on (?:the )?ground\b",
            r"\bground[- ]forag", r"\bforag\w* on the ground", r"\bpassive listening"],
    "per": [r"perch[- ]?hunt",r"sit[- ]and[- ]wait", r"\bfly-?catch(?:ing|es|er bat)\b", r"\bsall(?:y|ies|ying)\b",
            r"flutter[- ]detect", r"\bwait\w* perched", r"\b(?:hang\w*|wait\w*|hunt\w*|scan\w*) (?:[\w,]+ ){0,3}?from (?:a |its |their )?perch",
            r"\bfrom (?:a |its |their )?(?:feeding |hunting )?perch\w*,? (?:[\w,]+ ){0,5}?(?:prey|insects?|sall|attack|wait|captur)"],
    # a nectar or fruit bat hovering at its food; a hovering insect-eater is gleaning
    "hov": [r"\bhover\w*\s+(?:[\w,]+\s+){0,6}?(?:flowers?|blossoms?|inflorescences?|nectar|fruits?)",
            r"(?:flowers?|blossoms?|inflorescences?|nectar)\w*\s+(?:[\w,]+\s+){0,6}?(?:while |by )?hover"],
    "lnd": [r"\b(?:land|alight|cling|hang)\w* (?:on|onto|at|in front of|near) (?:[\w-]+ ){0,3}?(?:flowers?|blossoms?|fruits?|"
            r"inflorescences?|infructescences?|figs?|fallen fruits?)", r"\blands? on the ground for (?:fallen )?fruit",
            r"\bhold(?:s|ing)? onto (?:the )?flowers?"],
}
SPACE_PATTERNS = {
    "ope": [r"(?<!semi-)\bopen[- ]space", r"\bopen[- ]air\b", r"(?<!semi-)\bopen (?:areas?|habitats?|country|landscapes?|sky|spaces)\b",
            r"\b(?:above|over) (?:the )?(?:forest |tree )?canop(?:y|ies)\b(?!-)", r"\bhigh above", r"\bhigh[- ]fl(?:y|ying|ight)",
            r"\bfl(?:y|ies|ying) high\b", r"\bat great heights?\b", r"\bhigh in the (?:air|sky)",
            r"\bwell over \d+ m\b"],
    "edg": [r"(?<![-\w])edges?\b(?!-space)", r"\bedge[- ]space", r"\bclutter[- ]edge", r"\bclearings?\b",
            r"\bgaps?\b(?! (?:in|between) (?:the |its )?(?:front |upper |lower )?(?:teeth|incisors))",
            r"\bsemi-open\b", r"\bforest borders?\b", r"\b(?:over|above) (?:calm|still|open|slow[- ]\w+|standing) water",
            r"\balong (?:the )?(?:forest |woodland |vegetation )?(?:edges?|roads?|tracks?|trails?|rivers?|streams?|"
            r"hedgerows?|tree ?lines?|paths?|margins?|banks?|riverbanks?|coasts?|shorelines?)",
            r"\b(?:forest|woodland) margins?", r"\b(?:over|above) (?:the )?(?:open )?(?:water|streams?|rivers?|ponds?|lakes?|"
            r"pools?|lagoons?|reservoirs?|canals?|waterways?|the sea)\b", r"\blow over\b", r"\bwater surface",
            r"\btree ?lines?\b", r"\bhedgerows?", r"\b(?:around|near|at) (?:street ?)?(?:lights?|lamps?|street ?lamps?)",
            r"\bstreet ?lights?", r"\bforest (?:roads?|tracks?|trails?)"],
    "nar": [r"(?<![-\w])clutter(?!-free|[- ]edge|ed-edge)", r"\bcluttered", r"\bnarrow[- ]space",
            r"\bwithin (?:the )?(?:dense )?(?:forest|vegetation|foliage|canopy|undergrowth|understor\w*)",
            r"\bdense (?:vegetation|forest|foliage|undergrowth|understor\w*|thickets?|scrub)",
            r"\bunderstor(?:y|ey|ies)", r"\bundergrowth", r"\bclose to (?:the )?(?:vegetation|foliage|ground|leaves|branches)",
            r"\bnear (?:the )?ground", r"\blow to the ground", r"\b(?:among|between) (?:the )?(?:trees|branches|foliage|vegetation|leaves)",
            r"\binside (?:the )?forest", r"\b(?:beneath|below|under) (?:the )?(?:forest )?canopy", r"\bsub-?canopy",
            r"\bforest interior"],
}
# food that is not prey: catching it "on the wing" is not hawking
PLANT_FOOD = re.compile(r"(?i)\b(?:fruits?|figs?|flowers?|nectar|pollen|seeds?|infructescences?|blossoms?)\b")
# clauses that place the bat while it is not foraging, or where it was caught
# (a roost is checked per clause: "forages within 1 km of cave roosts, in clearings" still places it)
ROOST = re.compile(r"(?i)\b(?:roosts?|roosting)\b")
NOT_FORAGING = re.compile(r"(?i)\b(?:drink\w*|wetting|commut\w*|emit\w*|"
                          r"net(?:s|ted|ting)?|mist-?net\w*|trap(?:s|ped)?|(?:was|were|been|being) (?:captured|caught|recorded|collected)|"
                          r"(?:it|they|individuals|specimens) (?:is|are|was|were|has been|have been) (?:\w+ )?(?:captured|caught|netted|collected))\b")
# what follows these is what the bat does not do, or what other bats do
CONTRAST = re.compile(r"(?i)\b(?:rather than|instead of|in contrast to|unlike|than (?:do |does )?(?:other|most|typical))\b[^,;.]*")
OTHERS = re.compile(r"(?i)\bother (?:[\w-]+ ){0,3}(?:bats|phyllostomids|vespertilionids|species|members|congeners|relatives)\b")
NEGATION = re.compile(r"(?i)\b(?:not|never|nor|no evidence|absent|avoid\w*)\b|\bunlike\b")
OCCASIONAL = re.compile(r"(?i)\b(?:occasionally|sometimes|rarely|seldom|also|at times|less often|less frequently|"
                        r"opportunistic\w*|can also|may also|on occasion|infrequently|in some cases)\b")
HEDGE = re.compile(r"(?i)\b(?:probably|likely|possibly|presumably|apparently|may|might|perhaps|thought to|"
                   r"suggest\w*|expected|believed|presumed|assumed|reportedly|appears? to|seems? to|could|apparent)\b")
INFERRED = re.compile(r"(?i)\bother (?:[\w-]+ ){0,3}(?:bats|species of|members|congeners|relatives)\b|\bknowledge of other\b|\bas do\b|\blike all\b|"
                      r"\blike (?:other|related|its)\b|\bsimilar (?:to|foraging|feeding)\b|\bcongeners?\b|\brelated species\b|"
                      r"\bbased on (?:its )?(?:wing|morpholog|echolocation|call|skull|dental)|\bwing morphology\b|"
                      r"\bno (?:specific )?information\b|\bnothing is known\b")
# a clause ends at ; or at ", but"/" but " / ", and" before a new verb is too fine; ; and but are enough
CLAUSE = re.compile(r";|\bbut\b|\bwhereas\b|\bwhile\b(?! flying)|\bunlike\b")

# Sentences read by hand where the patterns get them wrong: account title prefix
# + start of the sentence -> the codes it really gives ({} = none).
READ_AS: dict[tuple[str, str], dict] = {
    # the riverbanks are where its food plant spreads, not where it forages
    ("Dobsonia minor", "It regularly feeds on infructesences"): {},
    # a comparison of wing shapes, not three strategies it uses
    ("Myotis tricolor", "Itis a clutter-edge forager"): {"m": {}, "h": {"edg": 2}},
}


def sentences(paragraph: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(“\"])", paragraph) if s.strip()]


def food_and_feeding(text: str) -> str:
    start = text.find("Food and Feeding")
    if start < 0:
        return ""
    end = min([i for i in (text.find(h, start) for h in ("Breeding.", "Activity patterns", "Movements, Home range"))
               if i > start] or [start + 3000])
    return text[start + len("Food and Feeding"):end].lstrip(" .")


def read_sentence(sentence: str) -> dict[str, dict[str, int]]:
    """{'m': {code: level}, 'h': {code: level}} for one sentence."""
    found: dict[str, dict[str, int]] = {"m": {}, "h": {}}
    text = OTHERS.sub(" ", CONTRAST.sub(" ", sentence))
    # a space named in a sentence about drinking, roosting, commuting or a
    # capture record says where the bat was, not where it forages
    placed = not NOT_FORAGING.search(sentence)
    for clause in CLAUSE.split(text):
        if NEGATION.search(clause):
            continue
        plant = bool(PLANT_FOOD.search(clause))
        for code, patterns in MODE_PATTERNS.items():
            if code == "haw" and plant:
                continue
            level = match_level(clause, patterns)
            if level:
                found["m"][code] = max(found["m"].get(code, 0), level)
        if not placed or (ROOST.search(clause) and not re.search(r"(?i)\bforag", clause)):
            continue
        for code, patterns in SPACE_PATTERNS.items():
            level = match_level(clause, patterns)
            if level:
                found["h"][code] = max(found["h"].get(code, 0), level)
    return found


def match_level(clause: str, patterns: list[str]) -> int:
    """0 when no pattern matches; else 2, or 1 when the clause says "sometimes",
    "also" and the like before the match ("hawks, and can also glean": hawking
    is typical, gleaning occasional)."""
    best = 0
    for pattern in patterns:
        for m in re.finditer(pattern, clause, re.I):
            best = max(best, 1 if OCCASIONAL.search(clause[:m.end()]) else 2)
    return best


def hmw_records(resolver: SizeResolver, by_id: dict) -> tuple[dict, list]:
    """MDD id -> HMW record; and every sentence read, for review."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    splits = {norm(k): v for k, v in SPLIT_ASSIGNMENTS.items()}
    records, review = {}, []
    for doc, meta in sorted(manifest.items()):
        title = html.unescape(meta["title"]).split()
        if len(title) < 2 or not title[1].islower():
            continue  # a genus or family treatment
        xml = (PLAZI / f"{doc}.xml").read_text(encoding="utf-8", errors="replace")
        paragraph = food_and_feeding(text_of(xml))
        if not paragraph:
            continue
        printed, species, _ = resolve_account(resolver, account_name(xml), title)
        targets, basis = ([species["id"]], "s") if species else ([], "")
        if not species and norm(printed) in splits:
            targets, basis = splits[norm(printed)]["daughters"], "p"
        if not targets:
            continue
        rec = {"d": doc, "p": meta["page"], "n": printed, "m": {}, "h": {}, "t": []}
        for sentence in sentences(paragraph):
            key = next((k for k in READ_AS if printed.startswith(k[0]) and sentence.startswith(k[1])), None)
            found = READ_AS[key] if key else read_sentence(sentence)
            if not (found.get("m") or found.get("h")):
                continue
            flags = ("h" if HEDGE.search(sentence) else "") + ("i" if INFERRED.search(sentence) else "")
            rec["t"].append(sentence)
            index = len(rec["t"]) - 1
            review.append((printed, sentence, found, flags))
            for trait in ("m", "h"):
                for code, level in found.get(trait, {}).items():
                    old = rec[trait].get(code)
                    if not old:
                        rec[trait][code] = [level, flags, [index]]
                    else:
                        old[0] = max(old[0], level)
                        # a code is hedged or inferred only if every sentence giving it is
                        old[1] = "".join(f for f in old[1] if f in flags)
                        old[2].append(index)
        if rec["t"]:
            for mdd_id in targets:
                records[mdd_id] = dict(rec, b=basis)
    return records, review


def afrobat_records(resolver: SizeResolver) -> dict:
    for name, digest in AFROBAT_FILES.items():
        got = sha256(AFROBAT / name)
        if got != digest:
            raise SystemExit(f"{name}: sha256 {got} != pinned {digest}; fetch it again (see docstring)")
    splits = {norm(k): v for k, v in SPLIT_ASSIGNMENTS.items()}
    records: dict[str, dict] = defaultdict(lambda: {"m": {}, "h": {}})
    for name, (trait, columns) in AFROBAT_COLUMNS.items():
        with (AFROBAT / name).open(encoding="latin-1") as handle:
            for row in csv.DictReader(handle):
                coded = {code: int(row[col]) for col, code in columns.items() if row[col] in ("1", "2")}
                if not coded:
                    continue
                binomial = f"{row['Genus']} {row['Species']}"
                split = splits.get(norm(binomial))
                if split:
                    targets, basis = split["daughters"], "p"
                else:
                    species, _ = resolver.resolve(AFROBAT_NAMES.get(binomial, binomial))
                    targets, basis = ([species["id"]], "s") if species else ([], "")
                for mdd_id in targets:
                    records[mdd_id][trait] = {c: [lv, "", []] for c, lv in coded.items()}
                    records[mdd_id]["n"] = binomial
                    records[mdd_id]["b"] = basis
    return dict(records)


def main() -> None:
    taxonomy = json.loads(TAXONOMY.read_text(encoding="utf-8"))["species"]
    by_id = {s["id"]: s for s in taxonomy}
    resolver = SizeResolver()
    afro = afrobat_records(resolver)
    hmw, review = hmw_records(resolver, by_id)

    species = {}
    for s in sorted(taxonomy, key=lambda s: s["sciName"]):
        sources = []
        if s["id"] in afro:
            sources.append(dict(afro[s["id"]], r="afrobat"))
        if s["id"] in hmw:
            sources.append(dict(hmw[s["id"]], r="hmw"))
        if sources:
            species[s["sciName"].replace("_", " ")] = sources

    result = {
        "_meta": {
            "scheme": "Denzinger A, Schnitzler H-U (2013) Bat guilds, a concept to classify the highly diverse "
                      "foraging and echolocation behaviors of microchiropteran bats. Front. Physiol. 4:164. "
                      "doi:10.3389/fphys.2013.00164",
            "modes": MODES, "mode_notes": MODE_NOTES, "spaces": SPACES, "space_notes": SPACE_NOTES,
            "levels": {"2": "typical", "1": "possible but not usual"},
            "flags": {"h": "the source hedges (probably, likely)",
                      "i": "the source infers it from related species or from wing shape"},
            "bases": {"s": "described under this species' own name",
                      "p": "described under the name before the species was split"},
            "sources": {
                "afrobat": {"label": "AfroBaT", "citation": "Cosentino F, Castiello G, Maiorano L (2023) A dataset on "
                            "African bats' functional traits. Scientific Data 10:623.",
                            "doi": "10.1038/s41597-023-02472-w", "data": "10.6084/m9.figshare.23587260.v1",
                            "licence": "CC0-1.0", "sha256": AFROBAT_FILES},
                "hmw": {"label": "HMW 9 (2019)", "citation": "Wilson DE, Mittermeier RA (eds) (2019) Handbook of the "
                        "Mammals of the World. Vol. 9. Bats. Lynx Edicions, Barcelona. Food and Feeding, via Plazi.",
                        "page": "https://tb.plazi.org/GgServer/html/{}"},
            },
            "shape": "species name -> list of source records {r: source, b: basis, n: name in the source, "
                     "m: {mode: [level, flags, [sentence indexes]]}, h: {space: [...]}, t: [sentences] (HMW), "
                     "d: Plazi treatment, p: page}",
        },
        "species": species,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    review_path = HERE / "raw" / "afrobat" / "hmw_foraging_review.tsv"
    with review_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        for printed, sentence, found, flags in review:
            writer.writerow([printed, " ".join(f"{k}{v}" for k, v in found["m"].items()),
                             " ".join(f"{k}{v}" for k, v in found["h"].items()), flags, sentence])

    def count(trait):
        return Counter(c for recs in species.values() for c in {c for r in recs for c in r[trait]})
    print(f"{OUT.name}: {len(species)} of {len(taxonomy)} species "
          f"(AfroBaT {len(afro)}, HMW {len(hmw)}, both {len(set(afro) & set(hmw))})")
    print("  with a mode:", sum(any(r["m"] for r in v) for v in species.values()),
          " with a space:", sum(any(r["h"] for r in v) for v in species.values()))
    print("  modes:", dict(count("m").most_common()))
    print("  spaces:", dict(count("h").most_common()))
    print(f"  review: {review_path}")


if __name__ == "__main__":
    main()
