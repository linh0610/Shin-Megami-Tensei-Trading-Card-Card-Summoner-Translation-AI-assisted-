#!/usr/bin/env python3
"""Render Bank 0x78 (0x1E1000) 9x9 1BPP font glyphs (18 bytes each) to a PNG sheet."""

from pathlib import Path
from extract_font import write_png_rgb

KANJI_BASE = 0x1E1000


def render_9x9_sheet(rom_path: Path, out_path: Path, count: int = 384, scale: int = 2) -> None:
    data = rom_path.read_bytes()
    cols = 16
    rows_of_tiles = (count + cols - 1) // cols
    cell = 10 * scale  # 9px + 1px gap
    width = cols * cell
    height = rows_of_tiles * cell
    pixels = bytearray([240] * (width * height * 3))  # light gray background

    for idx in range(count):
        off = KANJI_BASE + idx * 18
        tx = (idx % cols) * cell
        ty = (idx // cols) * cell
        for y in range(9):
            w = (data[off + y * 2] << 8) | data[off + y * 2 + 1]
            for x in range(9):
                on = (w >> (15 - x)) & 1
                val = 0 if on else 255
                for sy in range(scale):
                    for sx in range(scale):
                        px = tx + x * scale + sx
                        py = ty + y * scale + sy
                        p = (py * width + px) * 3
                        pixels[p] = val
                        pixels[p + 1] = val
                        pixels[p + 2] = val

    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_png_rgb(out_path, width, height, pixels)
    print(f"Rendered {count} 9x9 glyphs from 0x{KANJI_BASE:06X} -> {out_path}")


if __name__ == "__main__":
    render_9x9_sheet(
        Path("cardsummoner/rom/Shin Megami Tensei Trading Card - Card Summoner (Japan).gbc"),
        Path("dumps/font_kanji_9x9.png"),
    )
