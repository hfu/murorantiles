#!/usr/bin/env python3
"""Build footprint MVT for comparison with the GLB tiles."""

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
    parser.add_argument("--match-m1-metrics", type=Path,
                        help="match the buildings and solid elevations rendered at M1's highest zoom")
    parser.add_argument("--minimal-properties", action="store_true",
                        help="encode only height and base_z")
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
    m1_anchors = None
    lod2_rejections = set()
    lod_counts_expected = None
    if args.match_m1_metrics:
        m1 = json.loads(args.match_m1_metrics.read_text(encoding="utf-8"))
        if (m1["input_sha256"], tuple(m1["bbox_wsen"]), m1["zoom"]) != (digest, bbox, args.zoom):
            raise SystemExit("M1 metrics have a different input digest, bounding box, or highest zoom")
        if m1["zoom_levels"] != [args.zoom]:
            raise SystemExit("Use single-zoom M1 metrics to match the selected LODs")
        m1_anchors = {row["building_id"]: row for row in m1["terrain_anchor_samples"]}
        lod_counts_expected = m1["rendered_buildings_by_lod_at_max_zoom"]
        if len(m1_anchors) != sum(lod_counts_expected.values()):
            raise SystemExit("M1 anchor IDs do not match the count of rendered buildings")
        missing_footprints = set(m1_anchors) - selected.keys()
        if missing_footprints:
            raise SystemExit(f"{len(missing_footprints)} rendered buildings lack matching footprints")
        selected = {ident: feature for ident, feature in selected.items() if ident in m1_anchors}
        lod2_rejections = set(m1["lod2_rejected_buildings"])
    del m0
    missing_measured_height = sum(
        feature["properties"].get("height") is None for feature in selected.values()
    )
    solid_ranges: dict[str, tuple[float, float]] = {}
    lod_counts = {"1": 0, "2": 0}
    for source in inputs:
        for _, building in ET.iterparse(source, events=("end",)):
            if building.tag != f"{{{build_m0.BLDG}}}Building":
                continue
            ident = build_m0.building_id(building)
            if ident in selected:
                # A single-zoom M1 run uses LOD2 when present unless it rejected the solid.
                # Check both the reconstructed Z bases and the counts before writing tiles.
                lod = 2 if (lod_counts_expected and lod_counts_expected.get("2", 0)
                            and ident not in lod2_rejections
                            and building.find(f"{{{build_m0.BLDG}}}lod2Solid") is not None) else 1
                try:
                    rings = build_m1.read_solid(building, lod)
                    z = [point[2] for face in rings for point in build_m1.face_points(face)]
                    base_z = min(z)
                    if m1_anchors is not None and base_z != m1_anchors[ident]["base_z_m"]:
                        raise SystemExit(f"Solid base Z differs from M1 for {ident}")
                    solid_ranges[ident] = (base_z, max(z))
                    lod_counts[str(lod)] += 1
                except (ValueError, TypeError, OverflowError):
                    if m1_anchors is not None:
                        raise
            building.clear()

    if m1_anchors is not None and (set(solid_ranges) != set(m1_anchors)
                                   or {lod: n for lod, n in lod_counts.items() if n} != lod_counts_expected):
        raise SystemExit("MVT control does not match the rendered M1 population by LOD")
    excluded_missing_lod1 = len(selected) - len(solid_ranges)
    selected = {ident: feature for ident, feature in selected.items() if ident in solid_ranges}
    if not selected:
        raise SystemExit("No buildings have both usable footprints and solids")

    features = []
    bases, heights = [], []
    for ident, feature in selected.items():
        base_z, top_z = solid_ranges[ident]
        height = top_z - base_z
        properties = {"height": height, "base_z": base_z}
        if args.minimal_properties:
            feature["properties"] = properties
        else:
            anchor = shape(feature["geometry"]).representative_point()
            properties.update({"anchor_lon": anchor.x, "anchor_lat": anchor.y})
            feature["properties"].update(properties)
        features.append(feature)
        bases.append(base_z)
        heights.append(height)

    outdir = args.output_dir
    outdir.mkdir(parents=True, exist_ok=True)
    geojson_path = outdir / "buildings.geojson"
    stem = "matched-mvt" if args.match_m1_metrics else "muroran-m0"
    mbtiles_path = outdir / f"{stem}.mbtiles"
    pmtiles_path = outdir / f"{stem}.pmtiles"
    for generated in (mbtiles_path, pmtiles_path):
        generated.unlink(missing_ok=True)
    geojson_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                      separators=(",", ":")), encoding="utf-8")
    extraction_seconds = time.perf_counter() - started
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
        "experiment": "M2 matched MVT control; LOD0 footprints with solid base and extent",
        "input_path": str(args.input), "input_files": len(inputs),
        "input_bytes": sum(source.stat().st_size for source in inputs),
        "input_sha256": digest, "srs_names": srs_names, "bbox_wsen": bbox,
        "zoom": args.zoom, "selected_buildings": len(features),
        "population_rule": ("M1-rendered buildings at highest zoom" if m1_anchors is not None else
                            "M0 footprint representative point in bounds AND usable lod1Solid"),
        "match_m1_metrics": str(args.match_m1_metrics) if args.match_m1_metrics else None,
        "solid_lod_counts": lod_counts,
        "mvt_fields": sorted(features[0]["properties"]),
        "excluded_missing_lod1": excluded_missing_lod1, "geometry_failures": excluded_missing_lod1,
        "source_missing_measuredHeight": missing_measured_height, "missing_height": 0,
        "building_base_z_jgd2011_m_min_median_max": [min(bases), statistics.median(bases), max(bases)],
        ("solid_height_m_min_median_max" if m1_anchors is not None else
         "lod1_solid_height_m_min_median_max"): [min(heights), statistics.median(heights), max(heights)],
        "base_z_reference": "raw minimum gml:posList Z in source EPSG:6697; no JGD2024 conversion applied",
        "height_reference": "maximum minus minimum source Z of the selected solid",
        "timings_seconds": {
            "extract_and_write_geojson": round(extraction_seconds, 3),
            "tippecanoe": round(tippecanoe_seconds, 3),
            "pmtiles_convert": round(pmtiles_seconds, 3),
        },
        "tippecanoe": version(["tippecanoe", "--version"]),
        "pmtiles": version(["pmtiles", "version"]),
        "mvt_tiles": len(sizes), "tile_payload_bytes_total": sum(sizes),
        "tile_size_bytes_median_p95_max": [statistics.median(sizes), p95, max(sizes)],
        "mbtiles_size_bytes": mbtiles_path.stat().st_size,
        "pmtiles_size_bytes": pmtiles_path.stat().st_size,
        "pmtiles_sha256": hashlib.sha256(pmtiles_path.read_bytes()).hexdigest(),
    }
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
