#!/usr/bin/env python3
"""Dump Card Summoner (GBC) script dialogue and scan banks for text/pointer tables."""

import argparse
import json
import struct
from pathlib import Path

BANK_SIZE = 0x4000
SCRIPT_ARCHIVE_BASE = 0x0B4000
SCRIPT_SECTION_COUNT = 33


def load_table(tbl_path: Path) -> dict[int, str]:
    """Load a hex=char .tbl file into a byte-to-string mapping."""
    mapping: dict[int, str] = {}
    for raw_line in tbl_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip("\r\n")
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        hex_code, value = line.split("=", 1)
        mapping[int(hex_code.strip(), 16)] = value
    return mapping


def decode_bytes(raw: bytes, tbl: dict[int, str]) -> str:
    """Decode a raw string (without trailing 0x00) using the character table."""
    out: list[str] = []
    for b in raw:
        if b in tbl:
            out.append(tbl[b])
        else:
            out.append(f"<{b:02X}>")
    return "".join(out)


def fmt_bank_addr(offset: int) -> str:
    bank = offset // BANK_SIZE
    addr = offset if bank == 0 else 0x4000 + (offset % BANK_SIZE)
    return f"{bank:02X}:{addr:04X}"


def parse_script_archive(data: bytes, tbl: dict[int, str]) -> list[dict]:
    """Extract 0x70 ... 0x00 dialogue strings from the 33-section archive at 0x0B4000."""
    offsets = [
        struct.unpack_from("<I", data, SCRIPT_ARCHIVE_BASE + i * 4)[0]
        for i in range(SCRIPT_SECTION_COUNT)
    ]
    archive_end = 0x0EFD00  # End of Bank 0x3B data before trailing 0xFF padding
    results: list[dict] = []

    for sec_idx, rel_off in enumerate(offsets):
        sec_start = SCRIPT_ARCHIVE_BASE + rel_off
        sec_end = (
            SCRIPT_ARCHIVE_BASE + offsets[sec_idx + 1]
            if sec_idx + 1 < len(offsets)
            else archive_end
        )
        i = sec_start
        while i < sec_end:
            if data[i] == 0x70:
                end = data.find(b"\x00", i + 1, min(sec_end, i + 256))
                if end != -1 and end > i + 1:
                    raw = data[i + 1 : end]
                    # Heuristic: keep strings where most bytes are valid printable table entries
                    printable = sum(1 for b in raw if 0x01 <= b <= 0xE7 or b in (0xFE, 0xFF))
                    jp_chars = sum(1 for b in raw if 0x25 <= b <= 0xCA)
                    if printable == len(raw) and (jp_chars >= 2 or len(raw) >= 3):
                        prev_op = data[i - 1] if i > sec_start else None
                        results.append(
                            {
                                "section": sec_idx,
                                "offset": f"0x{i:06X}",
                                "bank_addr": fmt_bank_addr(i),
                                "prev_op": f"0x{prev_op:02X}" if prev_op is not None else None,
                                "length": len(raw),
                                "text": decode_bytes(raw, tbl),
                            }
                        )
                        i = end + 1
                        continue
            i += 1
    return results


def parse_script_banks(data: bytes, banks: list[int], tbl: dict[int, str]) -> list[dict]:
    """Extract 0x70 ... 0x00 dialogue strings from standalone script banks (e.g. 0x3C..0x41)."""
    results: list[dict] = []
    for bank in banks:
        sec_start = bank * BANK_SIZE
        sec_end = sec_start + BANK_SIZE
        i = sec_start
        while i < sec_end:
            if data[i] == 0x70:
                end = data.find(b"\x00", i + 1, min(sec_end, i + 256))
                if end != -1 and end > i + 1:
                    raw = data[i + 1 : end]
                    printable = sum(1 for b in raw if 0x01 <= b <= 0xE7 or b in (0xFE, 0xFF))
                    jp_chars = sum(1 for b in raw if 0x25 <= b <= 0xCA)
                    if printable == len(raw) and (jp_chars >= 2 or len(raw) >= 3):
                        prev_op = data[i - 1] if i > sec_start else None
                        results.append(
                            {
                                "bank": f"0x{bank:02X}",
                                "offset": f"0x{i:06X}",
                                "bank_addr": fmt_bank_addr(i),
                                "prev_op": f"0x{prev_op:02X}" if prev_op is not None else None,
                                "length": len(raw),
                                "text": decode_bytes(raw, tbl),
                            }
                        )
                        i = end + 1
                        continue
            i += 1
    return results


