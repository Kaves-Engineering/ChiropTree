# Tree of Bat Life

A lightweight, static tree and range map for bat (Chiroptera) taxonomy,
phylogenetic placement, and echolocation call characteristics. Built for lab
use, with no backend required.

Published with GitHub Pages.

## What's here

- **`chiroptera-tree.html`** — the main page: an expandable bat taxonomy tree,
  species search with licensed iNaturalist photos, and a clickable country
  range map. Deployed as the site's homepage.
- **`data/chiroptera_taxonomy.json`** — generated taxonomy data, Chiroptera
  subset of the [Mammal Diversity Database](https://www.mammaldiversity.org)
  (MDD) v2.5 release ([doi:10.5281/zenodo.21654811](https://doi.org/10.5281/zenodo.21654811)).
- **`data/echolocation_reference.json`** — a **starter** family/genus-level
  reference of echolocation call type, duty cycle, and peak frequency, hand
  compiled from standard comparative literature (Jones & Holderied 2007;
  Fenton & Simmons 2015; Neuweiler 2000; see `_meta.primary_sources` in the
  file itself). This is illustrative, not exhaustive or species-verified —
  treat it as a starting point to expand, not a citable primary source.
- **`data/build_taxonomy.py`** — regenerates `chiroptera_taxonomy.json` from
  the MDD release CSV (auto-downloads it into `data/raw/`, which is
  gitignored).
- **`data/danish_names.json`** — genuine Danish common names, fetched from
  [GBIF](https://www.gbif.org)'s vernacular-name records (mainly Denmark's
  National Checklist and Catalogue of Life). Danish names for bats barely
  exist outside the ~17 species found in Denmark — species without a
  recorded name are simply absent from this file rather than given an
  invented one.
- **`data/world_map.json`** — country outlines for the range map drawn in
  every species record: Equal Earth-projected, simplified SVG path strings plus
  centre points for the small islands the 110m outlines are too coarse to
  show, and a name index that resolves all 224 country spellings the MDD
  export uses. Built from [Natural Earth](https://www.naturalearthdata.com)
  (public domain).
- **`data/build_world_map.py`** — regenerates `world_map.json` from two
  Natural Earth GeoJSON files (auto-fetch commands are in the script's
  docstring; they land in the gitignored `data/raw/`). It reports any country
  name in the taxonomy it cannot place — that count should stay at zero. It
  also re-attributes Crimea from Russia's polygon to Ukraine's (Natural
  Earth's default draws it as Russian, which reflects control, not recognised
  sovereignty), using Shapely for that one boolean cut — declared as an inline
  `uv run` script dependency, so `uv run data/build_world_map.py` picks it up
  without adding it to the project's own dependencies.
- **`data/build_danish_names.py`** — regenerates `danish_names.json` by
  querying GBIF's species-match and vernacular-name APIs for every species
  in `chiroptera_taxonomy.json` (falls back to each species' MSW3-era name
  when MDD's current genus placement is ahead of GBIF's backbone, e.g. the
  *Eptesicus* → *Cnephaeus* split). Takes a few minutes; re-run after
  regenerating the taxonomy from a new MDD release.
- **`data/gbif_country_supplement.json`** — countries GBIF has real
  occurrence records for that MDD's own `countryDistribution` column omits
  (MDD's country list is a checklist column that lags real-world records —
  e.g. it was missing 4 of Denmark's 17 established species). Built from
  [GBIF](https://www.gbif.org) occurrence data by
  `data/build_country_distribution.py`; a country only counts if it has at
  least 3 non-fossil, non-captive, present-status records, to filter out
  vagrants/escapes/misidentifications. Merged into `countryDistribution`
  client-side at page load (see `luMergeCountrySupplement` in either page) —
  additive only, never removes or overrides an MDD-asserted country, and
  untouched by re-running `build_taxonomy.py` against a new MDD release.
- **`data/build_country_distribution.py`** — regenerates
  `gbif_country_supplement.json`. Caches per-species GBIF results in
  `data/raw/gbif_country_cache.json` (gitignored) so an interrupted run
  resumes cheaply; takes roughly 10–20 minutes for the full species list.
- **`data/chiroptera_name_history.json`** — what every bat species was called
  before, and which species it was split from. Built by
  **`data/build_name_history.py`** from two tables of the same MDD v2.5
  release: the species table's `taxonomyNotes` ("split from…", "previously
  included…", "moved from *A* to *B*", with their citations) and its MSW3
  (2005) and CMW (2020) names, plus the separate synonym table
  (`Species_Syn_v2.5.csv`, ~68 MB, auto-downloaded into `data/raw/`), which
  lists every name combination a species has carried, dated by the first use
  Hesperomys records. That date is a lower bound on the record, not always the
  year of the taxonomic act, and the page says so.

  A split link needs one of two signals. Either MDD's note says so, or the
  species' own name was once used as a subspecies of another current species.
  A subspecies usage on its own only counts when the species was *described*
  as a subspecies, or MSW3 did not list it as a species. One author's 1906
  trinomial does not make a split. A species MSW3 did not list cannot have
  been split before 2005, so its split year is taken from citations dated
  2005 or later. batnames.org (Simmons & Cirranello) was surveyed as a second
  source, but its species entries carry only name, authority and common name,
  and its history is free-text genus commentary, so the card links to its
  genus pages instead of paraphrasing them.

  On the page, the history shows in four places:
  - **Tree rows.** A species row carries "was *Eptesicus*" (its genus in MSW3,
    when that differs) and "split 2013" in the right-hand column. On phones
    only one tag fits, and the split takes priority.
  - **Split arrows.** Selecting a species draws dashed arrows from the older
    species to the one split from it, wherever both rows are open.
  - **Name history card section.** The name chain, the "split from" and
    "split from this one" lists (each name opens that species), the MSW3, CMW
    and MDD names side by side, MDD's note with references, and the synonyms.
  - **Search.** Search matches former names: "Eptesicus serotinus" finds
    *Cnephaeus serotinus*.

  The file loads after the taxonomy, so it never delays the first tree. The
  clone pages stamp `HISTORY_URL` to `null` and show none of this. Re-run the
  builder after updating the taxonomy to a new MDD release.
- **`data/chiroptera_body_size.json`**: each bat species' forearm length and
  body mass, from 46 sources. Built by **`data/size/build_size.py`** from one
  CSV per source in `data/size/`. Each CSV is written by that source's
  `data/size/import_<source>.py` from the source's own raw table, which is
  cached in the gitignored `data/raw/size/` and pinned by SHA-256. The fetch
  command is in each importer's docstring. `data/size/references.json` holds
  one record per source: citation, DOI, licence, checksums, and an
  independence group.

  | Source | What it gives |
  |---|---|
  | ATLANTIC MAMMAL TRAITS (2018) | 23,010 individual bats, 98 species, Atlantic Forest |
  | SONOZOTZ (2020) | 2,323 individual bats, 69 species, Mexico |
  | Jennings et al. (2004), Table 2 | 300 bats, 14 West Indian taxa, mean ± SD |
  | Clare & Simmons (2026), Lamanai field key v6 | forearm ranges for 49 species at Lamanai, Belize |
  | Velazco et al. (2021), bats of the Yavarí-Ucayali interfluve | forearm mean, range and n by sex for 92 species, NE Peru |
  | Castillo-Figueroa (2020), Table 1 | forearm mean ± SD of museum specimens, 90 Neotropical species, mainly Colombia |
  | EuroBaTrait 1.0 (2023) | population means, 40 European species |
  | COMBINE (2021) | forearm and mass for most bats, with estimates marked |
  | PanTHERIA (2009) | forearm and mass; masses from forearm marked as estimates |
  | EltonTraits 1.0, Amniote database, PHYLACINE 1.2.1, AnAge, AnimalTraits | body mass |
  | Collen (2012), Castro et al. (2024) | body mass, carried over from `data/calls/` |
  | *Handbook of the Mammals of the World* vol. 9 (2019), every species account | forearm range for 1,337 species and weight range for 1,158, read from the Plazi TreatmentBank text (`fetch_hmw.py`, `import_hmw.py`) |
  | 29 species descriptions, revisions and call papers | forearm for species with a measured call but no measured forearm, so they appear in the call plot (`import_literature_forearm.py`) |

  The literature forearms come from the studies that measured the bats.
  Most were read from Plazi TreatmentBank XML. The Handbook's figures are
  read automatically from Plazi's OCR, whose decimal points often turn into
  hyphens ("42-9-49 mm" is 42.9-49). Figures that can be read more than one
  way, and masses that cannot belong to the account's own forearm, are listed
  in `data/size/unresolved/hmw-2019-figures.md` for reading by hand. The
  automatic reading agrees with the 67 forearms read by hand before.
  Two call-plot species still have no measured forearm:
  *Molossus bondae* (only a paywalled revision measures it) and *Myotis
  nipalensis*.

  The rules the builder applies:
  - **Measured or estimated.** Every row says which it is. An estimate also
    says how it was made: COMBINE's phylogenetic imputation, a parent
    species' value copied after a split, PanTHERIA's mass from forearm,
    PHYLACINE's isometric scaling, or EltonTraits' genus averages. The card
    uses an estimate only when no measurement exists. It then shows it in a
    dashed box with an "Estimate" badge, a "≈" and the method.
  - **Copies count once.** The compilations copy each other: COMBINE took
    most bat masses from the Amniote database, which took them from
    PanTHERIA. Each row names its upstream source. When the upstream row
    carries the same value (within 3%), the copy is folded into it and listed
    as "also in". A value from a study cited inside a compilation, such as
    EuroBaTrait's population studies, counts as that study.
  - **Headline and range.** The headline value is the median over independent
    sources. Each source's value is the n-weighted mean of its records. The
    range is shown only where a source reports one: the central 95% of the
    individuals for the individual-level datasets with 20 or more adults,
    otherwise the reported minimum and maximum. No range is made up from
    means.
  - **Ranges without a mean.** A field key prints an identification range
    ("F.A.=61-69"), not a mean. It is stored as `range_only`. It widens a
    species' range, but its midpoint never enters the median while a real
    mean exists. When a range is all a species has (*Artibeus intermedius*,
    *Uroderma convexum*), the card shows the range itself, says no mean is
    published, and uses the midpoint only to place the marker.
  - **The Handbook range as a check.** A measured value more than 5% outside
    the Handbook's range for the species (10% of a single printed forearm,
    35% of a single printed mass) is almost always another species, a
    juvenile, or a unit or copying error. PanTHERIA's 68.8 mm forearm for
    *Vampyrum spectrum* is one: its adults measure 98-118 mm. Such a value
    stays in the record list, marked "outside the range in HMW 2019", but
    never enters the headline. When every measured value is outside, the
    card shows the Handbook range itself, as for a range-only species.
  - **Individual-level data.** Only adults are used, and pregnant females are
    left out of body mass. For SONOZOTZ, only identifications rated at least
    90% certain are used.
  - **Names** resolve with the call importers' policy. Two extra bridges,
    both read from MDD and both only when they point at exactly one species,
    cover the older databases: the CMW (2020) name, and a former combination
    from the name history. A name split since the source used it (for
    example *Pteronotus parnellii*) is never assigned to a species. It is
    parked in `data/size/unresolved/` for review, with any other name that
    does not resolve.
  - **Flags.** The card warns when independent sources disagree by more than
    30%. It also warns when every source predates a split of the species, so
    its bats may include some now in the split-off species.

  On the card, a **Size** section sits below Taxonomy and Call. It shows
  forearm length first, then body mass. Each has a log-scale bar from the
  smallest to the largest bat, the range as a band, and the share of bat
  species that are smaller. Every record behind the value is listed with its
  source, n, SD, area and upstream. The compare table gains Forearm and Body
  mass rows (`SIZE_COMPARE_ROWS`). The file loads after the taxonomy. The
  clone pages stamp `SIZE_URL` to `null`.

  To rebuild after a new MDD release or a source update, run each importer,
  then the builder:

  ```
  uv run data/size/import_combine.py
  uv run data/size/import_pantheria.py
  uv run data/size/import_eltontraits.py
  uv run data/size/import_amniote.py
  uv run data/size/import_phylacine.py
  uv run data/size/import_anage.py
  uv run data/size/import_animaltraits.py
  uv run data/size/import_eurobatrait.py
  uv run data/size/import_jennings_2004.py
  uv run data/size/import_lamanai_key.py
  uv run data/size/import_velazco_2021_matses.py
  uv run data/size/import_castillo_figueroa_2020.py
  uv run data/size/import_call_covariates.py
  uv run --with rdata --with pandas data/size/import_atlantic.py
  uv run --with openpyxl --with pandas data/size/import_sonozotz.py
  uv run data/size/import_literature_forearm.py
  uv run data/size/build_size.py
  ```

## Call plot

On the bat page a **Tree | Call plot** switch above the tree swaps it for a
scatter plot of peak call frequency against forearm length (on a phone it is
the third workspace button, **Plot**). It uses measured values only: a
forearm median that is not an estimate, from `chiroptera_body_size.json`, and
the headline recorded peak frequency of the species' call, from
`data/calls/exports/calls.json`. Values flagged `suspect` or `taxon_uncertain`
are left out, and so are genus and family defaults. A peak printed only as a
range is drawn as a vertical bar over that range.

Filters, under **Filters**, narrow the plot by family, tribe, genus (with a
search box) and diet, in one panel of four rows; a species is drawn only when
none of its values is left out, and the choice is remembered in
`localStorage`. The rows cascade: Tribe lists only the tribes of ticked
families, and Genus only the genera of ticked families and tribes, folded
behind a count while more than 30 are in reach. Each chip's count is the
number of species it would add given the other rows. Pointing at a filter chip
picks out its species. The marks are coloured either by family group or by
diet (**Group | Diet**); only three hues plus a neutral pass the colour-blind
checks against each other on the plot's canvas, so every family also has a
marker shape and style that is unique within its colour.

**`data/chiroptera_diet.json`** lists the foods each species eats. It is
built by **`data/build_diet.py`** from the `Diet-*` columns of EltonTraits 1.0
(Wilman et al. 2014, CC0), the same checksum-pinned `MamFuncDat.txt` the size
importer reads. A species belongs to every food group making up at least 30% of
its diet (insects, fruit, nectar, land vertebrates, fish), largest share
first, so a bat with a mixed diet counts under each food rather than in a
"mixed" group. The three vampire bats (Desmodontinae) are set to blood alone by
rule, since EltonTraits has no blood category. A species EltonTraits does not
list takes its genus's foods only when every listed congener agrees. Each
entry records which route it came from, and the plot's tooltip says so. On
the plot, marked by diet, a species eating several foods gets one overlapping
marker per food, and the diet filter keeps it while any of its foods is
ticked.

**`data/chiroptera_foraging.json`** says how each species hunts and in what
space, using the bat guilds of Denzinger & Schnitzler (2013,
[doi:10.3389/fphys.2013.00164](https://doi.org/10.3389/fphys.2013.00164)). It
is built by **`data/build_foraging.py`** and shown in the species card's
**Foraging** section, with the diet beside it.

- **Hunting strategy:** aerial hawking, trawling, gleaning, perch hunting
  (fly-catching), and for plant visitors, hovering or landing at plants.
- **Foraging space:** open space, edge space, narrow space.

A species can have several of each. Each one is *typical* or *occasional*.

It has two sources:

1. **AfroBaT** (Cosentino et al. 2023, Sci. Data, CC0), the pre-imputation
   tables. Its trophic traits were never imputed. They are coded per species,
   0/1/2, for 320 African bats. The zip is cached in the gitignored
   `data/raw/afrobat/` and pinned by SHA-256.
2. **HMW vol. 9 "Food and Feeding"**, from the Plazi treatments
   `data/size/fetch_hmw.py` caches. The text is read sentence by sentence
   with patterns, and every code keeps the sentence it came from. The card
   shows the sentence, and links to it at Plazi with it highlighted.
   - A hedged sentence ("probably") marks its codes *probably*.
   - A sentence that reasons from relatives or wing shape marks them
     *inferred*.
   - "Sometimes" or "also" makes a code *occasional*.
   - A "not" or "rather than" clause gives nothing.
   - Capture records and sentences about roosting or drinking give no space.
   - `READ_AS` in the builder overrides the few sentences the patterns read
     wrong.

   Every sentence the patterns read is written to
   `data/raw/afrobat/hmw_foraging_review.tsv` for checking by hand.

Nothing is filled in from the genus, because close relatives can forage
differently (*Myotis* hawks, gleans and trawls). About 640 of 1,514 species
have a record, and about 500 have a hunting strategy. The rest say "not
described". A name that has since been split gives its codes to every
daughter species, as diet does. The evidence ledger has one claim per code.
The HMW claims link to the Plazi sentence and are checked there.

The call plot has a **Foraging space** filter row (open, edge, narrow, not
described) beside the diet row. A species counts in each space a source calls
typical, or failing that in each space it uses occasionally. The filter keeps
it while any of its spaces is ticked. The tooltip and data table show the
space too.

To fill the plot, three call sources were added in November 2026:
- `build_zamora_2016_mexico_calls.py`: Zamora-Gutierrez et al. (2016), the
  per-call SonoBat measurements on Dryad (CC0). Values are summarised per
  bat, then per species and country, and flagged `derived`.
- `build_funakoshi_2010_kyushu_calls.py`: Funakoshi (2010), 13 Japanese
  species.
- `build_plazi_literature_calls.py`: call frequencies stated in species
  treatments on Plazi. These are mostly from the *Handbook of the Mammals
  of the World* (2019). Only text naming the peak becomes a peak frequency;
  CF and characteristic frequencies keep their own parameters. The call-gap
  search (see "Finding missing calls") added the HMW call statements of 102
  species that had no call at all.

With them, 620 species are plotted. A further 61 species have a measured
peak but no measured forearm yet, so they are not plotted. Run the three importers, then
`data/calls/build_calls.py`; the Zamora importer needs `uv run --with
openpyxl`.

Colour marks three groups (vesper and bent-winged, horseshoe and leaf-nosed,
free-tailed bats) plus a neutral for the rest; each family also has its own
marker (`PLOT_MARK`), so colour is never the only cue. The colours are
`--plot-*` tokens beside the palette, checked for colour-blind separation and
contrast on `--canvas` in both themes. Families can be left out with the
checkboxes under **Families**; that choice, log scales and the call-range
whiskers are remembered in `localStorage`. The country filter applies as it
does to the tree: **Country** shows only the selected country's bats, **All**
dims the rest.

A mark opens the same record the tree opens (the drawer on a phone). The
record gains an **In the call plot** line with **Show in tree** / **Show in
call plot** to move between the two views. With the plot focused, the arrow
keys step through species and Enter opens one; a data table lists every
plotted species as well. The tree keeps laying out in the background while
the plot is up, so search and "Show in tree" land on the right row. The plot
switches itself off where `SIZE_URL` is `null`, so the clone pages never show
it.

## Comparing species

Every species record has a **Compare** toggle. Picked species collect in a
tray along the bottom of the page (up to 10, set by `CMP_MAX`), and the tray
opens a side-by-side table: photos, names, every rank, the rank all of them
share, the countries they are recorded in together, and the page's own fields,
with an "only differences" filter. On the bat page a chart puts each species'
call frequency range on one kHz axis, with inferred ranges drawn as outlines;
the dinosaur page shows its Mesozoic time scale there instead. The picks are
remembered per page in `localStorage`, and an open comparison is mirrored into
the URL as `#compare=Genus_species,...`, so it can be shared as a link.

The feature lives in the master page. The clone pages inherit it. Their
content rows are `COMPARE_ROWS` and the chart is `compareChartHTML`, which
`build_dinosaur_page.py` swaps for fossil-record rows and the time scale. The
bird and marine pages keep the master's rows, and any row with no values for
the picked species is left out.

## Sources and evidence

Every value a bat's card shows (forearm, body mass, each call parameter, the
inferred call range, diet, countries) is listed in the card's **Sources &
evidence** panel. Each value shows its source with a link, where in the source
it is printed (page, table or file row), the text the source printed, and a
link to the row this project transcribed. It also carries a status:

- found at link: an automated check found the printed value on the page the link opens
- cited: the source and the place in it are named, but the value is not machine-checked
- index link, no page or table, not at link, unpublished, no link: how far
  the value falls short of that

A value read from a Plazi treatment (HMW 9 and journal articles) links to that
species' own treatment, with the printed figure highlighted (`#:~:text=`).
The panel ranks values from best evidence to worst and offers a CSV or JSON
download per species.

`uv run data/build_claims.py --check --page-export` builds it from the same rows
the cards are built from. It writes `data/evidence/index.json` (the sources, and
the SHA-256 of each species file) and one small file per species, so the panel
loads only the species opened. `--check` fetches the open Plazi and MDD pages,
one worker per host, caching them under `data/raw/claims_fetch/`. The full
ledger (`data/claims/claims.csv`, and a readable report with `--report`) is
regenerated on demand and not tracked. `validate_release.py` checks every
species file against the index. With the local server on port 8000, `node
data/test_evidence_browser.cjs` checks the panel on desktop and phone: what it
loads, its ranking, the treatment links and the CSV download.

## The marine mammal pages

A parallel set of pages covering marine mammals, built from the same MDD
release by the same mechanisms. They are separate files throughout — nothing
here changes what the bat pages show.

- **`marine-mammal-tree.html`** — **generated, do not edit by hand.**
  `chiroptera-tree.html` is the master; this page is stamped out of it by
  `data/build_marine_mammal_page.py`, which copies the skeleton verbatim —
  CSS, markup and every line of interaction code — and swaps only content:
  the data blocks, the data-file paths, and the strings that name the animals.
  The pages link to each other from the top nav. Change the bat page,
  re-run the script, and the marine page inherits the change; every swap is
  anchored on an exact string and the build exits loudly if one stops
  matching, so the two cannot silently drift apart. Deployed as
  `/marine.html`.

  That guard rail has already earned its keep once: the "unified explorer"
  rewrite of the bat page removed three of its five sections, and the next
  run of this script stopped on the first anchor rather than emitting a page
  half-built from a master that no longer existed. Re-pointing the anchors is
  the maintenance cost of the arrangement, and it is the cost that keeps the
  two pages the same page.
- **`data/build_marine_mammal_page.py`** — does that stamping, and
  **`data/build_marine_mammal_data_blocks.py`** — holds what it stamps in.
  Everything structural in there (which genus sits in which subfamily or
  tribe, the species lists, every count) is derived from MDD; only the
  natural history prose and the coarse ecology tags are hand-authored, which
  is the same split the master page uses.
- **`data/marine_palette.css`** — the marine page's colour palette. Every
  colour in `chiroptera-tree.html` resolves through one delimited region
  (`/* ===== PALETTE ===== */` ... `/* ===== /PALETTE ===== */`) of named
  tokens — surface, ink, map, and status colours, in both themes — and
  nothing outside that region names a colour directly. The build script lifts
  that region out of the master and drops this file in, after checking every
  token the master defines is also defined here; a palette missing one fails
  the build instead of silently painting an element transparent. The bat page
  reads as a cave at night: dark leaf-litter ground, lichen green for
  structure, one warm lamplit accent. This is that same system moved into
  cold water — deep sea and glacial blue for ground and structure — with the
  accent kept warm on purpose, since that is what a marine mammal actually
  is: a warm body in a cold ocean.
- The two pages also share a **page switch** in the top bar (next to the
  title, where "The branching of bats" / "Three ways into water" sits) —
  both destinations always visible, the current one held down. It replaces
  what was a one-way arrow link, and is itself part of the master/clone
  split: one `.pageswitch` block, `aria-current` swapped by the build script
  to mark whichever page it's rendering.
- **`marine-mammal-lookup.html`** — **not currently published.** It mirrored
  `index.html`, the standalone lookup, which the unified-explorer rewrite
  deleted; with no counterpart left on the bat side it is out of `build.sh`
  and kept only pending a decision to revive or delete it.
- **`data/marine_mammal_taxonomy.json`** — 144 species, 18 families, 67
  genera, built by **`data/build_marine_mammal_taxonomy.py`**. Unlike
  Chiroptera, marine mammals are not a clade: the file is the union of
  Cetacea (102 spp., which MDD v2.5 nests inside Artiodactyla), Sirenia
  (5 spp.) and the pinniped families Otariidae/Phocidae/Odobenidae within
  Carnivora (37 spp.). Every species record carries a `lineage` field, and
  the three lineages are counted separately in `_meta`. The pages lead with
  that polyphyly rather than papering over it.
- **`data/marine_mammal_danish_names.json`** / **`..._gbif_country_supplement.json`**
  — same GBIF sources and same client-side merge as the bat data, built by the
  matching `build_marine_mammal_*.py` scripts. The supplement matters more
  here than it does for bats: MDD's country column never names Svalbard, so
  without it the walrus, bowhead, and ringed and bearded seals have no Arctic
  presence on the map at all. It is worth 11 clickable places, Antarctica 22
  species → 28, and Svalbard 0 → 19.
- **`data/marine_world_map.json`** — the range map. Built by the *same*
  `data/build_world_map.py` with `--marine`, which differs in one respect:
  it draws Antarctica instead of cropping it at 57°S. Species range there —
  blue, fin and minke whales, the Weddell, crabeater, leopard and Ross seals,
  the southern elephant seal — so the bat map's crop would silently swallow a
  large share of the ranges. The map is correspondingly taller (viewBox
  height 405.8 vs 344.9); the page reads the height from the data, so nothing
  hardcodes it.

There is deliberately **no** marine equivalent of
`echolocation_reference.json`. Odontocetes are formidable echolocators, but no
comparable per-family reference was compiled, and inventing call parameters to
fill the same card would have produced numbers that look citable and are not.
`ECHO` and `ESP` are therefore stamped in as empty objects: every code path is
the master's and simply renders nothing, and the species drawer falls back to
the master's own "no reference data" wording.

Building the marine data (the bat commands are unchanged):

```
uv run python data/build_marine_mammal_taxonomy.py
uv run data/build_world_map.py --marine
uv run python data/build_marine_mammal_danish_names.py
uv run python data/build_marine_mammal_country_distribution.py
```

## The bird pages

A third tree, for birds, built the same way as the marine page: it is stamped
out of the bat page, and none of it changes what the bat page shows. The page
switch in the top bar has a **Birds** option on all three pages; on phones,
"Marine mammals" shortens to "Marine" so the three options fit.

- **`bird-tree.html`** — **generated, do not edit by hand.** Stamped out of
  `chiroptera-tree.html` by `data/build_bird_page.py`: the same guard rails as
  the marine build (every swap anchored on an exact string, loud failure on a
  miss, palette token check). Deployed as `/birds.html`.
- **`data/bird_taxonomy.json`** — 11,131 species, 2,376 genera, 252 families,
  46 orders, from [AviList](https://www.avilist.org) v2025b
  ([doi:10.2173/avilist.v2025b](https://doi.org/10.2173/avilist.v2025b),
  CC BY 4.0), the 2025 global checklist that unified Clements/eBird and
  BirdLife/HBW. Built by **`data/build_bird_taxonomy.py`**, which keeps MDD's
  record shape so the master's lookup, card and map code read it unchanged.
  AviList adds a range description (the species row's, or its subspecies'
  joined), an eBird species code (also the record id) and an Avibase ID; the
  card's MDD link becomes eBird and Avibase links, and Xeno-canto stays.
- **`data/bird_gbif_countries.json`** — AviList has no country column, so every
  bird country comes from GBIF occurrence records, built by
  **`data/build_bird_country_distribution.py`** and merged into the taxonomy.
  eBird dominates bird records and logs every twitched rarity hundreds of
  times, so the mammal scripts' flat 3-record floor would paint half of Europe
  for any vagrant. A country is kept only with at least 5 records *and* either
  a meaningful share of all bird records in that country or 5% of the
  species' own records (the docstring explains the thresholds and the species
  they were checked against). The card labels these countries as GBIF
  evidence, not a checklist: established introductions appear too. Not
  published — the page reads the merged taxonomy.
- **`data/bird_danish_names.json`** — Danish names for 99.6% of species, from
  DOF's *Navne på alverdens fugle* (Navnegruppen; IOC 12.1 base), built by
  **`data/build_bird_danish_names.py`**. The list follows IOC 12.1 and the
  page follows AviList, so each name records how it was matched: exact
  binomial, a DOF subspecies AviList has raised to species, or an identical
  English name (genus moves).
- **`data/build_bird_data_blocks.py`** — the tree the page draws. Counts,
  genera and family English names come from AviList; the clade headings
  (Palaeognathae, Galloanserae, Columbaves, Strisores, Afroaves, Australaves,
  and suborders and superfamilies within Passeriformes) and each family's
  range line and description are hand-authored. The Hoatzin sits under
  "Neoaves incertae sedis" because the phylogenomic studies still disagree
  about where it goes.
- **`data/bird_palette.css`** — the sky before dawn: dusk violet and heather
  for ground and structure, with the accent the first warm light.
- The range map is `marine_world_map.json`, the one that draws Antarctica
  (penguins, skuas, sheathbills).
- **No call data yet.** The page loads no call export, and the card's Call
  section shows the master's "no measurement yet" line: an empty slot to
  fill later. Species photos come live from iNaturalist; the offline image
  snapshot covers mammals only.

Building the bird data (downloads land in the gitignored `data/raw/`):

```
uv run data/build_bird_taxonomy.py
uv run data/build_bird_country_distribution.py   # ~2 h first time; cached
uv run data/build_bird_taxonomy.py               # merges the countries in
uv run data/build_bird_danish_names.py
uv run python data/build_bird_page.py
```

The weekly data-sync workflow follows MDD releases only. AviList publishes
about once a year, and picking up a new version means updating
`SOURCE_URL`/`SOURCE_VERSION` in `build_bird_taxonomy.py` and re-running the
steps above.

## The dinosaur pages

A fourth tree, for the non-avian dinosaurs, stamped out of the bat page like
the marine and bird pages; none of it changes what the other pages show. The
page switch gains a **Dinosaurs** option on all four pages ("Dino" on phones).

- **`dinosaur-tree.html`** — **generated, do not edit by hand.** Stamped out of
  `chiroptera-tree.html` by `data/build_dinosaur_page.py`, with the same guard
  rails as the other builds. Deployed as `/dinosaurs.html`.
- **`data/dinosaur_taxonomy.json`** — 1,435 species in 1,279 genera, from the
  [Paleobiology Database](https://paleobiodb.org) (PBDB, CC BY 4.0), pulled
  from its public API by **`data/build_dinosaur_taxonomy.py`**: one call for
  every accepted taxon under Dinosauria, one for every fossil occurrence.
  Accepted names only (no junior synonyms), body fossils only (no footprint or
  egg taxa), and no birds: everything under PBDB's Avialae and Aves is cut,
  Archaeopteryx included. Records keep MDD's shape and add the fossil fields
  the card shows: age (stages and millions of years), diet, the rock formations
  the species comes from, and the paper that named it.
- **The groups the tree draws.** PBDB's hierarchy is uneven (about half the
  genera have no family, and it keeps some families few workers use), so the
  script's `GROUPS` names 71 groups by the PBDB taxa each absorbs, and every
  genus lands in the group of its nearest named ancestor. That is the only
  editorial layer; membership is PBDB's. Groups such as *Theropoda* or
  *Sauropoda* are catch-alls for genera PBDB places no deeper, and their text
  says so. The build fails if a genus lands nowhere or a group ends up empty.
- **Countries** are where fossils identified to the species were found, on
  today's map. They come from PBDB occurrences, are spelled the way MDD spells
  them, and are drawn on `marine_world_map.json`, since Antarctica has
  dinosaurs too.
- **`data/dinosaur_images.json`** — one image per genus (1,081 of 1,279): the
  lead image of the genus's English Wikipedia article (a skeleton, fossil or
  life restoration), with author and licence read from Wikimedia Commons.
  Built by **`data/build_dinosaur_images.py`**. Only public-domain, CC0,
  CC BY, CC BY-SA and GFDL images are kept, and an article counts only if its
  title is the genus itself. A redirect to another genus is Wikipedia sinking
  the name as a synonym, and the picture would show a different animal. The
  page reads this file in place of the iNaturalist lookup; nothing is fetched
  from Wikipedia at runtime except the image itself.
- **`data/build_dinosaur_data_blocks.py`** — the cladogram layout (early
  dinosaurs, Ornithischia, Sauropodomorpha, Theropoda) and each group's
  English name and description. Each group's time span and top countries are
  computed from the data.
- **`data/dinosaur_palette.css`** — the badlands: basalt ground, sandstone and
  bone for structure, iron-red strata for rules, and the first cool accent,
  vivianite blue.
- **Time scale.** Group and species cards have a collapsible time scale set
  against the whole Mesozoic (Triassic, Jurassic, Cretaceous, 252–66 Ma). A
  group's card has one bar per genus, oldest first. A species card has its
  own bar. Bars run from first to last appearance in the rocks (PBDB's
  ages), which is not the same as how long the lineage lived. Open or closed
  is remembered per viewer. Phones show no group cards, so there the scale
  appears on species records only.
- No Danish names (dinosaurs have none beyond their Latin ones) and no call
  section.

Building the dinosaur data (downloads cached in the gitignored `data/raw/`):

```
uv run python data/build_dinosaur_taxonomy.py   # --refresh to re-download from PBDB
uv run python data/build_dinosaur_images.py     # --refresh to re-query Wikipedia
uv run python data/build_dinosaur_page.py
```

PBDB is a live database, not a versioned release, so the release manifest
records the checksum of the two API downloads in place of a version. Picking
up new dinosaurs means re-running the steps above with `--refresh`.

## Updating the taxonomy data

MDD publishes new releases periodically. To pick up a new one:

1. Find the current release at the MDD concept DOI (always resolves to
   latest): https://doi.org/10.5281/zenodo.4139722
2. Update `SOURCE_DOI` / `SOURCE_URL` in `data/build_taxonomy.py` to point at
   the new release's species CSV file.
3. Delete `data/raw/` and run:

   ```
   uv run python data/build_taxonomy.py
   uv run python data/build_name_history.py
   ```

   `build_name_history.py` pins the same release in its own `RECORD` URL and
   file names; update those too.
4. Re-run the body-size importers and `data/size/build_size.py` (see
   `data/chiroptera_body_size.json` above), since names resolve against the
   taxonomy and the name history.

## Running locally

### Install on Android

The published site is an installable web app named **Chiroptree**, with a
gold-and-green cladogram icon. All four animal groups stay inside the same app.

1. Publish the changes through the existing GitHub Pages workflow (a push to
   `master` builds and deploys the site).
2. On the phone, open the published **HTTPS** address in Chrome.
3. Tap **Install app** in the page footer when available, or open Chrome's
   **⋮** menu and choose **Add to home screen → Install**.
4. Launch **Chiroptree** from the home screen or app drawer.

Installation does not require a Play Store listing or an APK. Chrome controls
when it offers installation; the footer button appears only when a native
install prompt is available. See [Chrome's Android instructions](https://support.google.com/chrome/answer/9658361?co=GENIE.Platform%3DAndroid&hl=en).

Keep the app online for its first visit so the offline cache can finish.
The trees and core data then work offline. **Save images offline** downloads
the available image pack separately; live photos and external links still
need a connection. The app receives updates when reopened online (a further
reopen may be needed to display an update).

Phone installation requires HTTPS; a plain HTTP address on your home network
is not sufficient. The local development server intentionally skips the
service worker to avoid stale edits, so verify offline behavior on the built
site served over HTTPS.

The editable icon is `icons/icon.svg`. Regenerate its committed PNG exports
with `uv run python data/build_app_icons.py` after changing the mark. The
icon URL version in `manifest.webmanifest` and its matching entries in
`service-worker.js` must also change: Chrome 144+ detects icon updates from
changed manifest icon URLs or metadata, not changed image bytes alone.
Chrome may ask installed users to approve the new icon.
The
manifest includes 192px, 512px and Android maskable icons; build smoke checks
validate their dimensions and the offline asset paths.

`build.sh` writes the GitHub Pages site and its cacheable data files:

```
sh build.sh          # writes public/index.html
```

On Windows, open the bundled tree page directly without starting a local
server:

```
powershell -ExecutionPolicy Bypass -File .\open-tree.ps1
```

To keep the `http://localhost:8000/chiroptera-tree.html` URL available after
restarts, install the current-user Windows startup shortcut:

```
powershell -ExecutionPolicy Bypass -File .\install-startup-shortcut.ps1
```

The unbuilt `chiroptera-tree.html` in the repo root loads its data via
`fetch()`, so it needs to be served over HTTP. Opening it as a `file://` URL
fails silently on most browsers:

```
uv run python -m http.server 8000
```

Then open http://localhost:8000/chiroptera-tree.html.

GitHub Pages serves the data files directly. The service worker precaches the
application shell and core data after first visit, so the explorer works
offline without parsing a multi-megabyte HTML document at startup.

## Map performance checks

Touch devices draw the map to a canvas, using the same country paths, island
markers, hatching, selection and species ranges. The bitmap density is capped
at 2x. It redraws only for map state, theme or width changes, never for page
scrolling or on an idle timer. Country taps use the original paths for hit
testing; the country dropdown remains available for keyboard and screen readers.
Desktop and browsers without the canvas capabilities retain the SVG renderer.
That renderer preserves its geometry, batches view changes, and simplifies
fills and outlines during movement. All four pages inherit both renderers from
`chiroptera-tree.html`. Geometry is prepared off-document in small batches as
soon as the country index is ready. On phones it is attached only when the map
approaches the viewport, avoiding a large SVG parse during a swipe.
Vertical touch gestures leave the map view unchanged and scroll the document.

Tree labels use cached canvas font measurements instead of forcing an SVG
layout for each label or character. Tree redraws are assembled off-document,
search reuses normalized text, and the sticky header uses an opaque background
instead of blurring the scrolling page beneath it.
Page scrolling has no JavaScript scroll handler or fixed grain/glow overlays.
The mobile tree uses the document's scroll container, and the deferred map
reserves its height so mounting it does not change the page length mid-swipe.
Long trees mount nearby sections of 16 rows and release distant sections.
The logical hierarchy stays complete: keyboard Home/End, arrow navigation,
country filtering, and species search can mount any destination. Expensive
label preparation and taxonomy indexing yield between small batches; a newer
tree action cancels obsolete preparation. Touch devices use system fonts and
immediate navigation instead of downloading display fonts or animating jumps.
Core offline caching and optional image packs download at most two files at a
time while preserving the complete offline library.

With the local HTTP server running on port 8000 and Playwright plus Chromium
available, run `node data/test_map_browser.cjs`. If Playwright is installed
outside the project, set `PLAYWRIGHT_MODULE` to its module directory. This
checks country filtering, species ranges, preserved geometry, island markers,
dragging, zoom controls, wheel zoom, and narrow-screen selection on every page.
Run `node data/test_page_browser.cjs` for desktop and mobile checks of tree
expansion, keyboard focus, search equivalence, text measurement, species
details, deferred map rendering, and restoration of hatching after zoom.
Run `node data/test_scroll_browser.cjs` to check native touch swipes at 8x CPU
slowdown, sticky header/drawer alignment, stable map space, prepared geometry,
and absence of root style writes during scrolling on all four pages. It also
checks that swiping vertically on the map neither pans it nor swallows a tap.
Run `node data/test_plot_browser.cjs` for the call plot: one mark per plotted
species, hover, click and keyboard opening of the record, Show in tree and
back, family and country filtering, search while the plot is up, the phone
drawer, and its absence on the clone pages.
Run `node data/test_low_end_browser.cjs` for the 8x CPU-throttled mobile
performance budget and virtual-tree navigation/cancellation checks, and
`node data/test_service_worker.cjs` for precache concurrency and failure cleanup.
Run `node data/test_mobile_map_browser.cjs` for canvas country taps, range and
theme painting, island selection, touch panning, bitmap sizing and zero map
redraws when scrolling after the map has loaded, at 8x CPU slowdown.
See [PERFORMANCE.md](PERFORMANCE.md) for the budgets and measurement limits.

## Finding missing calls

Bats in echolocating families (every family but Pteropodidae) that have no
call in `data/calls/exports/calls.json` are searched for systematically,
under every name in their MDD name history:

```
uv run data/calls/search_call_gaps.py plazi europepmc triage gbif openalex log
```

- `plazi`: every Plazi treatment filed under one of the species' names,
  keeping each sentence that gives kHz or mentions echolocation. This found
  the HMW vol. 9 call statements now in `build_plazi_literature_calls.py`.
- `europepmc`, then `triage`: Europe PMC papers naming the species with an
  echolocation term. The triage reads each one's open full text, or failing
  that its abstract, and keeps the sentences that name the species with kHz
  or echolocation.
- `gbif`: whether sound recordings exist, as GBIF occurrence counts. Only
  names GBIF accepts as species count; a synonym's records belong to its
  parent. No audio is fetched. ChiroVox's robots.txt disallows all crawling
  and xeno-canto's disallows Anthropic's agents and its API, so neither site
  is contacted.
- `openalex`: OpenAlex limits keyless use to about 100 searches a day, so
  this pass resumes where it stopped and takes several days to finish. The
  first keyless run covered 94 species before it was rate-limited. The other
  563 were searched on 2026-11-10 through the claude.ai OpenAlex connector
  (records marked `"via"`): four combined title-and-abstract searches over
  every name of every species, with the same echolocation terms. Each work
  found was assigned to a species by matching its names, abbreviated forms
  like "M. schaubi" included, in the title, keywords and abstract
  (OpenAlex, Europe PMC, Crossref, DataCite, Semantic Scholar). When no open
  abstract named the species, the full OpenAlex record was read. Eight works
  name no target species that could be identified (obituaries, reviews and
  works with no abstract) and are left out.

Each pass writes a review queue to `data/calls/search/`; nothing in a queue
is a measurement. `log` then writes `data/calls/search_log.csv`, one row per
species with a status: `to_read`, `published_not_open`, `recording_only`,
`searched_none_found`, `described_not_measured` (the call is described, but
only as an unnamed frequency, a "mean frequency" or values reassigned from
other studies) or `stated_unknown`. A person's verdict after reading, in
`data/calls/search_decisions.csv`, overrides the automatic status.
`build_calls.py` copies the log into the export, and the card says where the
search stands. "None found" is never shown as "never recorded"; only a
source that says the call is undescribed gives `stated_unknown`.

**Reading the candidates (November 2026).** Every `to_read` species was
read. `data/build_call_gap_literature.py` imports what was found, one CSV
per source: 26 sources, 302 rows and 39 species, among them first call
descriptions (Thyroptera devivoi, Histiotus colombiae, Pharotis imogene,
Neoeptesicus innoxius, Myotis nimbaensis) and the per-species tables of
Gyorossy et al. (2024) and Jung et al. (2014) that the earlier worksheet
import lacked. Sources are cached Europe PMC XML, Plazi XML and open PDFs.
The PDFs are fetched by `data/calls/fetch_call_gap_papers.py` only where
robots.txt allows it, and the check is repeated on every redirect. Each
source is pinned by SHA-256, and each row's wording is checked against the
source text. One table whose PDF text layer is scrambled was read off the
rendered page, and its note says so. Values identified only from calls
("cf.") carry `taxon_uncertain`. The rest of the candidates got a verdict
with a note in `search_decisions.csv`. 22 stay `to_read`: an open source
exists, but this search could not fetch it (robots.txt, a 403, or a
script or bot check), and the note names it.

**Calls placed by locality.** A source that recorded bats under a name since
split recorded some of the daughter species. `build_calls.py` moves such a
row to a daughter (`data/calls/locality.py`) only when every country the row
names lies inside that daughter's MDD range and outside the range of the
parent and every other daughter. A "?" in MDD's country list counts as
possible presence and blocks the move. Moved rows keep `quality_flag
taxon_uncertain`, so they stay out of the call plot, and their note names
the printed name, the countries and the split. The card of the receiving
species says where the calls came from; the parent's card says where they
went (`localityMovedOut` in the export). Compilations without a country per
row (Collen 2012, Castro et al. 2024) cannot be placed this way.

## Extending the echolocation data

`data/echolocation_reference.json` is keyed by family, with optional
per-species/genus overrides under each family's `genusExamples`. To add or
correct an entry, add a key there (either a full species binomial like
`"Myotis lucifugus"` or a bare genus name) with `callType`, `dutyCycle`,
`peakFrequencyKHz`, and a `foragingNote`, and cite the source.

## License / attribution

Taxonomy data is © the Mammal Diversity Database contributors (ASM
Biodiversity Committee), used under their stated terms for downstream reuse —
retain attribution to MDD and its DOI when sharing derived data.

Bird taxonomy is from AviList (AviList Core Team. 2025. *AviList: The Global
Avian Checklist*, v2025b. https://doi.org/10.2173/avilist.v2025b), licensed
CC BY 4.0. Danish bird names are from Dansk Ornitologisk Forening's
Navnegruppen, *Navne på alverdens fugle*. Country presence for birds is derived
from GBIF-mediated occurrence data.

Bat body sizes come from the 15 sources listed in `data/size/references.json`,
each cited on the card. The tables committed in `data/size/` are from CC0 or
CC BY sources: COMBINE, EuroBaTrait (CC BY 4.0); PanTHERIA, EltonTraits,
the Amniote database, PHYLACINE, SONOZOTZ, AnimalTraits (CC0); AnAge (CC BY
3.0). ATLANTIC MAMMAL TRAITS states no copyright restrictions. Jennings et al.
(2004), Collen (2012) and Castro et al. (2024) contribute factual
measurements under the same terms as the call data. The Lamanai field key
(Clare & Simmons 2026) is not openly published; only its printed forearm
ranges are recorded. It was supplied by this project's owner, who vouches for it.

Dinosaur taxonomy, ages, diets and fossil occurrences are from the
Paleobiology Database (https://paleobiodb.org), licensed CC BY 4.0. Dinosaur
images are from Wikimedia Commons; each is credited on the card with its
author and its own licence.
