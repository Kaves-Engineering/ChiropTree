"""Validate every browser-visible release artifact before deployment."""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
MAX_IMAGE_BYTES = 60 * 1024 * 1024
ALLOWED_LICENSES = {
    "CC0", "CC-BY", "CC-BY-SA", "CC-BY-NC", "CC-BY-NC-SA",
    "CC-BY-ND", "CC-BY-NC-ND",
}


def load(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", value.lower())).strip()


def validate_taxonomy(payload: dict, label: str) -> tuple[set[str], set[str]]:
    species = payload["species"]
    ids = [record["id"] for record in species]
    names = [record["sciName"].replace("_", " ") for record in species]
    assert len(ids) == len(set(ids)), f"{label}: duplicate MDD ID"
    assert len(names) == len(set(names)), f"{label}: duplicate scientific name"
    assert payload["_meta"]["speciesCount"] == len(species), f"{label}: species count mismatch"
    assert payload["_meta"]["familyCount"] == len({record["family"] for record in species}), f"{label}: family count mismatch"
    assert payload["_meta"]["genusCount"] == len({record["genus"] for record in species}), f"{label}: genus count mismatch"
    assert re.fullmatch(r"[0-9a-f]{64}", payload["_meta"]["sourceChecksum"]), f"{label}: invalid source checksum"
    for record in species:
        assert all(record.get(field) for field in ("id", "sciName", "family", "genus")), f"{label}: incomplete taxon"
    return set(ids), set(names)


def validate_names(filename: str, ids: set[str]) -> None:
    for mdd_id, record in load(filename).items():
        assert mdd_id in ids, f"{filename}: unknown MDD ID {mdd_id}"
        assert record.get("mddId") == mdd_id, f"{filename}: mismatched MDD ID {mdd_id}"
        assert record.get("name") and record.get("source") and record.get("gbifKey"), f"{filename}: incomplete name {mdd_id}"


def validate_bird_names(ids: set[str]) -> None:
    """DOF names carry no GBIF key -- they come straight from DOF's list."""
    for bird_id, record in load("bird_danish_names.json").items():
        assert bird_id in ids, f"bird_danish_names.json: unknown species id {bird_id}"
        assert record.get("name") and record.get("source") and record.get("matchMethod"),             f"bird_danish_names.json: incomplete name {bird_id}"


def validate_dinosaur_images(genera: set[str]) -> None:
    """Wikipedia lead images: freely licensed, credited, and for a genus we have."""
    free = re.compile(r"^(public domain|pd\b|cc0|cc[ -]by(-sa)?\b|gfdl|copyrighted free use|no restrictions)", re.I)
    for genus, image in load("dinosaur_images.json").items():
        assert genus in genera, f"dinosaur_images.json: unknown genus {genus}"
        assert image.get("url", "").startswith("https://"), f"dinosaur_images.json: bad url for {genus}"
        assert free.search(image.get("license", "")), f"dinosaur_images.json: non-free licence for {genus}"
        assert image.get("attribution") and image.get("sourceUrl"), f"dinosaur_images.json: uncredited {genus}"


def validate_expectations(families: set[str]) -> None:
    """Check the inference tables used to sanity-check imports.

    These are never displayed and never enter the export, so the bar is that
    they are complete and parseable, not that they are sourced to a locator.
    """
    import csv

    path = HERE / "calls" / "family_call_defaults.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    required = {"family", "peak_freq_kHz_low", "peak_freq_kHz_high",
                "evidence_class", "freq_range_confidence"}
    for row in rows:
        missing = required - {k for k, v in row.items() if v}
        assert not missing, f"family defaults: {row.get('family')} missing {missing}"
        low, high = float(row["peak_freq_kHz_low"]), float(row["peak_freq_kHz_high"])
        assert 0 < low <= high, f"family defaults: {row['family']} has an invalid range"
    listed = {row["family"] for row in rows}
    assert families <= listed, f"family defaults: no row for {', '.join(sorted(families - listed))}"

    # Displayed inference must resolve to a reference record, same as a
    # measurement must. 'none' is the explicit "no identifiable source" marker.
    known = set(json.loads(
        (HERE / "calls" / "family_references.json").read_text(encoding="utf-8"))["references"])
    for row in rows:
        for reference_id in (row.get("reference_ids") or "").split(";"):
            reference_id = reference_id.strip()
            if reference_id and reference_id != "none":
                assert reference_id in known, \
                    f"family defaults: {row['family']} cites unknown reference {reference_id!r}"

    ranges = list(csv.DictReader((HERE / "calls" / "expected_ranges.csv").open(encoding="utf-8")))
    for row in ranges:
        low, high = float(row["peak_freq_kHz_low"]), float(row["peak_freq_kHz_high"])
        assert 0 < low <= high, f"expected ranges: {row['taxon']} has an invalid range"


