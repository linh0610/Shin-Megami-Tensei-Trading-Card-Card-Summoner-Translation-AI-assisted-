#!/usr/bin/env python3
"""Print a concise summary of extracted script and non-script text dumps."""

import json
from pathlib import Path


def main() -> None:
    script = json.loads(Path("dumps/script_sections.json").read_text(encoding="utf-8"))
    other = json.loads(Path("dumps/other_text_banks.json").read_text(encoding="utf-8"))
    print(f"Script archive lines (Banks 0x2D-0x3B): {len(script)}")
    print(f"Other 00-terminated strings (>=3 chars): {len(other)}")

    for bank in ("0x05", "0x3C", "0x3D", "0x3E", "0x3F", "0x40", "0x41", "0x76", "0x77"):
        items = [x for x in other if x["bank"] == bank and x["length"] >= 5]
        print(f"\n--- Bank {bank} ({len(items)} strings >=5 bytes) ---")
        for item in items[:8]:
            print(f"  {item['offset']} (len={item['length']:2d}): {item['text']}")


if __name__ == "__main__":
    main()
