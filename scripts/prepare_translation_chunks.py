#!/usr/bin/env python3
"""Filter genuine Japanese dialogue lines (excluding bytecode noise) and export clean translation chunks."""

import json
import re
from pathlib import Path

JP_CHAR_RE = re.compile(r"[\u3040-\u309F\u30A0-\u30FF]")


def is_clean_dialogue(text: str) -> bool:
    """Return True if text looks like genuine Japanese dialogue rather than bytecode noise."""
    cleaned = text.replace("<PLAYER>", "").replace("<D3>", "").replace("<D4>", "").replace("<DD>", "")
    if not cleaned:
        return False
    jp_chars = len(JP_CHAR_RE.findall(cleaned))
    if jp_chars < 2:
        return False
    # Reject bytecode-looking tokens with unmapped hex tags or weird ASCII/kana mixes
    if re.search(r"<[0-9A-F]{2}>", cleaned):
        return False
    # Reject lines with stray lowercase ASCII or dense uppercase noise (allow MAG/HP/AP/SP/OK/MP/PC/TCG/ID)
    stripped = re.sub(r"\b(MAG|HP|AP|SP|MP|OK|PC|ID|NPC|GUMP|COMP|Lv|A|B|C|D|X)\b", "", cleaned)
    ascii_letters = sum(1 for c in stripped if "A" <= c <= "Z" or "a" <= c <= "z")
    if ascii_letters >= 2 and jp_chars / max(1, len(cleaned)) < 0.65:
        return False
    return True


def main() -> None:
    already = set()
    for p in Path("translation").glob("*.json"):
        for item in json.loads(p.read_text(encoding="utf-8")):
            if "offset" in item:
                already.add(item["offset"])

    out_dir = Path("dumps/chunks")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Export clean chunks for Sections 01, 02, 04, 05, 06 and Battle Banks 0x3C (remaining), 0x3D
    script = json.loads(Path("dumps/script_sections.json").read_text(encoding="utf-8"))
    for sec in (1, 2, 4, 5, 6):
        items = [
            {"offset": x["offset"], "max_bytes": x["length"], "jp": x["text"]}
            for x in script
            if x["section"] == sec and x["offset"] not in already and is_clean_dialogue(x["text"])
        ]
        if items:
            # Split large sections into <=120-line batches so parallel agents stay fast & accurate
            for b_idx in range(0, len(items), 120):
                batch = items[b_idx : b_idx + 120]
                part_no = b_idx // 120 + 1
                fname = out_dir / f"sec{sec:02d}_p{part_no}.json"
                fname.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"{fname}: {len(batch)} lines")

    battle = json.loads(Path("dumps/battle_script.json").read_text(encoding="utf-8"))
    for bank in ("0x3C", "0x3D"):
        items = [
            {"offset": x["offset"], "max_bytes": x["length"], "jp": x["text"]}
            for x in battle
            if x["bank"] == bank and x["offset"] not in already and is_clean_dialogue(x["text"])
        ]
        if items:
            for b_idx in range(0, len(items), 120):
                batch = items[b_idx : b_idx + 120]
                part_no = b_idx // 120 + 1
                fname = out_dir / f"bank{bank[2:].lower()}_p{part_no}.json"
                fname.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"{fname}: {len(batch)} lines")


if __name__ == "__main__":
    main()
