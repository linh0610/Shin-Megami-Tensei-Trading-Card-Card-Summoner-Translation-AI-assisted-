#!/usr/bin/env python3
"""Extract all 2-byte JIS-encoded SP/Skill descriptions from Bank 0x0B (0x02C000)."""

import argparse
import json
import struct
from pathlib import Path

BANK_0B_BASE = 0x02C000
PTR_COUNT = 156


def custom_to_jis(h: int, l: int) -> tuple[int, int]:
    """Exact mirror of Card Summoner's 0x108E + 0x1110 routine."""
    h = (h << 1) & 0xFF
    l = (l - 0x1F) & 0xFF
    if (l & 0x80) == 0:
        c = 1 if l < 0x61 else 0
        l = (l + 0xDE + c) & 0xFF
    hl = ((h << 8) | l) + 0x1FA1
    h2 = (((hl >> 8) & 0x7F) - 0x0F) & 0xFF
    l2 = hl & 0x7F
    return h2, l2


def decode_2byte(buf: bytes) -> tuple[str, int]:
    """Decode 0x00-terminated 2-byte string; return (decoded_text, byte_length_before_00)."""
    out: list[str] = []
    i = 0
    while i < len(buf):
        b = buf[i]
        if b == 0:
            return "".join(out), i
        if b < 0x80:
            if b == 0x0D:
                pass
            elif b == 0x0A:
                out.append("\n")
            else:
                out.append(chr(b) if 0x20 <= b < 0x7F else f"<{b:02X}>")
            i += 1
        else:
            if i + 1 >= len(buf):
                break
            jh, jl = custom_to_jis(b, buf[i + 1])
            try:
                ch = bytes([jh | 0x80, jl | 0x80]).decode("euc_jp")
            except Exception:
                ch = f"[{b:02X}{buf[i+1]:02X}]"
            out.append(ch)
            i += 2
    return "".join(out), i


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract Bank 0x0B SP/Skill descriptions.")
    parser.add_argument("rom", type=Path, help="Path to Japanese .gbc ROM")
    parser.add_argument("--out-dir", type=Path, default=Path("dumps"))
    args = parser.parse_args()

    data = args.rom.read_bytes()
    ptrs = [struct.unpack_from("<H", data, BANK_0B_BASE + i * 2)[0] for i in range(PTR_COUNT)]

    records: list[dict] = []
    seen: set[int] = set()
    for idx, p in enumerate(ptrs):
        if p in seen or not (0x4000 <= p < 0x8000):
            continue
        seen.add(p)
        off = BANK_0B_BASE + (p - 0x4000)
        text, blen = decode_2byte(data[off : off + 300])
        if not text:
            continue
        records.append(
            {
                "id": idx,
                "ptr": f"0x{p:04X}",
                "offset": f"0x{off:06X}",
                "max_bytes": blen,
                "jp": text,
            }
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    txt_path = args.out_dir / "sp_skills.txt"
    json_path = args.out_dir / "sp_skills.json"

    with txt_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(f"=== SP #{r['id']:03d} ({r['offset']} | ptr={r['ptr']} | bytes={r['max_bytes']}) ===\n")
            f.write(r["jp"] + "\n")

    json_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(records)} SP/Skill descriptions -> {txt_path} and {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
