#!/usr/bin/env python3
"""Scan all 128 ROM banks for non-script text blocks (cards, demons, menus, UI) and dump them."""

import argparse
import json
from pathlib import Path

from dump_script import BANK_SIZE, decode_bytes, fmt_bank_addr, load_table

SCRIPT_START = 0x0B4000
SCRIPT_END = 0x0EFD00


def scan_non_script_text(data: bytes, tbl: dict[int, str], min_len: int = 3) -> list[dict]:
    """Find 00-terminated Japanese/ASCII text strings outside the 0x2D..0x3B script archive."""
    results: list[dict] = []
    n = len(data)
    i = 0

    while i < n:
        if SCRIPT_START <= i < SCRIPT_END:
            i = SCRIPT_END
            continue

        b = data[i]
        # Start on a valid printable character (not space/control)
        if 0x01 <= b <= 0xE7:
            j = i
            jp_count = 0
            while j < n and j - i < 160:
                cj = data[j]
                if 0x01 <= cj <= 0xE7 or cj in (0xFE, 0xFF):
                    if 0x25 <= cj <= 0xCA:
                        jp_count += 1
                    j += 1
                else:
                    break
            if j < n and data[j] == 0x00 and (j - i) >= min_len and jp_count >= 2:
                raw = data[i:j]
                results.append(
                    {
                        "bank": f"0x{i // BANK_SIZE:02X}",
                        "offset": f"0x{i:06X}",
                        "bank_addr": fmt_bank_addr(i),
                        "length": len(raw),
                        "text": decode_bytes(raw, tbl),
                    }
                )
                i = j + 1
                continue
        i += 1

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract non-script text strings across all ROM banks.")
    parser.add_argument("rom", type=Path, help="Path to .gbc ROM")
    parser.add_argument("--tbl", type=Path, default=Path("tables/jp_clean.tbl"), help="Path to .tbl file")
    parser.add_argument("--out-dir", type=Path, default=Path("dumps"), help="Output directory")
    args = parser.parse_args()

    data = args.rom.read_bytes()
    tbl = load_table(args.tbl)
    entries = scan_non_script_text(data, tbl)

    # Group by bank and filter out banks with tiny false-positive counts (< 5)
    by_bank: dict[str, list[dict]] = {}
    for e in entries:
        by_bank.setdefault(e["bank"], []).append(e)

    filtered: list[dict] = []
    bank_counts: list[tuple[str, int]] = []
    for bank, items in sorted(by_bank.items()):
        if len(items) >= 5:
            filtered.extend(items)
            bank_counts.append((bank, len(items)))

    args.out_dir.mkdir(parents=True, exist_ok=True)
    txt_path = args.out_dir / "other_text_banks.txt"
    json_path = args.out_dir / "other_text_banks.json"

    with txt_path.open("w", encoding="utf-8") as f:
        cur_bank = None
        for e in filtered:
            if e["bank"] != cur_bank:
                cur_bank = e["bank"]
                f.write(f"\n=== BANK {cur_bank} ===\n")
            f.write(f"[{e['offset']} | {e['bank_addr']} | len={e['length']:2d}] {e['text']}\n")

    json_path.write_text(json.dumps(filtered, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(filtered)} non-script strings across {len(bank_counts)} banks -> {txt_path}")
    for bank, count in bank_counts:
        print(f"  Bank {bank}: {count} strings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
