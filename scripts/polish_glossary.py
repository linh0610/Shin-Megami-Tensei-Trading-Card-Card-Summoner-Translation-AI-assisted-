#!/usr/bin/env python3
"""Standardize character names and Card Summoner glossary terms across translation/*.json."""

import json
import re
from pathlib import Path

from build_patch import encode_text, load_encode_table

# Canonical replacements matching walkthrough & SMT terminology (applied only if <= max_bytes)
REPLACEMENTS: list[tuple[str, str]] = [
    (r"\bMidri\b", "Midori"),
    (r"\bMido\b", "Midori"),
    (r"\bTsutm\b", "Tsutomu"),
    (r"\bTsutom\b", "Tsutomu"),
    (r"\bKurosw\b", "Kurosawa"),
    (r"\bSakamt\b", "Sakamoto"),
    (r"\bTaiz\b", "Taizo"),
    (r"\bDrao\b", "Draoh"),
    (r"\bGodDraw\b", "God Draw"),
    (r"\bSummonrs\b", "Summoners"),
    (r"\bSummonVid1\b", "Summon"),
    (r"\bCardBtl\b", "Card Btl"),
    (r"\bC\.Btl\b", "Cards"),
    (r"\bdeffu\b", ""),
    (r"\bDeff\b", ""),
    (r"\bdef\b", ""),
    (r"\bDef\b", ""),
    (r"\bGattai\b", "Fusion"),
    (r"\bgattai\b", "fusion"),
    (r"\bTehuda\b", "Hand"),
    (r"\btehuda\b", "hand"),
    (r"\bPrep Ph\b", "Prepare"),
]


def main() -> None:
    enc = load_encode_table(Path("tables/en_patch.tbl"))
    total_changed = 0
    files_changed = 0

    for p in sorted(Path("translation").glob("*.json")):
        if p.name in ("cards_en.json", "sp_skills_en.json", "prologue_en.json"):
            continue
        items = json.loads(p.read_text(encoding="utf-8"))
        changed = False
        for item in items:
            en = item.get("en", "")
            if not en:
                continue
            mb = item["max_bytes"]
            new_en = en
            for pat, repl in REPLACEMENTS:
                if not re.search(pat, new_en):
                    continue
                cand = re.sub(pat, repl, new_en)
                cand = re.sub(r" {2,}", " ", cand).strip()
                # Preserve intentional leading space for menu choices
                if en.startswith(" ") and not cand.startswith(" "):
                    cand = " " + cand
                if cand and len(encode_text(cand, enc)) <= mb:
                    new_en = cand
            if new_en != en:
                item["en"] = new_en
                total_changed += 1
                changed = True
        if changed:
            p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
            files_changed += 1

    print(f"Standardized {total_changed} lines across {files_changed} translation file(s).")


if __name__ == "__main__":
    main()
