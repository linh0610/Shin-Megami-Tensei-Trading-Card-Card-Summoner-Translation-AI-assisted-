#!/usr/bin/env python3
"""Insert custom user translations (from JSON, CSV, or edited dump .txt) into a Card Summoner ROM."""

import argparse
import csv
import json
import re
import struct
import sys
from pathlib import Path

from build_font import inject_english_font
from build_kanji_en_font import inject_kanji_english_font
from build_patch import create_ips_patch, encode_text, load_encode_table
from inspect_rom import compute_global_checksum, compute_header_checksum

TXT_LINE_RE = re.compile(r"^\[(0x[0-9A-Fa-f]+)\s*\|[^|]+\|\s*len=\s*(\d+)\]\s*(?:\[PAGE\]\s*)?(.*)$")


def parse_txt_translations(txt_path: Path) -> list[dict]:
    """Parse edited lines from a script_sections.txt / battle_script.txt style file."""
    entries: list[dict] = []
    for line_no, raw in enumerate(txt_path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip("\r\n")
        if not line or line.startswith("==="):
            continue
        m = TXT_LINE_RE.match(line)
        if not m:
            raise ValueError(f"{txt_path}:{line_no}: unrecognized line format: {line!r}")
        offset_hex, len_str, text = m.groups()
        entries.append({"offset": offset_hex, "max_bytes": int(len_str), "en": text})
    return entries


def parse_csv_translations(csv_path: Path) -> list[dict]:
    """Parse CSV with columns: offset, max_bytes, en."""
    entries: list[dict] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if not row.get("en"):
                continue
            entries.append(
                {
                    "offset": row["offset"].strip(),
                    "max_bytes": int(row["max_bytes"]),
                    "en": row["en"],
                }
            )
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description="Insert your own English translation into Card Summoner.")
    parser.add_argument("rom", type=Path, help="Path to clean Japanese .gbc ROM")
    parser.add_argument("--json", nargs="*", type=Path, default=[], help="Custom JSON translation files")
    parser.add_argument("--txt", nargs="*", type=Path, default=[], help="Edited dump .txt files")
    parser.add_argument("--csv", nargs="*", type=Path, default=[], help="CSV files (offset,max_bytes,en)")
    parser.add_argument("--tbl", type=Path, default=Path("tables/en_patch.tbl"), help="Encoding table path")
    parser.add_argument("--no-font", action="store_true", help="Skip injecting the English 2BPP/1BPP fonts")
    parser.add_argument("--dry-run", action="store_true", help="Validate all lines without writing output files")
    parser.add_argument("--out-rom", type=Path, default=Path("build/custom_en.gbc"), help="Output .gbc path")
    parser.add_argument("--out-ips", type=Path, default=Path("build/custom_en.ips"), help="Output .ips path")
    args = parser.parse_args()

    if not args.json and not args.txt and not args.csv:
        print("Error: provide at least one --json, --txt, or --csv translation file.", file=sys.stderr)
        return 1

    enc = load_encode_table(args.tbl)
    items: list[dict] = []
    for p in args.json:
        items.extend(json.loads(p.read_text(encoding="utf-8")))
    for p in args.txt:
        items.extend(parse_txt_translations(p))
    for p in args.csv:
        items.extend(parse_csv_translations(p))

    orig = args.rom.read_bytes()
    patched = bytearray(orig)
    if not args.no_font:
        inject_english_font(patched)
        inject_kanji_english_font(patched)

    errors: list[str] = []
    applied = 0
    for item in items:
        if not item.get("en"):
            continue
        off = int(item["offset"], 16)
        max_bytes = int(item["max_bytes"])
        if patched[off] != 0x70:
            errors.append(f"0x{off:06X}: expected 0x70 opcode, found 0x{patched[off]:02X}")
            continue
        if patched[off + 1 + max_bytes] != 0x00:
            errors.append(
                f"0x{off:06X}: expected 0x00 terminator at 0x{off + 1 + max_bytes:06X}, "
                f"found 0x{patched[off + 1 + max_bytes]:02X}"
            )
            continue
        try:
            encoded = encode_text(item["en"], enc)
        except ValueError as exc:
            errors.append(f"0x{off:06X}: {exc}")
            continue
        if len(encoded) > max_bytes:
            errors.append(f"0x{off:06X}: too long ({len(encoded)} > {max_bytes}) for {item['en']!r}")
            continue
        start = off + 1
        patched[start : start + len(encoded)] = encoded
        for pad in range(start + len(encoded), start + max_bytes):
            patched[pad] = 0xFF
        patched[start + max_bytes] = 0x00
        applied += 1

    if errors:
        print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors[:30]:
            print(" ", err, file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"Dry run OK: {applied} line(s) validated cleanly.")
        return 0

    patched[0x014D] = compute_header_checksum(bytes(patched))
    struct.pack_into(">H", patched, 0x014E, compute_global_checksum(bytes(patched)))

    args.out_rom.parent.mkdir(parents=True, exist_ok=True)
    args.out_rom.write_bytes(bytes(patched))
    ips_data = create_ips_patch(orig, bytes(patched))
    args.out_ips.write_bytes(ips_data)
    print(f"Inserted {applied} custom line(s) -> {args.out_rom} and {args.out_ips}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
