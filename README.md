# MuroranTiles

**3D buildings in ordinary map tiles.**
Make space.

MuroranTiles puts Draco-compressed GLB buildings in ordinary XYZ-addressed PMTiles. MapLibre GL JS draws them. No dedicated 3D tile server is needed.

## Muroran D proposal

The current build has 55,906 PLATEAU LOD1 buildings in four data tiers. z12 is an experiment control. It is not in the product archive.

| Tier | Tiles | GLB payload | Purpose |
| --- | ---: | ---: | --- |
| z13 | 13 | 1.66 MiB | Overview |
| z14 | 38 | 1.89 MiB | Mid zoom |
| z15 | 114 | 2.18 MiB | Detail |
| z16 | 369 | 2.61 MiB | Highest data zoom |
| Archive | 534 | 8.34 MiB | Single PMTiles v3 file |

Display zoom and data zoom are separate:

| Display zoom | What the viewer shows | Building data |
| --- | --- | --- |
| Below z13 | bvmap 2D only | None |
| z13–13.8 | Buildings fade in | z13 |
| z13.8–16 | Full-opacity 3D buildings | Matching z13–16 tier |
| Above z16 through z22 | Same buildings enlarged | Reuses z16 |

The highest data zoom is **z16**. Its measured horizontal displacement bound is 2.6 cm: 0.12 CSS px at display z18 and 1.88 px at z22. The viewer reuses z16 through z22. This allows a closer flight but adds no detail. The display cap is z22. The URL hash stores the map view.

## Why this approach looks promising

- It uses common formats: GLB/glTF meshes and a PMTiles v3 XYZ archive. No new mesh codec or tile server.
- In the matched z16 Muroran test, D was 21.84% smaller than A. A used LOD0 footprint extrusion; D used LOD1 solids. This is a useful result for Muroran, not a like-for-like geometry test or a general rule.
- The archive is 8.34 MiB. Its GLBs keep shape and placement, not building IDs or other attributes.
- A small MapLibre custom layer uses the map's WebGL2 context and Three.js's glTF and Draco loaders. It keeps the old tier visible while the next tier loads.
- The tour has landmark, railway and City Hall scenes. Path shows the estimated camera trace in the air as the tour plays. The City Hall roof is not a physical landing: exact contact needs z24.6 in the checked view, above the z22 cap. Map input stops playback.

The basemap is `bvmap-koicha-nightsky` from stars.optgeo.org. The viewer loads the full selected zoom tier. It does not yet request only tiles in view. GPU upload time and sustained frame rate are not measured.

Each PMTiles v3 `Unknown` tile holds standard GLB bytes. A metadata field names this MuroranTiles convention. It does not extend the PMTiles spec. Cesium support is untested.

The camera-plan controls and shipyard pacing take cues from [dwg7/dorayaki](https://github.com/dwg7/dorayaki). The Muroran routes use MapLibre and local data.

## Build and view

Requirements: Python 3.9+, GEOS 3.10+ (`geos-config`), GDAL (`gdaltransform`), gltfpack 0.19, gltf-pipeline 4.3.x, and the PMTiles CLI. Install the Python dependency. Put the tools on `PATH` or pass their paths:

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build_citywide_d.py \
  --gltfpack /path/to/gltfpack \
  --gltf-pipeline /path/to/gltf-pipeline
python3 scripts/serve_demo.py
```

Open http://127.0.0.1:8000/docs/. The build fetches official Muroran building GML files when needed. It creates the requested tiers, writes Draco GLBs, packages PMTiles and checks the archive. Source data and intermediates stay under ignored `data/` and `build/`. The page is `docs/citywide.html`; the archive is `docs/muroran-citywide.pmtiles`.

The build defaults to data zooms 13–16. Use `--zooms` to choose levels and `--package-zooms` to omit experiment tiers. The archive uses PMTiles v3 tile type Unknown (0), with no extra tile compression. Its metadata identifies the GLB payload convention.

## Hosting

The archive is 8.34 MiB. GitHub Pages can host this Muroran build. Measure size and delivery before choosing a host for a larger city such as Sapporo. Source Cooperative and Stars Martin remain options.

## Project notes

- The product site presents D only. A/MVT and the ABCD comparison remain in the experiment history; the project will not keep rebuilding A as a product.
- Project materials use CC0 1.0. PLATEAU source data has separate terms and requires attribution.
- The Mapterhorn Japan Bridge elevation layer is used through Stars XYZ/TileJSON, not a browser-side PMTiles DEM client.
- Mago3DTiler was studied as an open-source reference; no source was copied. Future reuse will include acknowledgement and license handling.

Detailed measurements and limits: [Experiments](documents/experiments.md). Durable choices: [Decisions](documents/decisions.md). System outline: [Architecture](documents/architecture.md). The current dependency inventory and reduction candidates are in the [software bill of materials](documents/software-bill-of-materials.md); the unpublished [LinkedIn draft](documents/linkedin-draft.md) is for review only. [AGENTS.md](AGENTS.md) records contributor guidance.
