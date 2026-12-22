#!/usr/bin/env python3
"""Write an Intel HEX that programs bootloader, table, otadata, and app.

Gaps, including NVS at 0x9000, are omitted so a keep-save USB flash does not
erase pet data. The contiguous *-factory.bin still pads those gaps with 0xFF.
"""
from __future__ import annotations

import argparse
from pathlib import Path


def ihex_record(addr: int, rectype: int, data: bytes) -> str:
    n = len(data)
    body = bytes([n, (addr >> 8) & 0xFF, addr & 0xFF, rectype]) + data
    csum = ((-sum(body)) & 0xFF)
    return ":" + body.hex().upper() + f"{csum:02X}"


def emit_region(lines: list[str], base: int, blob: bytes) -> None:
    off = 0
    upper = None
    while off < len(blob):
        addr = base + off
        hi = (addr >> 16) & 0xFFFF
        if hi != upper:
            lines.append(ihex_record(0, 4, bytes([(hi >> 8) & 0xFF, hi & 0xFF])))
            upper = hi
        chunk = blob[off:off + 16]
        lines.append(ihex_record(addr & 0xFFFF, 0, chunk))
        off += len(chunk)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("-o", "--output", required=True)
    p.add_argument("pairs", nargs="+", help="offset file, e.g. 0x0 bootloader.bin")
    args = p.parse_args()
    if len(args.pairs) % 2:
        raise SystemExit("need offset file pairs")
    lines: list[str] = []
    for i in range(0, len(args.pairs), 2):
        base = int(args.pairs[i], 0)
        blob = Path(args.pairs[i + 1]).read_bytes()
        emit_region(lines, base, blob)
    lines.append(":00000001FF")
    Path(args.output).write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
