# MuroranTiles

**3D buildings in ordinary map tiles.**

MuroranTiles puts Draco-compressed GLB buildings in ordinary XYZ-addressed PMTiles. MapLibre GL JS draws them. No dedicated 3D tile server is needed.

The [MLT v2 experiment](https://hfu.github.io/murorantiles/mlt/) shows Muroran and nine LOD2 buildings around Sapporo TV Tower. See [E051](documents/experiments.md#e051--textured-sapporo-tv-tower-and-a-pages-entry-point) for the textured comparison.

- [Explore Muroran](docs/citywide.html)
- [Sapporo Murorantiles](docs/sapporo-sample/review.html)

## Muroran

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

## Sapporo

The full-city z16 archive has 55,906 PLATEAU buildings and 2,332 tiles. It is hosted at Source Cooperative. The viewer requests tiles in the map view plus a one-tile margin. The archive is **43.60 MiB**; see the [release record](documents/experiments.md#2026-12-08--sapporo-full-city-texture-release).

The tour links the Clock Tower, TV Tower, Odori Park, Red Brick Office, Sapporo Station and an Asahiyama panorama. It plays with Michiyuki. The [TV Tower detail sample](docs/sapporo-sample/tv-tower.html) keeps one LOD2 building in a tiny local archive.

The earlier 55-tile downtown map remains available with `?city=sapporo&area=downtown`. It covers 14,067 buildings, including 1,252 LOD2 solids. The 42,006-building corridor and downtown size comparisons remain in [E023](documents/experiments.md#e023--downtown-sapporo-and-the-matched-mvt-control) and [E026](documents/experiments.md#e026--central-to-south-sapporo-size-comparison). The official V3 tower leaf examined contained LOD1/2 features, despite its LOD3 label; see [E029](documents/experiments.md#e029--official-sapporo-tv-tower-detail-sample).

## What D delivers

- It uses common formats: GLB/glTF meshes and a PMTiles v3 XYZ archive. No new mesh codec or tile server.
- In the matched z16 Muroran test, D was 21.84% smaller than A. A used LOD0 footprint extrusion; D used LOD1 solids. The two tests report size for their respective geometry and attribute choices.
- GLBs keep shape and placement. The tiles carry no per-building attributes.
- A small MapLibre custom layer uses the map's WebGL2 context and Three.js's glTF and Draco loaders. It keeps the old tier visible while the next tier loads.
- Muroran tours cover landmarks, the main line and Higashi-Muroran streets. Path traces the camera in the air. Map input stops playback.

The basemap is `bvmap-koicha-nightsky` from stars.optgeo.org. Muroran loads a selected full zoom tier; Sapporo requests the visible tile set with a one-tile margin. GPU upload time and sustained frame rate are not measured.

Each PMTiles v3 `Unknown` tile holds standard GLB bytes. A metadata field names this MuroranTiles convention. It does not extend the PMTiles spec. Cesium support is untested.

The camera-plan controls and shipyard pacing take cues from [dwg7/dorayaki](https://github.com/dwg7/dorayaki). The Muroran routes use MapLibre and local data.

## Build and view

Requirements: Python 3.9+, GEOS 3.10+ (`geos-config`), GDAL (`gdaltransform`), gltfpack (meshoptimizer v0.19), gltf-pipeline 4.3.x, and the PMTiles CLI. Install the Python dependency. Put the tools on `PATH` or pass their paths:

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build_citywide_d.py \
  --gltfpack /path/to/gltfpack \
  --gltf-pipeline /path/to/gltf-pipeline
python3 scripts/serve_demo.py
```

Open [the local demo](http://127.0.0.1:8000/docs/). The build fetches official Muroran building GML files when needed. It creates the requested tiers, writes Draco GLBs, packages PMTiles and checks the archive. Source data and intermediates stay under ignored `data/` and `build/`. The page is `docs/citywide.html`; the archive is `docs/muroran-citywide.pmtiles`.

The build defaults to data zooms 13–16. Use `--zooms` to choose levels and `--package-zooms` to omit experiment tiers. Each run keeps its intermediate files in a new directory under `--output-dir`. The default input cache must match the verified 100-file Muroran release. Choose a separate `--input` for a sample. The archive uses PMTiles v3 tile type Unknown (0), with no extra tile compression. Its metadata identifies the GLB payload convention.

The Sapporo commands are in [E023](documents/experiments.md#e023--downtown-sapporo-and-the-matched-mvt-control). They accept an external work directory.

## Hosting

GitHub Pages serves the 8.34 MiB Muroran archive. The 43.60 MiB Sapporo city archive is served from Source Cooperative at `smartmaps/foil4gr1/murorantiles/sapporo.pmtiles`; updates replace this object and its versioned viewer index together. Both use ordinary HTTP range requests. The earlier downtown and corridor archives remain local review artifacts.

## Project notes

- The product site presents D only. A/MVT and the ABCD comparison remain in the experiment history; the project will not keep rebuilding A as a product.
- Project materials use CC0 1.0. PLATEAU source data has separate terms and requires attribution.
- The Mapterhorn Japan Bridge elevation layer is used through Stars XYZ/TileJSON, not a browser-side PMTiles DEM client.
- Mago3DTiler was studied as an open-source reference; no source was copied. Future reuse will include acknowledgement and license handling.

Detailed measurements and limits: [Experiments](documents/experiments.md). For the same 1,056 V3 LOD1 buildings, xing's manifest and three B3DM tiles total **7.55 MiB**. Murorantiles D is **93.0 KiB**; minimal MVT is **45.8 KiB** with simpler footprint geometry. D omits the per-building attributes in B3DM. This is one controlled sample, not a universal ranking. See [E028](documents/experiments.md#e028--initial-comparison-with-plateau-3d-tiles). Durable choices: [Decisions](documents/decisions.md). System outline: [Architecture](documents/architecture.md). The current dependency inventory and reduction candidates are in the [software bill of materials](documents/software-bill-of-materials.md); the unpublished [LinkedIn draft](documents/linkedin-draft.md) is for review only. [AGENTS.md](AGENTS.md) records contributor guidance.