def validate_calls(species_ids: set[str]) -> None:
    direct = load("call_measurements.json")
    for mdd_id, record in direct["species"].items():
        assert mdd_id in species_ids, f"direct calls: unknown MDD ID {mdd_id}"
        assert record.get("summary") and record.get("context"), f"{mdd_id}: incomplete call summary"
        reference = direct["references"].get(record.get("reference"))
        assert reference and reference.get("url", "").startswith("https://"), f"{mdd_id}: invalid citation"


def validate_structured_calls(species_ids: set[str]) -> None:
    """Gate the export the page actually loads.

    The hard rule from the call design: nothing displayed as a species
    measurement may exist without a resolvable citation behind it.
    """
    export = load("calls/exports/calls.json")
    references = export["references"]
    for mdd_id, record in export["species"].items():
        assert mdd_id in species_ids, f"calls export: unknown MDD ID {mdd_id}"
        if record.get("format") != "structured":
            continue
        assert record.get("variants"), f"{mdd_id}: structured entry with no variants"
        assert record.get("headline"), f"{mdd_id}: structured entry with no headline"
        for citation in record["citations"]:
            reference = references.get(citation)
            assert reference and reference.get("url", "").startswith("https://"), \
                f"{mdd_id}: unresolvable citation {citation!r}"
        for variant in record["variants"]:
            for fact in variant["facts"]:
                assert fact.get("display"), f"{mdd_id}/{variant['id']}: fact with no value"
                assert fact["citation"] in references, \
                    f"{mdd_id}/{variant['id']}: {fact['parameter']} has no reference"
                for alternative in fact.get("alternatives", []):
                    assert alternative["citation"] in references, \
                        f"{mdd_id}/{variant['id']}: alternative value has no reference"


def validate_map(taxonomy: dict, filename: str) -> None:
    index = load(filename)["index"]
    unresolved = set()
    for record in taxonomy["species"]:
        for raw in (record.get("countryDistribution") or "").split("|"):
            country = raw.strip().rstrip("?").strip()
            if country and country != "NA" and norm(country) not in index:
                unresolved.add(country)
    assert not unresolved, f"{filename}: unresolved countries: {', '.join(sorted(unresolved))}"


def validate_media(all_ids: set[str]) -> None:
    assets = load("media-manifest.json")["assets"]
    assert set(assets) == all_ids, "media manifest taxon set mismatch"
    total = 0
    for mdd_id, asset in assets.items():
        assert asset.get("status") in {"available", "unavailable"}, f"{mdd_id}: invalid media status"
        if asset["status"] == "unavailable":
            continue
        assert asset.get("license") in ALLOWED_LICENSES, f"{mdd_id}: disallowed media licence"
        if asset["license"].endswith("-ND"):
            assert asset.get("modified") is False, f"{mdd_id}: ND media was modified"
            assert asset.get("sourceHash") == asset.get("outputHash"), f"{mdd_id}: ND media hash changed"
        assert asset.get("attribution") and asset.get("sourceUrl"), f"{mdd_id}: missing media attribution"
        path = Path(asset["path"])
        assert not path.is_absolute() and path.parts[:1] == ("images",), f"{mdd_id}: unsafe media path"
        absolute = HERE / path
        assert absolute.is_file(), f"{mdd_id}: missing media file"
        content = absolute.read_bytes()
        total += len(content)
        assert hashlib.sha256(content).hexdigest() == asset.get("outputHash"), f"{mdd_id}: media hash mismatch"
    assert total <= MAX_IMAGE_BYTES, f"image pack exceeds 60 MiB: {total} bytes"
    print(f"Validated {len(assets)} media records; image pack {total / 1024 / 1024:.1f} MiB")


