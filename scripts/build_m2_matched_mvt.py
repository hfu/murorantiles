#!/usr/bin/env python3
"""Build the matched-population MVT control with dimensions from LOD1 solids."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import statistics
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from shapely.geometry import shape

import build_m0
import build_m1


ROOT = Path(__file__).resolve().parents[1]


def version(command: list[str]) -> str:
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    return (result.stdout or result.stderr).strip().splitlines()[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / build_m0.SOURCE_RELATIVE)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/m2/matched-a")
    parser.add_argument("--bbox", nargs=4, type=float, default=build_m0.DEFAULT_BBOX)
    parser.add_argument("--zoom", type=int, default=build_m0.DEFAULT_ZOOM)
    args = parser.parse_args()
    if not args.input.exists() and args.input == ROOT / build_m0.SOURCE_RELATIVE:
        build_m0.download_source(args.input)
    inputs = build_m0.source_files(args.input)
    digest = build_m0.input_digest(inputs)
    if len(inputs) == 1 and inputs[0].name == build_m0.SOURCE_RELATIVE.name and digest != build_m0.SOURCE_SHA256:
        raise SystemExit(f"Input SHA-256 mismatch: {digest}")
    for executable in ("tippecanoe", "pmtiles"):
        if shutil.which(executable) is None:
            raise SystemExit(f"Missing required executable: {executable}")

    started = time.perf_counter()
    bbox = tuple(args.bbox)
    m0, _, _, srs_names, _ = build_m0.read_sources(inputs, bbox)
    if srs_names != [build_m0.EXPECTED_SRS]:
        raise SystemExit(f"Unexpected source srsName: {srs_names}")
    selected = {feature["properties"]["buildingID"]: feature for feature in m0["features"]}
    missing_measured_height = sum(
        feature["properties"].get("height") is None for feature in selected.values()
    )
    lod1_ranges: dict[str, tuple[float, float]] = {}
    for source in inputs:
        for _, building in ET.iterparse(source, events=("end",)):
            if building.tag != f"{{{build_m0.BLDG}}}Building":
                continue
            ident = build_m0.building_id(building)
            if ident in selected:
                try:
                    rings = build_m1.read_solid(building)
                    z = [point[2] for face in rings for point in build_m1.face_points(face)]
                    lod1_ranges[ident] = (min(z), max(z))
                except (ValueError, TypeError, OverflowError):
                    pass
            building.clear()

    excluded_missing_lod1 = len(selected) - len(lod1_ranges)
    selected = {ident: feature for ident, feature in selected.items() if ident in lod1_ranges}
    if not selected:
        raise SystemExit("No buildings have both measuredHeight and usable LOD1 solids")

    features = []
    bases, heights = [], []
    for ident, feature in selected.items():
        base_z, top_z = lod1_ranges[ident]
        geom = shape(feature["geometry"])
        anchor = geom.representative_point()
        height = top_z - base_z
        feature["properties"].update({
            "height": height,
            "base_z": base_z,
            "anchor_lon": anchor.x,
            "anchor_lat": anchor.y,
        })
        features.append(feature)
        bases.append(base_z)
        heights.append(height)

    outdir = args.output_dir
    outdir.mkdir(parents=True, exist_ok=True)
    geojson_path = outdir / "buildings.geojson"
    mbtiles_path = outdir / "muroran-m0.mbtiles"
    pmtiles_path = outdir / "muroran-m0.pmtiles"
    for generated in (mbtiles_path, pmtiles_path):
        generated.unlink(missing_ok=True)
    geojson_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                      separators=(",", ":")), encoding="utf-8")
    conversion_started = time.perf_counter()
    subprocess.run([
        "tippecanoe", "--force", "--output", str(mbtiles_path),
        "--layer", "buildings", "--minimum-zoom", str(args.zoom),
        "--maximum-zoom", str(args.zoom), "--no-feature-limit", "--no-tile-size-limit",
        "--read-parallel", str(geojson_path),
    ], check=True)
    tippecanoe_seconds = time.perf_counter() - conversion_started
    conversion_started = time.perf_counter()
    subprocess.run(["pmtiles", "convert", str(mbtiles_path), str(pmtiles_path)], check=True)
    pmtiles_seconds = time.perf_counter() - conversion_started

    import sqlite3
    with sqlite3.connect(mbtiles_path) as db:
        tile_rows = db.execute("SELECT length(tile_data) FROM tiles ORDER BY length(tile_data)").fetchall()
    sizes = [row[0] for row in tile_rows]
    p95 = sizes[max(0, math.ceil(.95 * len(sizes)) - 1)]
    metrics = {
        "experiment": "M2 matched MVT control; LOD0 footprints with LOD1 base and extent",
        "input_path": str(args.input), "input_files": len(inputs),
        "input_bytes": sum(source.stat().st_size for source in inputs),
        "input_sha256": digest, "srs_names": srs_names, "bbox_wsen": bbox,
        "zoom": args.zoom, "selected_buildings": len(features),
        "population_rule": "M0 footprint representative point in bounds AND usable lod1Solid; height is the LOD1 solid extent",
        "excluded_missing_lod1": excluded_missing_lod1, "geometry_failures": excluded_missing_lod1,
        "source_missing_measuredHeight": missing_measured_height, "missing_height": 0,
        "building_base_z_jgd2011_m_min_median_max": [min(bases), statistics.median(bases), max(bases)],
        "lod1_solid_height_m_min_median_max": [min(heights), statistics.median(heights), max(heights)],
        "base_z_reference": "raw minimum gml:posList Z in source EPSG:6697; no JGD2024 conversion applied",
        "height_reference": "maximum minus minimum LOD1 solid Z; matches each selected M1 solid extent",
        "timings_seconds": {
            "extract_lod0_and_match_lod1": round(time.perf_counter() - started, 3),
            "tippecanoe": round(tippecanoe_seconds, 3),
            "pmtiles_convert": round(pmtiles_seconds, 3),
        },
        "tippecanoe": version(["tippecanoe", "--version"]),
        "pmtiles": version(["pmtiles", "version"]),
        "mvt_tiles": len(sizes), "tile_size_bytes_median_p95_max": [statistics.median(sizes), p95, max(sizes)],
        "mbtiles_size_bytes": mbtiles_path.stat().st_size,
        "pmtiles_size_bytes": pmtiles_path.stat().st_size,
        "pmtiles_sha256": hashlib.sha256(pmtiles_path.read_bytes()).hexdigest(),
    }
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
