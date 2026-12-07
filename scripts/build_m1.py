#!/usr/bin/env python3
"""Build one local-coordinate GLB per occupied z/x/y tile from M0's buildings."""

from __future__ import annotations

import argparse
import atexit
import ctypes
import ctypes.util
import hashlib
import json
import math
import shutil
import statistics
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from shapely import from_wkb, to_wkb
from shapely.geometry import Polygon

import build_m0


ROOT = Path(__file__).resolve().parents[1]
G = build_m0.GML
B = build_m0.BLDG
U = build_m0.URO
EXPECTED_SRS = build_m0.EXPECTED_SRS
TARGET_CRS = "EPSG:3857"  # Match MapLibre's Web Mercator world coordinates exactly.
DEFAULT_ZOOM = build_m0.DEFAULT_ZOOM


class ConstrainedTriangulator:
    """Use GEOS's constrained Delaunay C API, including with Shapely 2.0."""

    def __init__(self):
        library = ctypes.util.find_library("geos_c")
        if not library and sys.platform == "darwin":
            flags = subprocess.run(["geos-config", "--clibs"], capture_output=True,
                                   text=True, check=True).stdout.split()
            library_dir = next(flag[2:] for flag in flags if flag.startswith("-L"))
            library = str(Path(library_dir) / "libgeos_c.dylib")
        if not library:
            raise RuntimeError("GEOS C library not found; install GEOS 3.10 or newer")
        self.lib = ctypes.CDLL(library)
        if not hasattr(self.lib, "GEOSConstrainedDelaunayTriangulation_r"):
            raise RuntimeError("GEOS constrained triangulation requires GEOS 3.10 or newer")
        pointer = ctypes.c_void_p
        size = ctypes.c_size_t
        self.lib.GEOS_init_r.restype = pointer
        self.context = self.lib.GEOS_init_r()
        self.lib.GEOSWKBReader_create_r.argtypes = [pointer]
        self.lib.GEOSWKBReader_create_r.restype = pointer
        self.lib.GEOSWKBReader_read_r.argtypes = [pointer, pointer, pointer, size]
        self.lib.GEOSWKBReader_read_r.restype = pointer
        self.lib.GEOSWKBWriter_create_r.argtypes = [pointer]
        self.lib.GEOSWKBWriter_create_r.restype = pointer
        self.lib.GEOSWKBWriter_write_r.argtypes = [pointer, pointer, pointer, ctypes.POINTER(size)]
        self.lib.GEOSWKBWriter_write_r.restype = pointer
        self.lib.GEOSConstrainedDelaunayTriangulation_r.argtypes = [pointer, pointer]
        self.lib.GEOSConstrainedDelaunayTriangulation_r.restype = pointer
        self.lib.GEOSGeom_destroy_r.argtypes = [pointer, pointer]
        self.lib.GEOSWKBReader_destroy_r.argtypes = [pointer, pointer]
        self.lib.GEOSWKBWriter_destroy_r.argtypes = [pointer, pointer]
        self.lib.GEOSFree_r.argtypes = [pointer, pointer]
        self.lib.GEOS_finish_r.argtypes = [pointer]
        self.reader = self.lib.GEOSWKBReader_create_r(self.context)
        self.writer = self.lib.GEOSWKBWriter_create_r(self.context)

    def __call__(self, polygon):
        wkb = to_wkb(polygon, output_dimension=2)
        buffer = ctypes.create_string_buffer(wkb)
        source = self.lib.GEOSWKBReader_read_r(
            self.context, self.reader, ctypes.cast(buffer, ctypes.c_void_p), len(wkb)
        )
        if not source:
            raise ValueError("GEOS could not read projected LOD1 polygon")
        result = self.lib.GEOSConstrainedDelaunayTriangulation_r(self.context, source)
        self.lib.GEOSGeom_destroy_r(self.context, source)
        if not result:
            raise ValueError("GEOS constrained triangulation failed")
        size = ctypes.c_size_t()
        data = self.lib.GEOSWKBWriter_write_r(
            self.context, self.writer, result, ctypes.byref(size)
        )
        self.lib.GEOSGeom_destroy_r(self.context, result)
        if not data:
            raise ValueError("GEOS could not serialize constrained triangulation")
        try:
            return from_wkb(ctypes.string_at(data, size.value))
        finally:
            self.lib.GEOSFree_r(self.context, data)

    def close(self):
        self.lib.GEOSWKBReader_destroy_r(self.context, self.reader)
        self.lib.GEOSWKBWriter_destroy_r(self.context, self.writer)
        self.lib.GEOS_finish_r(self.context)


