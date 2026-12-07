"""Package an XYZ directory of MLT tiles with go-pmtiles 1.30.1 or later."""
import argparse
import gzip
import json
import math
import sqlite3
import subprocess
import tempfile
from pathlib import Path


def package(source, output, cli, compress, attribution=None, texture=None):
    rows = {}
    for tile in source.rglob("*.mlt"):
        parts = tile.relative_to(source).with_suffix("").parts
        if len(parts) != 3 or not all(part.isdecimal() for part in parts):
            raise ValueError(f"Expected z/x/y.mlt, got {tile}")
        z, x, y = xyz = tuple(map(int, parts))
        if z > 30 or x >= 2**z or y >= 2**z or xyz in rows:
            raise ValueError(f"Invalid or duplicate XYZ address: {tile}")
        rows[xyz] = tile
    if not rows:
        raise ValueError(f"No MLT tiles in {source}")
    output.parent.mkdir(parents=True, exist_ok=True)
    levels = {}
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        db = Path(temp) / "tiles.mbtiles"
        archive = Path(temp) / "tiles.pmtiles"
        west, south, east, north = 180, 90, -180, -90
        for z, x, y in rows:
            n = 2**z
            west, east = min(west, x / n * 360 - 180), max(east, (x + 1) / n * 360 - 180)
            south = min(south, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n)))))
            north = max(north, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))))
        metadata = {
            "name": output.stem, "format": "mlt",
            "bounds": ",".join(map(str, (west, south, east, north))),
            "minzoom": str(min(rows)[0]), "maxzoom": str(max(rows)[0]),
        }
        if attribution:
            metadata["attribution"] = attribution
        if texture:
            metadata["texture"] = texture
        with sqlite3.connect(db) as connection:
            connection.executescript("""
                CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT);
                CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER,
                                    tile_data BLOB, PRIMARY KEY (zoom_level, tile_column, tile_row));
            """)
            connection.executemany("INSERT INTO metadata VALUES (?, ?)", metadata.items())
            for (z, x, y), path in sorted(rows.items()):
                raw = path.read_bytes()
                if not raw or raw.startswith(b"\x1f\x8b"):
                    raise ValueError(f"Expected raw MLT bytes: {path}")
                payload = gzip.compress(raw, mtime=0) if compress else raw
                connection.execute("INSERT INTO tiles VALUES (?, ?, ?, ?)", (z, x, (1 << z) - 1 - y, payload))
                count = levels.setdefault(z, {"tiles": 0, "raw_bytes": 0, "payload_bytes": 0})
                count["tiles"] += 1
                count["raw_bytes"] += len(raw)
                count["payload_bytes"] += len(payload)
        subprocess.run([cli, "convert", "--quiet", db, archive], check=True)
        header = json.loads(subprocess.check_output([cli, "show", "--header-json", archive]))
        expected = "gzip" if compress else "none"
        if header["tile_type"] != "mlt" or header["tile_compression"] != expected:
            header.update(tile_type="mlt", tile_compression=expected)
            edits = Path(temp) / "header.json"
            edits.write_text(json.dumps(header))
            subprocess.run([cli, "edit", archive, f"--header-json={edits}"], check=True)
            header = json.loads(subprocess.check_output([cli, "show", "--header-json", archive]))
        if header["tile_type"] != "mlt" or header["tile_compression"] != expected:
            raise RuntimeError(f"Incorrect MLT archive header: {header}")
        subprocess.run([cli, "verify", archive], check=True)
        archive.replace(output)
    manifest = {"tileType": "mlt", "tileCompression": expected, "bounds": [west, south, east, north],
                "archive_bytes": output.stat().st_size, "levels": levels, "tiles": sorted(rows)}
    output.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: v for k, v in manifest.items() if k != "tiles"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pmtiles", default="pmtiles")
    parser.add_argument("--gzip", action="store_true", help="Apply PMTiles tile compression to raw MLT")
    parser.add_argument("--attribution", help="Credit recorded in PMTiles metadata")
    parser.add_argument("--texture", help="Relative atlas file name recorded in PMTiles metadata")
    args = parser.parse_args()
    package(args.source, args.output, args.pmtiles, args.gzip, args.attribution, args.texture)
