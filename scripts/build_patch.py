#!/usr/bin/env python3
"""Build a patched English .gbc ROM and .ips patch for Card Summoner."""

import argparse
import json
import struct
import sys
from pathlib import Path

from build_font import inject_english_font
from build_kanji_en_font import build_2byte_encoder, inject_kanji_english_font
from inspect_rom import compute_global_checksum, compute_header_checksum
from patch_screens import patch_ns_screens
from patch_sjis_ui import patch_sjis_ui
from patch_ui_fnt import patch_ui_fnts


def load_encode_table(tbl_path: Path) -> dict[str, int]:
    """Load char -> byte mapping from a .tbl file."""
    enc: dict[str, int] = {}
    for raw_line in tbl_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip("\r\n")
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        hex_code, value = line.split("=", 1)
        if value != "[END]":
            enc[value] = int(hex_code.strip(), 16)
    return enc


def encode_text(text: str, enc: dict[str, int]) -> bytes:
    """Encode an English string (supporting <PLAYER>, <P>, <NL>, <WAIT> tokens) into ROM bytes."""
    tokens = {
        "<PLAYER>": enc["<PLAYER>"],
        "<P>": 0xF8,
        "<NL>": 0xFE,
        "<WAIT>": 0xFD,
    }
    out = bytearray()
    i = 0
    while i < len(text):
        matched = False
        for tok, val in tokens.items():
            if text.startswith(tok, i):
                out.append(val)
                i += len(tok)
                matched = True
                break
        if matched:
            continue
        ch = text[i]
        if ch == "\n":
            out.append(0xFE)
            i += 1
            continue
        if ch not in enc:
            raise ValueError(f"Character {ch!r} in {text!r} is not in en_patch.tbl")
        out.append(enc[ch])
        i += 1
    return bytes(out)


