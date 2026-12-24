#!/usr/bin/env python3
"""Patch pre-rendered Japanese UI button .fnt 'ns\\xff\\xff' archives with crisp English pixel art."""

from ns_archive import _pack_ns_stream, decompress_ns
from extract_font import decode_2bpp_tile

# Compact 5x7 uppercase bitmap font
FONT_5X7: dict[str, list[str]] = {
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "J": ["..###", "....#", "....#", "....#", "#...#", "#...#", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "!": ["#", "#", "#", "#", "#", ".", "#"],
    ".": ["..", "..", "..", "..", "..", "##", "##"],
    " ": ["..", "..", "..", "..", "..", "..", ".."],
}


def encode_2bpp_tile_indices(grid: list[list[int]]) -> bytes:
    out = bytearray()
    for row in grid:
        lo = 0
        hi = 0
        for x, val in enumerate(row):
            bit = 1 << (7 - x)
            if val & 1:
                lo |= bit
            if val & 2:
                hi |= bit
        out.append(lo)
        out.append(hi)
    return bytes(out)


def bytes_to_canvas(tile_bytes: bytes, cols: int = 16) -> list[list[int]]:
    count = len(tile_bytes) // 16
    rows_t = (count + cols - 1) // cols
    canvas = [[0] * (cols * 8) for _ in range(rows_t * 8)]
    for idx in range(count):
        tile = decode_2bpp_tile(tile_bytes[idx * 16 : (idx + 1) * 16])
        tx = (idx % cols) * 8
        ty = (idx // cols) * 8
        for y in range(8):
            for x in range(8):
                canvas[ty + y][tx + x] = tile[y][x]
    return canvas


def canvas_to_bytes(canvas: list[list[int]], tile_count: int, cols: int = 16) -> bytes:
    out = bytearray()
    for idx in range(tile_count):
        tx = (idx % cols) * 8
        ty = (idx // cols) * 8
        grid = [canvas[ty + y][tx : tx + 8] for y in range(8)]
        out.extend(encode_2bpp_tile_indices(grid))
    return bytes(out)


def clear_rect(canvas: list[list[int]], x0: int, y0: int, w: int, h: int, bg: int) -> None:
    for y in range(y0, min(y0 + h, len(canvas))):
        for x in range(x0, min(x0 + w, len(canvas[0]))):
            canvas[y][x] = bg


def text_width(text: str, spacing: int = 1, scale_x: int = 1) -> int:
    if not text:
        return 0
    return sum((len(FONT_5X7[ch][0]) * scale_x + spacing) for ch in text) - spacing


def draw_text(
    canvas: list[list[int]],
    text: str,
    x: int,
    y: int,
    fg: int = 3,
    outline: int | None = None,
    spacing: int = 1,
    scale_x: int = 1,
    scale_y: int = 1,
) -> None:
    h = len(canvas)
    w = len(canvas[0])
    # Collect foreground pixels
    pts: list[tuple[int, int]] = []
    cx = x
    for ch in text:
        glyph = FONT_5X7[ch]
        gw = len(glyph[0])
        for gy, row in enumerate(glyph):
            for gx, pix in enumerate(row):
                if pix == "#":
                    for sy in range(scale_y):
                        for sx in range(scale_x):
                            px = cx + gx * scale_x + sx
                            py = y + gy * scale_y + sy
                            if 0 <= px < w and 0 <= py < h:
                                pts.append((px, py))
        cx += gw * scale_x + spacing
    if outline is not None:
        pt_set = set(pts)
        for px, py in pts:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = px + dx, py + dy
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in pt_set:
                        canvas[ny][nx] = outline
    for px, py in pts:
        canvas[py][px] = fg


def _commit_ns(rom_bytes: bytearray, hdr_off: int, name: str, raw: bytes) -> None:
    capacity = int.from_bytes(rom_bytes[hdr_off+8:hdr_off+10], "little")
    recomp = _pack_ns_stream(bytes(raw), capacity)
    if len(recomp) != capacity:
        raise ValueError(f"{name} compressed length mismatch")
    start = hdr_off + 0x20
    rom_bytes[start:start+capacity] = recomp
    if decompress_ns(bytes(rom_bytes), hdr_off) != raw:
        raise ValueError(f"{name} failed decompression check")



def patch_ui_fnts(rom_bytes: bytearray) -> int:
    """Translate phase.fnt and turn.fnt battle banners into English in-place."""
    count = 0

    # 1. phase.fnt @ 0x064904 (256 tiles, top 3 rows = 6 phase labels, bg=3 dark/black, fg=0 white, outline=1)
    hdr = 0x064904
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    labels = [
        (0, 0, "PREP"),
        (64, 0, "DRAW"),
        (0, 8, "MAIN"),
        (64, 8, "DISCRD"),
        (0, 16, "END"),
        (64, 16, "BLOCK"),
    ]
    for lx, ly, txt in labels:
        clear_rect(canvas, lx, ly, 64, 8, bg=3)
        tw = text_width(txt, spacing=1)
        tx = lx + max(0, (64 - tw) // 2)
        draw_text(canvas, txt, tx, ly, fg=0, outline=1, spacing=1)
    _commit_ns(rom_bytes, hdr, "phase.fnt", canvas_to_bytes(canvas, len(raw) // 16))
    count += 1

    # 2. turn.fnt @ 0x064DD2 (96 tiles, bg=0 transparent/white)
    # Row 2 (y=16..23): x=0..47 = センコウ -> 1ST, x=48..95 = ターン -> TURN
    # Row 3 (y=24..31): x=0..47 = コウコウ -> 2ND
    # Row 4-5 (y=32..47): x=0..63 = スタート! -> START!
    hdr = 0x064DD2
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    clear_rect(canvas, 0, 16, 96, 8, bg=0)
    draw_text(canvas, "1ST", 12, 16, fg=1, outline=None, spacing=2)
    draw_text(canvas, "TURN", 54, 16, fg=1, outline=None, spacing=2)
    clear_rect(canvas, 0, 24, 48, 8, bg=0)
    draw_text(canvas, "2ND", 12, 24, fg=1, outline=None, spacing=2)
    clear_rect(canvas, 0, 32, 64, 16, bg=0)
    draw_text(canvas, "START!", 10, 34, fg=3, outline=None, spacing=2, scale_x=1, scale_y=2)
    draw_text(canvas, "START!", 9, 33, fg=1, outline=None, spacing=2, scale_x=1, scale_y=2)
    _commit_ns(rom_bytes, hdr, "turn.fnt", canvas_to_bytes(canvas, len(raw) // 16))
    count += 1

    # 3. logo.fnt @ 0x060B5A (title menu: CONT. / NEW / YES / NO)
    hdr = 0x060B5A
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    clear_rect(canvas, 40, 176, 44, 8, bg=0)
    draw_text(canvas, "CONT.", 44, 176, fg=3, outline=None, spacing=1)
    clear_rect(canvas, 88, 176, 32, 8, bg=0)
    draw_text(canvas, "NEW", 95, 176, fg=3, outline=None, spacing=1)
    clear_rect(canvas, 40, 64, 24, 8, bg=0)
    draw_text(canvas, "YES", 43, 64, fg=2, outline=None, spacing=1)
    clear_rect(canvas, 16, 72, 32, 8, bg=0)
    draw_text(canvas, "NO", 26, 72, fg=2, outline=None, spacing=1)
    # The original link and overwrite prompts share kana tiles. Give LINK
    # four unused tiles, then reuse only the tiles belonging to the prompt.
    screen = 0x6198D
    layout = bytearray(decompress_ns(bytes(rom_bytes), screen))
    layout[872:876] = bytes(range(0x7C, 0x80))
    clear_rect(canvas, 96, 184, 32, 8, bg=0)
    draw_text(canvas, "LINK", 100, 184, fg=3, outline=None, spacing=1)
    tiles = iter([*range(0x8E, 0x90), *range(0x96, 0xA5)])
    for row, col, size, label in ((19, 6, 5, "ERASE"), (20, 6, 7, "OLD SAVE"), (22, 1, 4, "SURE?")):
        line = [[0] * (8 * size) for _ in range(8)]
        draw_text(line, label, 0, 0, fg=2, outline=None, spacing=1)
        start = row * 32 + col
        layout[start:start+10] = bytes(10)
        for index in range(size):
            tile = next(tiles)
            layout[start+index] = tile
            x, y = tile % 16 * 8, tile // 16 * 8
            for dy in range(8):
                canvas[y+dy][x:x+8] = line[dy][index*8:index*8+8]

    _commit_ns(rom_bytes, screen, "logo.scr", bytes(layout))
    _commit_ns(rom_bytes, hdr, "logo.fnt", canvas_to_bytes(canvas, len(raw) // 16))
    count += 1

    # 4. name.fnt @ 0x067B90 (PLAYER NAME / DECK NAME / WIN! / LOSE)
    hdr = 0x067B90
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    clear_rect(canvas, 0, 136, 104, 8, bg=3)
    # Normal and highlighted page tabs share the same tile sheet.
    for origin, color in ((0, 2), (48, 1)):
        for index, label in enumerate(("AZ", "LC", "12")):
            x = origin + index * 16
            clear_rect(canvas, x, 152, 16, 8, bg=0)
            draw_text(canvas, label, x+2, 152, fg=color, outline=None, spacing=1)
    draw_text(canvas, "PLAYER NAME", 18, 136, fg=0, outline=2, spacing=1)
    clear_rect(canvas, 0, 144, 104, 8, bg=3)
    draw_text(canvas, "DECK NAME", 24, 144, fg=0, outline=2, spacing=1)
    clear_rect(canvas, 56, 168, 32, 16, bg=3)
    draw_text(canvas, "WIN!", 59, 169, fg=1, outline=None, spacing=1, scale_x=1, scale_y=2)
    clear_rect(canvas, 88, 168, 32, 16, bg=3)
    draw_text(canvas, "LOSE", 92, 169, fg=2, outline=None, spacing=1, scale_x=1, scale_y=2)
    clear_rect(canvas, 16, 168, 40, 8, bg=3)
    draw_text(canvas, "QUOTE", 21, 168, fg=0, outline=None, spacing=1)
    clear_rect(canvas, 16, 176, 16, 8, bg=0)
    draw_text(canvas, "DK", 18, 176, fg=3, outline=None, spacing=1)
    _commit_ns(rom_bytes, hdr, "name.fnt", canvas_to_bytes(canvas, len(raw) // 16))
    count += 1

    # 5. battle2a.fnt @ 0x062595 & battle3a.fnt @ 0x063373 (WAIT... / PHASE / ATTACK / BLOCK)
    for bname, hdr in (("battle2a.fnt", 0x062595), ("battle3a.fnt", 0x063373), ("bicon0.fnt", 0x6E88F)):
        raw = decompress_ns(bytes(rom_bytes), hdr)
        canvas = bytes_to_canvas(raw, cols=16)
        if bname != "bicon0.fnt":
            clear_rect(canvas, 2, 29, 36, 8, bg=2)
            draw_text(canvas, "WAIT...", 3, 29, fg=3, outline=None, spacing=1)
        clear_rect(canvas, 0, 160, 32, 8, bg=3)
        draw_text(canvas, "PHASE", 1, 160, fg=0, outline=None, spacing=1)
        clear_rect(canvas, 40, 160, 40, 8, bg=3)
        draw_text(canvas, "ATK" if hdr == 0x6E88F else "ATTACK", 48 if hdr == 0x6E88F else 42, 160, fg=0, outline=None, spacing=1)
        clear_rect(canvas, 80, 160, 40, 8, bg=3)
        draw_text(canvas, "BLK" if hdr == 0x6E88F else "BLOCK", 90 if hdr == 0x6E88F else 84, 160, fg=0, outline=None, spacing=1)
        _commit_ns(rom_bytes, hdr, bname, canvas_to_bytes(canvas, len(raw) // 16))
        count += 1

    # 6. deckbank.fnt @ 0x0650D7 (EDIT / MYDECK / COPY / ADJUST / NAME / ATTR / OK / YES / NO)
    hdr = 0x0650D7
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    for lx, ly, w, txt in (
        (0, 0, 48, "EDIT"),
        (48, 0, 48, "MYDECK"),
        (96, 0, 32, "COPY"),
        (0, 8, 48, "ADJUST"),
        (48, 8, 40, "NAME"),
        (88, 8, 40, "ATTR"),
        (0, 24, 48, "OK"),
        (48, 24, 32, "YES"),
        (80, 24, 32, "NO"),
    ):
        clear_rect(canvas, lx, ly, w, 8, bg=0)
        tw = text_width(txt, spacing=1)
        draw_text(canvas, txt, lx + max(0, (w - tw) // 2), ly, fg=3, outline=None, spacing=1)
    _commit_ns(rom_bytes, hdr, "deckbank.fnt", canvas_to_bytes(canvas, len(raw) // 16))
    count += 1

    # 7. shop.fnt @ 0x068F8E (SHOP / SINGLE / ATTR PACK / BOOSTER / EXIT; preserve price digits on row 8!)
    hdr = 0x068F8E
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    clear_rect(canvas, 0, 8, 56, 8, bg=2)
    draw_text(canvas, "SHOP", 15, 8, fg=3, outline=None, spacing=1)
    clear_rect(canvas, 0, 80, 64, 8, bg=0)
    draw_text(canvas, "SINGLE", 14, 80, fg=3, outline=None, spacing=1)
    clear_rect(canvas, 0, 88, 88, 8, bg=0)
    draw_text(canvas, "ATTR PACK", 16, 88, fg=3, outline=None, spacing=1)
    clear_rect(canvas, 0, 120, 64, 8, bg=0)
    draw_text(canvas, "BOOSTER", 11, 120, fg=3, outline=None, spacing=1)
    clear_rect(canvas, 68, 120, 44, 8, bg=0)
    draw_text(canvas, "EXIT", 78, 120, fg=3, outline=None, spacing=1)
    _commit_ns(rom_bytes, hdr, "shop.fnt", canvas_to_bytes(canvas, len(raw) // 16))
    count += 1

    # Versus screen deck labels, one per player.
    hdr = 0x642D0
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    for y in (152, 160):
        clear_rect(canvas, 112, y, 16, 8, bg=0)
        draw_text(canvas, "DK", 114, y, fg=2, outline=None, spacing=1)
    _commit_ns(rom_bytes, hdr, "vsv3.fnt", canvas_to_bytes(canvas, len(raw)//16))
    count += 1

    # Classroom lesson. These words are separate pieces of chalk art.
    hdr = 0x6BCA0
    raw = decompress_ns(bytes(rom_bytes), hdr)
    canvas = bytes_to_canvas(raw, cols=16)
    for x, y, width, label in ((32,128,32,"ALLY"), (64,128,32,"DEMON"),
                               (96,128,16,"AL"), (112,136,16,"LY")):
        clear_rect(canvas, x, y, width, 16, bg=2)
        draw_text(canvas, label, x + (width-text_width(label, spacing=1))//2,
                  y+4, fg=0, outline=None, spacing=1)
    # The second half of the combined word uses the lower tile row first.
    for row in range(136, 144):
        canvas[row][112:], canvas[row+8][112:] = canvas[row+8][112:], canvas[row][112:]
    # The lower equations reuse the MAG suffix of the first line.
    for x, y, width, label in ((0, 144, 56, "SUMMONER"), (56, 144, 56, "MAG"),
                               (0, 160, 32, "DEMON"), (32, 160, 40, "TOTAL")):
        clear_rect(canvas, x, y, width, 16, bg=2)
        draw_text(canvas, label, x+2, y+4, fg=0, outline=None, spacing=1)
    _commit_ns(rom_bytes, hdr, "kokuban.fnt", canvas_to_bytes(canvas, len(raw)//16))
    count += 1

    return count + patch_name_keyboards(rom_bytes)


def patch_name_keyboards(rom_bytes):
    """Keep the keyboard tile IDs in sync with the characters inserted by A."""
    upper = bytes(range(11, 37)) + bytes([203, 204, 207, 208])
    lower = bytes(range(37, 63)) + upper[-4:]
    symbols = bytes(range(1, 11)) + bytes([203, 204, 207, 208, 232, 209, 210, 213, 214, 218, 216, 217, 219, 220, 223, 228, 229, 230, 231, 234])
    columns = [upper, lower, symbols]
    for page, hdr in enumerate((0x68358, 0x68559, 0x68762)):
        data = bytearray(decompress_ns(bytes(rom_bytes), hdr))
        for row in range(6):
            for col in range(3):
                start = (4 + 2 * row) * 32 + 1 + 6 * col
                keys = columns[(col + page) % 3]
                data[start:start+5] = keys[row*5:row*5+5]
        _commit_ns(rom_bytes, hdr, "name keyboard", bytes(data))
        if decompress_ns(bytes(rom_bytes), hdr) != data:
            raise ValueError("Keyboard failed round trip")
    return 3
