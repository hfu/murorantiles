#!/usr/bin/env python3
"""Build the small Muroran M0 MVT + PMTiles baseline."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import statistics
import subprocess
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from shapely.geometry import Polygon, mapping
from shapely.ops import unary_union


ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = (
    "https://assets.cms.plateau.reearth.io/assets/ab/da35f0-8c55-43d1-ad9e-"
    "1689bbc084a8/01205_muroran-shi_city_2022_citygml_4_op/udx/bldg/"
    "63403777_bldg_6697_op.gml"
)
SOURCE_SHA256 = "48af0e554dfa37de6d75b483aab20b91f6c793744a5ea9da35e7f010013feca2"
SOURCE_RELATIVE = Path("data/raw/63403777_bldg_6697_op.gml")
DEFAULT_BBOX = (140.970, 42.311, 140.973, 42.314)
DEFAULT_ZOOM = 16
EXPECTED_SRS = "http://www.opengis.net/def/crs/EPSG/0/6697"
GML = "http://www.opengis.net/gml"
BLDG = "http://www.opengis.net/citygml/building/2.0"
URO = "https://www.geospatial.jp/iur/uro/3.1"


def download_source(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {SOURCE_URL}")
    with urllib.request.urlopen(SOURCE_URL, timeout=120) as response, path.open("wb") as out:
        shutil.copyfileobj(response, out)


def parse_ring(ring: ET.Element) -> list[tuple[float, float]]:
    pos_list = ring.find(f".//{{{GML}}}posList")
    if pos_list is None or not pos_list.text:
        raise ValueError("LinearRing has no gml:posList")
    dimension = int(pos_list.attrib.get("srsDimension", "3"))
    values = [float(v) for v in pos_list.text.split()]
    if dimension not in (2, 3) or len(values) % dimension:
        raise ValueError(f"Invalid posList dimension={dimension}, values={len(values)}")
    # EPSG:6697 axis order in these files is latitude, longitude, height.
    return [(values[i + 1], values[i]) for i in range(0, len(values), dimension)]


def footprint_from_building(building: ET.Element):
    roof_edge = building.find(f"{{{BLDG}}}lod0RoofEdge")
    if roof_edge is None:
        raise ValueError("missing bldg:lod0RoofEdge")
    polygons = []
    for polygon_node in roof_edge.iter(f"{{{GML}}}Polygon"):
        exterior = polygon_node.find(f".//{{{GML}}}exterior/{{{GML}}}LinearRing")
        if exterior is None:
            raise ValueError("footprint polygon has no exterior LinearRing")
        shell = parse_ring(exterior)
        holes = [parse_ring(r) for r in polygon_node.findall(f".//{{{GML}}}interior/{{{GML}}}LinearRing")]
        polygons.append(Polygon(shell, holes))
    if not polygons:
        raise ValueError("missing footprint polygon")
    geom = unary_union(polygons) if len(polygons) > 1 else polygons[0]
    if geom.is_empty or not geom.is_valid or geom.area <= 0:
        raise ValueError("empty, invalid, or zero-area footprint")
    return geom


def building_id(building: ET.Element) -> str:
    for item in building.iter(f"{{{URO}}}buildingID"):
        if item.text and item.text.strip():
            return item.text.strip()
    return building.attrib.get(f"{{{GML}}}id", "")


def height_value(building: ET.Element):
    node = building.find(f"{{{BLDG}}}measuredHeight")
    if node is None or node.text is None or node.text.strip() in ("", "nil", "unknown"):
        return None
    if node.attrib.get("uom", "m") != "m":
        raise ValueError(f"unexpected measuredHeight unit: {node.attrib.get('uom')}")
    value = float(node.text)
    if not math.isfinite(value) or value < 0:
        return None
    return value


def read_geojson(source: Path, bbox: tuple[float, float, float, float]):
    west, south, east, north = bbox
    rows = []
    counts = Counter()
    height_values = []
    seen_srs = set()
    start = time.perf_counter()
    for event, element in ET.iterparse(source, events=("start", "end")):
        if event == "start":
            srs = element.attrib.get("srsName")
            if srs:
                seen_srs.add(srs)
            continue
        if element.tag != f"{{{BLDG}}}Building":
            continue
        counts["source_buildings"] += 1
        try:
            geom = footprint_from_building(element)
        except (ValueError, TypeError, OverflowError):
            counts["geometry_failures"] += 1
            element.clear()
            continue
        representative = geom.representative_point()
        if not (west <= representative.x < east and south <= representative.y < north):
            counts["outside_bbox"] += 1
            element.clear()
            continue
        counts["selected_buildings"] += 1
        feature_id = building_id(element)
        if not feature_id:
            counts["missing_ids"] += 1
        try:
            height = height_value(element)
        except (ValueError, OverflowError):
            height = None
        props = {"height": height} if height is not None else {}
        if feature_id:
            props["buildingID"] = feature_id
        if height is None:
            counts["missing_height"] += 1
        else:
            height_values.append(height)
        rows.append({"type": "Feature", "geometry": mapping(geom), "properties": props})
        element.clear()
    if seen_srs != {EXPECTED_SRS}:
        raise ValueError(f"Expected only {EXPECTED_SRS}; found {sorted(seen_srs)}")
    collection = {"type": "FeatureCollection", "features": rows}
    return collection, counts, time.perf_counter() - start, sorted(seen_srs), height_values


def source_files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    if path.is_dir():
        files = sorted(path.glob("*_bldg_6697_op.gml"))
        if files:
            return files
    raise FileNotFoundError(f"No Muroran building GML found at {path}")


def read_sources(paths: list[Path], bbox: tuple[float, float, float, float]):
    collection = {"type": "FeatureCollection", "features": []}
    counts = Counter()
    heights = []
    srs_names = set()
    elapsed = 0.0
    for path in paths:
        part, part_counts, part_elapsed, part_srs, part_heights = read_geojson(path, bbox)
        collection["features"].extend(part["features"])
        counts.update(part_counts)
        heights.extend(part_heights)
        srs_names.update(part_srs)
        elapsed += part_elapsed
    return collection, counts, elapsed, sorted(srs_names), heights


def input_digest(paths: list[Path]) -> str:
    if len(paths) == 1:
        digest = hashlib.sha256()
        with paths[0].open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        file_hash = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                file_hash.update(block)
        digest.update(file_hash.digest())
    return digest.hexdigest()


def command_version(command: list[str]) -> str:
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return (result.stdout or result.stderr).strip().splitlines()[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / SOURCE_RELATIVE)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/m0")
    parser.add_argument("--bbox", nargs=4, type=float, default=DEFAULT_BBOX,
                        metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    parser.add_argument("--zoom", type=int, default=DEFAULT_ZOOM)
    args = parser.parse_args()
    if not args.input.exists() and args.input == ROOT / SOURCE_RELATIVE:
        download_source(args.input)
    inputs = source_files(args.input)
    digest = input_digest(inputs)
    if len(inputs) == 1 and inputs[0].name == SOURCE_RELATIVE.name and digest != SOURCE_SHA256:
        raise SystemExit(f"Input SHA-256 mismatch: {digest}")
    for executable in ("tippecanoe", "pmtiles"):
        if shutil.which(executable) is None:
            raise SystemExit(f"Missing required executable: {executable}")

    outdir = args.output_dir
    outdir.mkdir(parents=True, exist_ok=True)
    geojson_path = outdir / "buildings.geojson"
    mbtiles_path = outdir / "muroran-m0.mbtiles"
    pmtiles_path = outdir / "muroran-m0.pmtiles"
    bbox = tuple(args.bbox)
    collection, counts, extract_seconds, srs_names, heights = read_sources(inputs, bbox)
    serialize_started = time.perf_counter()
    geojson_path.write_text(json.dumps(collection, separators=(",", ":")), encoding="utf-8")
    geojson_seconds = time.perf_counter() - serialize_started
    feature_count = len(collection["features"])
    if not feature_count:
        raise SystemExit("No buildings selected; check --bbox")

    tippecanoe_version = command_version(["tippecanoe", "--version"])
    gdal_version = command_version(["ogrinfo", "--version"])
    pmtiles_version = command_version(["pmtiles", "version"])
    started = time.perf_counter()
    subprocess.run([
        "tippecanoe", "--force", "--output", str(mbtiles_path),
        "--layer", "buildings", "--minimum-zoom", str(args.zoom),
        "--maximum-zoom", str(args.zoom), "--no-feature-limit", "--no-tile-size-limit",
        "--read-parallel", str(geojson_path),
    ], check=True)
    tippecanoe_seconds = time.perf_counter() - started
    started = time.perf_counter()
    subprocess.run(["pmtiles", "convert", str(mbtiles_path), str(pmtiles_path)], check=True)
    pmtiles_seconds = time.perf_counter() - started

    import sqlite3
    with sqlite3.connect(mbtiles_path) as db:
        tile_rows = db.execute(
            "SELECT zoom_level, tile_column, tile_row, length(tile_data) "
            "FROM tiles ORDER BY length(tile_data)"
        ).fetchall()
    tile_sizes = [r[3] for r in tile_rows]
    # Use nearest-rank P95; MBTiles tile_data is the exact tile payload copied to PMTiles.
    p95 = tile_sizes[max(0, math.ceil(0.95 * len(tile_sizes)) - 1)]
    # PMTiles/MBTiles tile count is authoritative when a footprint crosses tile boundaries.
    median = statistics.median(tile_sizes)
    metrics = {
        "dataset": "PLATEAU 3D都市モデル 北海道室蘭市（2022年度）CityGML v4 / 仕様4.1",
        "catalog_url": "https://www.geospatial.jp/ckan/dataset/plateau-01205-muroran-shi-2022",
        "official_citygml_zip_url": "https://assets.cms.plateau.reearth.io/assets/ab/da35f0-8c55-43d1-ad9e-1689bbc084a8/01205_muroran-shi_city_2022_citygml_4_op.zip",
        "official_citygml_zip_size_bytes": 238403680,
        "input_url": SOURCE_URL,
        "input_files": len(inputs),
        "input_path": str(args.input),
        "input_size_bytes": sum(path.stat().st_size for path in inputs),
        "input_sha256": digest,
        "crs_srs_names": srs_names,
        "bbox_wsen": bbox,
        "zoom": args.zoom,
        "source_buildings": counts["source_buildings"],
        "selected_buildings": counts["selected_buildings"],
        "outside_bbox": counts["outside_bbox"],
        "missing_height": counts["missing_height"],
        "geometry_failures": counts["geometry_failures"],
        "missing_ids": counts["missing_ids"],
        "height_m_min_median_max": [min(heights), statistics.median(heights), max(heights)] if heights else None,
        "extraction_seconds": round(extract_seconds, 3),
        "geojson_write_seconds": round(geojson_seconds, 3),
        "tippecanoe_seconds": round(tippecanoe_seconds, 3),
        "pmtiles_convert_seconds": round(pmtiles_seconds, 3),
        "mvt_pipeline_seconds": round(extract_seconds + geojson_seconds + tippecanoe_seconds, 3),
        "tippecanoe": tippecanoe_version,
        "gdal": gdal_version,
        "pmtiles": pmtiles_version,
        "python": __import__("sys").version.split()[0],
        "shapely": __import__("shapely").__version__,
        "mvt_tiles": len(tile_rows),
        "tile_size_bytes_median_p95_max": [median, p95, max(tile_sizes)],
        "mbtiles_size_bytes": mbtiles_path.stat().st_size,
        "pmtiles_size_bytes": pmtiles_path.stat().st_size,
        "pmtiles_sha256": hashlib.sha256(pmtiles_path.read_bytes()).hexdigest(),
    }
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
