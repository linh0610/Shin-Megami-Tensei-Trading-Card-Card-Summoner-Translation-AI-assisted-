#!/usr/bin/env python3
"""Patch standard Shift-JIS (CP932) battle choice & UI menu strings in Banks 0x01, 0x02, and 0x04."""

import json
from pathlib import Path

# Full-width CP932 equivalents map directly through Bank 0x00's 0x108E decoder
# to the exact English 9x9 glyphs injected at JIS 0x23xx / 0x21xx in Bank 0x78.
_FW_PUNCT = {
    " ": "\u3000",
    "!": "！",
    "?": "？",
    ".": "．",
    ",": "，",
    ":": "：",
    "(": "（",
    ")": "）",
    "-": "－",
    "+": "＋",
    "%": "％",
    "&": "＆",
    "/": "／",
    "'": "’",
}


def encode_fullwidth_sjis(text: str, width_chars: int) -> bytes:
    """Encode ASCII text into exact-length full-width CP932 bytes padded with full-width spaces."""
    if len(text) > width_chars:
        raise ValueError(f"Full-width SJIS text too long: {len(text)} > {width_chars} ({text!r})")
    padded = text.ljust(width_chars, " ")
    out = bytearray()
    for ch in padded:
        if "A" <= ch <= "Z" or "a" <= ch <= "z" or "0" <= ch <= "9":
            fw = chr(ord(ch) + 0xFEE0)
        elif ch in _FW_PUNCT:
            fw = _FW_PUNCT[ch]
        else:
            raise ValueError(f"Unsupported char {ch!r} in full-width SJIS string {text!r}")
        out.extend(fw.encode("cp932"))
    return bytes(out)


# (rom_offset, exact_byte_len, english_text)
# Every entry is verified against the clean ROM's 0x00 terminator at rom_offset + exact_byte_len.
SJIS_UI_PATCHES: list[tuple[int, int, str]] = [
    # Bank 0x01: In-battle action & menu choice strings (each slot = 8 full-width chars = 16 bytes)
    (0x007A35, 32, "Hand    End Turn"),
    (0x007A56, 32, "Block   End Blk "),
    (0x007A77, 16, "Attack  "),
    (0x007A88, 32, "Cancel  No      "),
    (0x007AA9, 16, "Cancel  "),
    (0x007ABA, 32, "ContinueGive Up "),
    # Bank 0x02: Menu selection prompt
    (0x00819B, 26, "Select an"),
    (0x0081B6, 26, "option:"),
    # Bank 0x04: Confirmation dialog
    (0x01030B, 14, "OK now?"),
    (0x01031A, 6, "Yes"),
    (0x010321, 8, "No"),
]


def patch_sjis_ui(rom_bytes: bytearray) -> int:
    """Apply in-place full-width CP932 English patches to battle/UI menu tables and Bank 0x07/0x08 JSONs."""
    count = 0
    for off, byte_len, en_text in SJIS_UI_PATCHES:
        if byte_len % 2 != 0:
            raise ValueError(f"Odd byte length {byte_len} at 0x{off:06X}")
        if rom_bytes[off + byte_len] != 0x00:
            raise ValueError(
                f"Expected 0x00 terminator at 0x{off + byte_len:06X}, got 0x{rom_bytes[off + byte_len]:02X}"
            )
        rom_bytes[off : off + byte_len] = encode_fullwidth_sjis(en_text, byte_len // 2)
        count += 1

    tr_dir = Path("translation")
    for fp in sorted(tr_dir.glob("sjis_b*_en.json")):
        items = json.loads(fp.read_text(encoding="utf-8"))
        for it in items:
            en_text = it.get("en", "")
            if not en_text:
                continue
            off = int(it["offset"], 16)
            byte_len = int(it["max_bytes"])
            if rom_bytes[off + byte_len] != 0x00:
                raise ValueError(
                    f"Expected 0x00 terminator at 0x{off + byte_len:06X} for {fp.name} @ 0x{off:06X}"
                )
            rom_bytes[off : off + byte_len] = encode_fullwidth_sjis(en_text, byte_len // 2)
            count += 1

    # Banks 0x76-0x78 (0x1D8000..0x1E0800): In-battle Shift-JIS demon & character names
    # Stride = 0x40 bytes, name = 16 bytes (8 full-width CP932 chars) at +0x30.
    # Record 0 is blank; records 1..540 match cards_en.json[0..539] 1-to-1.
    cards_path = tr_dir / "cards_en.json"
    if cards_path.exists():
        cards = json.loads(cards_path.read_text(encoding="utf-8"))
        for i, card in enumerate(cards):
            en_name = card.get("en", "").strip()
            if not en_name:
                continue
            off = 0x1D8000 + (i + 1) * 0x40 + 0x30
            rom_bytes[off : off + 16] = encode_fullwidth_sjis(en_name[:8], 8)
            count += 1
        # Extra 3 records immediately after cards_en.json (indices 541..543)
        for idx, extra_name in ((541, "Pazuzu"), (542, "Seiten T"), (543, "Juggler")):
            off = 0x1D8000 + idx * 0x40 + 0x30
            rom_bytes[off : off + 16] = encode_fullwidth_sjis(extra_name, 8)
            count += 1
    return count
