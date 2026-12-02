#!/usr/bin/env python3
"""Build the D-only Muroran citywide PMTiles product from official building GML."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/raw/plateau-01205-muroran-2022-v4/udx/bldg"


def run(command: list[str]) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/muroran-d")
    parser.add_argument("--archive", type=Path, default=ROOT / "docs/muroran-citywide.pmtiles")
    parser.add_argument("--data-manifest", type=Path, default=ROOT / "docs/muroran-citywide-data.json")
    parser.add_argument("--bbox", nargs=4, type=float, default=(140.8, 42.2, 141.2, 42.5))
    parser.add_argument("--zooms", nargs="+", type=int, default=(13, 14, 15, 16))
    parser.add_argument("--package-zooms", nargs="+", type=int, default=(13, 14, 15, 16),
                        help="zoom levels included in PMTiles; unselected built levels remain controls")
    parser.add_argument("--gltfpack", default="gltfpack")
    parser.add_argument("--gltf-pipeline", default="gltf-pipeline")
    args = parser.parse_args()
    input_dir = args.input.resolve()
    output_dir = args.output_dir.resolve()
    archive = args.archive.resolve()
    data_manifest = args.data_manifest.resolve()
    started = time.perf_counter()

    if not input_dir.is_dir() or not any(input_dir.glob("*.gml")):
        run([
            sys.executable, "scripts/fetch_muroran_buildings.py",
            "--output", str(input_dir),
        ])

    m1_dir = output_dir / "m1"
    m2_dir = output_dir / "d"
    run([
        sys.executable, "scripts/build_m1.py",
        "--input", str(input_dir), "--output-dir", str(m1_dir),
        "--bbox", *(str(value) for value in args.bbox),
        "--zooms", *(str(value) for value in sorted(set(args.zooms))),
        "--gltfpack", args.gltfpack,
    ])
    run([
        sys.executable, "scripts/build_m2.py",
        "--input-dir", str(m1_dir), "--output-dir", str(m2_dir),
        "--variants", "D", "--gltf-pipeline", args.gltf_pipeline,
    ])
    run([
        sys.executable, "scripts/package_m2_pmtiles.py",
        "--input-dir", str(m2_dir / "D"), "--output", str(archive),
        "--metrics", str(m2_dir / "metrics.json"),
        "--m1-metrics", str(m1_dir / "metrics.json"),
        "--data-manifest", str(data_manifest),
        "--zooms", *(str(value) for value in sorted(set(args.package_zooms))),
    ])

    metrics_path = m2_dir / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    metrics["workflow"] = {
        "script": "scripts/build_citywide_d.py",
        "zooms": sorted(set(args.zooms)),
        "package_zooms": sorted(set(args.package_zooms)),
        "pipeline_seconds_including_fetch_and_package": round(time.perf_counter() - started, 3),
        "archive": str(archive.relative_to(ROOT)) if archive.is_relative_to(ROOT) else str(archive),
        "data_manifest": str(data_manifest.relative_to(ROOT)) if data_manifest.is_relative_to(ROOT) else str(data_manifest),
    }
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metrics["workflow"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
