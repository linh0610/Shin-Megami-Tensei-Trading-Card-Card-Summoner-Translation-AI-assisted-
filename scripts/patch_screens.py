#!/usr/bin/env python3
"""Patch text-based .scr 'ns\\xff\\xff' screens (monocro.scr, datadead.scr) in-place."""

from ns_archive import _pack_ns_stream, decompress_ns


def _encode_row(text: str, enc: dict[str, int], width: int = 32) -> bytes:
    """Encode an ASCII/English string into a 32-byte tilemap row padded with 0x00."""
    out = bytearray(width)
    for i, ch in enumerate(text[:width]):
        out[i] = 0x00 if ch == " " else enc[ch]
    return bytes(out)


def patch_ns_screens(rom_bytes: bytearray, enc: dict[str, int]) -> int:
    """Replace monocro.scr and datadead.scr with English text if recompressed size fits."""
    screens = [
        (
            0x077C57,
            "monocro.scr",
            {
                2: "     SMT TCG",
                3: "  Card Summoner",
                4: "",
                7: " This game is",
                9: " Game Boy Color",
                11: "     only.",
                13: " Please use a",
                15: " Game Boy Color.",
            },
        ),
        (
            0x077D3B,
            "datadead.scr",
            {
                4: " Save data is lost.",
                6: " Cannot load your",
                8: " saved progress.",
                11: " Please start",
                13: " a new game.",
            },
        ),
    ]
    count = 0
    for hdr_off, name, row_map in screens:
        raw = bytearray(decompress_ns(bytes(rom_bytes), hdr_off))
        for r_idx, txt in row_map.items():
            raw[r_idx * 32 : (r_idx + 1) * 32] = _encode_row(txt, enc)
        capacity = int.from_bytes(rom_bytes[hdr_off+8:hdr_off+10], "little")
        recomp = _pack_ns_stream(bytes(raw), capacity)
        if len(recomp) != capacity:
            raise ValueError(f"{name} compressed length mismatch")
        start = hdr_off + 0x20
        rom_bytes[start:start+capacity] = recomp
        if decompress_ns(bytes(rom_bytes), hdr_off) != raw:
            raise ValueError(f"{name} failed decompression check")
        count += 1
    return count
