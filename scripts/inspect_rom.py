#!/usr/bin/env python3
"""Inspect a Game Boy / Game Boy Color (.gbc) ROM header, checksums, and bank layout."""

import argparse
import hashlib
import struct
import sys
import zlib
from pathlib import Path

CART_TYPES = {
    0x00: "ROM ONLY",
    0x01: "MBC1",
    0x02: "MBC1+RAM",
    0x03: "MBC1+RAM+BATTERY",
    0x05: "MBC2",
    0x06: "MBC2+BATTERY",
    0x0F: "MBC3+TIMER+BATTERY",
    0x10: "MBC3+TIMER+RAM+BATTERY",
    0x11: "MBC3",
    0x12: "MBC3+RAM",
    0x13: "MBC3+RAM+BATTERY",
    0x19: "MBC5",
    0x1A: "MBC5+RAM",
    0x1B: "MBC5+RAM+BATTERY",
    0x1C: "MBC5+RUMBLE",
    0x1D: "MBC5+RUMBLE+RAM",
    0x1E: "MBC5+RUMBLE+RAM+BATTERY",
}

RAM_SIZES = {
    0x00: "0 KB (None)",
    0x01: "2 KB (Unused/Legacy)",
    0x02: "8 KB (1 bank)",
    0x03: "32 KB (4 banks of 8 KB)",
    0x04: "128 KB (16 banks of 8 KB)",
    0x05: "64 KB (8 banks of 8 KB)",
}

BANK_SIZE = 0x4000  # 16 KB


def compute_header_checksum(data: bytes) -> int:
    chk = 0
    for b in data[0x0134:0x014D]:
        chk = (chk - b - 1) & 0xFF
    return chk


def compute_global_checksum(data: bytes) -> int:
    total = sum(data[:0x014E]) + sum(data[0x0150:])
    return total & 0xFFFF


def inspect_rom(rom_path: Path, min_free_bytes: int = 256) -> None:
    data = rom_path.read_bytes()
    size = len(data)
    if size < 0x0150:
        raise ValueError(f"File too small ({size} bytes) to be a valid GB/GBC ROM.")

    cgb_flag = data[0x0143]
    title_end = 0x013F if cgb_flag in (0x80, 0xC0) else 0x0144
    raw_title = data[0x0134:title_end]
    title = raw_title.split(b"\x00", 1)[0].decode("ascii", errors="replace")

    mfg_code = data[0x013F:0x0143].decode("ascii", errors="replace")
    sgb_flag = data[0x0146]
    cart_type = data[0x0147]
    rom_size_code = data[0x0148]
    ram_size_code = data[0x0149]
    dest_code = data[0x014A]
    version = data[0x014C]

    hdr_chk_stored = data[0x014D]
    hdr_chk_calc = compute_header_checksum(data)
    glb_chk_stored = struct.unpack(">H", data[0x014E:0x0150])[0]
    glb_chk_calc = compute_global_checksum(data)

    crc32 = zlib.crc32(data) & 0xFFFFFFFF
    sha256 = hashlib.sha256(data).hexdigest()

    num_banks = size // BANK_SIZE
    expected_kb = 32 * (1 << rom_size_code) if rom_size_code <= 8 else 0

    print(f"File          : {rom_path}")
    print(f"File Size     : {size:,} bytes ({size // 1024} KB, {num_banks} x 16KB banks)")
    print(f"CRC32         : {crc32:08X}")
    print(f"SHA-256       : {sha256}")
    print("-" * 60)
    print(f"Title         : {title!r}")
    print(f"Mfg Code      : {mfg_code!r}")
    print(f"CGB Flag      : 0x{cgb_flag:02X} ({'GBC Only' if cgb_flag == 0xC0 else 'GBC Enhanced' if cgb_flag == 0x80 else 'DMG/Other'})")
    print(f"SGB Flag      : 0x{sgb_flag:02X}")
    print(f"Cartridge     : 0x{cart_type:02X} ({CART_TYPES.get(cart_type, 'Unknown')})")
    print(f"ROM Size Code : 0x{rom_size_code:02X} (Header says {expected_kb} KB)")
    print(f"RAM Size Code : 0x{ram_size_code:02X} ({RAM_SIZES.get(ram_size_code, 'Unknown')})")
    print(f"Region        : 0x{dest_code:02X} ({'Japan' if dest_code == 0x00 else 'Overseas'})")
    print(f"Mask Version  : v1.{version}")
    print(f"Header Chksum : stored=0x{hdr_chk_stored:02X}, calc=0x{hdr_chk_calc:02X} ({'OK' if hdr_chk_stored == hdr_chk_calc else 'MISMATCH'})")
    print(f"Global Chksum : stored=0x{glb_chk_stored:04X}, calc=0x{glb_chk_calc:04X} ({'OK' if glb_chk_stored == glb_chk_calc else 'MISMATCH'})")
    print("-" * 60)
    print(f"Banks with trailing padding >= {min_free_bytes} bytes (0xFF or 0x00):")

    free_banks = 0
    for bank in range(num_banks):
        start = bank * BANK_SIZE
        chunk = data[start : start + BANK_SIZE]
        for pad_byte in (0xFF, 0x00):
            tail = 0
            for b in reversed(chunk):
                if b == pad_byte:
                    tail += 1
                else:
                    break
            if tail >= min_free_bytes:
                free_start = start + BANK_SIZE - tail
                print(
                    f"  Bank 0x{bank:02X} (0x{start:06X}-0x{start + BANK_SIZE - 1:06X}): "
                    f"{tail:5d} bytes of 0x{pad_byte:02X} starting at 0x{free_start:06X}"
                )
                free_banks += 1
                break
    if free_banks == 0:
        print("  (None found at this threshold)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect a GB/GBC ROM header and bank padding.")
    parser.add_argument("rom", type=Path, help="Path to the .gbc ROM file")
    parser.add_argument("--min-free", type=int, default=256, help="Minimum trailing padding bytes to report per bank (default: 256)")
    args = parser.parse_args()

    if not args.rom.is_file():
        print(f"Error: ROM file not found: {args.rom}", file=sys.stderr)
        return 1

    inspect_rom(args.rom, args.min_free)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
