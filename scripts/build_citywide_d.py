#!/usr/bin/env python3
"""Build the D-only Muroran citywide PMTiles product from official building GML."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from tempfile import mkdtemp

from build_m0 import input_digest


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/raw/plateau-01205-muroran-2022-v4/udx/bldg"
# Combined digest of the 100 CRC-verified building files in E013.
DEFAULT_INPUT_SHA256 = "260aaf0bfa2edd66b8933d0491aa070083127834652c099bdef5c80336f22b2d"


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
    parser.add_argument("--package-zooms", nargs="+", type=int,
                        help="zoom levels included in PMTiles; defaults to all built levels")
    parser.add_argument("--gltfpack", default="gltfpack")
    parser.add_argument("--gltf-pipeline", default="gltf-pipeline")
    args = parser.parse_args()
    input_dir = args.input.resolve()
    output_dir = args.output_dir.resolve()
    archive = args.archive.resolve()
    data_manifest = args.data_manifest.resolve()
    started = time.perf_counter()
    zooms = sorted(set(args.zooms))
    package_zooms = sorted(set(args.package_zooms or zooms))
    if not set(package_zooms).issubset(zooms):
        parser.error("--package-zooms must be a subset of --zooms")

    if input_dir == DEFAULT_INPUT.resolve():
        sources = sorted(input_dir.glob("*_bldg_6697_op.gml"))
        if not sources:
            run([
                sys.executable, "scripts/fetch_muroran_buildings.py",
                "--output", str(input_dir),
            ])
            sources = sorted(input_dir.glob("*_bldg_6697_op.gml"))
        if len(sources) != 100 or input_digest(sources) != DEFAULT_INPUT_SHA256:
            parser.error(f"Incomplete or changed official Muroran cache at {input_dir}. "
                         "Restore the 100 official files or use --input with a separate sample.")

    output_dir.mkdir(parents=True, exist_ok=True)
    run_dir = Path(mkdtemp(prefix="run-", dir=output_dir))
    m1_dir = run_dir / "m1"
    m2_dir = run_dir / "d"
    run([
        sys.executable, "scripts/build_m1.py",
        "--input", str(input_dir), "--output-dir", str(m1_dir),
        "--bbox", *(str(value) for value in args.bbox),
        "--zooms", *(str(value) for value in zooms),
        "--gltfpack", args.gltfpack,
    ])
    run([
        sys.executable, "scripts/build_m2.py",
        "--input-dir", str(m1_dir), "--output-dir", str(m2_dir),
        "--variants", "D", "--gltf-pipeline", args.gltf_pipeline,
    ])
    m1_metrics_path = m1_dir / "metrics.json"
    metrics_path = m2_dir / "metrics.json"
    m1 = json.loads(m1_metrics_path.read_text(encoding="utf-8"))
    d = json.loads(metrics_path.read_text(encoding="utf-8"))["B_C_D"]["D"]
    expected = {tuple(row["zxy"]) for row in m1["tiles"]}
    encoded = {tuple(row["zxy"]) for row in d["tiles"]}
    if expected != encoded:
        raise SystemExit("Draco output does not match the M1 tile list")
    if not set(package_zooms).issubset({z for z, _, _ in expected}):
        raise SystemExit("A requested archive zoom has no tiles")

    run([
        sys.executable, "scripts/package_m2_pmtiles.py",
        "--input-dir", str(m2_dir / "D"), "--output", str(archive),
        "--metrics", str(metrics_path),
        "--m1-metrics", str(m1_metrics_path),
        "--mbtiles", str(run_dir / "tiles.mbtiles"),
        "--data-manifest", str(data_manifest),
        "--zooms", *(str(value) for value in package_zooms),
    ])

    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    metrics["workflow"] = {
        "script": "scripts/build_citywide_d.py",
        "zooms": zooms,
        "package_zooms": package_zooms,
        "run_dir": str(run_dir),
        "pipeline_seconds_including_fetch_and_package": round(time.perf_counter() - started, 3),
        "archive": str(archive.relative_to(ROOT)) if archive.is_relative_to(ROOT) else str(archive),
        "data_manifest": str(data_manifest.relative_to(ROOT)) if data_manifest.is_relative_to(ROOT) else str(data_manifest),
    }
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metrics["workflow"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
