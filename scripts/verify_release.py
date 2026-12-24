"""Check a release IPS against the clean input and the ROM used for playtesting."""
import argparse
import zlib
from pathlib import Path

from inspect_rom import compute_global_checksum, compute_header_checksum


def apply_ips(source: bytes, patch: bytes) -> bytes:
    if not patch.startswith(b"PATCH"):
        raise ValueError("Invalid IPS header")
    result = bytearray(source)
    pos = 5
    while patch[pos:pos + 3] != b"EOF":
        if pos + 5 > len(patch):
            raise ValueError("Truncated IPS record")
        address = int.from_bytes(patch[pos:pos + 3], "big")
        size = int.from_bytes(patch[pos + 3:pos + 5], "big")
        pos += 5
        if size:
            data = patch[pos:pos + size]
            pos += size
        else:
            size = int.from_bytes(patch[pos:pos + 2], "big")
            data = patch[pos + 2:pos + 3] * size
            pos += 3
        if not size or len(data) != size or address + size > len(result):
            raise ValueError(f"Invalid IPS record at {address:#x}")
        result[address:address + size] = data
    if pos + 3 != len(patch):
        raise ValueError("Unexpected trailing IPS bytes")
    return bytes(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    source = args.rom.read_bytes()
    if zlib.crc32(source) != 0x85264877:
        parser.error("Expected a clean Japanese ROM")
    base = Path("build/card_summoner_en_proto")
    result = apply_ips(source, base.with_suffix(".ips").read_bytes())
    if result != base.with_suffix(".gbc").read_bytes():
        raise ValueError("IPS output differs from the playtest ROM")
    if compute_header_checksum(result) != result[0x14D]:
        raise ValueError("Invalid header checksum")
    if compute_global_checksum(result) != int.from_bytes(result[0x14E:0x150], "big"):
        raise ValueError("Invalid global checksum")
    print(f"IPS round trip and both GBC checksums passed. CRC32 {zlib.crc32(result):08X}")


if __name__ == "__main__":
    main()
