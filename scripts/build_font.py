#!/usr/bin/env python3
"""Encode crisp 8x8 2BPP English lowercase glyphs (a-z) into Card Summoner's font table."""

from pathlib import Path

# Each glyph is 8 rows of 8 characters ('.' = color 0/transparent, '#' = color 3/black)
# Neater rounded GBC pixel font with consistent x-height (rows 2-6), baseline (row 6),
# clean ascenders (rows 0-6), and descenders (row 7).
# Placed at tile indices 0x25..0x3E (ROM offset 0x1B2800 + idx * 16)
LOWERCASE_GLYPHS: dict[str, list[str]] = {
    "a": [
        "........",
        "........",
        "..####..",
        "......#.",
        "..#####.",
        ".#....#.",
        "..#####.",
        "........",
    ],
    "b": [
        ".#......",
        ".#......",
        ".#####..",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        ".#####..",
        "........",
    ],
    "c": [
        "........",
        "........",
        "..####..",
        ".#....#.",
        ".#......",
        ".#....#.",
        "..####..",
        "........",
    ],
    "d": [
        "......#.",
        "......#.",
        "..#####.",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        "..#####.",
        "........",
    ],
    "e": [
        "........",
        "........",
        "..####..",
        ".#....#.",
        ".######.",
        ".#......",
        "..####..",
        "........",
    ],
    "f": [
        "...###..",
        "..#...#.",
        "..#.....",
        ".####...",
        "..#.....",
        "..#.....",
        "..#.....",
        "........",
    ],
    "g": [
        "........",
        "........",
        "..#####.",
        ".#....#.",
        "..#####.",
        "......#.",
        "..####..",
        "........",
    ],
    "h": [
        ".#......",
        ".#......",
        ".#####..",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        "........",
    ],
    "i": [
        "...#....",
        "........",
        "..##....",
        "...#....",
        "...#....",
        "...#....",
        "..###...",
        "........",
    ],
    "j": [
        "....#...",
        "........",
        "...##...",
        "....#...",
        "....#...",
        ".#..#...",
        "..##....",
        "........",
    ],
    "k": [
        ".#......",
        ".#......",
        ".#...#..",
        ".#..#...",
        ".###....",
        ".#..#...",
        ".#...#..",
        "........",
    ],
    "l": [
        "..##....",
        "...#....",
        "...#....",
        "...#....",
        "...#....",
        "...#....",
        "..###...",
        "........",
    ],
    "m": [
        "........",
        "........",
        ".######.",
        ".#.#..#.",
        ".#.#..#.",
        ".#.#..#.",
        ".#.#..#.",
        "........",
    ],
    "n": [
        "........",
        "........",
        ".#####..",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        "........",
    ],
    "o": [
        "........",
        "........",
        "..####..",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        "..####..",
        "........",
    ],
    "p": [
        "........",
        "........",
        ".#####..",
        ".#....#.",
        ".#####..",
        ".#......",
        ".#......",
        "........",
    ],
    "q": [
        "........",
        "........",
        "..#####.",
        ".#....#.",
        "..#####.",
        "......#.",
        "......#.",
        "........",
    ],
    "r": [
        "........",
        "........",
        ".#.###..",
        ".##...#.",
        ".#......",
        ".#......",
        ".#......",
        "........",
    ],
    "s": [
        "........",
        "........",
        "..#####.",
        ".#......",
        "..####..",
        "......#.",
        ".#####..",
        "........",
    ],
    "t": [
        "..#.....",
        "..#.....",
        ".####...",
        "..#.....",
        "..#.....",
        "..#...#.",
        "...###..",
        "........",
    ],
    "u": [
        "........",
        "........",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        "..#####.",
        "........",
    ],
    "v": [
        "........",
        "........",
        ".#....#.",
        ".#....#.",
        ".#....#.",
        "..#..#..",
        "...##...",
        "........",
    ],
    "w": [
        "........",
        "........",
        ".#....#.",
        ".#.##.#.",
        ".#.##.#.",
        ".#.##.#.",
        "..#..#..",
        "........",
    ],
    "x": [
        "........",
        "........",
        ".#....#.",
        "..#..#..",
        "...##...",
        "..#..#..",
        ".#....#.",
        "........",
    ],
    "y": [
        "........",
        "........",
        ".#....#.",
        ".#....#.",
        "..#####.",
        "......#.",
        "..####..",
        "........",
    ],
    "z": [
        "........",
        "........",
        ".######.",
        "....##..",
        "...##...",
        "..##....",
        ".######.",
        "........",
    ],
}


def encode_2bpp_tile(rows: list[str]) -> bytes:
    """Encode an 8x8 '.'/'#' glyph into 16 bytes of Game Boy 2BPP data."""
    out = bytearray()
    for row in rows:
        lo = 0
        hi = 0
        for x, ch in enumerate(row):
            bit = 1 << (7 - x)
            if ch == "#":
                lo |= bit
                hi |= bit
        out.append(lo)
        out.append(hi)
    return bytes(out)


def inject_english_font(rom_bytes: bytearray) -> None:
    """Write lowercase a-z 2BPP tiles into 0x1B2800 + (0x25..0x3E) * 16."""
    from ns_archive import decompress_ns, _pack_ns_stream

    header = 0x60349  # dfont.fnt used by the opening crawl
    if decompress_ns(bytes(rom_bytes), header) != rom_bytes[0x1B2000:0x1B3000]:
        raise ValueError("Unexpected compressed dialogue font")
    base = 0x1B2800
    for idx, ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
        tile_idx = 0x25 + idx
        off = base + tile_idx * 16
        rom_bytes[off : off + 16] = encode_2bpp_tile(LOWERCASE_GLYPHS[ch])


    packed = _pack_ns_stream(bytes(rom_bytes[0x1B2000:0x1B3000]))
    capacity = int.from_bytes(rom_bytes[header+8:header+10], "little")
    if len(packed) > capacity:
        raise ValueError("Opening font exceeds dfont.fnt allocation")
    start = header + 0x20
    rom_bytes[start:start+capacity] = packed.ljust(capacity, b"\xff")
    if decompress_ns(bytes(rom_bytes), header) != rom_bytes[0x1B2000:0x1B3000]:
        raise ValueError("Opening font failed round trip")


if __name__ == "__main__":
    from extract_font import extract_font

    src = Path("cardsummoner/rom/Shin Megami Tensei Trading Card - Card Summoner (Japan).gbc")
    buf = bytearray(src.read_bytes())
    inject_english_font(buf)
    tmp_rom = Path("dumps/_font_test.gbc")
    tmp_rom.write_bytes(buf)
    extract_font(tmp_rom, Path("dumps/font_en_preview.png"), ordered=True)
    tmp_rom.unlink()
