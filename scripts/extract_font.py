#!/usr/bin/env python3
"""Extract Game Boy 2BPP font tiles (0x1B1800..0x1B27FF) to a PNG sprite sheet."""

import argparse
import struct
import zlib
from pathlib import Path

FONT_START = 0x1B1800
TILE_COUNT = 256
TILE_BYTES = 16

# 2BPP grayscale palette (0=white, 1=light gray, 2=dark gray, 3=black)
PALETTE = [
    (255, 255, 255),
    (170, 170, 170),
    (85, 85, 85),
    (0, 0, 0),
]


def decode_2bpp_tile(tile_data: bytes) -> list[list[int]]:
    """Decode 16 bytes of GB 2BPP data into an 8x8 matrix of color indices (0..3)."""
    rows: list[list[int]] = []
    for y in range(8):
        lo = tile_data[y * 2]
        hi = tile_data[y * 2 + 1]
        row = []
        for x in range(7, -1, -1):
            c = ((hi >> x) & 1) << 1 | ((lo >> x) & 1)
            row.append(c)
        rows.append(row)
    return rows


def write_png_rgb(path: Path, width: int, height: int, pixels: bytearray) -> None:
    """Write an RGB PNG file using only standard library zlib/struct."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)  # filter type 0 (None)
        raw_rows.extend(pixels[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw_rows), 9))
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def extract_font(
    rom_path: Path,
    out_path: Path,
    offset: int = FONT_START,
    scale: int = 3,
    ordered: bool = False,
) -> None:
    data = rom_path.read_bytes()
    cols = 16
    rows_of_tiles = (TILE_COUNT + cols - 1) // cols
    cell = 8 * scale
    width = cols * cell
    height = rows_of_tiles * cell
    pixels = bytearray(width * height * 3)

    if ordered:
        # Card Summoner stores 0x80..0xFF at 0x1B2000 and 0x00..0x7F at 0x1B2800
        font_bytes = data[0x1B2800:0x1B3000] + data[0x1B2000:0x1B2800]
    else:
        font_bytes = data[offset : offset + TILE_COUNT * TILE_BYTES]

    for idx in range(TILE_COUNT):
        tile_off = idx * TILE_BYTES
        tile = decode_2bpp_tile(font_bytes[tile_off : tile_off + TILE_BYTES])
        tx = (idx % cols) * cell
        ty = (idx // cols) * cell
        for y in range(8):
            for x in range(8):
                r, g, b = PALETTE[tile[y][x]]
                for sy in range(scale):
                    for sx in range(scale):
                        px = tx + x * scale + sx
                        py = ty + y * scale + sy
                        p_idx = (py * width + px) * 3
                        pixels[p_idx] = r
                        pixels[p_idx + 1] = g
                        pixels[p_idx + 2] = b

    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_png_rgb(out_path, width, height, pixels)
    print(f"Extracted {TILE_COUNT} 2BPP tiles from 0x{offset:06X} -> {out_path} ({width}x{height})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract 2BPP font tileset to PNG.")
    parser.add_argument("rom", type=Path, help="Path to .gbc ROM")
    parser.add_argument("--out", type=Path, default=Path("dumps/font_0x1B1800.png"), help="Output PNG path")
    parser.add_argument("--offset", type=lambda x: int(x, 0), default=FONT_START, help="ROM offset of 256-tile font")
    parser.add_argument("--scale", type=int, default=3, help="Integer pixel scale (default: 3)")
    parser.add_argument("--ordered", action="store_true", help="Reorder 0x00..0x7F (0x1B2800) before 0x80..0xFF (0x1B2000)")
    args = parser.parse_args()
    extract_font(args.rom, args.out, args.offset, args.scale, args.ordered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
