# MuroranTiles

**Compact 3D buildings in everyday map tiles.**
Make space.

MuroranTiles packages Draco-compressed GLB building geometry in ordinary XYZ-addressed PMTiles and renders it with MapLibre GL JS. It is a small proposal for publishing citywide 3D buildings without operating a specialized 3D tile server.

## Muroran D proposal

The current review build contains 55,906 PLATEAU LOD1 buildings in four data zoom tiers. z12 remains an experiment control and is excluded from the product archive.

| Tier | Tiles | GLB payload | Purpose |
| --- | ---: | ---: | --- |
| z13 | 13 | 1.66 MiB | Overview |
| z14 | 38 | 1.89 MiB | Mid zoom |
| z15 | 114 | 2.18 MiB | Detail |
| z16 | 369 | 2.61 MiB | Highest data zoom |
| Archive | 534 | 8.34 MiB | Single PMTiles v3 file |

Below display zoom 13, the viewer shows bvmap's 2D context alone. At z13 the buildings are fully transparent; they fade linearly to full opacity at z13.8. Data tiers z13–16 serve display zooms 13–16, and z16 is reused through display z22. Browser review across z13–22 found z18 to be the more useful display cap: z22 works, but only magnifies the same geometry. The map keeps center, zoom, pitch and bearing in the URL hash.

Why Draco GLB in PMTiles? Draco compresses full mesh geometry, GLB is a common glTF container, and PMTiles packages standard XYZ-addressed tiles in one static range-readable archive. Together they deliver full LOD1 surfaces without a dedicated 3D tile server. In the measured z16 Muroran comparison, D was 21.84% smaller than the MVT archive, but A used footprint extrusion while D carried LOD1 solids. This result is specific to this dataset and zoom.

The GLB contains merged geometry, with no per-building IDs or semantic attributes. Cesium may be able to read the same standard GLB payloads; that path has not been verified.

## Build and view

Requirements: Python 3.9+, GEOS 3.10+ with `geos-config`, GDAL with `gdaltransform`, gltfpack 0.19, gltf-pipeline 4.3.x, and the PMTiles CLI. Install the pinned Python dependency, then put the executables on PATH or pass their paths:

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build_citywide_d.py \
  --gltfpack /path/to/gltfpack \
  --gltf-pipeline /path/to/gltf-pipeline
python3 scripts/serve_demo.py
```

Open http://127.0.0.1:8000/docs/. The build fetches only the official Muroran building GML members when absent, generates requested zooms in one CityGML pass, creates D/Draco GLBs, packages and verifies PMTiles, and writes the map tile index. Source GML and intermediate files stay under ignored data/ and build/ paths. The static product page is docs/citywide.html; the archive is docs/muroran-citywide.pmtiles.

The production script builds data zooms 13–16 by default. Use --zooms to select generated levels; --package-zooms can keep experiment controls out of the product archive. The archive contains PMTiles v3 tile type Unknown (0), no extra PMTiles tile compression, and a JSON metadata identifier for the GLB payload convention. It is not a PMTiles specification extension.

## Hosting

The current archive is 8.34 MiB, so GitHub Pages is suitable for this Muroran prototype. Measure archive growth and delivery load before selecting a host for a larger city such as Sapporo. Source Cooperative or Stars Martin remain options if the archive outgrows static Pages hosting.

## Project notes

- The product site presents D only. A/MVT and the ABCD comparison remain in the experiment history; the project will not keep rebuilding A as a product.
- Project materials use CC0 1.0. PLATEAU source data has separate terms and requires attribution.
- The Mapterhorn Japan Bridge elevation layer is used through Stars XYZ/TileJSON, not a browser-side PMTiles DEM client.
- Mago3DTiler was studied as an open-source reference; no source was copied. Future reuse will include acknowledgement and license handling.

Detailed measurements and limits: [Experiments](documents/experiments.md). Durable choices: [Decisions](documents/decisions.md). System outline: [Architecture](documents/architecture.md). [AGENTS.md](AGENTS.md) records contributor guidance.