_constrained_triangulator = None


def constrained_triangulate(polygon):
    global _constrained_triangulator
    if _constrained_triangulator is None:
        _constrained_triangulator = ConstrainedTriangulator()
        atexit.register(_constrained_triangulator.close)
    return _constrained_triangulator(polygon)


def tile_for(lon: float, lat: float, zoom: int) -> tuple[int, int, int]:
    lat = max(-85.05112878, min(85.05112878, lat))
    n = 1 << zoom
    x = int((lon + 180.0) / 360.0 * n)
    lat_rad = math.radians(lat)
    y = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return zoom, max(0, min(n - 1, x)), max(0, min(n - 1, y))


def tile_center(tile: tuple[int, int, int]) -> tuple[float, float]:
    z, x, y = tile
    n = 1 << z
    lon = (x + 0.5) / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (y + 0.5) / n))))
    return lon, lat


def solid_polygons(building: ET.Element, solid: ET.Element, lod: int):
    if lod == 1:
        yield from solid.iter(f"{{{G}}}Polygon")
        return
    # This sample refers to polygons in the same building by fragment ID.
    polygons = {poly.get(f"{{{G}}}id"): poly for poly in building.iter(f"{{{G}}}Polygon")}
    for member in solid.iter(f"{{{G}}}surfaceMember"):
        href = member.get("{http://www.w3.org/1999/xlink}href")
        polygon = member.find(f"{{{G}}}Polygon") if href is None else (
            polygons.get(href[1:]) if href.startswith("#") else None
        )
        if polygon is None:
            raise ValueError(f"unsupported LOD2 surface member: {href}")
        yield polygon


def read_solid(building: ET.Element, lod: int = 1) -> list[list[list[tuple[float, float, float]]]]:
    solid = building.find(f"{{{B}}}lod{lod}Solid")
    if solid is None:
        raise ValueError(f"missing bldg:lod{lod}Solid")
    faces = []
    for polygon in solid_polygons(building, solid, lod):
        boundaries = [polygon.find(f"./{{{G}}}exterior/{{{G}}}LinearRing")]
        boundaries.extend(polygon.findall(f"./{{{G}}}interior/{{{G}}}LinearRing"))
        face_rings = []
        for boundary in boundaries:
            pos_list = boundary.find(f"{{{G}}}posList") if boundary is not None else None
            if pos_list is None or not pos_list.text:
                raise ValueError("polygon boundary has no gml:posList")
            dimension = int(pos_list.attrib.get("srsDimension", "3"))
            values = [float(v) for v in pos_list.text.split()]
            if dimension != 3 or len(values) % dimension:
                raise ValueError(f"unsupported coordinate dimension: {dimension}")
            # EPSG:6697 axis order is latitude, longitude, height; GDAL uses
            # traditional GIS order here, so retain longitude, latitude, height.
            ring = [(values[i + 1], values[i], values[i + 2])
                    for i in range(0, len(values), 3)]
            if len(ring) < 4 or ring[0] != ring[-1]:
                raise ValueError("boundary ring is not closed")
            face_rings.append(ring)
        faces.append(face_rings)
    if not faces:
        raise ValueError("solid contains no polygons")
    return faces