def scan_bank_pointers(data: bytes, bank: int, tbl: dict[int, str], min_run: int = 8) -> list[dict]:
    """Scan a 16KB ROM bank for 16-bit little-endian pointer tables (0x4000-0x7FFF) pointing to 00-terminated text."""
    bank_start = bank * BANK_SIZE
    bank_data = data[bank_start : bank_start + BANK_SIZE]
    tables: list[dict] = []

    def is_text_at(rel: int) -> str | None:
        end = bank_data.find(b"\x00", rel, min(len(bank_data), rel + 128))
        if end == -1 or end == rel:
            return None
        raw = bank_data[rel:end]
        if all(0x01 <= b <= 0xE7 or b in (0xFE, 0xFF) for b in raw) and any(0x25 <= b <= 0xCA for b in raw):
            return decode_bytes(raw, tbl)
        return None

    pos = 0
    while pos + min_run * 2 <= BANK_SIZE:
        entries = []
        cur = pos
        while cur + 2 <= BANK_SIZE:
            ptr = struct.unpack_from("<H", bank_data, cur)[0]
            if not (0x4000 <= ptr < 0x8000):
                break
            rel = ptr - 0x4000
            txt = is_text_at(rel)
            if txt is None:
                break
            entries.append({"ptr": f"0x{ptr:04X}", "offset": f"0x{bank_start + rel:06X}", "text": txt})
            cur += 2
        if len(entries) >= min_run:
            tables.append(
                {
                    "bank": f"0x{bank:02X}",
                    "table_offset": f"0x{bank_start + pos:06X}",
                    "count": len(entries),
                    "sample": entries[:5],
                }
            )
            pos = cur
        else:
            pos += 2
    return tables


def main() -> int:
    parser = argparse.ArgumentParser(description="Dump Card Summoner dialogue and scan pointer tables.")
    parser.add_argument("rom", type=Path, help="Path to the Japanese .gbc ROM")
    parser.add_argument("--tbl", type=Path, default=Path("tables/jp_clean.tbl"), help="Path to .tbl file")
    parser.add_argument("--out-dir", type=Path, default=Path("dumps"), help="Output directory for script dumps")
    parser.add_argument("--scan-banks", nargs="*", type=lambda x: int(x, 0), help="Optional bank numbers (e.g. 0x05 0x3D) to scan for 16-bit pointer tables")
    args = parser.parse_args()

    data = args.rom.read_bytes()
    tbl = load_table(args.tbl)

    entries = parse_script_archive(data, tbl)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    txt_path = args.out_dir / "script_sections.txt"
    json_path = args.out_dir / "script_sections.json"

    with txt_path.open("w", encoding="utf-8") as f:
        cur_sec = -1
        for e in entries:
            if e["section"] != cur_sec:
                cur_sec = e["section"]
                f.write(f"\n=== SECTION {cur_sec:02d} ===\n")
            prefix = "[PAGE] " if e["prev_op"] == "0x6B" else ""
            f.write(f"[{e['offset']} | {e['bank_addr']} | len={e['length']:2d}] {prefix}{e['text']}\n")

    json_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(entries)} script dialogue lines -> {txt_path} and {json_path}")

    battle_entries = parse_script_banks(data, list(range(0x3C, 0x42)), tbl)
    battle_txt = args.out_dir / "battle_script.txt"
    battle_json = args.out_dir / "battle_script.json"
    with battle_txt.open("w", encoding="utf-8") as f:
        cur_bank = None
        for e in battle_entries:
            if e["bank"] != cur_bank:
                cur_bank = e["bank"]
                f.write(f"\n=== BANK {cur_bank} ===\n")
            prefix = "[PAGE] " if e["prev_op"] == "0x6B" else ""
            f.write(f"[{e['offset']} | {e['bank_addr']} | len={e['length']:2d}] {prefix}{e['text']}\n")
    battle_json.write_text(json.dumps(battle_entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(battle_entries)} battle/tutorial lines (0x3C-0x41) -> {battle_txt} and {battle_json}")

    if args.scan_banks:
        for bank in args.scan_banks:
            found = scan_bank_pointers(data, bank, tbl)
            print(f"\nBank 0x{bank:02X}: {len(found)} 16-bit pointer table(s) found")
            for t in found:
                print(f"  Table at {t['table_offset']} ({t['count']} entries):")
                for s in t["sample"]:
                    print(f"    {s['ptr']} ({s['offset']}): {s['text']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
