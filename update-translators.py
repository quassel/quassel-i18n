#!/usr/bin/env python3
"""Update translators.json from the # Translators: headers of *.po files.

Preserves all existing curated entries, skips anonymized Transifex hashes and
ignored maintenance accounts, resolves known aliases, and appends any newly
discovered translators cleanly sorted per language.
"""

import glob
import json
import os
import re
import sys
import unicodedata

HASH_RE = re.compile(r"^[0-9a-f]{32}(?:_[0-9a-f]+)?$", re.IGNORECASE)
YEAR_SUFFIX_RE = re.compile(r"(?:,\s*(?:19|20)\d\d(?:[-,]\s*(?:19|20)\d\d)*)+\.?\s*$")
EMAIL_RE = re.compile(r"<[^>]*>")


def fold_key(text: str) -> str:
    """Return a case- and diacritic-folded comparison key."""
    norm = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return re.sub(r"[\s\-_]+", " ", stripped).strip().casefold()


def sort_key(entry: dict) -> tuple:
    primary = entry.get("name") or entry.get("nick") or ""
    secondary = entry.get("nick") or ""
    return (fold_key(primary), fold_key(secondary), primary.casefold())


def extract_names_from_po(po_path: str) -> list[str]:
    """Extract raw translator names from # Translators: header lines."""
    names: list[str] = []
    in_translators = False
    with open(po_path, encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            if raw_line.startswith("msgid "):
                break
            if not raw_line.startswith("#"):
                continue
            text = raw_line[1:].strip()
            if not text:
                continue
            if text.lower().startswith("translators:"):
                in_translators = True
                continue
            if not in_translators:
                continue
            if text.lower().startswith("copyright "):
                continue

            # Strip trailing year ranges (e.g. ", 2012-2014,2018")
            body = YEAR_SUFFIX_RE.sub("", text).strip()
            if not body:
                continue

            # A single header line can list multiple "Name <email>" entries
            # separated by commas (e.g. "Martin Mayer <...>, Michael Groh <...>").
            parts = re.split(r",\s*", body) if "<" in body else [body]
            for part in parts:
                cleaned = EMAIL_RE.sub("", part).strip(" ,\t")
                if not cleaned:
                    continue
                if HASH_RE.match(cleaned):
                    continue
                names.append(cleaned)
    return names


def build_existing_index(entries: list[dict]) -> set[str]:
    keys: set[str] = set()
    for entry in entries:
        if entry.get("name"):
            keys.add(fold_key(entry["name"]))
        if entry.get("nick"):
            keys.add(fold_key(entry["nick"]))
    return keys


def main() -> int:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(script_dir, "translators.json")

    with open(json_path, encoding="utf-8") as fh:
        data = json.load(fh)

    ignore_keys = {fold_key(item) for item in data.get("ignore", [])}
    aliases = {fold_key(k): v for k, v in data.get("aliases", {}).items()}
    languages: dict[str, list[dict]] = data.get("languages", {})

    added_count = 0
    for po_path in sorted(glob.glob(os.path.join(script_dir, "*.po"))):
        lang = os.path.basename(po_path)[:-3]
        entries = languages.setdefault(lang, [])
        existing_keys = build_existing_index(entries)

        for raw_name in extract_names_from_po(po_path):
            key = fold_key(raw_name)
            if not key or key in ignore_keys:
                continue

            resolved = aliases.get(key)
            if resolved:
                cand_name = resolved.get("name", "")
                cand_nick = resolved.get("nick", "")
            else:
                cand_name = raw_name
                cand_nick = ""

            cand_keys = {fold_key(v) for v in (cand_name, cand_nick) if v}
            if cand_keys & existing_keys:
                continue

            entries.append({"name": cand_name, "nick": cand_nick})
            existing_keys.update(cand_keys)
            added_count += 1
            print(f"Added translator [{lang}]: {cand_name or cand_nick}")

        entries.sort(key=sort_key)

    # Keep top-level languages sorted alphabetically by code
    data["languages"] = {k: languages[k] for k in sorted(languages)}

    formatted = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with open(json_path, encoding="utf-8") as fh:
        previous = fh.read()

    if formatted != previous:
        with open(json_path, "w", encoding="utf-8") as fh:
            fh.write(formatted)
        print(f"Updated {json_path} ({added_count} new translator(s)).")
    else:
        print("translators.json is already up to date.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
