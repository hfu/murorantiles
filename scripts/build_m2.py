#!/usr/bin/env python3
"""Build first B/C/D GLB size variants from the fixed M1 tile meshes."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import statistics
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
M1_DIR = ROOT / "build/m1"
M0_DIR = ROOT / "build/m0"


def version(command: list[str]) -> str:
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    return (result.stdout or result.stderr).strip().splitlines()[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=M1_DIR)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/m2")
    parser.add_argument("--m0-dir", type=Path, default=M0_DIR,
                        help="MVT MBTiles and metrics used for the A reference")
    parser.add_argument("--gltfpack", default="gltfpack")
    parser.add_argument("--gltf-pipeline", default="gltf-pipeline")
    parser.add_argument("--position-bits", type=int, default=14)
    args = parser.parse_args()
    args.input_dir = args.input_dir.resolve()
    args.output_dir = args.output_dir.resolve()
    args.m0_dir = args.m0_dir.resolve()
    inputs = sorted(args.input_dir.rglob("*.glb"))
    if not inputs:
        raise SystemExit(f"No M1 GLB tiles in {args.input_dir}; run scripts/build_m1.py first")
    for command in (args.gltfpack, args.gltf_pipeline):
        if shutil.which(command) is None and not Path(command).is_file():
            raise SystemExit(f"Missing required executable: {command}")
    m0_metrics_path = args.m0_dir / "metrics.json"
    m0_mbtiles_path = args.m0_dir / "muroran-m0.mbtiles"
    if not m0_metrics_path.exists() or not m0_mbtiles_path.exists():
        raise SystemExit("M0 metrics/MBTiles are required for the Variant A reference")

    outdir = args.output_dir
    variants = {name: [] for name in ("B", "C", "D")}
    elapsed = {name: 0.0 for name in variants}
    for source in inputs:
        relative = source.relative_to(args.input_dir)
        out_b = outdir / "B" / relative
        out_c = outdir / "C" / relative
        out_d = outdir / "D" / relative
        for target in (out_b, out_c, out_d):
            target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, out_b)

        started = time.perf_counter()
        subprocess.run([
            args.gltfpack, "-i", str(source), "-o", str(out_c),
            "-vp", str(args.position_bits), "-c",
        ], check=True, capture_output=True, text=True)
        elapsed["C"] += time.perf_counter() - started

        started = time.perf_counter()
        subprocess.run([
            args.gltf_pipeline, "-i", str(source), "-o", str(out_d), "-d",
            "--draco.quantizePositionBits", str(args.position_bits),
        ], check=True, capture_output=True, text=True)
        elapsed["D"] += time.perf_counter() - started

        for variant, path in (("B", out_b), ("C", out_c), ("D", out_d)):
            variants[variant].append({
                "zxy": [int(v) for v in relative.with_suffix("").parts[-3:]],
                "path": str(path.relative_to(ROOT)),
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            })

    with m0_metrics_path.open(encoding="utf-8") as f:
        m0 = json.load(f)
    with (args.input_dir / "metrics.json").open(encoding="utf-8") as f:
        m1 = json.load(f)
    import sqlite3
    with sqlite3.connect(m0_mbtiles_path) as db:
        a_sizes = [r[0] for r in db.execute("SELECT length(tile_data) FROM tiles")]

    summary = {}
    for variant, rows in variants.items():
        sizes = [row["bytes"] for row in rows]
        summary[variant] = {
            "tile_count": len(rows), "total_bytes": sum(sizes),
            "tile_bytes_median_p95_max": [
                statistics.median(sizes), sizes[max(0, math.ceil(0.95 * len(sizes)) - 1)], max(sizes)
            ],
            "conversion_seconds": round(elapsed[variant], 3) if variant != "B" else None,
            "tiles": rows,
        }
    metrics = {
        "experiment": "M2 ABCD payload comparison",
        "status": "payload comparison generated; PMTiles packaging and GPU/frame measurements remain open",
        "input_m1_metrics": str((args.input_dir / "metrics.json").relative_to(ROOT)),
        "m0_variant_A": {
            "archive_bytes": m0["pmtiles_size_bytes"], "tile_count": m0["mvt_tiles"],
            "tile_payload_bytes_median_p95_max": m0["tile_size_bytes_median_p95_max"],
            "tile_payload_bytes_total": sum(a_sizes), "selected_buildings": m0["selected_buildings"],
            "missing_measuredHeight": m0["missing_height"],
        },
        "B_C_D": summary,
        "terrain_anchor_samples": m1.get("terrain_anchor_samples", []),
        "tools": {
            "gltfpack": version([args.gltfpack, "-v"]),
            "gltf_pipeline": version([args.gltf_pipeline, "--version"]),
        },
        "configuration": {
            "position_quantization_bits_for_C_and_D": args.position_bits,
            "C_meshopt": "gltfpack -vp N -c (quantization + EXT_meshopt_compression)",
            "D_draco": "gltf-pipeline -d --draco.quantizePositionBits N",
            "tile_ownership": "same four M1 z16 GLB tiles; complete buildings owned by footprint representative point",
        },
        "caveats": [
            f"A is M0 LOD0 footprint extrusion for {m0['selected_buildings']} selected buildings with {m0['missing_height']} missing measuredHeight values; B/C/D are LOD1 solids for {m1['selected_buildings']} selected buildings.",
            "Matched A and B/C/D use the same building IDs, but A uses LOD0 footprints and an LOD1 Z extent; it does not reproduce the LOD1 surfaces.",
            "MVT uses a terrain-relative zero base while GLB retains source absolute Z; the project owner confirms no datum correction is needed, but terrain residuals are not measured.",
            "A's Tippecanoe tiles clip/duplicate footprints at tile boundaries; B/C/D store each whole building once in its owner tile.",
            "Only B/C/D payload file sizes are compared here. Their PMTiles archive size and HTTP range behavior are not measured yet.",
            "HTTP wire bytes, GPU upload time, frame time, and terrain/base-Z agreement are not measured; browser display is a visual sanity check, not a quality assessment.",
        ],
    }
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