def create_ips_patch(orig: bytes, patched: bytes) -> bytes:
    """Generate a standard IPS patch from two equal-length ROM images."""
    if len(orig) != len(patched):
        raise ValueError("IPS generation requires equal-length ROMs.")
    ips = bytearray(b"PATCH")
    n = len(orig)
    i = 0
    while i < n:
        if orig[i] == patched[i]:
            i += 1
            continue
        # Avoid 0x454F46 ('EOF') sentinel offset by backing up 1 byte if needed
        start = i - 1 if i == 0x454F46 else i
        end = i + 1
        while end < n and (end - start) < 0xFFFF:
            if patched[end] != orig[end]:
                end += 1
            elif end + 1 < n and end + 2 < n and (
                patched[end + 1] != orig[end + 1] or patched[end + 2] != orig[end + 2]
            ):
                end += 1
            else:
                break
        chunk = patched[start:end]
        ips.extend(struct.pack(">I", start)[1:])  # 24-bit big-endian offset
        ips.extend(struct.pack(">H", len(chunk)))
        ips.extend(chunk)
        i = end
    ips.extend(b"EOF")
    return bytes(ips)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build patched English ROM and IPS patch.")
    parser.add_argument("rom", type=Path, help="Path to clean Japanese .gbc ROM")
    parser.add_argument("--tbl", type=Path, default=Path("tables/en_patch.tbl"), help="English encoding table")
    def default_translations() -> list[Path]:
        tr_dir = Path("translation")
        files: list[Path] = []
        for pattern in ("intro_en.json", "section*_en.json", "tutorial*_en.json", "battle*_en.json", "missed*_en.json", "menus_en.json"):
            files.extend(sorted(tr_dir.glob(pattern)))
        return files

    parser.add_argument(
        "--translations",
        nargs="+",
        type=Path,
        default=None,
        help="Script 0x70 translation JSON files (defaults to all section/tutorial/battle/intro/menus files)",
    )
    parser.add_argument("--fixed-tables", nargs="*", type=Path, default=[Path("translation/cards_en.json")], help="Fixed-width name translation JSON files")
    parser.add_argument("--raw-blocks", nargs="*", type=Path, default=[Path("translation/prologue_en.json")], help="Raw text block translation JSON files")
    def default_skills() -> list[Path]:
        tr_dir = Path("translation")
        files: list[Path] = []
        for pattern in ("sp_skills_en.json", "card_lore*_en.json"):
            files.extend(sorted(tr_dir.glob(pattern)))
        return files

    parser.add_argument("--skills", nargs="*", type=Path, default=None, help="2-byte Bank 0x0B / card lore JSON files")
    parser.add_argument("--out-rom", type=Path, default=Path("build/card_summoner_en_proto.gbc"), help="Output patched .gbc path")
    parser.add_argument("--out-ips", type=Path, default=Path("build/card_summoner_en_proto.ips"), help="Output .ips patch path")
    args = parser.parse_args()
    if args.translations is None:
        args.translations = default_translations()
    if args.skills is None:
        args.skills = default_skills()

    import zlib
    orig = args.rom.read_bytes()
    crc = zlib.crc32(orig)
    if crc != 0x85264877:
        parser.error(f"Expected Japanese ROM CRC32 85264877, got {crc:08X}")
    patched = bytearray(orig)

    # 1. Inject English 2BPP font + Bank 0x78 9x9 English glyphs
    inject_english_font(patched)
    inject_kanji_english_font(patched)

    # 2. Apply in-place script translations
    enc = load_encode_table(args.tbl)
    applied = 0
    skipped_empty = 0
    for tr_path in args.translations:
        items = json.loads(tr_path.read_text(encoding="utf-8"))
        for item in items:
            en_text = item.get("en", "")
            if not en_text:
                skipped_empty += 1
                continue
            op_off = int(item["offset"], 16)
            max_bytes = int(item["max_bytes"])
            if patched[op_off] != 0x70:
                raise ValueError(f"Expected 0x70 opcode at 0x{op_off:06X}, got 0x{patched[op_off]:02X}")
            if patched[op_off + 1 + max_bytes] != 0x00:
                raise ValueError(
                    f"Expected 0x00 terminator at 0x{op_off + 1 + max_bytes:06X} for {tr_path.name} @ 0x{op_off:06X}, "
                    f"got 0x{patched[op_off + 1 + max_bytes]:02X}"
                )
            encoded = encode_text(en_text, enc)
            if len(encoded) > max_bytes:
                raise ValueError(
                    f"Translation too long at 0x{op_off:06X}: {len(encoded)} > {max_bytes} ({en_text!r})"
                )
            str_start = op_off + 1
            patched[str_start : str_start + len(encoded)] = encoded
            # Pad unused bytes with 0xFF (space) so the VM only sees ONE 0x00 terminator
            for pad in range(str_start + len(encoded), str_start + max_bytes):
                patched[pad] = 0xFF
            patched[str_start + max_bytes] = 0x00
            applied += 1
    if skipped_empty:
        print(f"Skipped {skipped_empty} empty/non-text entries (left original bytes intact).")

    # 2b. Apply fixed-width name translations (e.g. 8-byte card/demon names, 0xFF-padded)
    fixed_applied = 0
    for ft_path in args.fixed_tables:
        if not ft_path.exists():
            continue
        items = json.loads(ft_path.read_text(encoding="utf-8"))
        for item in items:
            if not item.get("en"):
                continue
            name_off = int(item["name_offset"], 16)
            max_bytes = int(item["max_name_bytes"])
            encoded = encode_text(item["en"], enc)
            if len(encoded) > max_bytes:
                raise ValueError(
                    f"Fixed name too long at 0x{name_off:06X}: {len(encoded)} > {max_bytes} ({item['en']!r})"
                )
            patched[name_off : name_off + len(encoded)] = encoded
            for pad in range(name_off + len(encoded), name_off + max_bytes):
                patched[pad] = 0xFF
            fixed_applied += 1

    # 2c. Apply raw text block translations (e.g. prologue crawl, 0xFF-padded before <WAIT>/<00>)
    raw_applied = 0
    for rb_path in args.raw_blocks:
        if not rb_path.exists():
            continue
        items = json.loads(rb_path.read_text(encoding="utf-8"))
        for item in items:
            off = int(item["offset"], 16)
            max_bytes = int(item["max_bytes"])
            encoded = encode_text(item["en"], enc)
            if len(encoded) > max_bytes:
                raise ValueError(
                    f"Raw block too long at 0x{off:06X}: {len(encoded)} > {max_bytes}"
                )
            patched[off : off + len(encoded)] = encoded
            for pad in range(off + len(encoded), off + max_bytes):
                patched[pad] = 0xFF
            raw_applied += 1

    # 2d. Apply 2-byte JIS-encoded strings (Bank 0x0B SP skills, 0x00-terminated)
    skills_applied = 0
    enc_2b = build_2byte_encoder()
    space_2b = enc_2b[" "]
    for sk_path in args.skills:
        if not sk_path.exists():
            continue
        items = json.loads(sk_path.read_text(encoding="utf-8"))
        for item in items:
            if not item.get("en"):
                continue
            off = int(item["offset"], 16)
            max_bytes = int(item["max_bytes"])
            if patched[off + max_bytes] != 0x00:
                raise ValueError(
                    f"Expected 0x00 terminator at 0x{off + max_bytes:06X} for {sk_path.name} @ 0x{off:06X}, "
                    f"got 0x{patched[off + max_bytes]:02X}"
                )
            buf = bytearray()
            for ch in item["en"]:
                if ch not in enc_2b:
                    raise ValueError(f"Char {ch!r} not in 2-byte encoder ({item['en']!r})")
                buf.extend(enc_2b[ch])
            if len(buf) > max_bytes:
                raise ValueError(f"2-byte string too long at 0x{off:06X}: {len(buf)} > {max_bytes}")
            patched[off : off + len(buf)] = buf
            pos = off + len(buf)
            while pos + 2 <= off + max_bytes:
                patched[pos : pos + 2] = space_2b
                pos += 2
            if pos < off + max_bytes:
                patched[pos] = 0x00
            patched[off + max_bytes] = 0x00
            skills_applied += 1

    # 2e. Patch LZSS .scr screens, UI .fnt banners, and Shift-JIS battle choice menus
    scr_applied = patch_ns_screens(patched, enc)
    ui_applied = patch_ui_fnts(patched)
    sjis_applied = patch_sjis_ui(patched)

    # 3. Recalculate GBC header & global checksums
    patched[0x014D] = compute_header_checksum(bytes(patched))
    glb = compute_global_checksum(bytes(patched))
    struct.pack_into(">H", patched, 0x014E, glb)

    args.out_rom.parent.mkdir(parents=True, exist_ok=True)
    args.out_rom.write_bytes(bytes(patched))
    ips_data = create_ips_patch(orig, bytes(patched))
    args.out_ips.write_bytes(ips_data)

    print(f"Applied {applied} script lines + {fixed_applied} fixed-width names + {raw_applied} raw blocks + {skills_applied} 2-byte skills + {scr_applied} LZ screens + {ui_applied} UI .fnts + {sjis_applied} SJIS UI menus + English fonts.")
    print(f"Patched ROM : {args.out_rom} ({len(patched):,} bytes)")
    print(f"IPS Patch   : {args.out_ips} ({len(ips_data):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