def validate_name_history(taxonomy: dict) -> None:
    """Every species has a history, and every split link joins two of them
    in both directions -- a one-sided link would draw an arrow from nowhere."""
    history = load("chiroptera_name_history.json")
    species = {record["sciName"].replace("_", " ") for record in taxonomy["species"]}
    entries = history["species"]
    assert set(entries) == species, "chiroptera_name_history.json: species differ from the taxonomy"
    refs = len(history["refs"])
    for name, entry in entries.items():
        assert entry.get("names"), f"name history: {name} has no names"
        for key, back in (("from", "into"), ("into", "from")):
            for other, year, via in entry.get(key, ()):
                assert other in species and other != name, f"name history: {name} {key} unknown {other}"
                assert [name, year, via] in entries[other].get(back, ()), f"name history: {name} -> {other} is one-sided"
        assert all(0 <= i < refs for i in entry.get("cites", ())), f"name history: {name} cites a missing reference"


def validate_body_size(taxonomy: dict) -> None:
    """Every size record names a real species and source, every estimate is
    marked as one, and no headline uses an estimate while a measurement exists."""
    size = load("chiroptera_body_size.json")
    species = {record["sciName"].replace("_", " ") for record in taxonomy["species"]}
    refs = size["refs"]
    strings = len(size["strings"])
    assert set(size["species"]) <= species, "chiroptera_body_size.json: species not in the taxonomy"
    for name, entry in size["species"].items():
        assert set(entry) <= {"fa", "m"} and entry, f"body size: {name} has no traits"
        for trait, head in entry.items():
            records = head["r"]
            assert records and head["v"] > 0 and head["k"] >= 1, f"body size: {name} {trait} empty"
            measured = [r for r in records if "e" not in r]
            assert bool(head.get("est")) == (not measured), f"body size: {name} {trait} estimate flag disagrees with its records"
            if "lo" in head:
                assert head["lo"] <= head["hi"], f"body size: {name} {trait} range reversed"
            for r in records:
                assert 0 <= r["s"] < len(refs) and refs[r["s"]][5] != "upstream", f"body size: {name} cites a missing source"
                for key in ("e", "a", "u", "nm"):
                    assert key not in r or 0 <= r[key] < strings, f"body size: {name} points at a missing string"
                for i in [*r.get("al", ()), *([r["us"]] if "us" in r else ())]:
                    assert 0 <= i < len(refs), f"body size: {name} cites a missing upstream"


def validate_evidence(taxonomy: dict) -> None:
    """The Sources & evidence files: one per bat species, each matching the
    SHA-256 the index pins, every claim with a known status and every source it
    cites listed in the index."""
    index = load("evidence/index.json")
    ids = {record["id"] for record in taxonomy["species"]}
    assert set(index["species"]) == ids, "evidence/index.json: does not cover exactly the bat species"
    fields = index["_meta"]["fields"]
    statuses = set(index["_meta"]["statuses"])
    status, source = fields.index("status"), fields.index("source")
    for mdd_id, digest in index["species"].items():
        path = HERE / "evidence" / f"{mdd_id}.json"
        assert path.is_file(), f"evidence: missing {path.name}"
        content = path.read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(content).hexdigest() == digest, f"evidence: {path.name} does not match the index"
        file = json.loads(content)
        assert file["id"] == mdd_id, f"evidence: {path.name} holds another species"
        for row in file["claims"]:
            assert len(row) == len(fields), f"evidence: {path.name} has a claim of the wrong shape"
            assert row[status] in statuses, f"evidence: {path.name} has an unknown status {row[status]!r}"
            assert row[source] in index["sources"], f"evidence: {path.name} cites {row[source]!r}, not in the index"
    stray = {p.stem for p in (HERE / "evidence").glob("*.json")} - ids - {"index"}
    assert not stray, f"evidence: files for species not in the taxonomy: {sorted(stray)[:5]}"


