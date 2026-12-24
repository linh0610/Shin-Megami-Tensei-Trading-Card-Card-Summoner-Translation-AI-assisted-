#!/usr/bin/env python3
"""Decompress and recompress Card Summoner 'ns\\xff\\xff' LZSS archives, and extract UI fonts/screens."""

import argparse
from pathlib import Path
from extract_font import PALETTE, decode_2bpp_tile, write_png_rgb


def decompress_ns(src: bytes, hdr_off: int) -> bytes:
    """Decompress an 'ns\\xff\\xff' archive starting at its 32-byte header offset."""
    if src[hdr_off : hdr_off + 4] != b"ns\xff\xff":
        raise ValueError(f"Expected ns\\xff\\xff header at 0x{hdr_off:06X}")
    uncomp_size = src[hdr_off + 0x0C] | (src[hdr_off + 0x0D] << 8)
    pos = hdr_off + 0x20
    flags = src[pos]
    pos += 1
    bits_left = 8

    def next_bit() -> int:
        nonlocal flags, bits_left, pos
        if bits_left == 0:
            flags = src[pos]
            pos += 1
            bits_left = 8
        b = (flags >> 7) & 1
        flags = (flags << 1) & 0xFF
        bits_left -= 1
        return b

    out = bytearray()
    while len(out) < uncomp_size:
        if next_bit() == 1:
            out.append(src[pos])
            pos += 1
        else:
            if next_bit() == 0:
                length = ((next_bit() << 1) | next_bit()) + 2
                dist = src[pos] + 1
                pos += 1
            else:
                c = src[pos]
                b = src[pos + 1]
                pos += 2
                length = (c & 0x0F) + 3
                dist = ((b << 4) | (c >> 4)) + 1
            for _ in range(length):
                if len(out) >= uncomp_size:
                    break
                out.append(out[-dist])
    return bytes(out)


def compress_ns_payload(raw: bytes) -> bytes:
    """Compress raw bytes into the 'ns\\xff\\xff' LZSS payload format (after the 32-byte header)."""
    n = len(raw)
    bits: list[int] = []
    tokens: list[bytes] = []
    i = 0

    while i < n:
        # Look back up to 4096 bytes for longest match >= 3
        best_len = 0
        best_dist = 0
        win_start = max(0, i - 4096)
        max_len = min(18, n - i)
        if max_len >= 3:
            target = raw[i : i + 3]
            pos = raw.rfind(target, win_start, i)
            while pos != -1:
                mlen = 3
                while mlen < max_len and raw[pos + mlen] == raw[i + mlen]:
                    mlen += 1
                if mlen > best_len:
                    best_len = mlen
                    best_dist = i - pos
                    if best_len == 18:
                        break
                pos = raw.rfind(target, win_start, pos)

        if best_len >= 3:
            if best_len <= 5 and best_dist <= 256:
                bits.extend([0, 0, (best_len - 2) >> 1, (best_len - 2) & 1])
                tokens.append(bytes([best_dist - 1]))
            else:
                d = best_dist - 1
                c = ((d & 0x0F) << 4) | (best_len - 3)
                b = d >> 4
                bits.extend([0, 1])
                tokens.append(bytes([c, b]))
            i += best_len
        else:
            bits.append(1)
            tokens.append(bytes([raw[i]]))
            i += 1

    # Pack bitstream + interleaved tokens exactly as 0x135F reads them:
    # Actually 0x135F reads a flag byte ONLY when bits_left == 0!
    # Wait: flag bytes are read inline right BEFORE the bit that needs them!
    out = bytearray()
    bit_idx = 0
    tok_idx = 0
    # Re-emit cleanly by tracking exact token boundaries
    return _pack_ns_stream(raw)