def project_points(points: list[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
    payload = "".join(f"{x:.12f} {y:.12f} {z:.6f}\n" for x, y, z in points)
    result = subprocess.run(
        ["gdaltransform", "-s_srs", EXPECTED_SRS, "-t_srs", TARGET_CRS],
        input=payload, capture_output=True, text=True, check=True,
    )
    rows = [tuple(map(float, line.split())) for line in result.stdout.splitlines() if line.strip()]
    if len(rows) != len(points) or any(len(row) < 3 for row in rows):
        raise RuntimeError(f"gdaltransform returned {len(rows)} of {len(points)} points")
    return [(row[0], row[1], row[2]) for row in rows]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def face_points(rings: list[list[tuple[float, float, float]]]):
    return [point for ring in rings for point in ring]


def triangulate_face(rings: list[list[tuple[float, float, float]]]):
    p0 = rings[0][0]
    delta_rings = [[tuple(p[i] - p0[i] for i in range(3)) for p in ring[:-1]] for ring in rings]
    directions = delta_rings[0][1:]
    u_vec = next((delta for delta in directions if dot(delta, delta) > 1e-12), None)
    if u_vec is None:
        raise ValueError("degenerate face")

    def unit_normal(edge, others):
        for delta in others:
            normal = cross(edge, delta)
            length = math.sqrt(dot(normal, normal))
            if length > 1e-8:
                return tuple(value / length for value in normal)
        return None

    deltas = face_points(delta_rings)
    normal = unit_normal(u_vec, directions[1:])
    if normal is None:
        raise ValueError("collinear face")
    residual = max(abs(dot(delta, normal)) for delta in deltas)
    if residual > 0.02:
        # The leading vertices can be nearly collinear along a long edge.
        # Retry with a longer baseline and the largest triangle on that baseline.
        u_vec = max(directions, key=lambda delta: dot(delta, delta))
        normals = (cross(u_vec, delta) for delta in directions)
        candidate = max(normals, key=lambda n: dot(n, n))
        length = math.sqrt(dot(candidate, candidate))
        if length > 1e-8:
            normal = tuple(value / length for value in candidate)
            residual = max(abs(dot(delta, normal)) for delta in deltas)
        if residual > 0.02:
            raise ValueError(f"non-planar face; maximum residual {residual:.3f} m")

    length = math.sqrt(dot(u_vec, u_vec))
    u = tuple(value / length for value in u_vec)
    v = cross(normal, u)
    coords2 = [[(dot(delta, u), dot(delta, v)) for delta in ring] for ring in delta_rings]
    point_rings = [ring[:-1] for ring in rings]
    face2d = Polygon(coords2[0], coords2[1:])
    if face2d.is_empty or not face2d.is_valid or face2d.area <= 1e-10:
        raise ValueError("invalid projected face")
    orientation = 1 if face2d.exterior.is_ccw else -1
    by_coord = {
        (round(x, 7), round(y, 7)): point
        for ring_coords, ring_points in zip(coords2, point_rings)
        for (x, y), point in zip(ring_coords, ring_points)
    }
    triangulation = constrained_triangulate(face2d)
    faces = []
    for triangle in triangulation.geoms:
        tri = []
        for xy in list(triangle.exterior.coords)[:3]:
            key = (round(xy[0], 7), round(xy[1], 7))
            if key not in by_coord:
                raise ValueError("triangulation introduced a non-source vertex")
            tri.append(by_coord[key])
        if orientation < 0:
            tri.reverse()
        faces.append(tri)
    if not faces:
        raise ValueError("face triangulation produced no triangles")
    covered_area = sum(triangle.area for triangle in triangulation.geoms)
    if not math.isclose(covered_area, face2d.area, rel_tol=1e-9, abs_tol=1e-8):
        raise ValueError(
            f"triangulation does not cover polygon: {covered_area:.9f} of {face2d.area:.9f} m²"
        )
    return faces


def building_id(building: ET.Element) -> str:
    return build_m0.building_id(building)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / build_m0.SOURCE_RELATIVE)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/m1")
    parser.add_argument("--bbox", nargs=4, type=float, default=build_m0.DEFAULT_BBOX,
                        metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    parser.add_argument("--zoom", type=int, default=DEFAULT_ZOOM,
                        help="single zoom level (legacy; use --zooms for multiple levels)")
    parser.add_argument("--zooms", type=int, nargs="+",
                        help="zoom levels to generate in one CityGML pass")
    parser.add_argument("--require-measured-height", action="store_true",
                        help="restrict buildings to M0's non-null measuredHeight population")
    parser.add_argument("--building-ids", type=Path,
                        help="limit selection to one building ID per line (for matched comparisons)")
    parser.add_argument("--prefer-lod2", action="store_true",
                        help="prefer LOD2; fall back to the whole LOD1 solid if needed")
    parser.add_argument("--gltfpack", default="gltfpack",
                        help="gltfpack executable (e.g. PATH or an explicit path)")
    args = parser.parse_args()
    zooms = sorted(set(args.zooms or [args.zoom]))
    if not args.input.exists() and args.input == ROOT / build_m0.SOURCE_RELATIVE:
        build_m0.download_source(args.input)
    inputs = build_m0.source_files(args.input)
    digest = build_m0.input_digest(inputs)
    if len(inputs) == 1 and inputs[0].name == build_m0.SOURCE_RELATIVE.name and digest != build_m0.SOURCE_SHA256:
        raise SystemExit(f"Input SHA-256 mismatch: {digest}")
    for executable in ("gdaltransform", args.gltfpack):
        if shutil.which(executable) is None and not Path(executable).is_file():
            raise SystemExit(f"Missing required executable: {executable}")

    started = time.perf_counter()
    bbox = tuple(args.bbox)
    collection, _, _, srs_names, _ = build_m0.read_sources(inputs, bbox)
    building_ids = None
    if args.building_ids:
        requested = [line.strip() for line in args.building_ids.read_text(encoding="utf-8").splitlines()
                     if line.strip()]
        if len(requested) != len(set(requested)):
            raise SystemExit("Building ID allowlist contains duplicates")
        building_ids = set(requested)
    selected_tiles = {zoom: {} for zoom in zooms}
    selected_ids = set()
    selected_anchors = {}
    missing_measured_height = 0
    excluded_missing_measured_height = 0
    for feature in collection["features"]:
        ident = feature["properties"].get("buildingID")
        if not ident:
            raise SystemExit("M0-selected building is missing its stable ID")
        if building_ids is not None and ident not in building_ids:
            continue
        if feature["properties"].get("height") is None:
            if args.require_measured_height:
                excluded_missing_measured_height += 1
                continue
            missing_measured_height += 1
        from shapely.geometry import shape
        representative = shape(feature["geometry"]).representative_point()
        selected_ids.add(ident)
        for zoom in zooms:
            selected_tiles[zoom][ident] = tile_for(representative.x, representative.y, zoom)
        selected_anchors[ident] = (representative.x, representative.y)

    if building_ids is not None:
        missing_ids = building_ids - selected_ids
        if missing_ids:
            raise SystemExit(f"{len(missing_ids)} requested building IDs have no footprint in the bbox")

    del collection
    raw_buildings = {}
    lod2_read_errors = {}
    lod2_mesh_errors = {}
    failed_ids = set()
    coordinate_set = set()
    stats = Counter()
    for source in inputs:
        for _, element in ET.iterparse(source, events=("end",)):
            if element.tag != f"{{{B}}}Building":
                continue
            ident = building_id(element)
            if ident not in selected_ids:
                element.clear()
                continue
            if ident in raw_buildings or ident in failed_ids:
                raise SystemExit(f"Duplicate selected building ID: {ident} in {source}")
            candidates = {}
            lods = (2, 1) if args.prefer_lod2 and element.find(f"{{{B}}}lod2Solid") is not None else (1,)
            for lod in lods:
                try:
                    rings = read_solid(element, lod)
                except (ValueError, TypeError, OverflowError) as error:
                    if lod == 2:
                        lod2_read_errors[ident] = str(error)
                    continue
                candidates[lod] = rings
                for face in rings:
                    coordinate_set.update(face_points(face))
            if candidates:
                raw_buildings[ident] = candidates
                stats[f"source_buildings_with_lod{next(iter(candidates))}"] += 1
            else:
                failed_ids.add(ident)
            element.clear()
    stats["selected_buildings"] = len(selected_ids)
    stats["unreadable_solids"] = len(selected_ids) - len(raw_buildings)
    if srs_names != [EXPECTED_SRS]:
        raise SystemExit(f"Unexpected source srsName: {srs_names}")
    if not raw_buildings:
        raise SystemExit("No selected building solids found")

    tiles = sorted({tile for owners in selected_tiles.values() for tile in owners.values()})
    center_coords = {tile: tile_center(tile) + (0.0,) for tile in tiles}
    ordered_coords = sorted(coordinate_set)
    projection_started = time.perf_counter()
    transformed = project_points(ordered_coords + [center_coords[t] for t in tiles])
    transform_seconds = time.perf_counter() - projection_started
    projected = dict(zip(ordered_coords, transformed[:len(ordered_coords)]))
    origins = dict(zip(tiles, transformed[len(ordered_coords):]))
    z_deltas = [abs(projected[coord][2] - coord[2]) for coord in ordered_coords]

    tile_buildings = defaultdict(list)
    for owners in selected_tiles.values():
        for ident, tile in owners.items():
            if ident in raw_buildings:
                tile_buildings[tile].append((ident, raw_buildings[ident]))

    outdir = args.output_dir
    outdir.mkdir(parents=True, exist_ok=True)
    tile_metrics = []
    highest_lods = {}
    max_zoom = max(zooms)
    conversion_started = time.perf_counter()
    for tile, buildings in sorted(tile_buildings.items()):
        z, x, y = tile
        tile_dir = outdir / str(z) / str(x)
        tile_dir.mkdir(parents=True, exist_ok=True)
        obj_path = tile_dir / f"{y}.obj"
        glb_path = tile_dir / f"{y}.glb"
        origin = origins[tile]
        _, tile_lat = tile_center(tile)
        local_meter_scale = math.cos(math.radians(tile_lat))
        vertex_index = {}
        vertices = []
        faces = []
        face_count = 0
        buildings_written = 0
        lod_counts = Counter()
        for ident, candidates in buildings:
            for lod, rings in candidates.items():
                building_faces = []
                try:
                    for face in rings:
                        local_rings = [
                            [((x - origin[0]) * local_meter_scale, up - origin[2],
                              -(y - origin[1]) * local_meter_scale)
                             for x, y, up in (projected[coord] for coord in ring)]
                            for ring in face
                        ]
                        building_faces.extend(triangulate_face(local_rings))
                except ValueError as error:
                    if lod == 2:
                        lod2_mesh_errors.setdefault(ident, str(error))
                    continue
                break
            else:
                failed_ids.add(ident)
                continue
            if z == max_zoom:
                highest_lods[ident] = lod
            for triangle in building_faces:
                face = []
                for east, up, south in triangle:
                    # EPSG:3857 deltas scaled to local ground metres; +X east, +Y up, +Z south.
                    local = (east, up, south)
                    key = tuple(round(v, 6) for v in local)
                    if key not in vertex_index:
                        vertex_index[key] = len(vertices) + 1
                        vertices.append(key)
                    face.append(vertex_index[key])
                faces.append(face)
                face_count += 1
            buildings_written += 1
            lod_counts[lod] += 1
        if not faces:
            continue
        with obj_path.open("w", encoding="ascii") as obj:
            obj.write("# MuroranTiles M1 input mesh; coordinates are tile-local metres\n")
            for vx, vy, vz in vertices:
                obj.write(f"v {vx:.6f} {vy:.6f} {vz:.6f}\n")
            for a, b, c in faces:
                obj.write(f"f {a} {b} {c}\n")
        subprocess.run([args.gltfpack, "-i", str(obj_path), "-o", str(glb_path), "-noq"], check=True)
        tile_metrics.append({
            "zxy": list(tile), "buildings": buildings_written, "faces_triangles": face_count,
            "vertices": len(vertices), "buildings_by_lod": dict(lod_counts),
            "origin_epsg3857_xyz_m": [round(v, 4) for v in origin],
            "obj_bytes": obj_path.stat().st_size, "glb_bytes": glb_path.stat().st_size,
            "glb_sha256": hashlib.sha256(glb_path.read_bytes()).hexdigest(),
        })
    conversion_seconds = time.perf_counter() - conversion_started
    if not highest_lods:
        raise SystemExit(f"No valid buildings at data z{max_zoom}")
    terrain_anchor_samples = []
    base_elevations = []
    solid_heights = []
    for ident, lod in sorted(highest_lods.items()):
        elevations = [point[2] for face in raw_buildings[ident][lod] for point in face_points(face)]
        low, high = min(elevations), max(elevations)
        base_elevations.append(low)
        solid_heights.append(high - low)
        terrain_anchor_samples.append({"building_id": ident, "lon": selected_anchors[ident][0],
                                       "lat": selected_anchors[ident][1], "base_z_m": low})
    lod2_errors = lod2_read_errors | lod2_mesh_errors
    sizes = [row["glb_bytes"] for row in tile_metrics]
    ordered_sizes = sorted(sizes)
    zoom_metrics = []
    for zoom in zooms:
        level_rows = [row for row in tile_metrics if row["zxy"][0] == zoom]
        level_sizes = [row["glb_bytes"] for row in level_rows]
        ordered_level_sizes = sorted(level_sizes)
        zoom_metrics.append({
            "zoom": zoom,
            "tile_count": len(level_rows),
            "buildings": sum(row["buildings"] for row in level_rows),
            "glb_bytes_total": sum(level_sizes),
            "glb_tile_bytes_median_p95_max": [
                statistics.median(level_sizes),
                ordered_level_sizes[max(0, math.ceil(0.95 * len(ordered_level_sizes)) - 1)],
                max(level_sizes),
            ] if level_sizes else None,
        })
    metrics = {
        "experiment": "M1 building solids to plain GLB per XYZ tile",
        "input_path": str(args.input), "input_files": len(inputs),
        "input_bytes": sum(source.stat().st_size for source in inputs),
        "input_sha256": digest, "srs_names": srs_names,
        "target_crs": TARGET_CRS, "source_z_preservation_max_abs_delta_m": max(z_deltas),
        "bbox_wsen": bbox, "zoom": max(zooms), "zoom_levels": zooms,
        "selected_buildings": stats["selected_buildings"],
        "selected_id_allowlist_count": len(building_ids) if building_ids is not None else None,
        "selected_id_allowlist_sha256": hashlib.sha256(
            "\n".join(sorted(building_ids)).encode("utf-8")
        ).hexdigest() if building_ids is not None else None,
        "buildings_with_lod1": stats["source_buildings_with_lod1"],
        "buildings_with_lod2": stats["source_buildings_with_lod2"],
        "unreadable_solids": stats["unreadable_solids"], "geometry_failures": len(failed_ids),
        "rendered_buildings_by_lod_at_max_zoom": dict(Counter(highest_lods.values())),
        "lod2_fallback_at_max_zoom": sum(highest_lods.get(ident) == 1 for ident in lod2_errors),
        "lod2_rejected_buildings": lod2_errors,
        **({"missing_lod1": stats["unreadable_solids"]} if not args.prefer_lod2 else {}),
        "missing_m0_measuredHeight": missing_measured_height,
        "excluded_missing_m0_measuredHeight": excluded_missing_measured_height,
        "population_rule": "M0 measuredHeight present" if args.require_measured_height else "all M0-selected buildings",
        "building_base_z_m_min_median_max": [
            min(base_elevations), statistics.median(base_elevations), max(base_elevations)
        ] if base_elevations else None,
        ("solid_height_m_min_median_max" if args.prefer_lod2 else "lod1_solid_height_m_min_median_max"): [
            min(solid_heights), statistics.median(solid_heights), max(solid_heights)
        ] if solid_heights else None,
        "unique_source_vertices": len(ordered_coords), "tiles": tile_metrics,
        "terrain_anchor_samples": terrain_anchor_samples,
        "zoom_metrics": zoom_metrics,
        "tile_count": len(tile_metrics), "glb_bytes_total": sum(sizes),
        "glb_tile_bytes_median_p95_max": [
            statistics.median(sizes), ordered_sizes[max(0, math.ceil(0.95 * len(ordered_sizes)) - 1)], max(sizes)
        ] if sizes else None,
        "projection_seconds": round(transform_seconds, 3),
        "glb_conversion_seconds": round(conversion_seconds, 3),
        "pipeline_seconds_including_extract_and_projection": round(time.perf_counter() - started, 3),
        "tools": {
            "python": sys.version.split()[0], "shapely": __import__("shapely").__version__,
            "gdal": subprocess.run(["gdaltransform", "--version"], capture_output=True,
                                   text=True, check=False).stdout.strip(),
            "gltfpack": subprocess.run([args.gltfpack, "-v"], capture_output=True,
                                       text=True, check=False).stdout.strip(),
        },
        "gltf_axis": "+X east, +Y up, +Z south; right-handed; units metres",
        "tile_origin": "projected centre of the owning Web Mercator XYZ tile in EPSG:3857; horizontal local deltas are scaled by cos(tile-centre latitude) to ground metres",
        "mago3dtiler_reference": "https://github.com/Gaia3D/mago-3d-tiler",
    }
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps({
        "selected_buildings": metrics["selected_buildings"],
        "geometry_failures": metrics["geometry_failures"],
        "zoom_metrics": metrics["zoom_metrics"],
        "projection_seconds": metrics["projection_seconds"],
        "glb_conversion_seconds": metrics["glb_conversion_seconds"],
    }, indent=2))


if __name__ == "__main__":
    main()
