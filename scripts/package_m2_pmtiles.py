#!/usr/bin/env python3
"""Package D/Draco GLB tiles from one or more zoom levels as PMTiles v3."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sqlite3
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "build/muroran-d/d/D"
DEFAULT_OUTPUT = ROOT / "docs/muroran-citywide.pmtiles"
DEFAULT_METRICS = ROOT / "build/muroran-d/d/metrics.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mbtiles", type=Path,
                        help="optional ignored MBTiles intermediate path")
    parser.add_argument("--metrics", type=Path, default=DEFAULT_METRICS)
    parser.add_argument("--m1-metrics", type=Path,
                        help="explicit M1 manifest (needed when packaging a non-default build)")
    parser.add_argument("--data-manifest", type=Path,
                        help="optional path for the JSON tile index written beside the archive")
    parser.add_argument("--zooms", type=int, nargs="+",
                        help="zoom levels to package; other generated levels remain available as controls")
    parser.add_argument("--mvt-archive", type=Path,
                        help="optional MVT control archive to copy beside the GLB archive")
    parser.add_argument("--pmtiles", default="pmtiles")
    args = parser.parse_args()
    input_dir = args.input_dir.resolve()
    output = args.output.resolve()
    mbtiles = (args.mbtiles.resolve() if args.mbtiles else
               ROOT / "build/pmtiles" / f"{output.stem}.mbtiles")
    metrics_path = args.metrics.resolve()
    mvt_archive = args.mvt_archive.resolve() if args.mvt_archive else None
    if shutil.which(args.pmtiles) is None and not Path(args.pmtiles).is_file():
        raise SystemExit(f"Missing PMTiles CLI: {args.pmtiles}")
    pmtiles_version = subprocess.run(
        [args.pmtiles, "version"], check=True, capture_output=True, text=True).stdout.strip()

    rows = []
    for path in sorted(input_dir.rglob("*.glb")):
        if len(path.relative_to(input_dir).parts) != 3:
            continue
        z, x = (int(value) for value in path.relative_to(input_dir).parts[-3:-1])
        y = int(path.stem)
        data = path.read_bytes()
        if data[:4] != b"glTF":
            raise SystemExit(f"Not a GLB 2.0 binary: {path}")
        rows.append({"zxy": [z, x, y], "path": path, "bytes": data,
                     "sha256": hashlib.sha256(data).hexdigest()})
    if args.zooms:
        selected_zooms = set(args.zooms)
        rows = [row for row in rows if row["zxy"][0] in selected_zooms]
    if not rows:
        raise SystemExit(f"No D GLB tiles under {input_dir}/z/x/y")
    if mvt_archive and not mvt_archive.is_file():
        raise SystemExit(f"Missing matched MVT archive: {mvt_archive}")

    m1_metrics = (args.m1_metrics.resolve() if args.m1_metrics else
                  input_dir.parent.parent / "matched-m1" / "metrics.json")
    if not m1_metrics.exists():
        # The default matched build has a sibling matched-m1 directory. Allow
        # explicit inputs to use the manifest when that sibling is unavailable.
        manifest = metrics_path
        if not manifest.exists():
            raise SystemExit(f"Missing matched M1 metrics: {m1_metrics}")
        m1_metrics = manifest
    source_metrics = json.loads(m1_metrics.read_text(encoding="utf-8"))
    west, south, east, north = source_metrics["bbox_wsen"]
    zoom = source_metrics["zoom"]
    zoom_levels = sorted({row["zxy"][0] for row in rows})

    output.parent.mkdir(parents=True, exist_ok=True)
    mbtiles.parent.mkdir(parents=True, exist_ok=True)
    mvt_output = output.parent / "muroran-mvt.pmtiles"
    if mvt_archive and mvt_archive != mvt_output:
        shutil.copyfile(mvt_archive, mvt_output)
    if mbtiles.exists():
        mbtiles.unlink()
    with sqlite3.connect(mbtiles) as db:
        db.executescript("""
            CREATE TABLE metadata (name TEXT, value TEXT);
            CREATE TABLE tiles (
              zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB
            );
            CREATE UNIQUE INDEX tile_index ON tiles (zoom_level, tile_column, tile_row);
        """)
        metadata = {
            "name": "MuroranTiles D/Draco GLB citywide",
            "format": "glb",
            "bounds": f"{west},{south},{east},{north}",
            "center": f"{(west + east) / 2},{(south + north) / 2},{max(zoom_levels)}",
            "minzoom": min(zoom_levels),
            "maxzoom": max(zoom_levels),
            "description": "MuroranTiles application-level GLB payload convention over PMTiles v3.",
            "murorantiles:format": "glb",
            "murorantiles:version": "1",
            "murorantiles:tile_compression": "none",
            "murorantiles:tile_layout": "one complete building per owner XYZ tile at each generated zoom; tile address is external",
            "murorantiles:zoom_levels": ",".join(str(z) for z in sorted({row["zxy"][0] for row in rows})),
        }
        db.executemany("INSERT INTO metadata(name,value) VALUES(?,?)", metadata.items())
        for row in rows:
            z, x, y = row["zxy"]
            db.execute("INSERT INTO tiles VALUES(?,?,?,?)",
                       (z, x, (1 << z) - 1 - y, row["bytes"]))

    started = time.perf_counter()
    subprocess.run([args.pmtiles, "convert", str(mbtiles), str(output)], check=True)
    # go-pmtiles correctly infers an unrecognized GLB format as tile type 0,
    # but currently leaves compression at enum 0 (unknown). The payloads are
    # already Draco-compressed GLBs, so explicitly set PMTiles Compression.None.
    header_json = subprocess.run(
        [args.pmtiles, "show", "--header-json", str(output)],
        check=True, capture_output=True, text=True).stdout
    edited_header = json.loads(header_json)
    edited_header["tile_type"] = "unknown"
    edited_header["tile_compression"] = "none"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json") as header_file:
        json.dump(edited_header, header_file)
        header_file.flush()
        subprocess.run([args.pmtiles, "edit", str(output),
                        f"--header-json={header_file.name}"], check=True)
    convert_seconds = time.perf_counter() - started
    subprocess.run([args.pmtiles, "verify", str(output)], check=True)
    header = json.loads(subprocess.run(
        [args.pmtiles, "show", "--header-json", str(output)],
        check=True, capture_output=True, text=True).stdout)
    metadata = json.loads(subprocess.run(
        [args.pmtiles, "show", "--metadata", str(output)],
        check=True, capture_output=True, text=True).stdout)
    if header["tile_compression"] != "none" or header["tile_type"] not in ("", "unknown"):
        raise SystemExit(f"Unexpected PMTiles tile type/compression: {header}")

    tile_sizes = []
    for row in rows:
        z, x, y = row["zxy"]
        extracted = subprocess.run(
            [args.pmtiles, "tile", str(output), str(z), str(x), str(y)],
            check=True, capture_output=True).stdout
        if hashlib.sha256(extracted).hexdigest() != row["sha256"]:
            raise SystemExit(f"PMTiles payload mismatch for {z}/{x}/{y}")
        tile_sizes.append(len(extracted))

    manifest = json.loads(metrics_path.read_text(encoding="utf-8"))
    manifest["D"] = {
        "pmtiles_path": str(output.relative_to(ROOT)) if output.is_relative_to(ROOT) else str(output),
        "pmtiles_bytes": output.stat().st_size,
        "pmtiles_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "pmtiles_conversion_seconds": round(convert_seconds, 4),
        "pmtiles_cli": pmtiles_version,
        "pmtiles_tile_type": header["tile_type"] or "unknown (0)",
        "pmtiles_tile_compression": header["tile_compression"],
        "pmtiles_version": 3,
        "pmtiles_addressed_tiles": len(rows),
        "packaged_zoom_levels": zoom_levels,
        "pmtiles_tile_payload_bytes_median_p95_max": [
            statistics.median(tile_sizes),
            sorted(tile_sizes)[max(0, math.ceil(0.95 * len(tile_sizes)) - 1)],
            max(tile_sizes),
        ],
        "pmtiles_payloads_verified_byte_for_byte": True,
        "metadata": metadata,
    }
    manifest["status"] = "D GLB payloads packaged and verified in PMTiles v3"
    metrics_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    static_manifest = {
        "D": {
            "tile_count": len(rows),
            "total_bytes": sum(len(row["bytes"]) for row in rows),
            "pmtiles_bytes": output.stat().st_size,
            "zoom_levels": [
                {
                    "zoom": z,
                    "tile_count": sum(1 for row in rows if row["zxy"][0] == z),
                    "tile_payload_bytes": sum(len(row["bytes"]) for row in rows if row["zxy"][0] == z),
                }
                for z in zoom_levels
            ],
            "tiles": [{"zxy": row["zxy"]} for row in rows],
        },
    }
    if mvt_archive:
        static_manifest["m0_variant_A"] = {
            "tile_count": manifest["m0_variant_A"]["tile_count"],
            "archive_bytes": mvt_output.stat().st_size,
            "tile_payload_bytes_total": manifest["m0_variant_A"]["tile_payload_bytes_total"],
        }
    data_manifest = args.data_manifest.resolve() if args.data_manifest else output.with_name(
        f"{output.stem}-data.json"
    )
    data_manifest.parent.mkdir(parents=True, exist_ok=True)
    data_manifest.write_text(
        json.dumps(static_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        key: manifest["D"][key]
        for key in (
            "pmtiles_path", "pmtiles_bytes", "pmtiles_sha256", "pmtiles_conversion_seconds",
            "pmtiles_tile_type", "pmtiles_tile_compression", "pmtiles_addressed_tiles",
            "pmtiles_tile_payload_bytes_median_p95_max", "pmtiles_payloads_verified_byte_for_byte",
        )
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