def _best_match(raw: bytes, i: int) -> tuple[int, int, int]:
    """Return (length, dist, bit_cost) for the best LZSS match at position i, or (0, 0, 9)."""
    n = len(raw)
    max_len = min(18, n - i)
    best_len = 0
    best_dist = 0
    best_cost = 9
    best_gain = 0  # bits saved over literals

    # 1. Near match (dist <= 256, len 2..5): 12 bits total
    if max_len >= 2:
        near_start = max(0, i - 255)  # INC C wraps distance 256 to zero
        for mlen in range(min(5, max_len), 1, -1):
            pos = raw.rfind(raw[i : i + mlen], near_start, i)
            if pos != -1:
                gain = mlen * 9 - 12
                if gain > best_gain:
                    best_gain = gain
                    best_len = mlen
                    best_dist = i - pos
                    best_cost = 12
                break

    # 2. Far match (dist <= 4096, len 3..18): 18 bits total
    if max_len >= 3:
        win_start = max(0, i - 4096)
        target = raw[i : i + 3]
        pos = raw.rfind(target, win_start, i)
        far_len = 0
        far_dist = 0
        while pos != -1:
            mlen = 3
            while mlen < max_len and raw[pos + mlen] == raw[i + mlen]:
                mlen += 1
            if mlen > far_len:
                far_len = mlen
                far_dist = i - pos
                if far_len == 18:
                    break
            pos = raw.rfind(target, win_start, pos)
        if far_len >= 3:
            gain = far_len * 9 - 18
            if gain > best_gain:
                best_gain = gain
                best_len = far_len
                best_dist = far_dist
                best_cost = 18

    return best_len, best_dist, best_cost


def _pack_ns_stream(raw: bytes, target_size: int | None = None) -> bytes:
    """Emit optimal (backward-DP) interleaved flag bytes and LZSS tokens matching 0x135F."""
    n = len(raw)
    INF = 1 << 30
    dp = [INF] * (n + 1)
    choice: list[tuple[int, int, int]] = [(1, 0, 0)] * n  # (length, dist, kind: 0=lit,1=near,2=far)
    dp[n] = 0

    for i in range(n - 1, -1, -1):
        best = dp[i + 1] + 9
        best_c = (1, 0, 0)
        max_len = min(18, n - i)

        # Near match (dist <= 256, len 2..5): 12 bits
        if max_len >= 2:
            near_start = max(0, i - 255)  # INC C wraps distance 256 to zero
            for mlen in range(2, min(5, max_len) + 1):
                pos = raw.rfind(raw[i : i + mlen], near_start, i)
                if pos == -1:
                    break
                cost = dp[i + mlen] + 12
                if cost < best:
                    best = cost
                    best_c = (mlen, i - pos, 1)

        # Far match (dist <= 4096, len 3..18): 18 bits
        if max_len >= 3:
            win_start = max(0, i - 4096)
            pos = raw.rfind(raw[i : i + 3], win_start, i)
            best_far_by_len: dict[int, int] = {}
            while pos != -1:
                mlen = 3
                while mlen < max_len and raw[pos + mlen] == raw[i + mlen]:
                    mlen += 1
                for L in range(3, mlen + 1):
                    if L not in best_far_by_len:
                        best_far_by_len[L] = i - pos
                if mlen == 18:
                    break
                pos = raw.rfind(raw[i : i + 3], win_start, pos)
            for mlen, dist in best_far_by_len.items():
                cost = dp[i + mlen] + 18
                if cost < best:
                    best = cost
                    best_c = (mlen, dist, 2)

        dp[i] = best
        choice[i] = best_c

    if target_size is not None:
        # The decoder at 0x135F counts compressed bytes, including flag bytes.
        # Keep archive offsets fixed by expanding selected matches to literals.
        # A near match costs 12 bits and a far match costs 18, versus 9 per byte.
        budget = target_size * 8 - dp[0]
        if budget < 0:
            raise ValueError(f"Compressed data exceeds {target_size} bytes")
        reachable = 1
        mask = (1 << (budget + 1)) - 1
        steps = []
        pos = 0
        while pos < n and reachable.bit_length() - 1 < budget - 7:
            length, _, kind = choice[pos]
            if kind:
                extra = length * 9 - (12 if kind == 1 else 18)
                steps.append((pos, extra, reachable))
                reachable |= (reachable << extra) & mask
            pos += length
        remaining = reachable.bit_length() - 1
        if remaining < budget - 7:
            raise ValueError(f"Cannot fill {target_size} bytes with complete tokens")
        for pos, extra, previous in reversed(steps):
            if not (previous >> remaining) & 1:
                length = choice[pos][0]
                choice[pos:pos+length] = [(1, 0, 0)] * length
                remaining -= extra


    events: list[tuple[list[int], bytes]] = []
    i = 0
    while i < n:
        mlen, dist, kind = choice[i]
        if kind == 0:
            events.append(([1], bytes([raw[i]])))
        elif kind == 1:
            events.append(([0, 0, (mlen - 2) >> 1, (mlen - 2) & 1], bytes([dist - 1])))
        else:
            d = dist - 1
            c = ((d & 0x0F) << 4) | (mlen - 3)
            b = d >> 4
            events.append(([0, 1], bytes([c, b])))
        i += mlen

    out = bytearray()
    flag_pos = None
    flag_val = 0
    bits_used = 8  # forces new flag byte on first bit

    def push_bit(bit: int) -> None:
        nonlocal flag_pos, flag_val, bits_used
        if bits_used == 8:
            if flag_pos is not None:
                out[flag_pos] = flag_val
            flag_pos = len(out)
            out.append(0)
            flag_val = 0
            bits_used = 0
        flag_val = (flag_val << 1) | bit
        bits_used += 1

    for ev_bits, tok in events:
        for b in ev_bits:
            push_bit(b)
        out.extend(tok)

    if flag_pos is not None:
        flag_val <<= 8 - bits_used
        out[flag_pos] = flag_val
    return bytes(out)


