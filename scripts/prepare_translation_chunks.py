#!/usr/bin/env python3
"""Filter genuine Japanese dialogue lines across ALL remaining sections/banks and export clean chunks."""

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
    if re.search(r"<[0-9A-F]{2}>", cleaned):
        return False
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

    out_dir = Path("dumps/chunks_all")
    if out_dir.exists():
        for old in out_dir.glob("*.json"):
            old.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = []

    script = json.loads(Path("dumps/script_sections.json").read_text(encoding="utf-8"))
    for sec in range(33):
        items = [
            {"offset": x["offset"], "max_bytes": x["length"], "jp": x["text"]}
            for x in script
            if x["section"] == sec and x["offset"] not in already and is_clean_dialogue(x["text"])
        ]
        if items:
            for b_idx in range(0, len(items), 150):
                batch = items[b_idx : b_idx + 150]
                part_no = b_idx // 150 + 1
                src = out_dir / f"sec{sec:02d}_p{part_no}.json"
                dst = Path(f"translation/section{sec:02d}_p{part_no}_en.json")
                src.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
                manifest.append((str(src).replace("\\", "/"), str(dst).replace("\\", "/"), f"Sec {sec:02d} P{part_no}", len(batch)))

    battle = json.loads(Path("dumps/battle_script.json").read_text(encoding="utf-8"))
    for bank in ("0x3C", "0x3D", "0x3E", "0x3F", "0x40", "0x41"):
        items = [
            {"offset": x["offset"], "max_bytes": x["length"], "jp": x["text"]}
            for x in battle
            if x["bank"] == bank and x["offset"] not in already and is_clean_dialogue(x["text"])
        ]
        if items:
            for b_idx in range(0, len(items), 150):
                batch = items[b_idx : b_idx + 150]
                part_no = b_idx // 150 + 1
                bhex = bank[2:].lower()
                src = out_dir / f"bank{bhex}_p{part_no}.json"
                dst = Path(f"translation/battle_{bhex}_p{part_no}_en.json")
                src.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
                manifest.append((str(src).replace("\\", "/"), str(dst).replace("\\", "/"), f"Bank {bank} P{part_no}", len(batch)))

    Path("dumps/chunks_all/manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total_lines = sum(m[3] for m in manifest)
    print(f"Prepared {len(manifest)} chunks totaling {total_lines} clean dialogue lines.")


if __name__ == "__main__":
    main()
