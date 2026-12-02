#!/usr/bin/env python3
"""Range-fetch only the Muroran CityGML building files from the official ZIP."""

from __future__ import annotations

import argparse
import struct
import urllib.request
import zlib
from pathlib import Path


URL = (
    "https://assets.cms.plateau.reearth.io/assets/ab/da35f0-8c55-43d1-ad9e-"
    "1689bbc084a8/01205_muroran-shi_city_2022_citygml_4_op.zip"
)
ARCHIVE_SIZE = 238_403_688
DEFAULT_OUTPUT = Path("data/raw/plateau-01205-muroran-2022-v4/udx/bldg")


def fetch(start: int, end: int) -> bytes:
    request = urllib.request.Request(
        URL,
        headers={"Range": f"bytes={start}-{end}", "User-Agent": "MuroranTiles"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        if response.status != 206:
            raise RuntimeError(f"Expected HTTP 206, got {response.status}")
        if not response.headers.get("Content-Range", "").endswith(f"/{ARCHIVE_SIZE}"):
            raise RuntimeError("Official archive size changed; inspect before continuing")
        return response.read()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    tail = fetch(ARCHIVE_SIZE - 65_536, ARCHIVE_SIZE - 1)
    eocd = tail.rfind(b"PK\x05\x06")
    if eocd < 0:
        raise RuntimeError("ZIP end-of-central-directory record not found")
    _, _, _, _, entry_count, directory_size, directory_offset, _ = struct.unpack_from(
        "<4s4H2LH", tail, eocd
    )
    directory = fetch(directory_offset, directory_offset + directory_size - 1)
    entries = []
    offset = 0
    while offset < len(directory):
        fields = struct.unpack_from("<4s6H3L5H2L", directory, offset)
        if fields[0] != b"PK\x01\x02":
            raise RuntimeError(f"Invalid central directory entry at {offset}")
        method, crc, packed_size, size = fields[4], fields[7], fields[8], fields[9]
        name_size, extra_size, comment_size, local_offset = fields[10], fields[11], fields[12], fields[16]
        name = directory[offset + 46 : offset + 46 + name_size].decode("utf-8")
        if name.startswith("udx/bldg/") and name.endswith("_bldg_6697_op.gml"):
            entries.append((name, method, crc, packed_size, size, local_offset))
        offset += 46 + name_size + extra_size + comment_size
    if len(entries) != 100 or entry_count != 312:
        raise RuntimeError(f"Unexpected archive layout: {entry_count} entries, {len(entries)} buildings")

    first = min(entry[5] for entry in entries)
    last = min(ARCHIVE_SIZE - 1, max(entry[5] + entry[3] + 65_536 for entry in entries))
    member_data = fetch(first, last)
    args.output.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, method, expected_crc, packed_size, size, local_offset in entries:
        header = member_data[local_offset - first : local_offset - first + 30]
        if header[:4] != b"PK\x03\x04":
            raise RuntimeError(f"Invalid local header for {name}")
        name_size, extra_size = struct.unpack_from("<HH", header, 26)
        data_offset = local_offset - first + 30 + name_size + extra_size
        packed = member_data[data_offset : data_offset + packed_size]
        if len(packed) != packed_size:
            raise RuntimeError(f"Truncated ZIP member: {name}")
        data = zlib.decompress(packed, -15) if method == 8 else packed if method == 0 else None
        if data is None or len(data) != size or zlib.crc32(data) & 0xFFFFFFFF != expected_crc:
            raise RuntimeError(f"ZIP member failed size/CRC validation: {name}")
        (args.output / Path(name).name).write_bytes(data)
        total += size

    print(
        f"source={URL}\narchive_bytes={ARCHIVE_SIZE}\nbuilding_files={len(entries)}"
        f"\nrange_bytes={len(member_data)}\nexpanded_bytes={total}\noutput={args.output}"
    )


if __name__ == "__main__":
    main()