def render_2bpp_bytes_to_png(tile_bytes: bytes, out_path: Path, scale: int = 2) -> None:
    count = len(tile_bytes) // 16
    cols = 16
    rows_of_tiles = max(1, (count + cols - 1) // cols)
    cell = 8 * scale
    width = cols * cell
    height = rows_of_tiles * cell
    pixels = bytearray([255] * (width * height * 3))
    for idx in range(count):
        tile = decode_2bpp_tile(tile_bytes[idx * 16 : (idx + 1) * 16])
        tx = (idx % cols) * cell
        ty = (idx // cols) * cell
        for y in range(8):
            for x in range(8):
                r, g, b = PALETTE[tile[y][x]]
                for sy in range(scale):
                    for sx in range(scale):
                        px = tx + x * scale + sx
                        py = ty + y * scale + sy
                        p = (py * width + px) * 3
                        pixels[p : p + 3] = bytes([r, g, b])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_png_rgb(out_path, width, height, pixels)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect and extract UI .fnt/.scr archives.")
    parser.add_argument("rom", type=Path)
    parser.add_argument("--out-dir", type=Path, default=Path("dumps/ui"))
    args = parser.parse_args()

    data = args.rom.read_bytes()
    targets = [
        ("phase.fnt", 0x064904),
        ("turn.fnt", 0x064DD2),
        ("name.fnt", 0x067B90),
        ("shop.fnt", 0x068F8E),
        ("battle2a.fnt", 0x062595),
        ("battle3a.fnt", 0x063373),
        ("armcomp.fnt", 0x066552),
        ("deckbank.fnt", 0x0650D7),
        ("logo.fnt", 0x060B5A),
    ]
    for name, off in targets:
        raw = decompress_ns(data, off)
        # Verify roundtrip compression
        recomp = _pack_ns_stream(raw)
        fake_hdr = bytearray(data[off : off + 0x20]) + recomp
        roundtrip = decompress_ns(bytes(fake_hdr), 0)
        assert roundtrip == raw, f"Roundtrip mismatch for {name}!"
        orig_csize = data[off + 8] | (data[off + 9] << 8)
        render_2bpp_bytes_to_png(raw, args.out_dir / f"{name}.png")
        print(f"{name:14s}: uncomp={len(raw):4d} orig_comp={orig_csize:4d} recomp={len(recomp):4d} (OK)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