def validate_diet(taxonomy: dict) -> None:
    """Every diet entry names a real species, known guilds and a known route."""
    diet = load("chiroptera_diet.json")
    species = {record["sciName"].replace("_", " ") for record in taxonomy["species"]}
    guilds, bases = set(diet["_meta"]["guilds"]), set(diet["_meta"]["bases"])
    assert set(diet["species"]) <= species, "chiroptera_diet.json: species not in the taxonomy"
    for name, entry in diet["species"].items():
        foods = entry["g"]
        assert isinstance(foods, list) and foods and len(set(foods)) == len(foods), f"diet: {name} needs a list of distinct foods"
        assert set(foods) <= guilds, f"diet: {name} has an unknown guild in {foods!r}"
        assert entry["b"] in bases, f"diet: {name} has an unknown route {entry['b']!r}"
        if "sh" in entry:
            assert 0 < sum(entry["sh"].values()) <= 101, f"diet: {name} shares do not add up"


def validate_foraging(taxonomy: dict) -> None:
    """Every foraging record names a real species, known codes, levels and flags,
    and every HMW code points at a sentence it keeps."""
    data = load("chiroptera_foraging.json")
    meta = data["_meta"]
    species = {record["sciName"].replace("_", " ") for record in taxonomy["species"]}
    assert set(data["species"]) <= species, "chiroptera_foraging.json: species not in the taxonomy"
    codes = {"m": set(meta["modes"]), "h": set(meta["spaces"])}
    for name, records in data["species"].items():
        assert records, f"foraging: {name} has no source records"
        for rec in records:
            assert rec["r"] in meta["sources"], f"foraging: {name} has an unknown source {rec['r']!r}"
            assert rec["b"] in meta["bases"], f"foraging: {name} has an unknown basis {rec['b']!r}"
            assert rec["m"] or rec["h"], f"foraging: {name} has an empty {rec['r']} record"
            for trait in ("m", "h"):
                for code, (level, flags, sentences) in rec[trait].items():
                    assert code in codes[trait], f"foraging: {name} has an unknown code {code!r}"
                    assert level in (1, 2), f"foraging: {name} {code} has level {level!r}"
                    assert set(flags) <= set(meta["flags"]), f"foraging: {name} {code} has flags {flags!r}"
                    if rec["r"] == "hmw":
                        assert sentences and all(0 <= i < len(rec["t"]) for i in sentences), \
                            f"foraging: {name} {code} does not point at a kept sentence"


def validate_manifest() -> None:
    manifest = load("release.json")
    for name, expected in manifest["files"].items():
        path = HERE / name
        assert path.is_file(), f"release manifest: missing {name}"
        # Compare against LF-normalised content, matching how the manifest is
        # generated, so a CRLF working tree does not fail validation.
        content = path.read_bytes().replace(b"\r\n", b"\n")
        assert len(content) == expected["bytes"], f"release manifest: size mismatch for {name}"
        assert hashlib.sha256(content).hexdigest() == expected["sha256"], f"release manifest: hash mismatch for {name}"


def main() -> None:
    bats = load("chiroptera_taxonomy.json")
    marine = load("marine_mammal_taxonomy.json")
    bat_ids, _ = validate_taxonomy(bats, "bats")
    marine_ids, _ = validate_taxonomy(marine, "marine mammals")
    validate_names("danish_names.json", bat_ids)
    validate_name_history(bats)
    validate_body_size(bats)
    validate_diet(bats)
    validate_foraging(bats)
    validate_evidence(bats)
    validate_names("marine_mammal_danish_names.json", marine_ids)
    birds = load("bird_taxonomy.json")
    bird_ids, _ = validate_taxonomy(birds, "birds")
    validate_bird_names(bird_ids)
    validate_calls(bat_ids)
    validate_structured_calls(bat_ids)
    validate_expectations(set(bats["families"]))
    validate_map(bats, "world_map.json")
    validate_map(marine, "marine_world_map.json")
    validate_map(birds, "marine_world_map.json")
    dinosaurs = load("dinosaur_taxonomy.json")
    validate_taxonomy(dinosaurs, "dinosaurs")
    validate_dinosaur_images({record["genus"] for record in dinosaurs["species"]})
    validate_map(dinosaurs, "marine_world_map.json")
    validate_media(bat_ids | marine_ids)
    validate_manifest()
    print("Release validation passed")


if __name__ == "__main__":
    main()
