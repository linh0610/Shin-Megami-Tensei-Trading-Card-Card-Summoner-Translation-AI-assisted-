#!/usr/bin/env python3
"""Extract 256-byte card, demon, and summoner records from Banks 0x6D..0x75 (0x1B4000..0x1D5FFF)."""

import argparse
import json
from pathlib import Path

from dump_script import decode_bytes, fmt_bank_addr, load_table
from extract_sp_skills import decode_2byte

RECORD_START = 0x1B4000
RECORD_END = 0x1D6000
RECORD_SIZE = 0x100


def extract_records(data: bytes, tbl: dict[int, str]) -> list[dict]:
    records: list[dict] = []
    for idx, off in enumerate(range(RECORD_START, RECORD_END, RECORD_SIZE)):
        rec = data[off : off + RECORD_SIZE]
        name_raw = rec[0x18:0x20]
        # Valid names have printable table bytes (0x01..0xE7) followed by 0xFF/0x00 padding
        stripped = name_raw.rstrip(b"\xff\x00")
        if not stripped:
            continue
        if not all(0x01 <= b <= 0xE7 or b == 0xFF for b in stripped):
            continue
        if not any(0x0B <= b <= 0xCA for b in stripped):
            continue
        name = decode_bytes(stripped, tbl)
        lore_jp, lore_bytes = decode_2byte(rec[0x20:])
        records.append(
            {
                "id": idx,
                "offset": f"0x{off:06X}",
                "name_offset": f"0x{off + 0x18:06X}",
                "bank_addr": fmt_bank_addr(off),
                "name_jp": name,
                "max_name_bytes": 8,
                "lore_offset": f"0x{off + 0x20:06X}",
                "lore_max_bytes": lore_bytes,
                "lore_jp": lore_jp,
            }
        )
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract 256-byte card/demon/summoner records.")
    parser.add_argument("rom", type=Path, help="Path to Japanese .gbc ROM")
    parser.add_argument("--tbl", type=Path, default=Path("tables/jp_clean.tbl"))
    parser.add_argument("--out-dir", type=Path, default=Path("dumps"))
    args = parser.parse_args()

    data = args.rom.read_bytes()
    tbl = load_table(args.tbl)
    records = extract_records(data, tbl)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    txt_path = args.out_dir / "cards_and_demons.txt"
    json_path = args.out_dir / "cards_and_demons.json"

    with txt_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(f"[{r['id']:3d} | {r['name_offset']} | {r['bank_addr']}] {r['name_jp']}\n")
            if r["lore_jp"]:
                f.write(f"    Lore ({r['lore_offset']}, {r['lore_max_bytes']}b): {r['lore_jp']}\n")

    json_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(records)} card/demon/summoner records -> {txt_path} and {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
