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


def manifest_path(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=M1_DIR)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/m2")
    parser.add_argument("--m0-dir", type=Path,
                        help="optional MVT MBTiles and metrics for historical A comparisons")
    parser.add_argument("--gltfpack", default="gltfpack")
    parser.add_argument("--gltf-pipeline", default="gltf-pipeline")
    parser.add_argument("--position-bits", type=int, default=14)
    parser.add_argument("--variants", nargs="+", choices=("B", "C", "D"),
                        default=("B", "C", "D"))
    args = parser.parse_args()
    args.input_dir = args.input_dir.resolve()
    args.output_dir = args.output_dir.resolve()
    args.m0_dir = args.m0_dir.resolve() if args.m0_dir else None
    inputs = sorted(args.input_dir.rglob("*.glb"))
    if not inputs:
        raise SystemExit(f"No M1 GLB tiles in {args.input_dir}; run scripts/build_m1.py first")
    commands = {"C": args.gltfpack, "D": args.gltf_pipeline}
    for name in args.variants:
        command = commands.get(name)
        if command is None:
            continue
        if shutil.which(command) is None and not Path(command).is_file():
            raise SystemExit(f"Missing required executable: {command}")
    m0 = None
    a_sizes = None
    if args.m0_dir:
        m0_metrics_path = args.m0_dir / "metrics.json"
        m0_mbtiles_path = args.m0_dir / "muroran-m0.mbtiles"
        if not m0_metrics_path.exists() or not m0_mbtiles_path.exists():
            raise SystemExit("MVT metrics/MBTiles are required when --m0-dir is supplied")
        with m0_metrics_path.open(encoding="utf-8") as f:
            m0 = json.load(f)
        import sqlite3
        with sqlite3.connect(m0_mbtiles_path) as db:
            a_sizes = [r[0] for r in db.execute("SELECT length(tile_data) FROM tiles")]

    outdir = args.output_dir
    variants = {name: [] for name in args.variants}
    elapsed = {name: 0.0 for name in variants}
    for source in inputs:
        relative = source.relative_to(args.input_dir)
        out_b = outdir / "B" / relative
        out_c = outdir / "C" / relative
        out_d = outdir / "D" / relative
        for target in (out_b, out_c, out_d):
            target.parent.mkdir(parents=True, exist_ok=True)
        if "B" in variants:
            shutil.copyfile(source, out_b)
        if "C" in variants:
            started = time.perf_counter()
            subprocess.run([
                args.gltfpack, "-i", str(source), "-o", str(out_c),
                "-vp", str(args.position_bits), "-c",
            ], check=True, capture_output=True, text=True)
            elapsed["C"] += time.perf_counter() - started
        if "D" in variants:
            started = time.perf_counter()
            subprocess.run([
                args.gltf_pipeline, "-i", str(source), "-o", str(out_d), "-d",
                "--draco.quantizePositionBits", str(args.position_bits),
            ], check=True, capture_output=True, text=True)
            elapsed["D"] += time.perf_counter() - started

        for variant in variants:
            path = {"B": out_b, "C": out_c, "D": out_d}[variant]
            variants[variant].append({
                "zxy": [int(v) for v in relative.with_suffix("").parts[-3:]],
                "path": manifest_path(path),
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            })

    with (args.input_dir / "metrics.json").open(encoding="utf-8") as f:
        m1 = json.load(f)

    summary = {}
    for variant, rows in variants.items():
        sizes = [row["bytes"] for row in rows]
        ordered_sizes = sorted(sizes)
        summary[variant] = {
            "tile_count": len(rows), "total_bytes": sum(sizes),
            "tile_bytes_median_p95_max": [
                statistics.median(sizes), ordered_sizes[max(0, math.ceil(0.95 * len(ordered_sizes)) - 1)], max(sizes)
            ],
            "conversion_seconds": round(elapsed[variant], 3) if variant != "B" else None,
            "tiles": rows,
        }
    metrics = {
        "experiment": "MuroranTiles GLB payload build",
        "status": "GLB payloads generated; PMTiles packaging and browser rendering are separate steps",
        "input_m1_metrics": manifest_path(args.input_dir / "metrics.json"),
        "B_C_D": summary,
        "terrain_anchor_samples": m1.get("terrain_anchor_samples", []),
        "tools": {},
        "configuration": {
            "position_quantization_bits_for_C_and_D": args.position_bits,
            "C_meshopt": "gltfpack -vp N -c (quantization + EXT_meshopt_compression)",
            "D_draco": "gltf-pipeline -d --draco.quantizePositionBits N",
            "tile_ownership": "same M1 XYZ tiles; complete buildings owned by footprint representative point",
        },
        "caveats": [
            "D stores each complete LOD1 building in its deterministic owner XYZ tile.",
            "HTTP wire bytes, GPU upload time, frame time, and terrain/base-Z agreement are measured separately from this conversion step.",
        ],
    }
    if "C" in variants:
        metrics["tools"]["gltfpack"] = version([args.gltfpack, "-v"])
    if "D" in variants:
        metrics["tools"]["gltf_pipeline"] = version([args.gltf_pipeline, "--version"])
    if m0:
        metrics["m0_variant_A"] = {
            "archive_bytes": m0["pmtiles_size_bytes"], "tile_count": m0["mvt_tiles"],
            "tile_payload_bytes_median_p95_max": m0["tile_size_bytes_median_p95_max"],
            "tile_payload_bytes_total": sum(a_sizes), "selected_buildings": m0["selected_buildings"],
            "missing_measuredHeight": m0["missing_height"],
        }
        metrics["caveats"].append(
            f"A is an MVT control for {m0['selected_buildings']} selected buildings; it is included for comparison only."
        )
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps({
        "D": {
            key: metrics["B_C_D"]["D"][key]
            for key in ("tile_count", "total_bytes", "tile_bytes_median_p95_max", "conversion_seconds")
        } if "D" in metrics["B_C_D"] else None,
        "C": {
            key: metrics["B_C_D"]["C"][key]
            for key in ("tile_count", "total_bytes", "tile_bytes_median_p95_max", "conversion_seconds")
        } if "C" in metrics["B_C_D"] else None,
    }, indent=2))


if __name__ == "__main__":
    main()
