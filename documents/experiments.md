# Experiments

Record measured results, including failed attempts. Do not replace measurements with estimates without labelling them.

Entries record the state at the time of each run. See [README](../README.md), [Architecture](architecture.md), and [Decisions](decisions.md) for the current setup. E023 is the current Sapporo size comparison.

## E000 — Initial testbed assessment

**Date:** 2026-12-01
**Status:** Catalogue-level research; package not yet downloaded or inspected.

### Dataset candidate

PLATEAU 2022 Muroran City, current catalogue entry V4.

Catalogue-reported facts:

- CityGML V4 archive: approximately 238 MB.
- Building models: LOD0 and LOD1.
- LOD1 coverage: approximately 81.01 km².
- Existing 3D Tiles/MVT archive: approximately 62 MB.
- In that existing delivery, building LOD1 is 3D Tiles; MVT is used for transport, land use, and other themes. This is not an existing building-MVT baseline.

Sources:

- https://search.ckan.jp/datasets/www.geospatial.jp__ckan__dataset%3Aplateau-01205-muroran-shi-2022
- https://docs.plateauview.mlit.go.jp/datasets/citygml/

### Next actions

1. Download the V4 CityGML archive and record its exact URL, date, size, and SHA-256.
2. Inspect the archive's `README`, metadata, product specifications, building GML files, `srsName`, and height reference.
3. Identify a small representative test area with a useful mix of building sizes and densities.
4. Generate the first building MVT layer with minimum properties (`height`, and `min_height` only where justified).
5. Package and render it as Variant A before writing the GLB pipeline.

### Measurements

No local conversion or rendering measurements have been made yet.

---

## E001 — M0 building MVT baseline (Variant A)

**Date:** 2026-12-02
**Status:** Successful first M0 prototype; build, PMTiles verification, Range delivery, and browser rendering confirmed.

### Source data and terms

- Dataset: Project PLATEAU 3D city model, Muroran FY2022, CityGML v4, product specification 4.1.
- Dataset page: https://www.geospatial.jp/ckan/dataset/plateau-01205-muroran-shi-2022
- Official CityGML ZIP URL: https://assets.cms.plateau.reearth.io/assets/ab/da35f0-8c55-43d1-ad9e-1689bbc084a8/01205_muroran-shi_city_2022_citygml_4_op.zip
- Catalog-reported full ZIP size: 238,403,680 bytes. The full ZIP was deliberately not downloaded, so its SHA-256 is **not measured**. The official catalog/API does not publish a checksum.
- The official CityGML file API lists 100 building GML mesh files for Muroran; each reports `maxLod: 1`. The selected file contains 1,445 `bldg:Building` features with `lod0RoofEdge` and `lod1Solid` geometry.
- Selected source file URL: https://assets.cms.plateau.reearth.io/assets/ab/da35f0-8c55-43d1-ad9e-1689bbc084a8/01205_muroran-shi_city_2022_citygml_4_op/udx/bldg/63403777_bldg_6697_op.gml
- Selected input size: 13,119,657 bytes; SHA-256: `48af0e554dfa37de6d75b483aab20b91f6c793744a5ea9da35e7f010013feca2`.
- The catalog's `license_id` is `plateau`, referring to the PLATEAU Site Policy. It states that source attribution is required; use the attribution form “出典：国土交通省 PLATEAUウェブサイト（当該ページのURL）”. The dataset metadata says use is free, including commercial use. This is separate from the repository's CC0 1.0 `LICENSE`.
- Official metadata/API: https://api.plateauview.mlit.go.jp/datacatalog/plateau-datasets and https://api.plateauview.mlit.go.jp/datacatalog/citygml/01205
- Coordinate metadata observed in the actual GML: `srsName="http://www.opengis.net/def/crs/EPSG/0/6697"`, including the envelope and geometry. Under PLATEAU standard 4.1 this is JGD2011 geographic latitude/longitude plus JGD2011 vertical height (Tokyo Peil / Tokyo Bay mean sea level); the file stores coordinate tuples in latitude, longitude, height order. GeoJSON output swaps the first two ordinates to longitude, latitude. No vertical coordinate is used for this 2.5D MVT, and no horizontal datum transformation is applied.
- Relevant source fields: `bldg:lod0RoofEdge` is the footprint geometry; `bldg:measuredHeight` is in metres and means the measured height from the building's lowest ground point to its highest point. The source also has `bldg:lod1Solid` geometry. `uro:buildingID` provides a stable building identifier.
- PLATEAU references: https://www.mlit.go.jp/plateau/learning/tpc03-4/ (coordinate and height reference); https://www.mlit.go.jp/plateaudocument02/tocC/tocC_03/tocC_03_02/tocC_03_02_03/ (measuredHeight definition); https://www.mlit.go.jp/plateau/site-policy/ (attribution policy).

### Fixed area and representation

- Input mesh: `63403777_bldg_6697_op.gml`; the file envelope is approximately 140.962479–140.975073°E, 42.308268–42.316847°N.
- Selection bounds (west, south, east, north): **140.970, 42.311, 140.973, 42.314**.
- Selection rule: keep full LOD0 footprint polygons whose Shapely representative point falls within the fixed bounds. Footprints are not clipped to the bounds.
- Zoom: **z16 only**. The bounds straddle four XYZ tiles; PMTiles contains 4 addressed tiles.
- Selected buildings: **275**. This is a compact, dense built-up portion of one 1 km mesh, selected from a source file with 1,445 buildings. The fixed rectangle is approximately 0.25 km by 0.33 km at this latitude. It was chosen to give a few hundred footprints and four manageable z16 tiles without downloading the whole city archive.
- MVT properties: `height` from `bldg:measuredHeight` in metres; `buildingID` from `uro:buildingID` (fallback to `gml:id`). `min_height` is omitted.
- MapLibre uses `fill-extrusion-height = height` and a base of zero. This is a simple height extrusion: it does not reproduce LOD1 roof geometry, slopes, footprint elevation, or terrain. Height is relative to the base used by the style, so vertical placement against TP elevation / a terrain surface is not modeled in this M0 view.

### Implementation and execution

- Rebuild command: `python3 scripts/build_m0.py`
- Preview command: `python3 scripts/serve_demo.py`, then open `http://127.0.0.1:8000/demo/`.
- The script fetches only the one selected official GML file if absent, verifies its pinned SHA-256, parses CityGML `lod0RoofEdge` and `measuredHeight`, writes GeoJSON, runs Tippecanoe at z16, and converts the MBTiles archive with the PMTiles CLI.
- Environment: macOS 27.2.1, arm64; Python 3.9.6; Shapely 2.0.7; GDAL 3.13.1; Tippecanoe v2.79.0; PMTiles CLI 1.28.0. `mapbox_vector_tile` was installed but not used. The final build script uses Python's standard XML parser plus Shapely.
- Exact Tippecanoe invocation generated on this checkout: `tippecanoe --force --output /Users/hfu/murorantiles/build/m0/muroran-m0.mbtiles --layer buildings --minimum-zoom 16 --maximum-zoom 16 --no-feature-limit --no-tile-size-limit --read-parallel /Users/hfu/murorantiles/build/m0/buildings.geojson`; then `pmtiles convert /Users/hfu/murorantiles/build/m0/muroran-m0.mbtiles /Users/hfu/murorantiles/build/m0/muroran-m0.pmtiles`.
- MapLibre GL JS 6.20.0 and PMTiles JS 3.2.0 are pinned in `demo/index.html`. The demo uses the PMTiles protocol and the `https://stars.optgeo.org/style/bvmap-koicha-nightsky` style as its background. That style serves bvmap-koicha tiles encoded as MLT and includes its own GSI attribution.

### Measurements

| Metric | Measured result |
| --- | ---: |
| Full official CityGML ZIP size (catalog) | 238,403,680 bytes |
| Downloaded source GML | 13,119,657 bytes |
| Input SHA-256 | `48af0e554dfa37de6d75b483aab20b91f6c793744a5ea9da35e7f010013feca2` |
| Source buildings in selected mesh file | 1,445 |
| Selected MVT buildings | 275 |
| Missing/invalid `measuredHeight` among selected features | 14 |
| Failed footprint conversions in the source mesh | 0 |
| `measuredHeight` min / median / max | 2.3 / 8.0 / 28.2 m |
| CityGML extraction + GeoJSON write + MVT generation | 0.448 s (0.294 s extraction, 0.002 s GeoJSON write, 0.152 s Tippecanoe) |
| PMTiles conversion | 0.038 s |
| MBTiles intermediate size | 49,152 bytes |
| PMTiles archive size | 10,507 bytes |
| PMTiles archive SHA-256 | `2508ebcf5887f98416cda8e5a53517a89b4dd08b06decb2e625906fec53a667c` |
| Tile count | 4 at z16 |
| Tile size median / P95 / max | 1,880 / 5,125 / 5,125 bytes |

Tile sizes were read from the MBTiles rows and individually fetched from the PMTiles archive with `pmtiles tile`; the four raw tile payload lengths matched exactly (476, 649, 3,111, and 5,125 bytes). `pmtiles show` and `pmtiles verify` verified PMTiles v3, tile type MVT, gzip tile compression, z16, and four addressed tiles. Decoding all four tiles yielded 344 tile features (buildings repeated across tile boundaries); 328 copies had `height`, and 16 copies corresponded to the 14 unique selected buildings without a usable height value. The browser issued HTTP 206 range requests for the archive. The MapLibre 3D view rendered the buildings over Stars' `bvmap-koicha-nightsky` MLT style at the selected Muroran location, with the basemap features visually aligned.

### Follow-up

1. Freeze these bounds, representative-point selection rule, and z16 as Variant A's first reference run.
2. Use the Mapterhorn Japan Terrain PMTiles in MapLibre before M2 visual comparisons, then compare terrain samples with PLATEAU LOD1 base Z and align the A/B vertical treatment.

---

## Results template

For each controlled run, record:

- Run ID / date / commit:
- Dataset URL / version / SHA-256:
- Test area / bounds:
- LOD and building count:
- XYZ zoom range and tile count:
- Encoder and exact version / command:
- PMTiles archive bytes:
- Tile-size median / p95 / maximum:
- Fixed-view transferred bytes:
- Parse/decode time:
- GPU upload time:
- Time to first useful frame:
- Frame time / FPS:
- Visual observations and defects:
- Machine / OS / browser / GPU:
- Conclusion and follow-up:

---

## E002 — M1 first LOD1 GLB tiles

**Date:** 2026-12-02
**Status:** Successful geometry extraction and plain-GLB generation for all four occupied z16 tiles; browser rendering and PMTiles packaging remain later milestones.

### Feasibility and tool choice

- Reused the pinned 13,119,657-byte PLATEAU GML from M0; no larger archive download was needed.
- The fixed M0 population is 275 buildings. All 275 have `bldg:lod1Solid`; parsing found 1,995 exterior surface polygons, 2,888 unique source vertices, and no interior rings.
- GDAL's generic GML driver has only partial CityGML support and is intended for simple features, so this prototype reads the already-inspected CityGML structure with the existing M0 XML/Shapely utilities and uses `gdaltransform` for the coordinate operation.
- `gltfpack` 0.19 was available from the local npm cache and converted the per-tile OBJ meshes to ordinary GLB. Python package installation was attempted for Trimesh/pyproj but package-index DNS was unavailable; no new Python dependency was added.
- Mago3DTiler (Gaia3D, MPL-2.0) was reviewed as an established CityGML/glTF/3D Tiles implementation. Its documented output is a 3D Tiles hierarchy/content workflow, not the direct whole-building XYZ GLB tree required here, so it was not added as a runtime dependency. Its documentation informed this feasibility review; no Mago3DTiler source code was copied. Acknowledgement is recorded in README. If code is reused later, review and follow MPL-2.0 requirements.
- Source references: [Mago3DTiler repository](https://github.com/Gaia3D/mago-3d-tiler), [Mago3DTiler manual](https://github.com/Gaia3D/mago-3d-tiler/blob/main/MANUAL.md), [GDAL GML driver](https://gdal.org/en/stable/drivers/vector/gml.html).

### Geometry and coordinate handling

- Same geographic bounds as M0: 140.970, 42.311, 140.973, 42.314; z16; same 275 selected building IDs.
- The original `srsName` remains EPSG:6697. Horizontal coordinates were transformed to EPSG:32654 (UTM zone 54N) using GDAL 3.13.1; the source Z ordinate was retained unchanged, with maximum measured transformation delta 0.00000046 m.
- Polygon faces were triangulated in each face's local plane. Source faces deviating more than 2 cm from their fitted plane, polygons with holes, invalid polygons, and missing solids are treated as geometry failures. None occurred in this selection.
- GLB frame: +X east, +Y up, +Z south (right-handed), metres. Per-tile origin is the projected centre of the owning z16 Web Mercator tile. Buildings remain whole and are assigned using the representative point of their M0 `lod0RoofEdge` footprint; no clipping is performed.
- This first version projected JGD2011 source coordinates to EPSG:32654 (WGS84 / UTM 54N); E006 later replaces that local approximation with EPSG:3857 aligned to the MapLibre world plane.
- This is actual LOD1 surface geometry, not the simplified M0 footprint extrusion. It represents 275 solids including 14 buildings for which M0 has no valid `measuredHeight`; controlled A/B comparison should either use the 261-building intersection or explicitly include/report that difference.

### Execution and measurements

- Command: `PATH="/Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin:$PATH" python3 scripts/build_m1.py --gltfpack gltfpack`
- Environment: macOS 27.2.1 arm64; Python 3.9.6; Shapely 2.0.7; GDAL 3.13.1; gltfpack 0.19.1. Khronos glTF Validator 2.0.0-dev.3.10 reported zero errors, warnings, infos, and hints for all four GLBs.
- LOD1 parsing + projection + mesh conversion: 1.893 s total; coordinate projection 0.703 s; OBJ-to-GLB conversion 0.553 s.
- Output: 4 GLB files, 275 buildings, 4,678 triangles, 65,308 total GLB bytes. Tile bytes: 1,744; 20,220; 2,560; 40,784. Median 11,390 bytes; nearest-rank P95 40,784 bytes; max 40,784 bytes.
- PLATEAU LOD1 solid base Z min / median / max: 2.31 / 3.20 / 14.33 m; solid vertical extent min / median / max: 2.00 / 6.841 / 21.643 m. These are source coordinates in the inspected EPSG:6697 compound reference, not sampled terrain heights.
- The M0 PMTiles archive is 10,507 bytes. The raw M1 GLB sum is about 6.2× that archive, but this is not yet a controlled size comparison: A is gzip-compressed MVT with a single height property and footprint representation; B is uncompressed LOD1 surfaces, and B is not yet PMTiles-packaged. M1 does not establish a winner.
- Exact generated file list, per-tile hashes, tool strings, counts, and timings are in ignored `build/m1/metrics.json`.

### Terrain source and next check

- The preview now configures MapLibre's `raster-dem` and `setTerrain()` from public `https://data.source.coop/smartmaps/mapterhorn-japan-bridge/japan.pmtiles`, with Terrarium encoding and 512-pixel tiles. No terrain archive was downloaded or copied into this repository.
- The product describes 1 m Japan DEM where available with 5 m/10 m fallbacks, encoded as `(R × 256 + G + B / 256) - 32768` metres. It is an interim bridge built from GSI data; its page records GSI attribution/approval R8JHf51 and says to check upstream Mapterhorn for the official source as coverage is updated. Display attribution is included in the map.
- Source references: [Mapterhorn Bridge product and data details](https://source.coop/smartmaps/mapterhorn-japan-bridge), [PMTiles object URL](https://data.source.coop/smartmaps/mapterhorn-japan-bridge/japan.pmtiles), [MapLibre raster-dem source](https://maplibre.org/maplibre-style-spec/sources/), [MapLibre terrain API](https://maplibre.org/maplibre-gl-js/docs/API/classes/Map/).
- Terrain was enabled in the ABCD comparison map. PLATEAU LOD1 base Z has not yet been compared against sampled terrain; visible alignment in the demo is positional, not a validated vertical datum match.

---

## E003 — M2 first ABCD comparison

**Date:** 2026-12-02
**Status:** A/B/C/D payload-size pass and browser display completed for the fixed z16 area. Candidate trade-offs are visible; controlled PMTiles and GPU/frame-time measurements remain open.

### Setup and execution

- Fixed area and population: E001/E002 bounds **140.970, 42.311, 140.973, 42.314**; z16; 275 IDs selected by the same footprint representative-point rule. Four occupied tiles.
- Input: the single selected Muroran building GML file, **13,119,657 bytes**, SHA-256 `48af0e554dfa37de6d75b483aab20b91f6c793744a5ea9da35e7f010013feca2` (same source as E002; the full city ZIP was not downloaded).
- A uses the existing M0 PMTiles archive (LOD0 footprints extruded from `measuredHeight`). B is the M1 LOD1 GLB; C uses `gltfpack` position quantization at 14 bits and `EXT_meshopt_compression`; D uses `gltf-pipeline` position quantization at 14 bits and `KHR_draco_mesh_compression`.
- Build command:

  ```sh
  python3 scripts/build_m2.py \
    --gltfpack /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltfpack \
    --gltf-pipeline /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltf-pipeline
  ```

- Browser: `python3 scripts/serve_demo.py`, then open `http://127.0.0.1:8000/demo/abcd.html`. The page switches A/B/C/D on the same Stars style, Mapterhorn terrain, extent, and camera. It fetches all four GLBs for each B/C/D selection so reported transfer bytes are the raw payload sizes, not HTTP wire bytes.
- Environment: macOS arm64 workspace; MapLibre GL JS 6.20.0; Three.js 0.186.1 GLTFLoader with its Meshopt decoder and Google Draco decoder; `gltfpack 0.19`; `gltf-pipeline 4.3.1`; PMTiles 3.2.0 JS for A. Browser engine build and GPU identity were not available from the in-app browser, so they are **unrecorded**.

### Measurements

| Variant | Tile payload total | Four-tile median / P95 / max | Browser payload transferred | GLB parse + extension decode |
| --- | ---: | ---: | ---: | ---: |
| A — MVT | 9,361 B raw tile payload; 10,507 B PMTiles archive | 1,880 / 5,125 / 5,125 B | not isolated from map/style/terrain traffic | MapLibre MVT processing not isolated |
| B — plain GLB | 65,308 B | 11,390 / 40,784 / 40,784 B | 65,308 B / 4 tiles | 0.002 s |
| C — quantized + meshopt | 21,728 B | 4,196 / 11,748 / 11,748 B | 21,728 B / 4 tiles | 0.005 s |
| D — quantized + Draco | 15,032 B | 2,932 / 7,984 / 7,984 B | 15,032 B / 4 tiles | 0.356 s |

- Relative to B's raw payload sum: C is **66.7% smaller** and D is **77.0% smaller**; D is **30.8% smaller** than C. These are one browser pass, not a repeatable benchmark distribution.
- Across three conversion runs, C took **0.291–0.330 s** and D took **1.090–1.214 s**. B is copied from M1, so a B conversion time does not apply. Its source M1 OBJ-to-GLB stage took **0.553 s** (E002), but this was not rerun as part of the B/C/D conversion script.
- A's archive is smaller than the raw B/C/D sums, but this is not a fair geometry-equivalent result: A omits 14 buildings without `measuredHeight`, carries LOD0 footprint extrusions, and Tippecanoe clips/duplicates features across tile boundaries; B/C/D contain full LOD1 surfaces and store each complete building once. A has 261 buildings with height and B/C/D have 275 buildings.
- Each B/C/D was visually shown at the fixed area over terrain and aligned to the expected block pattern. The GLB renderer overrides source materials to a uniform double-sided color for this comparison. This validates approximate horizontal placement and visible geometry, not ground-height agreement.
- GPU upload, Three.js dependency download size, HTTP wire transfer, first-useful-frame, frame time/FPS, repeated browser cold-cache variation, and terrain versus PLATEAU base-Z residual are **not measured**. A/B/C/D are not yet PMTiles-packaged together under matched archive semantics; only A's archive size is available.
- The Khronos validator reported no errors or warnings for B/C/D; it reported two informational messages for each compressed file because this validator build did not decode/report support for `EXT_meshopt_compression` or `KHR_draco_mesh_compression`. The browser GLTFLoader did successfully load and display both C and D.
- Geometry conversion failures: **0** in E002's 275-building LOD1 run. MVT missing-height count: **14** in A. These counts differ by representation and are recorded rather than imputed.

### Current conclusion and next experiment

- For this small, dense sample, C and D both substantially reduce LOD1 GLB payload bytes. D is smallest but took about 59× as long as C to parse/decode in the single observed browser pass; C is the current balanced GLB candidate. A remains an unusually compact native MapLibre baseline for this area, but the geometry is not equivalent.
- Keep ABCD available; do not declare a final format winner from the current incomplete measurements. The matched-population follow-up is recorded in E004. Next capture repeated cold/warm browser runs and frame/GPU timing. Package GLB PMTiles only once the payload candidate is stable enough to test the archive convention.
- Refactor the comparison viewer around a narrow GLB-loading/rendering boundary. The current Three.js adapter is intentionally temporary; investigate a feature-limited GLB/WebGL reader only after the next comparable measurement shows that Three.js materially harms size, startup, or maintenance. Any such implementation should remain limited to the GLB subset MuroranTiles emits (plus only the compression extensions the winning variant requires).
- MapLibre core exposes a WebGL custom-layer API but does not provide a native GLTF layer; its official example uses a Three.js integration. Cesium's `Model.fromGltfAsync()` illustrates a higher-level, more complete loader/renderer API, but Cesium is not a dependency candidate for this lightweight MapLibre prototype. References: [MapLibre custom layer API](https://maplibre.org/maplibre-gl-js/docs/API/interfaces/CustomLayerInterface/), [MapLibre GLTF/Three.js example](https://maplibre.org/maplibre-gl-js/docs/examples/add-3d-tiles-3d-objects-and-models-using-threejs/), [Cesium Model API](https://cesium.com/learn/cesiumjs/ref-doc/Model.html).

---

## E004 — Matched 261-building ABCD control and terrain datum check

**Date:** 2026-12-02
**Status:** Same-ID A/B/C/D data generated and rendered. Population is controlled; the later E004 follow-up records the project's no-correction height-reference premise.

### Setup

- Fixed bounds: **140.970, 42.311, 140.973, 42.314**, approximately **0.25 km × 0.33 km** in a dense central Muroran block with small and larger buildings. z16, four occupied XYZ tiles.
- Source GML: `63403777_bldg_6697_op.gml`, **13,119,657 bytes**, SHA-256 `48af0e554dfa37de6d75b483aab20b91f6c793744a5ea9da35e7f010013feca2`; `srsName` is `http://www.opengis.net/def/crs/EPSG/0/6697`.
- Population: the **261** M0 footprint IDs inside the fixed bounds that also have `measuredHeight`; all 261 have usable `lod1Solid` and zero geometry failures. This excludes the 14 M0 buildings without `measuredHeight`.
- A uses LOD0 footprint polygons and LOD1 `maxZ - minZ` as `height`; B/C/D use the same IDs' full LOD1 solids. MVT's `base_z` property stores the raw LOD1 minimum Z for investigation but the demo uses `fill-extrusion-base = 0`, which MapLibre measures from terrain ground. GLB retains the source absolute Z. The geometries remain different; E005 checks horizontal placement separately.
- `base_z` observed in source EPSG:6697: **2.31 / 3.21 / 14.33 m** (min / median / max). LOD1 solid height: **2.014 / 6.891 / 21.643 m** (min / median / max).

### Matched payload measurements

| Variant | Raw tile payload total | Four-tile median / P95 / max | Archive bytes | Build/conversion time |
| --- | ---: | ---: | ---: | ---: |
| A — MVT | 17,894 B | 3,638.5 / 9,784 / 9,784 B | 21,190 B | extraction/matching 0.684 s; Tippecanoe 0.136 s; PMTiles conversion 0.087 s |
| B — plain GLB | 62,860 B | 11,090 / 38,936 / 38,936 B | not packaged | M1 pipeline 1.513 s; copied from matched M1 output |
| C — quantized + meshopt | 21,128 B | 4,110 / 11,320 / 11,320 B | not packaged | 0.312–0.525 s across three builds |
| D — quantized + Draco | 14,616 B | 2,872 / 7,688 / 7,688 B | not packaged | 1.086–1.482 s across three builds |

- Relative to B's GLB payload sum, C is **66.4% smaller**, D is **76.8% smaller**, and D is **30.8% smaller** than C. The MVT payload sum is a tile-payload comparison, not an archive-to-archive comparison. Only A's PMTiles archive is measured here.
- The browser showed matched A MVT, C meshopt and D Draco at the same extent over the selected Stars style and Mapterhorn terrain, with no console errors. C's observed parse+decode was **0.005–0.009 s** across repeated variant loads in one session; D's was **0.091 s** in one load. These are warm-session observations, not a cold/warm benchmark. GLB payload fetched for the four local tiles equalled the file payload sum. MVT HTTP wire bytes cannot be isolated from terrain/style requests and are not measured. GPU upload and frame time remain unmeasured.
- Visual placement in this preview is a sanity check only. The GML identifies a JGD2011 vertical height component. GSI states the 2025-04-01 move to Geodetic Datum 2024 requires choosing a correction parameter according to whether source heights derive from leveling benchmarks or triangulation benchmarks. The Mapterhorn source metadata inspected so far identifies horizontal EPSG:6668 but does not state its vertical reference. Its exact relation to the PLATEAU source heights is therefore unverified. The official JGD2011-to-JGD2024 grid file was not downloaded in this environment: the browser download safety gate did not grant access. No correction, checksum, or terrain/base residual has been measured.
- At the time of E004, the vertical relation had not been verified and no residuals were measured. The project owner's follow-up below sets the working premise and supersedes the pending-correction recommendation. MapLibre's `fill-extrusion-base = 0` means ground-relative height when terrain is enabled; see the [MapLibre fill-extrusion style reference](https://maplibre.org/maplibre-style-spec/layers/).

### Follow-up clarification

- The project owner confirms PLATEAU and Mapterhorn share the intended height reference and directs that no vertical correction be applied. This supersedes the earlier unresolved-datum status above; no correction grid is part of the pipeline. An empirical terrain residual was not measured in this pass.

## E005 — Position quantization and plan-view alignment check

**Date:** 2026-12-02
**Status:** Unquantized B and D/Draco variants display in a zero-pitch view. The reported scroll flicker has not yet been reproduced or attributed to a cause.

- Added a `pitch` query parameter to the ABCD demo so the same fixed extent can be checked at `?pitch=0`, reducing roof parallax while checking horizontal placement.
- Compared B (unquantized GLB, 62,860 bytes), D (14-bit Draco, 14,616 bytes), and D′ (24-bit Draco with unified position quantization, 23,232 bytes) for the same matched buildings and camera. B, D, and D′ all showed broadly aligned roof polygons in plan view; the large apparent offsets in the oblique screenshot are therefore not evidence by themselves of coarse XY quantization. This visual check does not establish sub-pixel accuracy.
- The D′ conversion used `gltf-pipeline 4.3.1`, `-d --draco.quantizePositionBits 24 --draco.unifiedQuantization`, across four tiles; conversion took 1.299 s and the payload sum was 23,232 bytes. A 30-bit request aborted in the Draco encoder; 24 bits succeeded. D′ is 59.0% larger than the existing D payload.
- Reproduce D′ by running `gltf-pipeline -i INPUT.glb -o OUTPUT.glb -d --draco.quantizePositionBits 24 --draco.unifiedQuantization` once for each GLB under `build/m2/matched-m1/16/`, preserving its z/x/y relative path under `build/m2/matched-quantization/D24-unified/`.
- The 14-bit unified run produced the same 14,616-byte sum as the existing D output. It did not materially change the plan-view appearance in the side-by-side browser inspection.
- The browser comparison used MapLibre GL JS 6.20.0 and Three.js 0.186.1. `renderer.resetState()` is already called before each Three.js render, and tiles are loaded once per variant; no speculative render-loop change was made. The official [MapLibre CustomLayerInterface documentation](https://maplibre.org/maplibre-gl-js/docs/API/interfaces/CustomLayerInterface/) says custom layers share the GL context and cannot assume GL state beyond blending/depth setup. That makes state interaction a candidate for flicker, not a confirmed cause.
- One browser scroll event changed the camera by a large zoom step, so it was not a controlled flicker reproduction; a static screenshot cannot establish transient flicker. Flicker frequency, frame time, and GPU upload remain unmeasured. Next capture a short screen recording or add temporary frame/state instrumentation while scrolling; do not attribute flicker to Three.js or Draco until reproduced.

## E006 — Trace the LOD1-to-screen geometry route

**Date:** 2026-12-02
**Status:** No large geometry corruption was found in CityGML parsing, face triangulation, OBJ→GLB, or Draco. A measurable CRS/local-scale mismatch was corrected in a separate Web Mercator aligned candidate. The oblique-view discrepancy remains visible and is not explained by that correction.

### Route checks

- Source selection: 261 matched buildings, 1,909 GML polygons and 2,772 unique source vertices; 4,502 triangles emitted. No geometry conversion failures or degenerate triangles. A topology audit found 0 nonmanifold edges, 0 inconsistent paired-edge directions, and positive signed volume for all 261 solids. One building has 6 unpaired boundary edges; the other 260 are closed.
- Face construction: polygons are triangulated in a local 3D plane after CRS projection. Output OBJ triangle connectivity agrees with its plain B GLB for all 2,876 triangles in the largest tile. OBJ-to-GLB positions map one-to-one with maximum coordinate error **0.000011 m** (float32 serialization).
- Draco decode: direct `draco3d 1.5.7` decode of the largest D tile produced the same **1,752 vertices / 2,876 triangles**. Nearest-vertex difference from plain B is **P95 0.0138 m / max 0.0164 m** for 14-bit D, and **P95 0.000038 m / max 0.000050 m** for 24-bit D′. At z16 these errors are far below a screen pixel and cannot explain the large apparent displacement.
- Browser placement: GLB axis mapping is `x→east`, `y→up`, `z→south`; the Three.js matrix applies local meters at the tile centre using MapLibre's `meterInMercatorCoordinateUnits()`. The sign and matrix ordering are consistent with the authored `+X east, +Y up, +Z south` vertices. B′ with the corrected route renders successfully in the same demo.
- PMTiles terrain registration: both demos set a `pmtiles://` raster-dem URL but previously registered only the local building archives with `protocol.add(...)`. Added Mapterhorn's archive to the same protocol registry in both pages. This was a definite missing link in the terrain request path. After reload, `queryTerrainElevation()` still returned exactly `0.00 m` for all 261 anchors and the browser showed no JS or console errors; therefore the terrain samples remain invalid/unexplained and are not reported as a measured terrain residual. The registration fix alone did not establish that DEM tiles returned usable elevations.
- Browser visual check: after loading D′, the zero-pitch view showed its orange buildings broadly within the matched PLATEAU LOD0 footprint outlines. This is evidence against a large horizontal transform or Draco deformation in that view; it does not resolve the oblique-view appearance or scroll-time flicker. The matched outlines are a diagnostic overlay, not a claim that the different LOD0 and LOD1 surfaces should coincide exactly.
- Controlled pitch/render isolation (MapLibre 6.20.0, same 261 IDs and four GLB tiles): after waiting for the page's initial map load and then selecting B, B is visible at pitch 0° but absent from the viewport at pitch 58° while its payload and parse/decode metrics report all four tiles loaded. The MVT A extrusion is visible at 58°. Replacing `defaultProjectionData.mainMatrix` with the supplied `modelViewProjectionMatrix` did not restore B. Setting the custom layer to `renderingMode = "2d"` (no shared depth buffer) also did not restore B. Both diagnostic edits were reverted. This narrows the static oblique disappearance to the GLB screen placement/render path; shared depth alone is not its cause. It does not yet identify which transform or clip stage fails.
- MapLibre's custom-layer docs describe `defaultProjectionData.mainMatrix` as sufficient for simple layers that support Mercator only, and `renderingMode: "3d"` as sharing depth with other layers ([CustomRenderMethodInput](https://maplibre.org/maplibre-gl-js/docs/API/type-aliases/CustomRenderMethodInput/), [CustomLayerInterface](https://maplibre.org/maplibre-gl-js/docs/API/interfaces/CustomLayerInterface/)). The tests above therefore do not justify retaining the alternate matrix or 2D mode as a fix.

### Coordinate mismatch found and corrected

- The first route transformed source EPSG:6697 to **EPSG:32654 (WGS 84 / UTM 54N)**, then treated UTM metre deltas as if one constant `cos(latitude)` scale converted them to MapLibre Web Mercator. This is only an approximation because UTM and Web Mercator have different local scale factors.
- Reprojecting all selected vertices through the old tile-local UTM transform and comparing to direct Web Mercator placement yielded **max 0.735 m / P95 0.629 m** horizontal residual. This is a real subpixel placement error at z16, but not large enough to explain the visible shape deformation.
- M1 now has an EPSG:3857 aligned path: transform the source and tile centre directly to Web Mercator, then multiply local horizontal deltas by `cos(tile-centre latitude)` to express them in local ground metres. The new B′ prototype was regenerated for all 261 buildings / four tiles; geometry counts and heights are unchanged. Its plain GLB payload is **62,856 B** versus **62,860 B** in B. Visual plan-view comparison did not materially change the apparent shape. Therefore the CRS approximation is fixed, but it is not the main cause of the user's reported garbling.
- The demo now overlays the exact matched PLATEAU LOD0 MVT footprint outlines while showing a GLB. This separates GLB roof geometry from the unrelated bvmap background building outlines. At an oblique camera, a roof above ground is expected to project away from its ground footprint; the zero-pitch view removes most of that parallax. Remaining differences between LOD0 outlines and LOD1 roof edges are source-model differences, not Draco artifacts.
- Reproduction commands for the corrected B′ candidate:

  ```sh
  python3 scripts/build_m1.py --require-measured-height --output-dir build/m2/matched-m1-webmercator \
    --gltfpack /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltfpack
  python3 scripts/build_m2.py --input-dir build/m2/matched-m1-webmercator \
    --output-dir build/m2/matched-webmercator --m0-dir build/m2/matched-a \
    --gltfpack /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltfpack \
    --gltf-pipeline /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltf-pipeline
  ```

  Open `http://127.0.0.1:8000/demo/abcd.html?pitch=0`, select **Matched — 261 buildings**, then **B′ — Web Mercator aligned GLB**. The page keeps the same PLATEAU footprint outline layer hidden for A and visible for GLB candidates.

### Conclusion and remaining check

- The evidence points away from the CityGML→triangulation→OBJ→GLB→Draco data path as the source of the large apparent deformation: B preserves emitted triangles, D/D′ preserve counts and vertex placement within the measured errors, and the LOD1 solids pass basic closure/orientation checks. A prior horizontal projection approximation was measured and corrected but did not materially change the view. The zero-pitch D′ view broadly aligns with matched PLATEAU outlines. This still does not fully explain the user's oblique-view report; inspect the renderer/projection interaction next rather than increasing quantization precision again.
- Scroll flicker remains unattributed. `renderingMode: "2d"` did not fix the static oblique disappearance, so shared depth is not sufficient to explain that symptom; scroll-time flicker still needs a controlled recording or frame instrumentation. Next isolate placement in view space by drawing a test point/box at one known building anchor using MapLibre's own `map.project` result, then compare it against the same GLB vertex transformed through the Three.js world/view matrices at pitch 0° and 58°. This separates camera/world-transform errors from mesh/decoder errors. Terrain sampling cannot currently test base intersections: after protocol registration, all 261 `queryTerrainElevation()` results remained zero. Establish actual raster-dem tile/elevation loading before using it for base comparisons; do not apply a datum correction.
- Tool versions: Python 3.9.6, Shapely 2.0.7, GDAL 3.13.1, `gltfpack 0.19`, `gltf-pipeline 4.3.1`, Draco decoder 1.5.7, MapLibre GL JS 6.20.0, Three.js 0.186.1.

### Rendering matrix axis correction

- **Superseded by E008:** the first attempted basis correction swapped axes both in the model matrix and the camera anchor frame, and also swapped the tile-origin Y/Z translation components. It was incomplete; its earlier visual/projection conclusion should not be used as the final placement validation.

### Reproduction

```sh
python3 scripts/build_m2_matched_mvt.py
python3 scripts/build_m1.py --require-measured-height --output-dir build/m2/matched-m1 \
  --gltfpack /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltfpack
python3 scripts/build_m2.py \
  --input-dir build/m2/matched-m1 \
  --output-dir build/m2/matched \
  --m0-dir build/m2/matched-a \
  --gltfpack /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltfpack \
  --gltf-pipeline /Users/hfu/.npm/_npx/82dbac2faa7dcea4/node_modules/.bin/gltf-pipeline
python3 scripts/serve_demo.py
```

## E007 — Terrain and shared-depth isolation

**Date:** 2026-12-02
**Status:** The pitch-70° blank canvas is reproduced when the Mapterhorn DEM is loaded through the client-side PMTiles protocol. It was not reproduced when the same named Stars Japan Bridge source was consumed as ordinary XYZ/TileJSON, including with the MVT extrusion layer enabled. A core-only MapLibre page with direct Stars terrain also remained visible during pitch-70° zooming. The viewer's DEM path is now retired in favor of Stars TileJSON/XYZ; this does not implicate MapLibre GL JS core by itself. PMTiles remains the building-vector archive path.

- The browser pins MapLibre GL JS **6.20.0** in both CSS and ES module URLs; GitHub's official release page identifies 6.20.0 (released 2026-11-27) as the latest release checked on 2026-12-02. Updating MapLibre is not the first response to this symptom.
- Added a small `MapLibre terrain` checkbox to `demo/abcd.html` for repeatable on/off comparison. At the same pitch (58°), same matched 261 buildings and B′ payload (62,856 bytes across four tiles), the GLB buildings were visible with terrain off and disappeared with terrain on while `renderingMode: "3d"` shared MapLibre's depth buffer. Switching only the custom layer to `renderingMode: "2d"` made the GLBs visible with terrain on. The source setting was restored to `"3d"`; the 2D result is diagnostic only because it does not share depth with the map.
- This isolates the static disappearance to the terrain/depth interaction, or to vertical placement relative to the terrain surface. It does not prove that the same mechanism causes the user's rapid scroll flicker. In particular, 2D visibility alone does not establish that the GLB heights agree with the rendered DEM surface.
- Existing upstream reports worth tracking: [#1077 / #1540](https://github.com/maplibre/maplibre-gl-js/issues/1077) concerns zoom-time terrain tile flicker and was closed as fixed through #1672; [#6987](https://github.com/maplibre/maplibre-gl-js/issues/6987) reports terrain render-to-texture ordering/occlusion involving 3D extrusions; [#5318](https://github.com/maplibre/maplibre-gl-js/discussions/5318) discusses custom layers and terrain render-to-texture integration. These are related symptoms/paths, not proof of an identical GLB bug. The custom-layer GL state issue [#8132](https://github.com/maplibre/maplibre-gl-js/pull/8132) is also already fixed in the current release line.
- A particularly close report is [#5222](https://github.com/maplibre/maplibre-gl-js/issues/5222): with terrain and a custom 3D layer, high pitch makes layers disappear, including road labels. It was filed against 5.0.0-pre9 and remains open/needs more information, so it is a matching symptom rather than a confirmed 6.20.0 regression. Important limitation: selecting A in this demo does **not** remove `GLBComparisonLayer`; the empty custom layer remains attached, so A selection alone does not exclude the custom-layer/terrain interaction.
- Added a separate checkbox to physically remove/re-add `GLBComparisonLayer`. With terrain ON and the GLB custom layer removed, A's MVT `fill-extrusion` buildings were visible at pitch 58°. An initial pitch-75 observation showed the buildings missing while the basemap remained, but a later settled repeat at pitch 75 showed the buildings visible; treat that pitch-75-only result as intermittent/unconfirmed.
- Controlled terrain toggle at pitch 70°, same A/261 buildings and with `GLBComparisonLayer` physically removed: terrain OFF shows both basemap and MVT extrusions; switching only terrain ON makes the whole map canvas white; switching terrain OFF restores it; switching ON reproduces the blank canvas after a 5-second wait. The browser showed no console errors, and the demo still reports the 4 MVT tiles loaded. This demonstrates that an A/MVT symptom can occur independently of GLB conversion and the GLB custom layer. Terrain/camera rendering is implicated, but the exact failing MapLibre stage is not identified.
- Added independent MVT-layer and debug-footprint controls, and a `zoom` query parameter to the demo. The MVT control physically removes both project `fill-extrusion` definitions from the style when off (the vector sources remain registered). In the original `pmtiles://` DEM path at pitch 70° / zoom 16, the MVT layers present and GLB custom layer removed produced a white canvas; removing MVT layers restored some Stars labels but left the canvas background white. Terrain OFF restored the basemap and extrusion. These observations initially suggested a terrain × MVT layer interaction, but the direct Stars DEM comparison below shows the MVT extrusion can render with terrain ON at the same pitch when the DEM uses ordinary XYZ access.
- With terrain ON, MVT extrusion OFF, and the matched footprint outline switched ON, the basemap lines and outline rendered at pitch 58° after several zoom-in control clicks; turning the outline OFF did not change the building/map rendering. The outline itself is not implicated by this check. A low-zoom view (`zoom=14`) showed the regional basemap without the z16 building set, consistent with no MVT extrusion being drawn at that scale; this alone does not prove why scrolling flickers.
- Some rapid zoom-control transitions yielded a transient white canvas that later settled back to visible buildings. The 64×64 `readPixels` probe initially counted white pixels only and missed the blank state because the WebGL patch was transparent/black while the browser screenshot showed white. The probe now counts this cleared-buffer pattern as well as white and building-color pixels. It samples MapLibre render events, not every compositor/display refresh.
- A settled repeat at pitch 75° with terrain ON showed the basemap and all 261 A buildings, so the disappearance does not follow a simple “above N degrees” threshold. Static checks at pitch 65° also showed both terrain-on and terrain-off views. The reproducible failure was specifically pitch 70° with the DEM coming through the client-side PMTiles protocol; direct Stars XYZ remained visible there.
- The live Stars style JSON has no explicit `projection` field, and this demo's MapLibre constructor also does not set one, so it uses MapLibre's default projection. The upstream Nov 28 main-branch commit [da63c2e, “vertical-perspective not drawing the map on terrain”](https://github.com/maplibre/maplibre-gl-js/commit/da63c2effa280607fe45c2517ddf655b539c1505) is not a direct match for this default-projection setup. It was authored after the pinned 6.20.0 release (Nov 27); 6.20.0 is the latest published release checked on Dec 2. Therefore test a build containing this upstream fix only if we later reproduce the issue under `vertical-perspective`; do not attribute the current reproduction to that commit. [Official release history](https://github.com/maplibre/maplibre-gl-js/releases).
- Added a 5-second render-event capture control in `demo/abcd.html`. It samples a 64×64 patch using WebGL `readPixels` and counts visible MVT features. At pitch 58°, terrain ON, matched A/261 buildings, and GLB custom layer physically removed, the zoom-scroll capture with the original project layers sampled 52 render events across z16.60–17.62: building pixels and MVT features were present in 52/52; white pixels were 0. With the MVT layers removed, the matched capture sampled 40 events across z16.63–17.62: building pixels/features were 0/40, white pixels were 0, and the basemap remained visible. This capture did not reproduce flicker at pitch 58°.
- The pitch-70° 2×2 terrain/MVT check used the original PMTiles DEM source. With terrain ON, MVT ON and GLB custom layer removed, the screenshot was white and all 30/30 sampled events at z16.00–17.77 had a transparent/black 64×64 buffer patch; MVT features were 0/30. With terrain ON and MVT removed, the screenshot remained white and 27/27 events at z17.77–18.55 had the same empty patch. With terrain OFF and MVT ON, the basemap/buildings were visible; 57/57 events at z16.00–17.03 had MVT features, 18/57 showed building-colored pixels, and none had an empty patch. Terrain OFF/MVT OFF also retained the basemap, with no empty patches in 39 events at z17.03–18.80. Since the scroll runs reached different zoom ranges, treat this as strong isolation evidence rather than a pixel-identical A/B.
- Added `demo/minimal-maplibre.html`, a core-only control using the same Stars style and direct Stars Japan Bridge TileJSON, without the PMTiles protocol, Three.js, project sources, or project layers. At pitch 70° / zoom 16 it remained visible with terrain both off and on; with direct terrain ON it remained visible after scrolling to zoom 17.72. The direct Stars TileJSON is `https://stars.optgeo.org/mapterhorn-japan-bridge`; its `tiles` template is `https://stars.optgeo.org/mapterhorn-japan-bridge/{z}/{x}/{y}`, and its encoding is `terrarium` (verified in the live Stars catalog). The [MapLibre 3D terrain example](https://maplibre.org/maplibre-gl-js/docs/examples/3d-terrain/) also uses a regular `raster-dem` TileJSON source.
- The pitch-70° comparison sampled 57 direct-Stars render events across z16.00–17.02: MVT features were present 57/57, 17/57 had building-colored pixels in the center sample, and no event had white pixels or an empty patch. The prior PMTiles DEM route produced a white screenshot; 30/30 events across z16.00–17.77 had an empty patch and MVT features were 0/30. The direct route therefore fixes the observed blank state in this browser session while leaving the MVT PMTiles sources and extrusion enabled.
- Exact per-tile byte equivalence between the PMTiles archive and Stars-served tiles has not been checked, so the evidence isolates the failing access path or its served bytes, not the PMTiles protocol implementation by itself. The earlier `queryTerrainElevation()` probe still returns zero and is not valid evidence for terrain-height residuals; do not apply a datum correction. The user-facing comparison viewer now has no PMTiles DEM switch and uses direct Stars XYZ.

For the last two conversion tools, pass `--gltfpack` and `--gltf-pipeline` executable paths if they are not on `PATH`. Choose the same `gltfpack 0.19` and `gltf-pipeline 4.3.x` versions as the recorded build for reproduction. Open `http://127.0.0.1:8000/demo/abcd.html`; choose **Matched — 261 buildings** for the controlled population, or **Initial — 275 buildings** to inspect the first pass.

For E007, open `http://127.0.0.1:8000/demo/abcd.html?pitch=70&zoom=16` for the supported direct Stars XYZ terrain path. The retired PMTiles DEM route was measured as documented above and is no longer exposed. Open `http://127.0.0.1:8000/demo/minimal-maplibre.html?pitch=70&zoom=16&terrain=1` for the core-only Stars terrain control.

## E008 — GLB model-to-MapLibre axis correction

**Date:** 2026-12-02
**Status:** Corrected the GLB custom-layer transform and visually verified B/C/D/D′ at the fixed matched-building extent. The GLB payloads did not need rebuilding.

- The source GLBs use `+X=east, +Y=up, +Z=south`; MapLibre's Mercator coordinates use `X=east, Y=south, Z=up`. The tile group should swap model Y/Z once. The prior code also swapped Y/Z in the camera anchor frame and exchanged the tile-origin Y/Z offsets, so the model axes and tile placement disagreed.
- In `demo/abcd.html`, the camera anchor is now an XYZ scale-and-translation frame. The group transform performs the sole basis swap and places each tile using `tileOrigin.x/y/z` in MapLibre's matching X/Y/Z order. Source GLB vertices, quantization and compression are unchanged.
- Manual browser check, MapLibre GL JS 6.20.0, matched 261 buildings: B/C/D/D′ each loaded all four tiles; B and D′ visually tracked the diagnostic MVT footprints at pitch 58° / zoom 17. D rendered with terrain enabled at pitch 70° / zoom 16. No CityGML or GLB rebuild was required.
- Projection diagnostic using B′ at pitch 70° / zoom 16: MapLibre anchor **(339.83, 402.30 px)**; Three tile transform **(339.63, 405.39 px)**; residual **−0.20 px, +3.09 px**. This is consistent with corrected horizontal positioning at the tested anchor.
- This fixes the model-to-map axis/translation bug. It does not establish that zoom-scroll flicker is fixed, nor that LOD1 roof surfaces should exactly coincide with LOD0 footprints. Keep the established controlled ABCD comparison and recheck scroll behavior separately.

## E009 — ABCD narrowed to A and D

**Date:** 2026-12-02
**Status:** The controlled Muroran M2 comparison is complete for selecting the next prototype candidate. D is the primary GLB candidate; A remains the MVT control. B, C, and D′ are retired from the active viewer, with measurements retained here.

### Evidence

- Population and area: same **261 building IDs**, bounds **140.970, 42.311, 140.973, 42.314**, z16, four occupied tiles. A is LOD0 footprint extrusion with LOD1 height extent; B/C/D/D′ are full LOD1 solids, so the shapes are related but not geometrically equivalent.
- Payload sizes at the time of this A/B/C/D run: **A 17,894 B raw tile payload / 21,190 B PMTiles archive; B 62,860 B; C 21,128 B; D 14,616 B; D′ 23,232 B**. D is **76.8% smaller than B**, **30.8% smaller than C**, and **18.3% smaller than A's raw tile payload**. The subsequent archive-to-archive result is recorded in E010.
- Repeated browser parse+extension-decode observations after switching the same four tiles three times (seconds; rounded to milliseconds): B **0.003 / 0.001 / 0.001**; C **0.002 / 0.002 / 0.002**; D **0.546 / 0.043 / 0.038**; D′ **0.035 / 0.042 / 0.043**. Warm medians are approximately **B 0.001 s, C 0.002 s, D 0.043 s, D′ 0.042 s**. D's first observed 0.546 s includes some first-use work; decoder initialization/network cost was not separated. D is materially slower to decode than C, but the repeat observations were under 50 ms for all four tiles.
- D is about **31% smaller than C** at the cost of about **21×** C's warm parse+decode time in this browser (0.043 vs 0.002 s). C is a reasonable fallback if decode latency becomes more important than the extra 6.5 kB per selected area.
- D′ is **59.0% larger than D**. Existing decoded-vertex comparison found 14-bit D at **P95 0.0138 m / max 0.0164 m** from plain B; D′ reduces that numerical error, but both errors are far below one screen pixel at z16. Same-view browser comparison did not reveal a useful visual improvement. The 24-bit variant is not justified for this prototype.
- After E008's axis/translation correction, the same 261-building D and D′ views track the diagnostic footprint pattern at pitch 58° / zoom 17. B/C/D/D′ each loaded four tiles. D also rendered with terrain ON at pitch 70° / zoom 16.
- Controlled 5-second pitch-70° zoom capture with direct Stars XYZ terrain, one upward scroll from z16.00 to z16.29–16.78: A recorded **36 render events**, with building-colored pixels and MVT features in **36/36**, and white/empty samples **0/0**. D recorded **39 render events**, with building-colored pixels in **39/39**, white/empty samples **0/0**, and MVT features **0/39** as expected with its MVT layer disabled. This did not reproduce a blank frame or flicker. The probe samples MapLibre render events and a central 64×64 pixel patch, not every compositor refresh.

### Decision and limits

- For this compact, dense Muroran area, D is the best GLB continuation: it renders after the matrix fix, has the smallest measured full-LOD1 tile payload, and its 14-bit placement error is below visible tolerance here. Keep A as a native MapLibre control. Remove B/C/D′ from the active viewer to focus the next cycle.
- Keep the conclusion scoped to this 261-building z16 test. A and D have different geometric semantics; this is not proof that D wins in every area or at every zoom.
- At the time E009 was written, D had not yet been written to PMTiles. The first archive packaging and local archive checks are recorded in E010. Browser HTTP Range reads, cold-start first-use time, GPU upload time, and whole-frame/FPS behavior remain open.

### Reproduction and environment

- Browser: MapLibre GL JS **6.20.0**, Three.js **0.186.1** GLTFLoader + Draco decoder **1.5.7**; same workspace browser session throughout. Browser engine build and GPU identity remain unrecorded.
- Matched sizes and conversion measurements: see E004/E005. Browser switched B/C/D/D′ three times for decode timing, then selected A and D at pitch 70° / zoom 16 and used the viewer's 5-second capture control with one wheel-up gesture.
- No source geometry, GLB payload, or generated archive was rebuilt for E009; the only production-path correction was the JavaScript transform recorded in E008.

### Earlier datum research (superseded)

- The earlier GSI/EPSG investigation and proposed JGD2011-to-JGD2024 correction were superseded by the project owner's clarification recorded under E004. No height transformation is planned. A terrain residual can still be measured as a display diagnostic, without applying a datum correction.
+
## E010 — First D GLB PMTiles archive

**Date:** 2026-12-02
**Status:** Four matched D/Draco GLBs are packaged as a PMTiles v3 archive. The PMTiles CLI verified the archive structure, its tile extraction output matches every input GLB byte-for-byte, and the browser loaded all four tiles from the archive and rendered D. The published GitHub Pages demo and archive delivery have since been checked; see E011 for the whole-city local build.

- Added `scripts/package_m2_pmtiles.py`. It reads the four z16 D tiles, creates a temporary ignored MBTiles database with the GLB bytes unchanged, and invokes the established `pmtiles convert` CLI. MBTiles uses TMS row numbering at the conversion boundary; the PMTiles directory exposes the original XYZ addresses.
- The CLI maps custom `format=glb` to PMTiles `tile_type=Unknown` (0), but its default header left `tile_compression=Unknown` (0). The script therefore uses `pmtiles edit` to explicitly set tile compression to `None` (1), consistent with direct Draco-compressed GLB bytes. The PMTiles CLI then verifies the edited archive.
- Archive: `docs/murorantiles.pmtiles`, **15,005 B**, SHA-256 `8c65ee9aa0b364c9545a7708ebeb2acd9aa655e183d12d627d8cd2431dd27ec8`. The input payload sum is **14,616 B**; the archive contains **4** addressed tiles. Extracted tile payload sizes: median **2,872 B**, P95 **7,688 B**, maximum **7,688 B**. The matched A archive is copied to `docs/muroran-mvt.pmtiles` (21,190 B); both are small, intentionally versioned static-demo assets.
- Compared with A's 21,190 B PMTiles archive for the same four tile addresses, D's archive is **29.2% smaller**. This is a storage comparison; A's LOD0 footprint extrusion and D's full LOD1 surfaces are not geometrically equivalent.
- Package step: **0.1223 s** on the successful docs-output run, including MBTiles conversion, header edit, structural verification, metadata/header inspection and four byte-for-byte tile extraction checks. `pmtiles` CLI **1.28.0** (commit `9a400a68d039dfa71e1706f154139558cbd1999f`). The timed value includes local command startup and should not be treated as a general throughput benchmark.
- PMTiles metadata identifies `murorantiles:format=glb`, convention version `1`, and no tile compression. The archive is a standard PMTiles v3 container carrying application-level GLB tile payloads; no PMTiles specification extension was introduced.
- The active A/D demo reads D tile payloads from this PMTiles archive by z/x/y using PMTiles.js, while A uses a separate MVT PMTiles source. The browser loaded all four D tiles from `docs/abcd.html`, showed the buildings, and switched A→D without console errors. The local server implements HTTP byte ranges. A fresh-page parse+decode observation was **0.521 s**; subsequent observations in the same session were **0.063 s** and **0.040 s**. First-use decoder/network cost is not isolated, so these are observations, not a cold-start benchmark. Exact HTTP status and wire bytes were not captured.
- The D viewer material uses `MeshStandardMaterial`, with Muroran industrial-furnace amber-gold (`#ffca55`) and strong warm key/rim lights for contrast over the dark basemap; a cool fill gives edges a second highlight. Emissive material was removed as too neon-like; the current look comes from material color and lighting. GLB geometry is unchanged. No textures or UV mapping were added.
- The static site is prepared in `docs/`, with `index.html`, the A/D demo, the MVT control, and two small PMTiles archives. `docs/abcd-data.json` supplies the fixed tile list and measurements. The former `demo/` URLs remain local symlinks to the published pages. PMTiles' documentation says GitHub Pages can host an archive below its repository limit, but [discussion #582](https://github.com/protomaps/PMTiles/discussions/582) records intermittent Firefox/Range-cache failures. The hosted Pages URL has not yet been tested; keep this caveat visible and validate it before relying on the published reader.
- GLB is inserted below MapLibre symbol layers so Stars place names/annotations draw over the 3D buildings. This deliberately favors label legibility over depth occlusion by the buildings; the local browser screenshot confirmed labels remain visible over the buildings.

### Reproduction

```sh
python3 scripts/package_m2_pmtiles.py
python3 scripts/serve_demo.py
```

Open `http://127.0.0.1:8000/docs/abcd.html` and switch between D and A. D reads its tiles from `docs/murorantiles.pmtiles`; the default package inputs are `build/m2/matched/D/16/{x}/{y}.glb`.

## E011 — Whole-city Muroran A/D comparison at z16

**Date:** 2026-12-03
**Status:** Successful full-city z16 build and local browser review. D is smaller than A for this dataset and zoom, while retaining full LOD1 solids. This is evidence for the current Muroran direction, not a general result across zoom levels or cities.

### Source and fixed scope

- Dataset: Project PLATEAU 3D city model, Muroran FY2022, CityGML v4, product specification 4.1. Official archive: https://assets.cms.plateau.reearth.io/assets/ab/da35f0-8c55-43d1-ad9e-1689bbc084a8/01205_muroran-shi_city_2022_citygml_4_op.zip
- Catalog/HTTP archive size: 238,403,688 B. HTTP ETag observed: 75435cd753235c13bda4f48e194df54e (not a cryptographic checksum). Full archive SHA-256 was not measured.
- The ZIP central directory has 312 entries, including 100 building GML files. The fetch script used HTTP Range requests to obtain only udx/bldg/*_bldg_6697_op.gml; it transferred 22,778,095 B, extracted 508,426,846 B, and validated each selected member's ZIP CRC and uncompressed size. No full archive download was needed.
- Building GML aggregate SHA-256: 260aaf0bfa2edd66b8933d0491aa070083127834652c099bdef5c80336f22b2d. All inspected srsName values were EPSG:6697. No vertical datum correction was applied.
- Selection bounds (west, south, east, north): 140.8, 42.2, 141.2, 42.5; z16. The rectangle covers Muroran's complete building distribution with margin. A assigns each complete LOD0 footprint to tiles by its representative point; D uses the same selected building population and one owner tile per building.
- The area includes industrial waterfront, central dense blocks, detached and mid-rise neighborhoods, and sparser hillsides. Measured source footprint envelope: 140.908446–141.048746°E, 42.302084–42.420657°N. Selected buildings: 55,906.

### Geometry and population

- A: LOD0 footprint extrusions; height is the min-to-max Z extent of that building's LOD1 solid. This is not a full LOD1 roof/wall mesh. min_height is omitted.
- D: full LOD1 solids, converted to per-z16-tile local GLB and compressed with 14-bit position quantization plus Draco. This preserves source LOD1 face geometry up to conversion/quantization, unlike the footprint extrusion.
- Source measuredHeight is absent for 4,447 buildings. They were not dropped: A uses the LOD1 solid Z extent as height, matching D's measured solid extent. Population IDs are matched, but the geometries are intentionally not equivalent.
- The first full-city parser run exposed 51 solids with interior rings. The parser was corrected to retain and triangulate inner rings; the completed build reports 0 geometry conversion failures and all 55,906 buildings have usable LOD1 solids.
- LOD1 solid height min/median/max: 2.0 / 5.819 / 71.572 m. Base Z min/median/max: -0.56 / 24.385 / 485.46 m.

### Results

| Metric | A · MVT footprint extrusion | D · Draco GLB solids |
| --- | ---: | ---: |
| Buildings | 55,906 | 55,906 |
| Occupied z16 tiles | 374 | 369 |
| Tile payload total | 3,448,161 B | 2,697,360 B |
| PMTiles archive | 3,452,363 B | 2,698,536 B |
| Tile payload median / P95 / max | 5,780 / 28,929 / 44,034 B | 4,752 / 20,624 / 32,560 B |

D's archive is 753,827 B (21.84%) smaller than A's. D is 80.75% smaller than the same tiles as plain GLB (14,010,540 B before Draco). This conclusion is scoped to z16: archive tile sets differ because A clips MVT features at tile boundaries while D assigns complete buildings to an owner tile.

### Time and environment

- Partial source GML Range transfer: 22,778,095 B; extracted building files: 508,426,846 B.
- A extraction/matching: 25.959 s; Tippecanoe: 1.862 s; PMTiles conversion: 0.162 s.
- M1 parse/projection and plain GLB build total: 105.459 s (projection 3.588 s, GLB/OBJ tile conversion 74.255 s).
- D Draco conversion: 94.241 s; PMTiles packaging: 0.0953 s.
- Runtime: macOS 27.2.1 arm64; Python 3.9.6; Shapely 2.0.7; GDAL 3.13.1; Tippecanoe 2.79.0; PMTiles CLI 1.28.0; gltfpack 0.19; gltf-pipeline 4.3.1; MapLibre GL JS 6.20.0; Three.js 0.186.1; PMTiles.js 3.2.0.
- Both generated archives passed pmtiles verify; all 369 D tile payloads were extracted and byte-compared with source GLBs.

### Browser review and limits

The local A/D viewer loaded the 369 D tiles and displayed buildings at central, west, east, south, and north parts of the city at their expected map locations. During a 5-second z17→z16.27–16.71 zoom capture, a central 64×64 pixel sample saw A buildings in 27/27 render samples and D buildings in 38/38; white/empty samples were 0 for either variant. This is a central-pixel diagnostic, not full-frame FPS, compositor refresh, or GPU-upload measurement.

The all-city archive currently contains z16 only. Overview zooms, lower-zoom aggregation/generalization, GPU upload and frame performance, network cold-start, and quantitative PLATEAU/terrain residual remain unmeasured. Full-city output stays under ignored build/; only the earlier 261-building demo is published.

### Reproduction

First fetch the 100 building GML members with:

```sh
python3 scripts/fetch_muroran_buildings.py
```

Then run:

```sh
python3 scripts/build_m0.py --input data/raw/plateau-01205-muroran-2022-v4/udx/bldg --output-dir build/citywide/all-lod1-a --bbox 140.8 42.2 141.2 42.5 --zoom 16
python3 scripts/build_m1.py --input data/raw/plateau-01205-muroran-2022-v4/udx/bldg --output-dir build/citywide/all-lod1-m1 --bbox 140.8 42.2 141.2 42.5 --zoom 16
python3 scripts/build_m2_matched_mvt.py --input data/raw/plateau-01205-muroran-2022-v4/udx/bldg --output-dir build/citywide/all-lod1-a --bbox 140.8 42.2 141.2 42.5 --zoom 16
python3 scripts/build_m2.py --input-dir build/citywide/all-lod1-m1 --m0-dir build/citywide/all-lod1-a --output-dir build/citywide/all-lod1-d --variants D
python3 scripts/package_m2_pmtiles.py --input-dir build/citywide/all-lod1-d --output build/citywide/all-lod1-pmtiles/muroran-citywide.pmtiles --mvt-archive build/citywide/all-lod1-a/muroran-m0.pmtiles --m1-metrics build/citywide/all-lod1-m1/metrics.json
```

## E012 — D-only whole-city zoom coverage and pixel scale

**Date:** 2026-12-03
**Status:** Historical first multizoom build, superseded by E013's z13–z16 experiment and product archive. This run remains useful as a z12 control and earlier visual measurement.

- The z12 build groups the same 55,906 LOD1 buildings into **4** owner tiles. Plain GLB payloads total **19,988,356 B**; after 14-bit Draco they total **1,535,376 B**. Tile payload median / P95 / max: **396,640 / 542,072 / 542,072 B**. PMTiles archive: **1,535,800 B**.
- The existing z16 D tier has **369** tiles, **2,697,360 B** total Draco GLB payload, and **2,698,536 B** as a standalone PMTiles archive. Tile payload median / P95 / max: **4,752 / 20,624 / 32,560 B**.
- Combined D-only archive, containing z12 and z16: **4,233,963 B**, 373 addressed tiles, payload sum **4,232,736 B**. PMTiles v3 type Unknown (0), compression None; all 373 payloads passed byte-for-byte extraction verification. This combined archive remains under 5 MB and far below GitHub's per-file 100 MiB repository cap.
- Browser review loaded all four z12 tiles (the complete city) from PMTiles. Parse + Draco observations across separate page loads were **0.225–0.280 s**. At z12 the view reads as a useful whole-city 3D overview; z14–15 views using the same z12 tier remained visually coherent. This test loaded every tile at the selected zoom tier and did not cull to the viewport. GPU upload and compositor/FPS remain unmeasured.
- Footprint pixel width was estimated from each LOD0 polygon's minimum rotated rectangle, using a local tangent-plane conversion near 42.36°N and Web Mercator pixel scale. Selected width percentiles were: P01 **1.29 m**, P05 **1.78 m**, P10 **2.05 m**, P25 **3.03 m**, median **6.97 m**, P75 **8.94 m**. Estimated pixel widths at z12: P05 **0.13 px**, P10 **0.15 px**, median **0.49 px**; at z16: P05 **2.01 px**, P10 **2.32 px**, median **7.89 px**. The minimum geometry width includes narrow/outlier footprints; these are indicators for choosing the map floor, not a screen-space visibility guarantee.
- At the time of E012, the viewer used z12–z16: below z12, buildings were left to bvmap; z12–15 used four overview GLBs; z16 used 369 detail GLBs. E013 replaces this with z13–z16 data tiers and a z13–13.8 opacity ramp.
- GLBs contain merged geometry only: the inspected z12 file has a single unnamed node and mesh, POSITION/index attributes, and no per-building IDs, extras, or semantic attributes. PMTiles supplies the external XYZ address. The product site describes Cesium GLTF reading as a future possibility, not a verified capability.

The browser-facing proposal is now D-only. MVT A remains in the E001/E011 experimental record as a historical/control measurement; the product site does not build or serve a citywide A archive.

## E013 — constrained faces, multizoom data and precision budget

**Date:** 2026-12-03
**Status:** The malformed roof was traced to unconstrained Delaunay filtering and fixed. Data zooms 12–16 were generated and measured; the product PMTiles contains only z13–16. The repaired building, opacity ramp, below-z13 basemap handoff, and display views z13–22 were visually checked. The viewer uses z16 data through display z22; z18 remains a candidate display cap pending owner choice.

### Geometry diagnosis and fix

- The reported structure is PLATEAU building `01205-bldg-9832` in `63403798_bldg_6697_op.gml`. Its LOD1 top ring is valid and concave.
- The old `shapely.ops.triangulate` path created 10 candidate triangles, then discarded triangles not fully covered by the polygon. Only 7 remained, covering **56.8%** of the roof area. This left the large triangular holes visible in the viewer.
- GEOS constrained Delaunay triangulation returns 8 roof triangles and covers **100%** of the polygon area. The pipeline now calls the established GEOS C API (GEOS 3.10+), and checks the sum of triangle areas against the face area. Shapely remains pinned at 2.0.7; the local system GEOS is 3.14.1.
- The corrected multizoom build retained all **55,906** LOD1 solids and reported **0** geometry failures. The report's z12–z16 test output has 538 tiles; the product archive deliberately excludes its 4 z12 control tiles.

### Tile bytes

All values below are compressed Draco GLB tile payloads. P95 is nearest-rank over sorted tile sizes.

| Data zoom | Tiles | Payload total | Median / P95 / max |
| --- | ---: | ---: | ---: |
| z12 control | 4 | 1,529,640 B | 394,756 / 540,704 / 540,704 B |
| z13 | 13 | 1,736,928 B | 163,968 / 343,640 / 343,640 B |
| z14 | 38 | 1,983,424 B | 31,536 / 179,416 / 225,632 B |
| z15 | 114 | 2,289,568 B | 12,704 / 67,544 / 87,664 B |
| z16 | 369 | 2,734,944 B | 4,792 / 20,720 / 33,120 B |

The z13–z16 product payload is **8,744,864 B**. Its verified PMTiles v3 archive is **8,746,517 B (8.34 MiB)**, containing 534 addressed tiles, tile type Unknown (0), and tile compression None. SHA-256: `127fcd84a76cb4b951a804ce1cd15f73f205d171c75b3cdd39a2e2cfcf7fafa3`. All archived payloads were extracted and byte-compared with their source GLBs. Including z12 as a product tier would add **1,529,640 B** of payload; z12 remains available in ignored build outputs for comparison.

### Position resolution and display scale

The D GLBs use 14-bit Draco position quantization. For each encoded position accessor, the quantization interval is its local-metre bounding span divided by 16,383. East/south are tile-local ground metres; up is metres. The table reports the per-tile maximum horizontal vertex displacement bound (half the diagonal of the east/south quantization cell):

| Data zoom | P50 | P95 | Max |
| --- | ---: | ---: | ---: |
| z12 control | 0.251 m | 0.270 m | 0.270 m |
| z13 | 0.122 m | 0.157 m | 0.157 m |
| z14 | 0.072 m | 0.081 m | 0.081 m |
| z15 | 0.036 m | 0.041 m | 0.043 m |
| z16 | 0.018 m | 0.021 m | **0.026 m** |

For z16, the encoded east grid step is 2.57 cm at the median, 3.00 cm at P95 and 4.17 cm at max; south is 2.72 / 2.97 / 3.87 cm; the vertical step is 0.19 / 0.56 / 0.91 cm. The worst tile is `16/58435/24248`.

The Muroran dataset record assigns quality “Map Information Level 2500 equivalent.” PLATEAU describes that quality class as horizontal position standard deviation at or below 1.75 m and elevation at or below 0.66 m, while noting some datasets are more accurate. This is a statistical quality class, not a per-vertex maximum-error guarantee. The [Muroran dataset record](https://search.ckan.jp/datasets/www.geospatial.jp__ckan__dataset:plateau-01205-muroran-shi-2022) carries the class; PLATEAU's [accuracy explanation](https://www.mlit.go.jp/plateau/learning/tpc03-3/) defines the standard deviations. The downloaded individual GML members do not state a more precise numeric position error.

At latitude 42.33° and MapLibre's 512 CSS-pixel world tile, map scale is approximately 7.064 m/px at z13, 4.057 m/px at z13.8, 0.883 m/px at z16, 0.221 m/px at z18 and 0.0138 m/px at z22. The z16 maximum quantization bound is 0.03 px at display z16, 0.12 px at z18 and 1.88 px at z22. The dataset's 1.75 m horizontal standard deviation corresponds to about 1.98 px at z16, 7.93 px at z18 and 127 px at z22. The worst z16 quantization bound is about 1.5% of the published 1.75 m standard deviation; even at z22, source-position uncertainty is much larger than the quantization step. At ordinary display zooms, 14-bit quantization is therefore comfortably finer than the source quality class. At z22 the quantization grid itself can become visible at edges, but finer encoding would not restore source detail. This supports z16 as a sensible data maximum and z18 as a sensible default display cap; z22 is an overzoom review point, not a precision target.

In the local browser, the reported building was revisited at display z15.36 after rebuilding the roof with constrained triangulation; the formerly missing triangular roof area was filled. At z12.9 the D layer was removed and the bvmap 2D context remained. The loaded z13 layer was invisible at display z13 (opacity 0), visibly semi-transparent at z13.4 (opacity 0.5), and opaque at z13.8 (opacity 1). The opacity function updates on each MapLibre `zoom` event, while tile-tier changes happen at `zoomend`.

Representative views at display z13, 13.4, 13.8, 14, 15, 16, 17, 18, 20, 21 and 22 were reviewed. The viewer loaded the matching z13, z14 and z15 tiers and z16 at display z16 and above; the z16 panel reported 369 tiles, 2.61 MiB, and 0.328 s parse+Draco in this browser session. Views stayed aligned with the basemap across those transitions. z18 and z22 were compared on the same target area: z22 displayed the same z16 geometry at a much tighter crop, with no new shape detail and no obvious quantization artifacts in the reviewed roof edges. z18 keeps more surrounding context and remains the preferred display-cap candidate; the viewer's maxZoom stays 22 pending owner choice.

MapLibre GL JS 6.20.0 requires WebGL2; its custom layer receives the WebGL2 context, which this page passes to Three.js. The GLB is decoded by GLTFLoader/DRACOLoader and rendered in that shared WebGL2 context. This is not a direct shader feed.

### Runtime and limits

- Input GML: **508,426,846 B** (100 building GML files). The five-level build took **565.526 s** end to end; M1 geometry generation took **374.997 s**, D Draco conversion **142.031 s**, and packaging the four product tiers **0.178 s**.
- Environment: macOS 27.2.1 arm64; Python 3.9.6; Shapely 2.0.7; GEOS C API 3.14.1; GDAL 3.13.1; gltfpack 0.19; gltf-pipeline 4.3.1; PMTiles CLI 1.28.0; MapLibre GL JS 6.20.0; Three.js 0.186.1.
- The viewer shows D from display z13 and fades to full opacity at z13.8. Data tiers z13–16 are selected at display z13–16, and z16 is reused through z22. The repaired building, fade, below-z13 handoff, and representative z13–22 views were visually checked. GPU upload, full-frame FPS, and terrain residual remain unmeasured.

## E014 — z16 data overzoom and viewer maxZoom diagnosis

**Date:** 2026-12-03
**Status:** The displayed z16→22 failure was traced to the local product page's `maxZoom: 18` setting, introduced while applying the z18 candidate as a hard cap. The PMTiles z16 reuse path and custom-layer anchor transform were not the cause. The viewer maxZoom was restored to 22 as requested; z18 remains a candidate, not a final owner decision. After the change, z16 geometry remained visible at z16, z18, z20 and z22 at the fixed camera.

### Reproduction and evidence

- The existing local demo at `http://127.0.0.1:8000/docs/citywide.html` was used. Starting at z15, the panel reported D z15 / 114 tiles; at z16 it reported D z16 / 369 tiles. The browser displayed the buildings and retained the same camera center, pitch, and bearing.
- On the working-tree version before correction, `docs/citywide.html` set MapLibre `maxZoom: 18`. Thus users could not interactively zoom farther than z18 even though `activeZoomLevel()` correctly returned data z16 for every zoom >=16 and `showLevel()` intentionally avoided reloading when the active tier remained z16. This was the direct cause of the reported failure to reach z20/z22.
- After restoring `maxZoom: 22`, the same location, center, pitch and bearing were checked at z16, z18, z20 and z22. Buildings stayed aligned with the basemap and visible. The info panel continued to report D · LOD1 · z16 / 369 tiles and 2.61 MiB at every zoom; after the initial z16 load (parse + Draco 0.327 s, complete load 0.885 s in this browser session), zooming within the tier required no new GLB parse/load. No flicker or anchor drift was observed in this short visual check.
- The local `serve_demo.py` invocation could not bind to 127.0.0.1:8000 under this execution sandbox (`PermissionError`). The already-running local demo at that URL served the working-tree files and was reused for browser checks. The pre-fix and post-fix screens were reviewed at the same camera; the pre-fix code limited interactive zoom at 18, while the post-fix page allows z22.

| Display zoom | Selected data tier | Buildings visible | Transferred GLB / parse+Draco | Screenshot |
| --- | ---: | --- | --- | --- |
| z16 | z16 | Yes | 2.61 MiB / 0.327 s parse + Draco | Browser capture reviewed |
| z18 | z16 | Yes | Same loaded set; no new parse/load observed | Browser capture reviewed |
| z20 | z16 | Yes | Same loaded set; no new parse/load observed | Browser capture reviewed |
| z22 | z16 | Yes | Same loaded set; no new parse/load observed | Browser capture reviewed |

## E015 — steel material and temper-blue interface accent

**Date:** 2026-12-03
**Status:** Steel/blue palette applied only in `docs/citywide.html` and visually reviewed over the unchanged bvmap-koicha-nightsky basemap. This is a palette proposal for owner review, not a durable design decision.

- Building material changed from gold to silver-blue steel (`#b9c7d8`), with metalness 0.42 and roughness 0.34. Key and fill lights were shifted to neutral/cool blue; the warm orange furnace light was replaced with a subdued temper-blue light so the overall building reads as steel.
- Panel border, brand metadata and statistics use temper-blue accents based on `#2e4a8a`; the panel background shifts to blue-black. The external basemap style was not changed.
- The z16, z18, z20 and z22 views were checked at the same camera after the change. Building silhouettes and positions remained stable; metallic highlights read as cool steel against the dark context. A possible alternative is to restore a low-intensity orange furnace rim light while retaining the steel material and blue UI accents; owner preference remains open.

## E016 — Muroran landmark flight plan and route overlay

**Date:** 2026-12-03
**Status:** The landmark tour, shared camera-target path, and terrain-sampled 3D route are in `docs/citywide.html` and were visually checked locally. The camera now follows the path tangent and allocates a three-minute playthrough by path length; it still follows a hand-authored scenic spline, not a railway or road centerline.

- The hand-written camera plan makes close, high-pitch passes around Muroran Station, Cape Chikyu, Mount Sokuryo, Hakucho Bridge, and the industrial port/shipyard waterfront, with a maximum zoom of 18. Play and previous/next interpolate the map center along the same centripetal Catmull–Rom horizontal path used by the overlay; zoom and pitch ease between stops, while bearing follows the horizontal path tangent so the view looks ahead. A three-minute full playthrough is divided in proportion to segment length.
- bvmap exposes 8,796 loaded `RdCL` line features through `map.querySourceFeatures('bvmap', {sourceLayer: 'RdCL'})`; 387 intersect a 0.02° box around the central-city camera view. This confirms a direct centerline source, but no network stitching or road-following path has been implemented yet.
- The live `bvmap-koicha-nightsky` style JSON exposes `RailCL` as the railway-centerline source layer. Its JR features are distinguished by `vt_rtcode: "JR"`; `vt_railstate` identifies tunnels, underground sections, and bridges/elevated sections, while `vt_sngldbl` identifies station sections and track configuration. A view of the local tour showed railway geometry in the industrial/urban corridor. The current spline has not been snapped to those lines. A dedicated Muroran Main Line scenario should use these source geometries, join tile-split features, and derive forward bearing from the resulting track path.
- `map.queryTerrainElevation` returned sampled values after `idle`, including about 93 m at the Cape Chikyu shot and 194 m at the Mount Sokuryo shot. The shared route samples terrain every ~24 m and draws a Three.js tube 24 m above sampled ground for visibility.
- Local browser review confirmed Play advanced from stop 1 to stop 3 while the map center followed the displayed path. The path describes the camera target/map center, not the camera eye; the visible 24 m tube offset is not a claim about flight altitude. It is still not a road route.
- Railway scenario research found that stars' current bvmap style contains the JR line geometry and useful rail-state attributes. Multiple concise scenarios (scenic flight, Muroran Main Line, and later a city-hall landing) would clarify distinct flight intentions; add a selector only when at least two complete paths are ready.
- A PLATEAU-aware Muroran City Hall landing is feasible as a small dedicated beat, but is not implemented. The local source GML contains candidate building `01205-bldg-55591` in `63403777_bldg_6697_op.gml`; its LOD1 solid has a horizontal roof face at 17.882 m, while `measuredHeight` is 22.8 m. The candidate roof point is 140.9737643, 42.3152062, in z16 tile 16/58431/24250, which is present in the D dataset. Use the roof-face geometry, not `measuredHeight`, for contact height. The building-to-city-hall identity and roof point still need visual confirmation against the official address at 幸町1番2号. A true landing also needs control of the camera eye/clearance; moving MapLibre's center target to the roof is not itself a landing. A plaza jump needs a verified open-space point and terrain-height check.
- The shot-script and industrial shipyard-tour pacing were informed by [dwg7/dorayaki](https://github.com/dwg7/dorayaki). This implementation remains a compact MapLibre-native plan rather than a port of dorayaki's player.

## E017 — Muroran Main Line geometry feasibility

**Date:** 2026-12-03
**Status:** A short connected JR line candidate was extracted from the live bvmap source in the local MapLibre page. This confirms feasibility for a bounded railway scenario; it is not yet a citywide rail-network solution.

- At display z14.03 around Muroran Station, `map.querySourceFeatures('bvmap', {sourceLayer: 'RailCL'})` returned 140 loaded railway features, including 29 with `vt_rtcode: "JR"`. The JR set contained 27 `LineString` and 2 `MultiLineString` features; flattening multi-lines produced 32 line parts.
- Endpoints snapped to a 1e-5-degree grid (about 0.8 m east-west and 1.1 m north-south at Muroran) yielded a largest tunnel-bearing component of 15 parts and 54 vertices. It had exactly two degree-1 endpoints and fourteen degree-2 nodes, no branches, and measured approximately 2,426 m along the source vertices. Its endpoints were [140.99578, 42.32622] and [140.97635, 42.31773]. The component carried `通常部` and `トンネル` rail states, and `複線以上`, `駅部分`, and `非表示` track classifications.
- This is enough for a short camera run along connected line geometry. Since `querySourceFeatures` only returns currently loaded tiles, a scenario must first bring this corridor into view and wait for source tiles to load. The route extractor must handle `MultiLineString`, tile-split parts, and a small endpoint tolerance. The candidate itself contained no bridge state; that does not establish whether other Muroran Main Line segments contain bridges.
- The evidence was obtained from the actual live style source and decoded feature geometries, rather than the style catalogue description alone. A temporary in-page diagnostic was removed after measurement.

## E018 — Railway-following camera scenario

**Date:** 2026-12-03
**Status:** The local citywide demo now offers a separate Muroran Main Line scenario beside the scenic tour. The browser loaded the railway route, showed its route overlay, and visibly advanced the camera along the extracted line.

- Selecting the railway scenario moves to the Muroran Station corridor at z14.03, waits for bvmap tiles, queries the live `RailCL` source layer, flattens `LineString`/`MultiLineString` features, joins endpoint-matched segments, and selects the longest unbranched JR component containing a non-surface rail state. No route coordinates are hand-entered.
- The measured candidate is about 2.43 km and becomes 15 camera stops spaced at roughly 220 m, plus state transitions. Play uses the existing three-minute length-proportional animation and computes bearing from the path tangent, looking along the travel direction. The z16 camera begins at the eastern end near 140.99578, 42.32622 and proceeds southwest toward Muroran Station.
- The route overlay is colored by source state: normal line, tunnel, or bridge/elevated. The selected sample contains ordinary and tunnel sections; it contains no bridge section, so the bridge color is implemented but not exercised by this route. Stop labels also expose the current state and distance.
- A local browser check confirmed the selector, z16 route view, route overlay, and camera movement after Play (map hash changed along the route; first stop advanced about 34 m during a 1.8 s observation). Scenic playback remains the default. This short viewport-derived sample is a prototype, not a persistent citywide rail graph; its behavior depends on the currently served bvmap style and loaded source tiles.

## E019 — City Hall roof-position arrival and plaza jump

**Date:** 2026-12-03
**Status:** A third selectable scene locates the PLATEAU City Hall model and the adjacent plaza, reads terrain height, and animates a roof-position arrival followed by a jump to the plaza while retaining the product z18 cap. It is a visual arrival effect, not a physical camera touchdown.

- At z17–18 the candidate PLATEAU model `01205-bldg-55591` in `63403777_bldg_6697_op.gml` aligns with the `室蘭市役所` basemap label and the expected City Hall footprint. The CityGML LOD1 horizontal roof face is at 17.882 m; `measuredHeight` is 22.8 m and is not the roof contact elevation.
- The open parcel immediately south of the building was selected as plaza point [140.97385, 42.31458]. `map.queryTerrainElevation(..., {exaggerated:false})` returned 2.4 m. The roof-to-plaza vertical difference is therefore about 15.5 m using the project’s adopted PLATEAU/Mapterhorn height alignment.
- MapLibre GL JS 6.20.0 exposes `calculateCameraOptionsFromCameraLngLatAltRotation`, which converts a camera position and rotation to regular map camera options. A camera 2 m above the 17.882 m roof at the roof coordinate resolves to display z24.6 in this viewport. Allowing that zoom made the bvmap/PLATEAU view blank. The ordinary product cap is z18, so the scene clamps to z18 and remains visible instead of claiming physical contact. The cap is restored to z18 when changing scenarios.
- At z18 the roof-position arrival and plaza scene completed in the browser with the buildings and basemap still visible; the URL ended near [140.97385, 42.314574, z18]. The camera position requested by the script is not physically realized once the maxZoom clamp applies. Exact roof contact remains an open idea only if it can be done without blanking the map or changing the chosen display cap.
- The scene uses the verified roof-face elevation and queried plaza DEM height; it does not alter or synthesize building geometry. The route overlay is disabled for this scene because the existing overlay represents camera targets rather than the camera-eye arc.

## E020 — Sapporo LOD2 single-mesh conversion feasibility

**Date:** 2026-12-04

**Status:** A bounded Sapporo sample confirms that individual mesh files can be fetched and that the current projection and constrained triangulation work for most selected LOD2 buildings after resolving shared polygon references. This did not produce GLB or PMTiles: the environment lacks `gltfpack`, and the production reader assumes inline LOD1 surfaces. No repository implementation or generated data was changed by the trial.

- The official PLATEAU catalog/API identifies Sapporo (`01100`), data year **2020**, registration year **2024**, CityGML specification **4.1**. Dataset page: https://www.geospatial.jp/ckan/dataset/plateau-01100-sapporo-shi-2020. API query: https://api.plateauview.mlit.go.jp/datacatalog/citygml/mm:64414267?types=bldg. The API is marked experimental.
- Mesh `64414267` has `maxLod: 2` and a direct GML URL: https://assets.cms.plateau.reearth.io/assets/be/3b8cfb-5459-4f9d-b08c-fb4ab72fbdbd/01100_sapporo-shi_city_2020_citygml_7_op/udx/bldg/64414267_bldg_6697_op.gml. Its `srsName` is EPSG:6697. The data license was not confirmed from the API response; confirm it on the dataset page before redistribution. A full-city archive checksum was not obtained.
- Only this GML was downloaded. Server-reported gzip size: **2,258,463 B**; decompressed size: **31,270,016 B**; SHA-256 of the downloaded GML: `6b5e4f1421f3f9de8cfcac2e17057e3f1c5019984f70d51c42b0a18922383966`. The roughly 2.7 GB full-city archive was not downloaded.
- Fixed sample: bbox `[141.347, 43.055, 141.350, 43.057]`, data z16. The selected sample has **85 buildings**, of which **50** have LOD2. It was chosen for its compact extent and high LOD2 concentration within one mesh.
- The production attempt was `python3 scripts/build_m1.py --input /private/tmp/64414267_bldg_6697_op.gml --bbox 141.347 43.055 141.350 43.057 --zooms 16 --output-dir /private/tmp/sapporo-citywide-m1`. It stopped in **0.34 s** during preflight with `Missing required executable: gltfpack`. Environment versions reported by the agent: Python system interpreter, Shapely **2.0.7**, GDAL **3.13.1**.
- The incompatibility is structural: Sapporo LOD2 `lod2Solid` surfaces use `gml:CompositeSurface` with `xlink:href` references to shared `gml:Polygon` elements; `build_m1.read_solid` expects inline LOD1 polygons. A temporary resolver handled **4,694** surface references. Using the project CRS transform and constrained triangulator then produced **79/85** buildings: **44 LOD2** and **35 LOD1 fallback**. **6** failed the existing 0.02 m planarity check, with residuals from **0.048 m to 7.703 m**. Successful output was **5,912 triangles**, **3,113 vertices**, and **198,677 B** of tile-local OBJ across z16 tiles `16/58499/24066` and `16/58499/24067`, in **2.55 s**.
- This is geometry feasibility only. It is not a GLB/PMTiles size result and does not establish the storage advantage of D for Sapporo. The follow-up must choose a defensible non-planar-face policy, resolve LOD2 references in a bounded way, and complete GLB plus PMTiles packaging before comparing formats.

## E021 — Camera route, terrain clearance and compact tour controls

**Date:** 2026-12-04
**Status:** The Path toggle shows the estimated 3D camera-eye trace recorded during playback. Continuous seeking works for the landmark and City Hall scenes. Terrain clearance remains a heuristic and needs review on the steep route sections.

- The old route mesh sampled terrain every 24 m, raised each point by 24 m, then passed those points through a Catmull–Rom tube. That smoothing can dip below the terrain between samples. We also tried a draped GeoJSON line for the map centre. The current Path control shows only the estimated camera-eye trace, which playback records without a preloaded terrain profile.
- MapLibre GL JS 6.20.0's public `Map` API documents `calculateCameraOptionsFromCameraLngLatAltRotation`, but no `getFreeCameraOptions` method. The camera-eye estimate uses zoom, pitch, bearing, viewport height, a 36.9° field-of-view assumption, and sampled terrain elevation. A playback check raises the camera by lowering pitch when estimated clearance falls below 35 m; missing terrain uses a 22° pitch fallback. This is a safety heuristic, not a proven clearance bound.
- The first playback implementation failed because it called the undocumented `getFreeCameraOptions()`. A separate Three.js `CatmullRomCurve3.getPointAt()` error also appeared in the earlier run. The implementation now uses a fixed arc-length sample table and the documented map camera conversion. A short browser playback advanced through the route with no new error; the older console entries remained from the failed attempt.
- Fresh browser review showed the attribution collapsed, the map panel at **356 px** outer width (from 496 px; **28% narrower**), and three tour buttons instead of five. The active tier line now uses `z15 / 114 tiles / 2.18 MiB / 0.250 s` format. A z14 browser read measured `z14 / 38 tiles / 1.89 MiB / 0.533 s` in that session.
- Clicking the range input moved the landmark route to **50%**. Playback resumed from **51%** and advanced to **51.4%** in 2.5 seconds before it was stopped. The same slider moved the City Hall scene to its midpoint (roof approach complete, plaza jump at 0%). These are UI checks, not a review of all route heights.

Next, inspect clearance around Cape Chikyu and Mount Sokuryo, replace the FOV estimate with a directly controlled camera-eye plan if the visual error is material, and reduce the long sea crossings. The 3D trace grows as the tour plays.


## E022 — Building-focused route and Sapporo D sample

**Date:** 2026-12-04

The scenic route now starts at the steelworks and moves along the developed waterfront through Tsukiji, then over the city toward Cape Chikyu. Existing LOD1 footprint representative points within 300 m of the steelworks, Tsukiji and station candidates numbered 173, 97 and 442. The two former harbor candidates had 4 and 5. These counts compare nearby building density, not screen coverage. Local playback and slider checks showed 3D buildings near the opening, midpoint and final view. Continuous clearance is still unmeasured.

The Sapporo follow-up kept the E020 bounding box and the existing 0.02 m face-planarity threshold. With `--prefer-lod2`, local fragment links resolve to polygons in the same building. Buildings with no LOD2 solid use LOD1; buildings with a non-planar LOD2 face were rejected in this run. The same 79 of 85 buildings produced meshes (44 LOD2, 35 LOD1). This sample still uses M0's LOD1 footprint selection, so it does not measure coverage of buildings that lack an eligible LOD1 footprint.

| Measure | Result |
| --- | ---: |
| Plain GLB payload | 74,132 B |
| Draco GLB payload | 14,208 B |
| PMTiles archive | 14,623 B |
| Tiles | 2 |
| Draco tile minimum / median / maximum | 2,448 / 7,104 / 11,760 B |
| Source through plain GLB | 3.162 s |
| Draco encoding | 0.538 s |
| Packaging | 0.070 s |

Both archived payloads matched the source GLB bytes and `pmtiles verify` passed. Archive SHA-256: `3d9de8ca007962541a22051564abb576c6ffcf5ddb99f8a0a59bb7de8e35307b`. Tested with Python 3.9.6, Shapely 2.0.7, GDAL 3.13.1, Node 22.19.0, gltf-pipeline 4.3.0, and PMTiles CLI 1.28.0. gltfpack was built from meshoptimizer tag `v0.19` (commit `fbe26ff91317bd89c67c3890e038965d55f3e354`); the executable printed `0.18`.

```sh
python3 scripts/build_m1.py --input /private/tmp/64414267_bldg_6697_op.gml \
  --bbox 141.347 43.055 141.350 43.057 --zooms 16 --prefer-lod2 \
  --output-dir build/sapporo-sample/m1
python3 scripts/build_m2.py --input-dir build/sapporo-sample/m1 \
  --output-dir build/sapporo-sample/d --variants D
python3 scripts/package_m2_pmtiles.py --input-dir build/sapporo-sample/d/D \
  --metrics build/sapporo-sample/d/metrics.json --m1-metrics build/sapporo-sample/m1/metrics.json \
  --output build/sapporo-sample/sapporo-sample.pmtiles \
  --data-manifest build/sapporo-sample/sapporo-sample-data.json
pmtiles verify build/sapporo-sample/sapporo-sample.pmtiles
```

Put gltfpack and gltf-pipeline on PATH or pass their paths explicitly. A local copy of the Muroran viewer pointed at this archive and manifest. At display z17.5 it reused both z16 tiles and rendered the LOD2 buildings near Shiseikan Elementary School. The browser reported 13.88 KiB transferred and 0.096 s for parsing plus Draco decoding in one run. The sample is local. Citywide coverage and a matched MVT size comparison were not measured. Dataset terms still need confirmation before sharing the archive.

## E023 — Downtown Sapporo and the matched MVT control

**Date:** 2026-12-04

The FY2020 CityGML v4 / spec 4.1 building sample uses nine official PLATEAU distribution meshes. The bounds are `[141.324, 43.041, 141.363, 43.067]` and the data zoom is z16. Four meshes have catalog maximum LOD2. The files total **293,088,447 B** after expansion. The combined M1 input digest is `16772f07779003158b9cf12e4d496b9b53b950441791536d54c0711a6aaef924`. The [official dataset entry on e-Gov](https://data.e-gov.go.jp/data/dataset/mlit_20211007_0032/resource/905c6bdf-ca3d-4e30-b6b1-c9f44deb3843) lists the Government Standard Terms of Use, version 2.0.

The converter kept the 0.02 m face-planarity check and used complete LOD1 solids when LOD2 failed. The 85-building E022 sample now renders all 85 buildings, with six LOD1 fallbacks. The four GLBs for the 261-building Muroran LOD1 check matched their earlier SHA-256 hashes. In the wider Sapporo run, all **14,067** selected buildings yielded meshes. It rendered **822 LOD2** and **13,245 LOD1**, including **432 LOD1 fallbacks** from LOD2. Selection still requires an eligible LOD0 footprint. These counts do not measure all buildings in the source or city.

| Representation | PMTiles bytes | Payload bytes | Median / P95 / max tile bytes |
| --- | ---: | ---: | ---: |
| D, Draco GLB | 956,192 | 955,616 | 17,920 / 31,512 / 43,056 |
| A, MVT height and base elevation | 539,180 | 537,626 | 9,667 / 19,813 / 20,275 |
| A, MVT with ID and anchor fields | 944,741 | 941,499 | 16,870 / 35,939 / 36,575 |

All three have the same 55 XYZ addresses. The MVT controls use the same building IDs and LOD0 outlines. Their extrusion height is the extent of the solid selected for D. Their base elevation is the same solid's minimum Z. Tippecanoe encodes gzip MVT with extent 4096 and retains all matched IDs in the control that carries IDs. It emits 16,093 tile features, including boundary copies and pieces. D assigns a complete building to its owner tile and stores Draco GLB at 14 position bits. PMTiles validation passed. D payloads matched their source GLBs byte for byte.

D is **77.3% larger** than lean MVT and **1.2% larger** than MVT with ID and anchor fields. Lean MVT is smaller in all 55 corresponding tiles, including tiles with only LOD1 buildings. Draco reduces the original GLB payload from 5,213,296 B to 955,616 B (**81.7%**). MVT encodes a footprint extrusion. D carries the roof and wall geometry of the chosen solid. The size comparison depends on both geometry and attributes.

CityGML through plain GLB took 55.89 s wall time with maximum resident size 525,697,024 B. Draco encoding took 16.068 s and D packaging 0.066 s. Lean MVT took 15.36 s wall time including extraction, 0.865 s for Tippecanoe and 0.036 s for PMTiles conversion. Build tools match E022, with Tippecanoe 2.79.0 for MVT. The D archive SHA-256 is `a8a8f4f41aa1ca66b2d173560471309b1ead4ee986e11c60e77184a7190ad6cb`.

### Reproduce

Use the E022 Python and GLB tools on PATH or pass their paths. Set `work` to a volume with room for the input and intermediates. Use a fresh output directory for a new run.

```sh
work=/Volumes/dorayaki/murorantiles-sapporo-trial
python3 scripts/fetch_sapporo_buildings.py --output "$work/gml" \
  64414256 64414257 64414258 64414266 64414267 64414268 64414276 64414277 64414278
python3 scripts/build_m1.py --input "$work/gml" --bbox 141.324 43.041 141.363 43.067 \
  --zooms 16 --prefer-lod2 --output-dir "$work/m1"
python3 scripts/build_m2.py --input-dir "$work/m1" --output-dir "$work/d" --variants D
python3 scripts/package_m2_pmtiles.py --input-dir "$work/d/D" --metrics "$work/d/metrics.json" \
  --m1-metrics "$work/m1/metrics.json" --output "$work/sapporo-wide.pmtiles" \
  --data-manifest "$work/sapporo-wide-data.json"
python3 scripts/build_m2_matched_mvt.py --input "$work/gml" --bbox 141.324 43.041 141.363 43.067 \
  --zoom 16 --match-m1-metrics "$work/m1/metrics.json" --minimal-properties \
  --output-dir "$work/mvt-minimal"
```

Omit `--minimal-properties` and use another output directory for the ID and anchor control. Copy the verified D archive and index to `docs/sapporo-sample/` for the linked demonstration. Keep inputs and intermediate files in the work directory. Textures, citywide coverage and sustained browser frame rate remain open.


## E024 — Browser review of Sapporo and live tour speed

**Date:** 2026-12-04

The Sapporo link on the index opened the shared viewer at display z15.5. It read 55 z16 tiles and rendered the buildings around Odori and Susukino. The stats line reported 933.22 KiB of GLB payload and 0.183 s for parsing plus Draco decoding in this run.

The tour used to convert the selected speed into a fixed duration at the start. The shared animation loop now reads the speed as it advances each frame. In one continuous landmark playback, the 0–1000 slider advanced 12, 25 and 49 ticks over windows of about 2.2 s at 1×, 2× and 4×. The City Hall scene also reached the plaza at 4×.

The railway camera uses the existing route vertices. The surface view starts at a target of 10 m above DEM and a pitch of 73 degrees. Tunnel and bridge sections use higher targets. Browser checks showed a low view at the route start and an Above tunnel label around 80%. These observations do not establish clearance along the whole flight.

## E025 — Sapporo LOD2 plane check

**Date:** 2026-12-04

Replayed the original E023 converter on all 45,768 LOD2 faces of the 432 fallback buildings. The first error was a reported non-planar face in 430 buildings and a collinear triangle in two. Counting all faces within those buildings, the converter reported 1,321 non-planar faces and two collinear faces.

The original check uses the first acceptable cross product from vertices near the start of the exterior ring. When those vertices lie almost along an edge, tiny coordinate differences can point the resulting normal away from the actual plane. For the first rejected face of each of the 430 buildings, the original cross product was at least 1,000 times smaller than the one from a longer baseline and the largest triangle anchored on that baseline. The original first-face residual ranged from 0.024 to 47.134 m, with a median of 1.788 m.

As an independent check, subtract the vertex centroid and use the last right singular vector as the normal of a least-squares plane. Repeat in both the tile-local projected frame and a local affine metre frame from the source longitude, latitude and height. For the 1,321 faces reported as non-planar, maximum residuals were 0.118 mm and 0.122 mm respectively. Both are far below the 20 mm limit. The two remaining triangles from mesh 64414268 have no usable area: `01100-bldg-648346` has three distinct elevations at one horizontal coordinate, and `01100-bldg-345946` has an almost collinear horizontal triangle at one elevation.

The revised check retries only when the first residual exceeds 20 mm. It keeps the first exterior point, uses the farthest exterior point to set the baseline, and chooses the third point with the largest cross product. It retains the 20 mm limit, source vertices, and the existing triangulation checks. The two true degeneracies still fall back as whole buildings.

| E023 sample rebuilt at z16 | Original plane | Stable retry |
| --- | ---: | ---: |
| LOD2 buildings | 822 | 1,252 |
| LOD1 buildings | 13,245 | 12,815 |
| LOD2 failures that fell back | 432 | 2 |
| D PMTiles bytes | 956,192 | 1,137,787 |
| D payload median / P95 / max | 17,920 / 31,512 / 43,056 B | 19,312 / 50,192 / 71,552 B |

The selected IDs and 55 XYZ addresses were identical. The new archive is 19.0% larger with the additional LOD2 detail. The packaging check matched all 55 GLBs byte for byte. This is a new geometry mix, separate from the old A/D comparison. The four Muroran regression GLBs matched their previous hashes. The Pages downtown sample used its original E023 archive until E030.

The homepage copy dropped from 244 to 164 visible words. Its two map links and source credits remain.

## E026 — Central-to-south Sapporo size comparison

**Date:** 2026-12-04

Extended the Sapporo sample south to include the central city and the Makomanai area. The fixed WGS84 bounds are `[141.324, 42.974, 141.363, 43.067]`, at data zoom z16. The 33-mesh set includes 29 meshes with LOD1 and four with LOD2. Expanded CityGML is 639,450,815 B; combined source digest `ef16ae1b91950214528f457eb3aea1051a1525246652608b3f03b14cb012f805`. This is a corridor sample, not all Sapporo.

The revised stable-plane converter selected **42,006** buildings: **1,252 LOD2** and **40,754 LOD1**, including two genuine degenerate LOD2 fallbacks. Missing heights: 0. The matched MVT control carried the same building IDs and source outlines. MVT boundary clipping can split and copy features, so its feature count is 47,952 rather than 42,006.

| Representation | PMTiles archive | Tile payload | Tiles | Median / P95 / max tile |
| --- | ---: | ---: | ---: | ---: |
| D, quantized Draco GLB | 2,620,621 B (2.50 MiB) | 2,619,768 B | 173 | 13,712 / 31,432 / 71,552 B |
| A, minimal height + base MVT | 1,528,268 B (1.46 MiB) | 1,526,403 B | 177 | 8,143 / 18,999 / 21,719 B |
| A, ID + anchor MVT | 2,731,393 B (2.60 MiB) | 2,727,792 B | 177 | 14,339 / 34,565 / 39,474 B |

Against minimal MVT, D is **71.5% larger**. Against the older MVT property set, D is **4.1% smaller**. The minimal MVT is smaller in every corresponding tile. All 173 D tile addresses exist in both MVT controls; A has four additional southern boundary tiles. D stores complete LOD1/LOD2 surfaces. A extrudes LOD0 outlines and stores only measured height and base elevation; neither size is a like-for-like geometry representation. The result rejects a blanket claim that D beats MVT on bytes. It also shows that even a small property schema changes the relative result substantially.

The corridor payload divided into downtown / middle / south was 1,170,864 / 509,040 / 939,864 B for D and 565,648 / 329,989 / 630,766 B for minimal MVT. Ratios were 2.070 / 1.543 / 1.490. These zones differ in building mix and LOD; they are descriptive, not a controlled urban-density experiment.

M1 plus D generation took 119.62 s wall time; peak RSS was 974,684,160 B. Draco encoding took 52.394 s. MVT extraction and build took 39.58 s; Tippecanoe 2.033 s; PMTiles packaging 0.132 s. D PMTiles verification passed, and the archived tile bytes matched all 173 GLBs. The browser sample rendered all 173 z16 tiles. In one review it transferred 2.50 MiB and parsed plus decoded Draco in 0.275 s. GPU upload and sustained frame rate remain unmeasured.

The [source manifest](sapporo-corridor-sources.txt) lists the 33 official meshes, their resolved URL pattern, expanded lengths and SHA-256 hashes. Use the mesh codes with `scripts/fetch_sapporo_buildings.py` and check the downloaded files against the manifest. Run the E023 conversion and packaging commands with fresh output directories and substitute the E026 bounds in the M1 and MVT commands. Inputs and generated corridor archives remain outside Git.

## E027 — Sapporo cinematic route and coastal style

**Date:** 2026-12-04

The shared viewer offers a single west-to-east camera run through the built-up axis of Odori Park. It descends from a high approach to a low, oblique pass between the surrounding buildings, pans gently across the park, then climbs to reveal more of the central city. The checked line runs from `[141.33800, 43.05884]` to `[141.35500, 43.06096]` (about 1.40 km). Playback takes 85 s at 1×; the existing speed control adjusts it live. At 4× it completed in the browser. The local sample review is linked from the index and uses the same route controls as Muroran.

The route was compared against the broader 42,006-building solids and eight GSI elevation samples. The two footprint intersections had a maximum roof top of 25.0 m; within 10 m of the line the maximum was also 25.0 m. Ground samples along the axis were 17.7–20.4 m. The eye plan uses about 28 m minimum clearance over ground at the low pass, or roughly 46–48 m absolute elevation at sampled midpoints. This is a sampled clearance check, not a continuous guarantee; trees, unmodelled structures and DEM gaps remain possible. The final rise provides a city reveal near the TV Tower area; the tower itself is not guaranteed to exist in the selected building data.

The longer Makomanai-to-Nakajima hillside route, Maruyama/Hokkaido Shrine, Tsukisamu Park, Moere Park and Ishikari Bay remain later scenes. Several are outside the loaded 33-mesh corridor and need more 3D coverage before they can be planned with the same evidence. A roof landing remains a separate, higher-zoom problem.

The same viewer now keeps the Dorayaki-derived dark blue water fill visible through overzoom and sets a dark blue sky. The harbor color was visually checked at display z15.5 and z22; the sky was checked at pitch 75 degrees. Source palette reference: [Dorayaki main.ts](https://github.com/dwg7/dorayaki/blob/d63dfcf9e0c6e24e55c7534c56492ef788944938/demo/src/main.ts#L382-L412).

## E028 — Initial comparison with PLATEAU 3D Tiles

**Status:** A 1,056-building, exact-ID, same-source-version, same-LOD comparison is measured. The first spatial sample remains as a record of the discovery path.

The [Source Cooperative `smartmaps/xing` catalog](https://source.coop/smartmaps/xing) is public and describes PLATEAU vector and 3D Tiles. Its contents include FY2020 Sapporo building sets by ward and LOD. The Chuo Ward LOD1 and LOD2 sets are candidate inputs near the current sample. Indexed catalog entries show legacy `.b3dm` content in at least some of the LOD2 sets. This is an existing 3D Tiles distribution, not evidence that its package is current or directly comparable.

The catalog README says its xing selection is limited to **PLATEAU Standard Product Specification V3**. The earlier Sapporo corridor D and MVT builds used FY2020 specification 4.1, so their comparison to xing was not controlled. The follow-up below uses the official V3 source and the exact building IDs from xing.

### Initial Odori sample

The Chuo LOD1 manifest is 107,657 B, has a SHA-256 of `b5fd603c793e788c9561da9d13476ef8e76fccedfa2476c0679933c034bbb96c`, asset version 1.0, and root refinement `REPLACE`. It describes 176 B3DM contents, depths 0–4, with geographic regions encoded in radians. Its root bounds are approximately `[141.248324, 43.013274, 141.388400, 43.084479]`. The manifest and the three smallest final content tiles intersecting the west-to-east Odori camera line were enough to start. No ward-wide payload was downloaded.

The three intersecting final tile regions are from the Chuo FY2020 LOD1 set. They contain 1,056 unique `gml_id` values in their B3DM batch tables. The exact downloaded object sizes and hashes are:

| Content | B3DM bytes | Batch features | Embedded GLB bytes | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `data27.b3dm` | 3,437,548 | 449 | 1,708,748 | `7ced44ff39aeb4ffd7b6284867135714c72b649115adeea790f8bbcc563013bc` |
| `data36.b3dm` | 2,552,336 | 315 | 1,391,808 | `d8051c23900cd9bd1cc58c22503985c8e83ace02db39680efd41fda4e3343728` |
| `data37.b3dm` | 1,821,368 | 292 | 769,824 | `532dc21b664e43ca85ff87fa9833a54d2ad01b5a21ce82b36bb63c8c6703f314` |
| **Total** | **7,811,252** | **1,056** | **3,870,380** | — |

All three are B3DM version 1 containing GLB. Each embedded GLB requires `KHR_draco_mesh_compression` and `CESIUM_RTC`. The batch table includes GML IDs and building attributes such as class, use, construction year, measured height and storeys. The B3DM container and tables add 3,940,872 B to these three embedded GLBs.

For a geographic cross-check only, the union of these three final tile regions intersects 12 z16 D tile addresses in the existing Sapporo corridor archive. Those D tile payloads total **350,744 B** and contain **2,213 buildings**, of which 801 are LOD2. This apparent result is striking: the D payload is 95.5% smaller despite nearly twice as many buildings and some higher-LOD geometry. It is not yet a controlled win. The D tiles cover about twice the land area because XYZ tile edges do not align with the 3D Tiles regions; IDs do not match across source vintages; D mixes LOD1 and LOD2; and xing carries per-building batch metadata that D omits. The 3.87 MB embedded-GLB subtotal also shows the embedded geometry alone is larger than the complete corridor D comparison, but those population and area caveats still apply.

HTTP HEAD reported object sizes of 3,437,548 / 2,552,336 / 1,821,368 B and last-modified dates on 2024-11-21. The downloaded bytes matched B3DM version and declared length. Content SHA-256 values are above. Manifest, tiles and temporary audit outputs are in `/tmp/xing-chuo-lod1/`; none are tracked in Git. Source pages: [Chuo LOD1 tileset](https://source.coop/smartmaps/xing/01100_sapporo-shi_city_2020_citygml_6_op_bldg_3dtiles_01101_chuo-ku_lod1/tileset.json), [data27](https://source.coop/smartmaps/xing/01100_sapporo-shi_city_2020_citygml_6_op_bldg_3dtiles_01101_chuo-ku_lod1/data/data27.b3dm), [data36](https://source.coop/smartmaps/xing/01100_sapporo-shi_city_2020_citygml_6_op_bldg_3dtiles_01101_chuo-ku_lod1/data/data36.b3dm), and [data37](https://source.coop/smartmaps/xing/01100_sapporo-shi_city_2020_citygml_6_op_bldg_3dtiles_01101_chuo-ku_lod1/data/data37.b3dm).

### Question

For the same geography and useful visual detail, how many bytes must a client request to display PLATEAU buildings from D/PMTiles versus the available 3D Tiles tileset? Compare both total archive/catalog footprint and bytes actually requested for fixed camera views. Report rendering/decode separately; do not compare only one whole-city archive to one adaptive request.

### Protocol

1. Inspect the catalog’s tileset JSON, asset/version, `geometricError`, refinement mode, content URIs, bounding volumes, tile formats (`b3dm`, `i3dm`, `glb`, or other), compression, and source/license statements. Fetch only the manifest and a small number of intersecting content files first. Record URL, modification date, content length, and SHA-256 for every downloaded object. Verify format by reading actual bytes.
2. Use the FY2020 Sapporo data and the central z16 corridor as the primary comparison. Determine the exact intersection between the xing tileset and `[141.324, 42.974, 141.363, 43.067]`. Do not infer equal building populations from matching place names. Where source IDs or outlines permit, quantify matching coverage. If the xing set has no exact bounded subset, report its full ward size separately and use fixed-view request measurements as the primary comparison.
3. Preserve D’s existing Draco/PMTiles result and the two MVT controls as separate baselines. For 3D Tiles, count the complete tileset’s reachable content bytes and measure cold-cache request bytes for at least three recorded camera states: wide overview, low Odori pass, and close building view. Fix screen size, camera, target detail/visual error, network cache state and compression accounting. Record both compressed transfer bytes (HTTP content encoding included as served) and uncompressed object bytes; avoid double-counting shared resources.
4. Validate that compared content actually renders and note loader support. The catalog’s `.b3dm` data may use legacy `BATCH_LENGTH` / batch-table semantics or embedded glTF extensions; inspect before selecting a client. Do not convert the 3D Tiles set to MuroranTiles as the comparison method, since that would erase the distribution overhead being measured.
5. Report archive and request bytes, number of requests, tile/content counts, LOD/detail, geometry population where recoverable, build and decode time where measurable, and a concise limitations section. Keep licensing/attribution distinct from project software licensing.

### First checkpoint — catalog inspection

The public catalog lists Chuo Ward LOD1, LOD2, LOD2 without textures, LOD3 and LOD4 building products for Sapporo City FY2020. Search-indexed Source Cooperative object pages confirm `.b3dm` content in Sapporo sets. For example, the Chuo LOD3 catalog lists `data100.b3dm` at 5.62 MB and `data111.b3dm` at 2.15 MB. These individual objects establish that a single delivered 3D Tiles content file can exceed the full 2.50 MiB corridor D archive, but they are **not a matched size comparison**: their bounds, LOD and selected geometry have not been matched. Indexed listings also report the Chuo LOD4 `tileset.json` as 3.82 MB; this unusual manifest size itself warrants inspection before interpreting the set.

The restricted default shell initially could not resolve `data.source.coop`; an approved network path then fetched the manifest and only three intersecting LOD1 leaves. The exact-ID follow-up below resolves the source-version, population, and LOD mismatches. It does not measure cold-browser request behavior or compare the Chuo LOD2 hierarchy.

### Exact-ID comparison with the official V3 source

The Sapporo CKAN catalog provides separate FY2020 **CityGML (v3)** and **3D Tiles, MVT (v3)** products. The V3 CityGML is the source vintage declared by xing. The six meshes named by the three B3DM batch tables are `64414266`, `64414267`, `64414268`, `64414276`, `64414277`, and `64414278`. They total **254,360,409 B** expanded. The individual mesh SHA-256 values are:

| Mesh | Expanded GML bytes | SHA-256 |
| --- | ---: | --- |
| `64414266` | 21,623,695 | `606ad431d109816398edb03d1d320e40f7f41ec65c3f382c7201651d5ccb3150` |
| `64414267` | 26,325,404 | `c674022c79476696f1ff5446b6cc7149f178596921fe8536fc7f699285c53faa` |
| `64414268` | 44,478,187 | `d75fb72aa0fe4a085d1fc24060eaa974c9d3c2bd5d093c99fd6234145d442c37` |
| `64414276` | 14,961,324 | `a0e04bff042ce1198827a39d00ee2af820e48217ad9319979e6a9a40a6c142d6` |
| `64414277` | 19,528,331 | `ab37be8dbac04c7a570d7434b6443f38b74a1370b31b64a40db804f42ab70a91` |
| `64414278` | 127,443,468 | `e4cc9748b34e8602e961514e51ae686fc78fa5ba19c91d4df9ee6080484edbbc` |

The xing `gml_id` list contains **1,056 unique buildings**. Every ID appears in these six source GML meshes and has an LOD1 solid. The revised M1 script accepts that ID list using `--building-ids`; it rejects IDs without a footprint inside the fixed bounds. M1 then produced all 1,056 buildings as LOD1 with zero geometry failures. The MVT control consumed those same M1 metrics and checked the same ID set and LOD counts.

The full selected population has **35,668 triangles** in both the three xing GLBs and the twelve D GLBs. The xing GLBs expose 106,994 positions and carry `NORMAL`, `COLOR_0`, and `_BATCHID`; D exposes 19,936 positions and only `POSITION`. D uses tile-local coordinates and quantizes each smaller z16 tile independently. This helps explain the byte difference. Triangle count and exact IDs match, although this does not assert vertex-by-vertex coordinate equality.

| Same 1,056 V3 LOD1 buildings | Tile contents | Tile bytes | Index / archive bytes |
| --- | ---: | ---: | ---: |
| xing B3DM, three leaf tiles | 3 | 7,811,252 | 107,657 B tileset manifest |
| xing embedded Draco GLB only | 3 | 3,870,380 | — |
| MuroranTiles D, Draco GLB | 12 | 94,824 | 95,271 B PMTiles archive |
| A, minimal height/base MVT | 12 | 45,571 | 46,910 B PMTiles archive |

The xing B3DM tile median / P95 / max is 2,552,336 / 3,437,548 / 3,437,548 B. D is **98.8% smaller** than the three B3DM payloads (82.4× by tile-payload bytes); its full PMTiles archive is 95,271 B versus 7,918,909 B for the xing tileset manifest plus these three content objects (83.1×). The embedded xing GLBs alone are **40.8×** larger than D's Draco payload. These are bytes for the exact same source buildings and LOD1, not just nearby areas.

MVT is **2.03× smaller** than D by full archive size. It uses an LOD0 footprint extrusion with only `height` and `base_z`; it does not preserve the LOD1 triangle surfaces. The xing B3DM also carries per-building GML IDs and descriptive attributes. D deliberately omits them. The results therefore show a strong compactness advantage over this xing 3D Tiles product for the selected geometry, alongside a size penalty versus minimal MVT and a different attribute contract. They do not establish a universal ranking across tilers, quantization, semantics, or LODs.

### Timings and reproduction

M1 processed the 254,360,409 B of source GML in 22.962 s including extraction and projection; projection took 0.897 s and GLB conversion 4.877 s. D Draco conversion took 9.424 s; PMTiles packaging took 0.136 s. The MVT extraction and GeoJSON write took 24.076 s, Tippecanoe 0.440 s, and PMTiles packaging 0.223 s. Both PMTiles builds contain 12 z16 tiles. D tile median / P95 / max is 5,096 / 21,944 / 21,944 B; MVT is 2,466.5 / 10,108 / 10,108 B. `pmtiles verify` passed and D archived payloads matched the 12 source GLBs byte for byte.

The M1 ID allowlist SHA-256 is `9a37638fcd1bffe24a36be2e55a621d9cba68798d56e82c337fc9d99f5b164d3`; the six-GML combined digest is `237470c9eab4a12ff0273de10aef67e73fc8dc3541352fc946f72b55d9a19638`. Python 3.9.6, Shapely 2.0.7, GDAL 3.13.1, gltfpack 0.18 (the existing build used for the city corridor), gltf-pipeline 4.3.1, Tippecanoe 2.79.0, and PMTiles CLI 1.28.0 ran on macOS 27.2.1 arm64.

For a repeat, fetch the six individual GML members from the official [V3 CityGML product](https://assets.cms.plateau.reearth.io/assets/19/748b09-977d-4fff-bad6-4e90a85f6b0b/01100_sapporo-shi_city_2020_citygml_6_op.zip) and the three exact xing B3DM objects above. The official CMS exposes each mesh below `udx/bldg/`. Extract `gml_id` from the B3DM batch tables into one ID per line:

```sh
work=/Volumes/dorayaki/murorantiles-sapporo-trial/xing-v3-match
mkdir -p "$work/gml" "$work/xing"
for mesh in 64414266 64414267 64414268 64414276 64414277 64414278; do
  curl -fL "https://assets.cms.plateau.reearth.io/assets/19/748b09-977d-4fff-bad6-4e90a85f6b0b/01100_sapporo-shi_city_2020_citygml_6_op/udx/bldg/${mesh}_bldg_6697_op.gml" \
    -o "$work/gml/${mesh}_bldg_6697_op.gml"
done
```

Save the three xing `.b3dm` objects as `$work/xing/data27.b3dm`, `data36.b3dm`, and `data37.b3dm`, then extract the batch tables:

```sh
python3 - "$work" <<'PY'
import json, struct, sys
from pathlib import Path
work = Path(sys.argv[1])
ids = set()
for path in sorted((work / "xing").glob("*.b3dm")):
    data = path.read_bytes()
    _, _, ft_json, ft_bin, bt_json, bt_bin = struct.unpack_from("<6I", data, 4)
    start = 28 + ft_json + ft_bin
    batch = json.loads(data[start:start + bt_json].rstrip(b" \\0"))
    ids.update(batch["gml_id"])
(work / "xing-lod1-ids.txt").write_text("".join(value + "\n" for value in sorted(ids)))
print(len(ids), "unique IDs")
PY
```

Then run:

```sh
work=/Volumes/dorayaki/murorantiles-sapporo-trial/xing-v3-match
python3 scripts/build_m1.py --gltfpack /path/to/gltfpack --input "$work/gml" \
  --bbox 141.3357524185551 43.057614743455645 141.36217729823565 43.06254375220588 \
  --zooms 16 --building-ids "$work/xing-lod1-ids.txt" --output-dir "$work/m1-matched"
python3 scripts/build_m2.py --gltf-pipeline /path/to/gltf-pipeline \
  --input-dir "$work/m1-matched" --output-dir "$work/d" --variants D
python3 scripts/package_m2_pmtiles.py --input-dir "$work/d/D" \
  --metrics "$work/d/metrics.json" --m1-metrics "$work/m1-matched/metrics.json" \
  --output "$work/sapporo-xing-lod1-d.pmtiles"
python3 scripts/build_m2_matched_mvt.py --input "$work/gml" \
  --bbox 141.3357524185551 43.057614743455645 141.36217729823565 43.06254375220588 \
  --zoom 16 --match-m1-metrics "$work/m1-matched/metrics.json" \
  --minimal-properties --output-dir "$work/mvt-minimal"
```

This is an exact-population packaging comparison, not yet a cold-browser request trace. The next check should record bytes and request count for a fixed view from the xing hierarchy and D/PMTiles, including manifest and range-directory reads, then compare decode time. Inputs and outputs remain on the external volume; the corridor archive is not in Git.

## E029 — Official Sapporo TV Tower detail sample

The source of record is the official [G-space PLATEAU Sapporo FY2020 dataset](https://www.geospatial.jp/ckan/dataset/plateau-01100-sapporo-shi-2020), under the listed PLATEAU Site Policy. The converted solid comes from the official [V4 CityGML mesh 64414278](https://assets.cms.plateau.reearth.io/assets/be/3b8cfb-5459-4f9d-b08c-fb4ab72fbdbd/01100_sapporo-shi_city_2020_citygml_7_op/udx/bldg/64414278_bldg_6697_op.gml). The expanded GML is **65,191,236 B**, SHA-256 `04b24a82f803fbe488d77c2c9d173e17dd14efffba7d19f37c6029201a63dba3`, and `srsName` is `http://www.opengis.net/def/crs/EPSG/0/6697`.

The official [V3 3D Tiles/MVT ZIP](https://assets.cms.plateau.reearth.io/assets/2b/2ae413-8309-4eed-9798-1b37dada1bc7/01100_sapporo-shi_city_2020_3dtiles_mvt_6_op.zip) is **3,964,044,079 B** and supports HTTP byte ranges. The complete archive was not downloaded. Only the ZIP central directory and the one official Chuo Ward leaf covering the TV Tower were fetched. Its path inside the archive is `01100_sapporo-shi_city_2020_citygml_6_op_bldg_3dtiles_01101_chuo-ku_lod3/data/data27.b3dm`. The selected member is 6,673,908 B compressed and 11,747,148 B expanded; SHA-256 of the expanded B3DM is `ce1091eb235be8ea4b7836a8e7f0e61055dc0a38c1e92f5715a09496122900e9`.

That leaf contains 449 features. Its `_lod` values are **233 LOD1 and 216 LOD2; none are LOD3**. The feature at the TV Tower position is `01100-bldg-648255`, GML ID `bldg_b0ed7abd-582a-429e-9ce4-ef7494211e23`. The source `gml:name` is `中央警察署大通交番`, while `measuredHeight` is 145.1 m and its geometry is centered at the TV Tower location. The mismatch means the sample can be judged visually as a tower shape, but its source semantic name does not identify it as the TV Tower. The feature itself is LOD2. The LOD3 directory name is not evidence that each contained feature is LOD3.

### One-feature D build

The existing M1 converter selected that one feature from the official CityGML mesh, used its LOD2 solid, projected EPSG:6697 to EPSG:3857, and assigned it to z16/x58501/y24065. The result has **1,304 triangles**, **654 vertices**, and **zero geometry failures**. No new geometry repair or synthetic extrusion was used.

| Measure | Result |
| --- | ---: |
| Input mesh | 65,191,236 B |
| Selected buildings | 1 (LOD2) |
| M1 GLB | 16,320 B |
| D Draco tile payload | 3,656 B (3.57 KiB) |
| D PMTiles archive | 4,066 B (3.97 KiB), 1 tile |
| M1 elapsed, including extraction and projection | 5.326 s |
| Projection / GLB conversion | 1.901 s / 0.357 s |
| D Draco conversion / PMTiles packaging | 0.448 s / 0.088 s |
| Browser parse + Draco | 0.336 s, 1 tile |
| GPU upload / frame rate | Not measured |

`pmtiles verify` passed and the archived payload matched the D GLB. The local MapLibre sample at [`docs/sapporo-sample/tv-tower.html`](../docs/sapporo-sample/tv-tower.html) displayed the tall tower-shaped feature at the expected position. The sample identifies its source level as LOD2. No LOD3 geometry has been integrated yet.

### Reproduction

Fetch the one V4 CityGML mesh directly.

```sh
work=/tmp/sapporo-tv-tower
mkdir -p "$work"
curl -fL "https://assets.cms.plateau.reearth.io/assets/be/3b8cfb-5459-4f9d-b08c-fb4ab72fbdbd/01100_sapporo-shi_city_2020_citygml_7_op/udx/bldg/64414278_bldg_6697_op.gml" \
  -o "$work/64414278_bldg_6697_op.gml"
printf '%s\n' '01100-bldg-648255' > "$work/tv-tower-id.txt"
python3 scripts/build_m1.py --input "$work/64414278_bldg_6697_op.gml" \
  --output-dir "$work/m1" --bbox 141.324 42.974 141.363 43.067 --zooms 16 \
  --building-ids "$work/tv-tower-id.txt" --prefer-lod2 --gltfpack gltfpack
python3 scripts/build_m2.py --input-dir "$work/m1" --output-dir "$work/m2" \
  --variants D --gltf-pipeline gltf-pipeline
python3 scripts/package_m2_pmtiles.py --input-dir "$work/m2/D" \
  --output "$work/tv-tower.pmtiles" --metrics "$work/m2/metrics.json" \
  --m1-metrics "$work/m1/metrics.json" --zooms 16
```

The run used macOS 27.2.1 arm64, Python 3.9.6, Shapely 2.0.7, GDAL 3.13.1, gltfpack 0.19, gltf-pipeline 4.3.1, PMTiles CLI 1.28.0. The small PMTiles sample is kept in `docs/` so the review page works on GitHub Pages; CityGML, B3DM and intermediate files remain outside Git.

### Next question

The official V3 product has an LOD3-labeled path, yet the tested leaf and tower feature contain no LOD3 geometry. The current official V4 catalog lists building LOD1 and LOD2. Continue checking the official G-space catalog and source meshes for a true TV Tower LOD3 model. If none exists, keep the LOD2 geometry as the honest Sapporo showcase and test the next best official detail source before expanding this path.

## E030 — LOD2 in the downtown Sapporo map

Rebuilt the E023 nine meshes for the Pages map with the E025 stable-plane check. Use the E023 bounds, source files and D build commands. The input digest and all 55 z16 tile addresses match E023. All 14,067 buildings converted. The map now has 1,252 LOD2 buildings and 12,815 LOD1 buildings. Two degenerate LOD2 solids used LOD1. This brings the additional 430 LOD2 solids from E025 into the viewer.

Compared oriented triangles before Draco encoding in owner tile `16/58501/24065`. For each OBJ face, read the three tile-local vertex coordinates, rotate the indices to a common first vertex, and count duplicates. All **1,304 of 1,304** triangles in the E029 tower mesh occur in the rebuilt tile. The earlier E023 OBJ matched zero. The rebuilt tile holds 165 LOD2 and eight LOD1 buildings. [Open the tower in its city block](../docs/citywide.html?city=sapporo#map=17.5/43.06112/141.35643/-25/60).

The archive contains **1,137,787 B** (1.09 MiB), including **1,137,208 B** of GLB. Median / P95 / maximum payloads are 19,312 / 50,192 / 71,552 B. All 55 archived payloads matched their Draco GLBs byte for byte. PMTiles SHA-256 is `45ed44f27b3995869e7f7bf55e7dfc435f224c96f3795a564057f9a99105531c`.

## E031 — Isolated rebuild and camera bearing checks

Ran `scripts/build_citywide_d.py` twice with the same output paths and a fresh intermediate directory for each run. Input was Muroran mesh `63403777_bldg_6697_op.gml`, with bounds `140.970 42.311 140.973 42.314`. The first run contained 275 buildings in four z16 tiles (15,669 B). The second kept 275 buildings in one z15 tile (12,522 B). The z15 archive contained only the new tile. Both archives passed PMTiles verification and the payload checks. An archive zoom outside the build zooms was rejected. The local 100-file official cache matched the E013 combined digest.

Evaluated the viewer's eye calculation with a flat target and checked the displacement at bearings 0°, 90°, 180° and 270°. It now points behind the view in all four cases. This check covers the direction of the estimated eye. Browser terrain clearance and contact with PLATEAU geometry still need review.

## E032 — Sapporo corridor delivery baseline

The 33-mesh corridor archive covers 42,006 buildings in 173 z16 tiles. It passed `pmtiles verify`. The file is 2,620,621 B, with SHA-256 `0b05d89784f71b920263fd42e902a91147df16d92211354d4afab8b046beaeea`.

Used the existing corridor viewer on local HTTP with a new PMTiles URL query on each navigation to avoid reusing cached archive responses. Measured once per view in a 1280 × 720 browser. Request count and HTTP body size come from Resource Timing for the PMTiles URL. The viewer times parsing and Draco decode together, and records elapsed time at layer completion before the next paint. Basemap and library caches were uncontrolled.

| View hash | PMTiles requests | HTTP body | Parse and Draco | Layer ready from navigation |
| --- | ---: | ---: | ---: | ---: |
| `#map=17/43.06112/141.35643/-25/60` | 174 | 2.51 MiB | 0.367 s | 2.150 s |
| `#map=17/42.993/141.351/-25/60` | 174 | 2.51 MiB | 0.513 s | 1.888 s |

Both views request the whole z16 tier. Use these cameras to compare a viewport selection with a margin for buildings owned by neighboring tiles. The timings are local observations. Remote latency and first visible paint remain unmeasured.

### Source Cooperative publication

On 2026-12-06 JST, the verified 2,620,621-byte archive was published at [sapporo.pmtiles](https://data.source.coop/smartmaps/foil4gr1/murorantiles/sapporo.pmtiles). Downloaded bytes match the local SHA-256 above. An HTTPS request for bytes 0–126 with the GitHub Pages origin returned HTTP 206, the expected total size, an ETag and CORS access. Future updates replace this object at the same URL.

The local HTTP viewer read the published HTTPS archive directly and rendered the TV Tower view. One navigation made 174 archive requests, decoded 2.50 MiB of GLB in 0.586 s and prepared the building layer after 37.432 s. Cross-origin Resource Timing did not expose the HTTP body byte count. This single run shows the cost of loading the full tier with sequential requests. It does not establish typical Source Cooperative latency.

## E033 — Sapporo viewport loading on Source Cooperative

The isolated `codex/muroran-follow-review` worktree serves `docs/sapporo-sample/viewport-review.html` on local HTTP. It uses the E032 HTTPS archive and tile index. The viewer selects z16 owner tiles that intersect the MapLibre viewport bounds, plus one tile on each edge. In the 173 pre-Draco OBJ tiles, the largest vertex overhang was 0.4779 tile widths beyond its owner tile, measured on the horizontal tile axes. The margin covers this sample's owner overhang. It does not account for all tilted views, tall roofs or future datasets.

The queue starts nearby tiles first, limits active tile jobs to six and uses two Draco workers. The map draws ready tiles as they arrive, keeps tiles also wanted by the next view and asks PMTiles to abort obsolete requests. Decoded meshes that leave the viewport selection are disposed. The experiment has no offscreen mesh cache. This corridor uses a single data zoom. Cross-zoom replacement remains a separate check.

At 1280 × 720, one round trip visited the E032 views in the same page. The viewer used a fresh archive query on the first view. The following request counts are browser resource entries and may include HTTP cache hits. GLB bytes are the payload bytes handed to the viewer. They exclude PMTiles directory reads and HTTP overhead.

| View | Tiles | Requests | GLB payload | New decodes | Parse and Draco | Selection ready |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TV Tower, first view | 20 | 21 | 509.05 KiB | 20 | 0.144 s | 6.746 s |
| Makomanai | 28 | 28 | 283.12 KiB | 28 | 0.059 s | 4.491 s |
| TV Tower, return | 20 | 20 | 509.05 KiB | 20 | 0.192 s | 0.282 s |

Both views rendered buildings. The first TV Tower view used 88% fewer archive requests and about 80% less GLB payload than the E032 full-tier run. The E032 37.432 s starts at navigation. E033 starts when the selection is made, so their elapsed times are not a controlled speed ratio. The return decoded 20 meshes again, but its short response suggests a warm HTTP cache. No cross-origin network byte count, first visible paint, GPU memory peak or rapid-pan cancellation rate was measured.

Keep the first implementation without an offscreen cache. Test a small cache of decoded meshes in a closer repeat-pan scenario with decoded-byte accounting before choosing a default. Source Cooperative request order and bounded concurrency were adapted from [Dorayaki](https://github.com/dwg7/dorayaki/blob/5d9ca6f1d9f38961b06df801b7952bb70b625aeb/demo/src/tile-streamer.ts).

In the shared viewer candidate, rapid jumps between the two views sent cancellation to 12 obsolete jobs. The final Makomanai view loaded 28 tiles. Moving the view center east to longitude 141.354 kept those 28 tiles and added two requests. The boundary spot check showed buildings in both views. This checks one crossing at one pitch and viewport.

## E034 — Reuse decoded meshes on short pans

Compared the published E033 logic against a local preview that keeps decoded offscreen meshes, with an 8 MiB geometry budget and a limit of 24 tiles. Measured on a 1280 × 720 browser using the Source Cooperative archive. Each condition started on a new page with a fresh archive query. The sequence was A–B–A–B–A, waiting for the selected tiles after each move. A is `#map=17/42.993/141.351/-25/60`. B is `#map=17/43.002/141.351/-25/60`. A and B held 28 and 27 tiles.

| Condition | First view requests | First move to B requests | Next three revisits: requests / decodes | Peak retained geometry |
| --- | ---: | ---: | ---: | ---: |
| No offscreen cache | 28 | 9 | 29 / 29 | 0 B |
| Offscreen cache | 28 | 9 | 0 / 0 | 1,000,536 B |

Without the cache, the four moves after A took 5.757 s in total to prepare their selected sets. With the cache, they took 1.515 s. These are single runs and may include network variation. Counts include browser resource entries and do not isolate CDN bytes. Geometry memory is the size of distinct typed-array backing buffers within each retained GLB scene. This does not measure GPU allocation, browser working set or frame time. A smaller candidate budget of 2 MiB and 16 offscreen tiles would cover the observed 10 returning tiles, subject to broader checks.

PR #7 deployed the 2 MiB and 16-tile cache. A short round trip in Pages returned four tiles from the cache with zero new requests or decodes.

The downtown cache check used A–B–A–C–A at z17. A after B needed four requests and decodes with retention off and zero with retention on. A after C needed 20 requests and decodes off; with retention on, 14 returned from cache and six decoded. The observed retention peak was 2,087,352 B, below the 2 MiB limit, with 16 tiles retained after the final return. These are one-run browser observations; GPU memory was not measured.

## E035 — City Hall eye clearance and plaza framing

Sampled the unshifted Michiyuki v0.1.0 eye shot at 50 Hz using `compileTour` and `eyeOf`. Intersected consecutive eye positions with the pre-Draco z16 owner mesh triangles in the nine tiles along and around the route. Of those, 42 faces had bounds intersecting the path's horizontal rectangle. The 2,605 sampled path segments had zero triangle intersections. Minimum vertical clearance above a sampled roof was 2.018 m. Unshifted Mapterhorn z15 Terrarium gave a minimum ground clearance of 1.977 m and no missing samples. The check uses modeled surfaces and line segments between samples. It does not measure the browser camera or unmodeled objects.

A second plan used a 30° roof pitch, a 72° plaza pitch and 354° final bearing toward City Hall. The first and roof holds were shortened to one second each. Michiyuki compiled the turn and descent to 34.8 s, up from 25.4 s. Total time was 58.5 s, up from 52.1 s. Peak yaw rate was 14.91°/s. The sampled candidate had zero mesh intersections and the same minimum roof and ground clearances.

In the local MapLibre 6.20.0 viewer, City Hall filled the final paused frame. At 55 s during playback only its upper part was near the frame edge. When playback completed, the view jumped to the paused composition. Michiyuki restores MapLibre center ground clamping at end, which is a candidate cause. Confirm the browser pose and end behavior before selecting the final framing. The longer look-back remains a trial option.

## E036 — City Hall plaza cut and final pose

The local trial compares the E035 continuous turn with a cut after landing. Both use Michiyuki v0.1.0 (`b526331c3adf6e805879939b95723bdc3f73523f`) and unshifted Mapterhorn terrain. The cut version keeps the 25.4 s descent and runs for 50.1 s, compared with 58.5 s for the continuous turn. At 47.1 s the camera cuts from the landing pose at 4.4 m elevation to a three-second hold at 38.4 m elevation. The hold looks toward City Hall at bearing 354° and pitch 61°. The camera has the same longitude and latitude in both shots. A first trial at 18.4 m elevation and 72° pitch showed the façade but cropped most of the roof. The higher cut shows both in the 1280 × 720 test view. The continuous turn still leaves much of the last frame to the ground.

The viewer now holds MapLibre ground clamping off through an eye scene and its final pose. A route change or manual map input restores the previous setting. In the local MapLibre 6.20.0 viewer, the cut's paused preview and the completed run both returned `#map=19.25/42.3153614/140.9737389/-6/61`. Both showed the roof and façade on inspection. A cropped screenshot taken immediately after completion returned a blank map once. Subsequent inspection showed the expected map. Frame-by-frame continuity is unmeasured.

The final shot is a separate static eye plan. The cut is intentional, and Michiyuki's `check().flight.cuts` returned an empty list for these concatenated shots. Preserve the E035 distinction between sampled mesh clearance and browser observation. This experiment covers the plaza variant. The library roof route is a separate plan.

## E037 — Higashi-Muroran street run

Tested whether the main line's low, forward view also works on a road with buildings on both sides. The local review page adds one route. It uses the GSI [optimal vector tiles](https://github.com/gsi-cyberjapan/optimal_bvmap), the source data behind bvmap-koicha, at `https://cyberjapandata.gsi.go.jp/xyz/optimal_bvmap-v1/16/{x}/{y}.pbf`. Read `RdCL` at x58434–58442 and y24241–24246. Keep code 2701 at level 0, national and prefectural roads in the 13–19.5 m and 19.5 m or wider classes. Join equal vertices in the global tile grid and take the shortest path between the chosen vertices `141.02256641,42.34212883` and `141.03105828,42.34586973`. The review worktree stores the 23 points in `docs/higashi-muroran-road.json`.

The polyline is 830 m. Playback takes 55 s at 1×, about 15.1 m/s. The eye follows the centerline at a target height of 7 m above terrain and looks 24 m ahead. At 50 Hz the offline z15 Mapterhorn sample gave 2.50–2.94 m ground elevation with no missing samples. Peak sampled turn and vertical speeds were 11.7°/s and 0.68 m/s. These are path estimates. They do not measure the actual browser trajectory or collisions.

Chrome at 1280 × 720 completed the route at 4×. Start, middle and end views showed z16 GLB buildings. At 73° pitch, the road occupied most of the picture. At 82°, façades and the skyline stayed in view in the checked frames. The local review menu omits the City Hall continuous turn and plaza cut. The main line remains the reference. Its tunnel portals and bridge decks need separate review because surface elevations cannot locate either deck or track.

### Heading filter

The road view now takes its heading from a 64 m chord, normally 20 m behind to 44 m ahead of the camera. Slide the whole chord inside the route at either end. The eye stays on the same centerline, at the same speed and height. The heading depends on distance, so seeking uses the same rule as playback.

Sampled both heading rules at 50 Hz along the same 55 s route, using bearings in the local Mercator plane. Replacing the 24 m forward chord reduced peak turn rate from 11.72°/s to 5.57°/s and RMS turn rate from 2.43°/s to 1.42°/s. The largest heading difference was 6.67°. These are offline calculations. The local browser completed playback at 1× and returned to the start on seek.

The product viewer now offers the smoothed street run alongside the landmark and railway routes. The old City Hall plaza scene was removed from the product menu. On local HTTP, the road run finished at 4×, the railway run started from a seek at 37.5%, and the landmark route accepted a seek after switching from the railway.

## E038 — Sapporo citywide source inventory and west pilot

The official [Sapporo FY2020 PLATEAU catalog](https://www.geospatial.jp/ckan/dataset/plateau-01100-sapporo-shi-2020) links the V4 CityGML ZIP, product specification 4.1. HTTP 206 gives 2,718,857,710 B and ETag `335f77f5ed06185867c8c1c37ad7d762`. The 631,256 B central directory lists 604 building GML files under `udx/bldg/`. They total 363,103,815 compressed bytes and 8,081,308,748 expanded bytes. The inventory counts the vendor's members. It does not imply that every building in the municipality is modeled.

Used HTTP ranges to extract the building GML members and checked lengths and ZIP CRCs. Reused 33 corridor files that passed both checks. The full ZIP and texture directories were not needed for this input cache. Keep the inputs and intermediates on the external SSD. The local working set is `/Volumes/dorayaki/murorantiles-sapporo-citywide`.

A separate streaming XML pass found 646,474 unique building IDs, each with an LOD0 roof edge and LOD1 solid element. It found 3,649 LOD2 solid elements. The combined input SHA-256 is `8e94d3ffb5e8f0b3bea9bbaa4a529f81287fb0572f4f0a29f86845809d11f103` (filename, NUL and binary digest in filename order). The element counts do not measure validity.

The west pilot used 18 source meshes with prefixes `6441313`, `6441314` and `6441315`, 20,163,695 B of CityGML. The WGS84 bounds were `141.129611675 42.941645358 141.249967814 42.966784664`. Ran `build_m1.py --zooms 16 --prefer-lod2`, then `build_m2.py --variants D` and `package_m2_pmtiles.py`. Python 3.9.6, gltfpack 0.19 and gltf-pipeline 4.3.1 ran on the 8 GiB Mac. M1 took 6.79 s and peaked at 64,389,120 B RSS. All 2,006 selected buildings rendered at LOD1. The 61 tiles made a 142,037 B PMTiles archive, verified byte for byte. Median, P95 and maximum payloads were 1,768, 5,224 and 11,920 B. The local viewport reader showed 3D buildings in Toyotaki. The frame at `#map=16.6/42.95039/141.23749/-20/52` selected 31 tiles and decoded 80.48 KiB in 0.327 s once.

The west pilot also ran `build_m2_matched_mvt.py --zoom 16 --minimal-properties --match-m1-metrics` against the same 2,006 building IDs. The MVT used LOD0 footprints with the same LOD1 base and height. It made 64 tiles and a 77,153 B archive. The D archive is 84.1% larger on this sample. The geometry differs and tippecanoe may place a footprint in more than one tile.

## E039 — One official Sapporo texture in Draco GLB and PMTiles

The E038 ZIP lists 3,649 JPEGs under `udx/bldg/` totaling 242,279,646 B. That is the size of the source JPEG files, before any re-encoding or duplication across XYZ tiles. It is not a textured archive estimate. The E029 TV Tower LOD2 solid resolves 691 polygons. The CityGML `ParameterizedTexture` links 690 to `64414278_bldg_6697_appearance/sapo0003.jpg` and identifies the UVs by ring ID. No target matched the tower's LOD1 polygon IDs in that mesh. The original JPEG was 1024 × 512, 124,670 B, SHA-256 `16a9b88fced280c5916f44cc4ab8cc982bcb2a109b2a7ac16641afe7b00e879d`.

Across the full cache, all 3,649 LOD2 buildings had at least one same-file polygon ID linked to a texture with ring UVs. Of 173,180 identified LOD2 surfaces, 167,931 matched. Three buildings had every identified surface matched. The texture target check establishes links, not UV validity or image quality for every building. These buildings are 0.56% of the input building count.

Reused the E029 XYZ origin and triangulation. The pilot carries ring UVs onto 1,276 triangles and uses a plain material on 28 triangles. Wrote OBJ and MTL for gltfpack 0.19 (`-noq`), ran gltf-pipeline 4.3.1 (`-d --draco.quantizePositionBits 14`), and packaged the result as the existing GLB payload type. The GLB carries Draco geometry, `TEXCOORD_0`, a base-color texture and the JPEG in a binary buffer view. The PMTiles writer verified the payload byte for byte.

| TV Tower only | GLB payload | PMTiles |
| --- | ---: | ---: |
| E029 shape only | 3,656 B | 4,066 B |
| E039 original JPEG | 132,888 B | 133,299 B |
| E039 512 × 256 JPEG | 70,152 B | 70,563 B |

The JPEG accounts for 94% of the textured GLB payload. The local browser showed the tower photo from the same PMTiles read path after preserving its GLB material. The stock product viewer replaces that material with steel. The one-tile local run reported 0.088 s for GLTFLoader parsing and decoding, including image load. Texture fidelity for other buildings, GPU allocation and dense-view rendering were not measured. Test smaller images on a mixed block before choosing a wider texture policy.

Re-encoded the same photo at 512 × 256 with `sips -Z 512 -s formatOptions 80`. Both Draco geometry buffer views are byte-identical to the original resolution variant. The resized archive is 47% smaller. At the same z16.9 camera, the browser still showed the tower lattice. Close-view image quality and other texture atlases remain open.

### Texture size by display zoom

The single-tower viewer selects the 512 px atlas below display z17.5 and the 1024 px atlas at or above z17.5. Both archives expose the same z16 XYZ tile with the same geometry. The viewer keeps the previous scene until the replacement has loaded and decoded. Tested at 1280 × 720, from z16.9 to z17.9 and back with the zoom buttons. The stats changed from 68.51 KiB to 129.77 KiB and back to 68.51 KiB. These numbers are GLB payload sizes. The upward swap loads the whole large GLB, so a complete first low-to-high visit can handle more GLB bytes than a high-only visit. Transfer cache effects and transition frames were not measured. The z17.5 cutoff is for this tower trial. Use visible face size, image detail and request cost to judge other buildings.

### Steel palette

Mapped the official image's luminance to a blue-gray ramp from `#151922` to `#dfe8f5` with Pillow. The framed view at `#map=17.15/43.06137/141.35652/-25/56` showed the lattice and the tower decks in both palettes. Steel reduced the warm contrast with the basemap. The comparison uses a single textured building. It does not establish how a block containing several atlases will look.

| PMTiles | Original color | Steel palette |
| --- | ---: | ---: |
| 512 × 256 JPEG | 70,563 B | 38,059 B |
| 1024 × 512 JPEG | 133,299 B | 101,979 B |

The steel variants use Pillow JPEG quality 80. The full-size color variant keeps the source JPEG and the smaller color variant uses sips. This is a comparison of the actual trial payloads, not a test of color at matched encoder settings. The local palette button swaps the texture GLB without moving the camera. Verified both palettes at each resolution.

## E040 — Sapporo full shape trial at z16

Built all 604 E038 building members on the 8 GiB Mac. Used two concurrent M1 runs with at most 256 MiB of source per batch and the existing LOD2 preference. Merged same-XYZ OBJ faces before Draco encoding. The tile origin is the same for each part of an XYZ address. Of 2,332 tiles, 667 had more than one part. A three-part tile retained all 10,812 triangles after the merge and encode. The largest M1 process RSS was 400,441,344 B. The run reached the package step in 1,536 s, including time waiting for the last source members.

Rendered 646,469 unique buildings: 642,823 LOD1 and 3,646 LOD2. Five source buildings had unusable LOD0 roof-edge footprints and were excluded before mesh conversion. Of the selected buildings, two fell back to LOD1 and none failed the mesh conversion. No textures are in this archive.

The archive is **30,691,841 B (29.27 MiB)**. The median, P95 and maximum payloads are 10,656, 31,464 and 77,696 B. PMTiles verifies, and all archived GLBs match the encoded payloads byte for byte. SHA-256 is `694d54340f780a794e9855cc0686da933b6ac2e625f36a5b83713256917bb8cb`. The archive and matching index are local. The build scripts and official member inventory are in `/Volumes/dorayaki/murorantiles-sapporo-citywide/reproduce`. From the repository root, run `python3 -u /private/tmp/sapporo-citywide-build.py /Volumes/dorayaki/murorantiles-sapporo-citywide` with a fresh shape output directory.

Used the Pages viewport reader from `1f20393` with the local archive. The browser rendered at the TV Tower, Makomanai and the northern city edge. One observation per view at 632 × 805 CSS px:

| Camera | Selected tiles | New GLB payload | View ready |
| --- | ---: | ---: | ---: |
| TV Tower, z17 | 30 | 863.37 KiB | 0.374 s |
| Makomanai, z17 | 28 | 283.12 KiB | 0.290 s |
| Northern edge, z17 | 20 | 75.77 KiB | 0.398 s |
| TV Tower, z15.5 | 80 | 1.75 MiB | 0.488 s |
| TV Tower, z13.8 | 511 | 9.93 MiB | 2.014 s |

The downtown views use pitch 60° and bearing −25°. These are local HTTP readings. View ready starts when the viewport selection is made. The payload column excludes archive directory and HTTP overhead. Remote latency and the visual benefit of 3D at z13.8 remain open. It is costly to serve z16 meshes directly at that display zoom.

### Matched MVT control

Ran `/private/tmp/sapporo-citywide-mvt.py` against the same source archive. It combines the rendered building IDs, base elevations and LOD2 rejection lists from the 32 M1 manifests, then calls `build_m2_matched_mvt.py --zoom 16 --minimal-properties --match-m1-metrics`. The control matched all 646,469 building IDs and their solid base elevations. It keeps LOD0 roof-edge footprints and uses only `base_z` and `height` from the matching solid. The formats represent different shapes. MVT may place a footprint in multiple tiles.

| z16 archive | Tiles | PMTiles | Tile median / P95 / max |
| --- | ---: | ---: | ---: |
| A, minimal extrusion | 2,376 | 20,916,712 B (19.95 MiB) | 7,134.5 / 21,886 / 29,512 B |
| D, solid GLB | 2,332 | 30,691,841 B (29.27 MiB) | 10,656 / 31,464 / 77,696 B |

D is 46.7% larger in this citywide comparison. The control archive passed PMTiles verification and has SHA-256 `8f63d00e9cfc7e9db4d06a7eba24e9e9377fe415b5c2fd53037a0112fa1eaf0c`. Extraction and GeoJSON writing took 698.9 s, Tippecanoe took 21.4 s, and packaging took 0.3 s. Both are shape-only archives. D retains the LOD2 solid detail where available.

## E041 — A textured tower in the citywide scene

The E040 viewport reader loads the shape archive for Sapporo and selects a steel replacement for XYZ `16/58501/24065` when that tile is visible. The trial uses shapes below display z16.5, a 512 × 256 JPEG from z16.5, and 1024 × 512 from z17.5. Both image resolutions use the same data zoom and the same D027 palette. The previous tile stays visible until the replacement is ready. A missing replacement on a cold view falls back to the shape tile. Textured meshes bypass the geometry-only offscreen cache and dispose their textures when removed.

Identified the tower triangles from the E039 one-building OBJ by oriented vertex triples rounded to six decimal places in the owner's local coordinate system. Matched all 1,304 triangles. Replaced them in the owner OBJ, leaving 24,214 triangles for the surrounding 172 buildings. Each final Draco GLB has 25,518 triangles in two material primitives and one embedded JPEG. Packaged both replacement GLBs as one-tile PMTiles and verified their payloads byte for byte.

| Owner tile | GLB payload | Replacement PMTiles |
| --- | ---: | ---: |
| Shape only | 45,184 B | Part of E040 |
| Steel 512 | 79,688 B | 80,099 B |
| Steel 1024 | 143,608 B | 144,019 B |

At `#map=17.1/43.06137/141.35652/-25/56`, the same 20 tile addresses rendered for the shape control and the integrated 512 px view. New GLB payload was 707.41 KiB for the control and 741.10 KiB for the integrated view. The chrome browser displayed the tower against surrounding steel material. Tested a z17.1 → z18.1 → z17.1 → z16.1 round trip, and a cold load with the replacement archive absent. The warm 512 → 1024 switch decoded one tile, and the missing archive kept all 20 tiles visible via the shape fallback. These are local observations. Frame-by-frame transition and texture memory were not measured.

The reproducible pilot files are under `/Volumes/dorayaki/murorantiles-sapporo-citywide/reproduce/texture-integration`. The integration trial textures the TV Tower. The first multi-building texture group should measure material and image counts before expanding to other LOD2 owners.

## E042 — Nine textured buildings in one downtown tile

Extended E041 at XYZ `16/58501/24065`. Selected the TV Tower and the eight nearest LOD2 buildings in that owner tile with distinct single-image CityGML appearances. The selection contains nine official JPEGs from mesh `64414278`. The run matched 3,719 triangles to ring UVs. All four outputs keep the original 25,518 triangles and the same D027 blue-gray palette.

Compared one embedded JPEG per building with one embedded JPEG atlas. Both versions used the same resized image pixels before JPEG encoding at quality 80. The tower gets the top half of the atlas. Four-pixel edge padding separates the image regions. Positions use the same Draco settings. The atlas remaps UVs and shares one textured material. All archives passed PMTiles verification and a byte-for-byte payload check.

| Image tier | Layout | JPEGs / materials | Embedded images | GLB payload | Draws for owner tile / buildings layer |
| --- | --- | ---: | ---: | ---: | ---: |
| 512 px | Separate | 9 / 10 | 37,732 B | 102,872 B | 10 / 21 |
| 512 px | Atlas | 1 / 2 | 39,214 B | 93,408 B | 2 / 13 |
| 1024 px | Separate | 9 / 10 | 107,455 B | 172,632 B | 10 / 16 |
| 1024 px | Atlas | 1 / 2 | 114,295 B | 168,496 B | 2 / 8 |

The local viewer used a 1280 × 720 viewport and cameras `#map=17.2/43.06147/141.35689/-25/51` and `#map=18.2/43.06147/141.35689/-25/51`. Counts come from Three.js render calls during the buildings pass. The base map shares the canvas and is outside these counts. The atlas showed the same roof and façade placement in the checked views. Some façades still look soft at close range. Sustained frame time was not measured.

Use the atlas in the local nine-building review. The fixed atlas grid leaves empty space. At 1024 px it contains 1,048,576 pixels compared with 619,760 across the separate images. That would be 4 MiB versus 2.36 MiB as uncompressed RGBA8 before mipmaps. Actual GPU allocation was not measured. Check tighter atlas packing and view memory before expanding across the city. Scripts, source selection, test viewer and archives are in `/Volumes/dorayaki/murorantiles-sapporo-citywide/reproduce/steel-block`.

## E043 — Sapporo, from the street to the hills

The full-city steel preview plays six chapters with Michiyuki v0.1.0 (CC0, commit `b526331c3adf6e805879939b95723bdc3f73523f`). Eye shots frame the Clock Tower, TV Tower, Red Brick Office and Sapporo Station. Follow runs west along Odori Park. The last dolly keeps a downtown point in view while the camera backs toward the Asahiyama side, from 1.45 to 4.20 km from the target. The cuts between chapters are deliberate. The full tour takes 216.9 s at 1×.

Compiled the plan with unshifted Mapterhorn Japan z15 Terrarium tiles at 512 px. Fetch XYZ tiles from `https://stars.optgeo.org/mapterhorn-japan-bridge/15/{x}/{y}` for the bounding box 141.308–141.362° E, 43.034–43.077° N, and save their raw RGB bytes as `{x}-{y}.rgb`. Rebuild with:

```sh
node scripts/compile_sapporo_tour.mjs /path/to/michiyuki.js /path/to/dem-rgb \
  docs/sapporo-sample/sapporo-tour-shots.json /tmp/sapporo-tour-samples.json
```

The compiler records chapter times from the public shot format. The serialized follow motion uses the public schema's units and names. Michiyuki measured a peak of 19.0 m/s in the first five chapters and 145.7 m/s during the pullback. The minimum ground clearance in the 20 Hz samples was 26.0 m. A segment–triangle test across 4,343 within-chapter segments and 57 owner tiles found no building mesh intersections. Where a roof was directly below a sampled camera, the minimum clearance was 9.9 m. These checks use the sampled DEM and the available PLATEAU geometry.

The full-city review uses the E040 viewport reader and E042 steel replacements. It limits tile-selection updates to about once per 220 ms in motion. In the 632 × 805 browser view, chapter selection and scrubbing worked, and a 4× run reached the last frame. The opening used 12 tiles and the last frame had 897 tiles loaded. The Clock Tower can still be partly hidden by a nearer building in the opening view. Frame time and memory during the pullback still need measurement.

## E044 — A street connection between Sapporo chapters

Read `RdCL` from six GSI optimal vector tiles at z16, x58499–58500 and y24063–24065, using GDAL's MVT reader. Kept level 0 roads in the 13–19.5 m and 19.5 m or wider categories. Joined vertices rounded to 0.1 m in Web Mercator, then chose the shortest path between vertices near the Red Brick and station camera poses. The test endpoints were 141.349575° E, 43.064162° N and 141.351338° E, 43.069833° N. The route has 23 vertices, covers 1,105 m and has three turns close to 90°.

At about 1 m sampling and 12 m above the unshifted E043 DEM, the original road path had zero segment–triangle hits in 1,115 segments. A 647 m straight line between the same endpoints at the same height above terrain produced 16 segment–tile hits. These are intersection flags and can count the same building more than once. The test covers the available PLATEAU mesh. Rounded corners, the links to the camera poses and playback remain to be checked.

Tested a raw Michiyuki `eye` shot with a 90° bearing change over 9 s. The sampled eye held the same position and altitude at the start, middle and end. Try this at one marked intersection where the pan can reveal the next subject. Use Odori's street axis for the long glide, and reframe the station as an approach from the south plaza.

## E045 — Stop or roll at Odori

Built a continuous three-chapter flight in the full-city steel preview. The first leg runs east on the straight north-side street axis of Odori Park. The turn leads onto Sapporo Ekimae-dori. A separate pan down the Kita 3-jo axis reveals the Red Brick Office in both versions. The last shot follows the station street north, rising to frame the south plaza and station roof together. The two versions share the same subjects and station framing.

The plan simplifies the flat, straight `RdCL` centerlines from GSI optimal vector tiles at z16. The source tiles span x58498–58500 and y24064–24066. The motion uses Michiyuki `track` on the street and `eye` for fixed pans and the final rise. Reuse the E043 module and DEM. Pass `stop` or `roll` as the fifth argument to `scripts/compile_sapporo_tour.mjs`, after the samples output. In the local full-city viewer, set `?corner=stop` or `?corner=roll` to select the corresponding shot JSON.

| At Odori and Ekimae-dori | Tour duration | Peak bearing rate in Odori chapter | Mesh intersections |
| --- | ---: | ---: | ---: |
| Stop and pan 90° in 12 s | 203.8 s | 22.2°/s | 0 in 4,078 segments |
| Slow through a 15 m rounded turn | 189.1 s | 16.6°/s | 0 in 3,784 segments |

The 20 Hz path samples include joins. Both variants had a minimum terrain clearance of 21.8 m and zero position gaps at shot boundaries to the displayed precision of 0.01 m. The mesh check used 21 available PLATEAU owner tiles. Bearing rates come from Michiyuki's flight check. The track still has brief acceleration peaks around 17–18 m/s². Browser spot checks covered the approach to the corner, the Red Brick pan and the station frame. The rolling turn keeps the street flight moving and has a lower peak yaw rate. The fixed pan suits the Red Brick reveal. This trial covers three chapters of the wider tour.

## E046 — The downtown street tour

Used the rolling corner in the downtown Sapporo map. Kept the 15 m corner radius and 17 m/s cruise limit. Reduced the track's planned acceleration from 1.8 to 0.65 m/s² and the heading limit from 12 to 8°/s. Raised the sightline while keeping the street camera at the same height. The straight view now uses about 79° of pitch, up from 74°. The Red Brick pans take 15 s each, up from 13 s.

| Rolling corner | E045 | E046 |
| --- | ---: | ---: |
| Tour duration | 189.1 s | 220.9 s |
| Peak bearing rate in Odori chapter | 16.6°/s | 11.0°/s |
| Peak acceleration in Odori chapter | 17.1 m/s² | 10.2 m/s² |
| Minimum terrain clearance | 21.8 m | 21.8 m |

Bearing and acceleration figures use Michiyuki's flight check. The acceleration peak still exceeds the input limit on its sampled track. The 20 Hz mesh audit found zero intersections in 4,420 segments against 21 available PLATEAU owner tiles. The standard Sapporo page loaded the pinned Michiyuki v0.1.0 module from jsDelivr. Checked the rolling corner at 1× and reached the station in a 4× run. The stopped comparison and the earlier six-chapter plan remain available for local review.

The first run exposed a coverage gap at the station. The small downtown archive listed the right XYZ addresses, but the source cut omitted buildings at its northern edge. Replaced three payloads, `16/{58499,58500,58501}/24064`, from the E040 citywide shape archive. Extracted the two sources with `pmtiles tile` and built the 55-tile archive and index with `scripts/package_m2_pmtiles.py`. The other 52 payloads are byte-identical to the previous downtown archive. The archive grew from 1,137,787 to 1,196,804 bytes, SHA-256 `04004f16ef029ac45edcfc13f64afd5332dba172657e7634bd266ebeb8662d95`. Verified the package and checked the station framing again in the browser. The station roof, façade and the south plaza structures now appear in 3D.

## E047 — One flight from the Clock Tower to Asahiyama

Linked six chapters on the full-city steel preview. The Clock Tower opens from the southwest across the street. The TV Tower holds its full height in frame before the camera backs west, still looking east, and drops to join the Odori street run. That run keeps the E046 rolling corner and Red Brick pan. From the station plaza, a Michiyuki traverse shifts the gaze toward downtown and joins the final dolly at the same camera center, range, pitch and bearing. The dolly backs toward Asahiyama. The full route takes 580.9 s at 1×.

Use the E043 module and DEM and set the compiler's fifth argument to `long`:

```sh
node scripts/compile_sapporo_tour.mjs /path/to/michiyuki.js /path/to/dem-rgb \
  docs/sapporo-sample/sapporo-tour-linked.json /tmp/sapporo-tour-linked-samples.json long
```

The compiler checks eye position, pitch and bearing at every shot boundary. The largest eye gap rounded to 0.00000 m. The camera reference point changes at the two street-track joins because track and eye shots use different look distances. The altitude and view direction match there. The mesh audit included each join and found zero intersections in 11,623 sampled segments across 56 owner tiles. Minimum terrain clearance was 21.8 m. Where a roof lay directly below a sampled eye, the minimum clearance was 10.1 m.

In the local preview, `?tour=linked` selects the composed shot file. Checked the Clock Tower, TV Tower and street entry on screen, then ran all six chapters at 4× without seeking. The player reached the panorama and reported completion. The final 632 × 805 view had 897 z16 tiles loaded. E048 measures frame time and memory.

## E048 — Sapporo street and panorama rendering

Measured the E047 full-city route on Apple M1 with the Codex in-app Chromium browser (Chrome 158 user agent, ANGLE Metal), MapLibre GL JS 6.20.0 and Three.js 0.186.1. The canvas was 632 × 805 CSS pixels and 1264 × 1610 drawing-buffer pixels. Used the same z16 archive, default 2 MiB/16-tile retention and steel texture settings as E047.

Ran each case twice. After the starting view settled, forced repaints for 5 s in the fixed views and played at 1× for 12 s in the moving views. The fixed Odori and final views were at 250.0 and 580.9 s. The growing and late dolly runs started at 528.9 and 563.9 s. This measures the settled starting views and subsequent motion. Cold-start time and browser or GPU process memory remain unmeasured.

| View | Resident tiles | Active geometry | Map render interval p50 / p95 | Buildings CPU p50 / p95 | Buildings GPU p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Odori, fixed | 16 | 5.48 MiB | 16.7–16.9 / 18.9–19.1 ms | 0.2 / 0.3 ms | 3.56–3.58 / 4.75–5.20 ms |
| Dolly, adding tiles | 708–835 | 82.96–100.02 MiB | 16.6–16.7 / 18.2–18.8 ms | 1.4–1.5 / 1.8–2.5 ms | 5.51–7.43 / 7.26–11.14 ms |
| Dolly, late | 897 | 109.54 MiB | 16.7 / 18.3–18.4 ms | 1.6–1.9 / 2.1–2.7 ms | 6.74–8.15 / 8.85–10.68 ms |
| Panorama, fixed | 897 | 109.54 MiB | 16.7 / 17.6–17.8 ms | 1.6–1.9 / 2.0–2.5 ms | 5.76–7.68 / 7.49–10.04 ms |

Ranges give the two run results. There were 300 map intervals per fixed run and 720 per moving run. The longest map interval was 28.3 ms. The growing dolly reached six concurrent tile jobs and no failed tiles. At the fixed panorama the buildings pass issued 344 draw calls and about 2.04 million triangles, versus 11 calls and about 218,000 triangles at Odori. Three.js reported 344 geometry objects with GPU allocations at the panorama. The CPU-side decoded arrays cover all 897 resident tile groups.

The map interval is the time between MapLibre render events. Buildings CPU duration covers transforms and the Three.js render call. The GPU pass uses `EXT_disjoint_timer_query_webgl2` every fourth building frame. CPU and GPU timings can overlap. Active and retained bytes sum decoded vertex and index ArrayBuffers, sampled every 200 ms. The largest separate retention value was 1.85 MiB during the growing dolly. The Odori steel image adds a 4.00 MiB RGBA8 base-level estimate. The footprint excludes mipmaps, renderer and worker overhead, basemap assets and actual GPU memory.

The local probe is `scripts/sapporo_render_probe.mjs`. The review copy calls `begin(gl)` before the building transform and `end(gl, frame, renderer.info)` after the draw. It passes real tile-buffer counts and Michiyuki positioning and playback callbacks to `run`. On the local review server use `/docs/sapporo-render-bench.html?tour=linked` and add `&motion=expanding` for the growing view. The probe reports JSON and is outside the product page.

## 2026-12-08 — Sapporo full-city texture release

Published the FY2020 Sapporo z16 Draco GLB archive to [Source Cooperative](https://data.source.coop/smartmaps/foil4gr1/murorantiles/sapporo.pmtiles), replacing the earlier corridor archive at the same path. The archive contains 2,332 tiles, 45,712,728 B of tile payload and 45,717,993 B total (43.60 MiB). SHA-256: `791fd6c9fc6ea07594b701396857ce169fa8b834d3ecd15c576347cab05e5ace`. The manifest in `docs/sapporo-sample/sapporo-citywide-data.json` pins this hash as its version and records the same archive size and payload total.

Verified the object size and ETag with an HTTPS HEAD request, then requested bytes 0–126 and received HTTP 206 with the expected archive total. A request using the GitHub Pages origin received `Access-Control-Allow-Origin: *`. The returned prefix matched the local archive. No PMTiles client path or archive format changed.

The viewer now reads the full-city manifest, selects the viewport plus one tile of margin, and retains the previous tile groups until the replacement selection is ready. In the local browser review at 1280 × 805, the initial z16 view selected 80 tiles (11.28 MiB payload; parse+Draco 0.518 s). After a northeast pan it selected 81 tiles (11.67 MiB; 0.602 s). Buildings and steel textures remained visible. These are local decode measurements; network transfer time, cold-load duration and lower-memory-device behavior remain unmeasured.

Future releases should replace the archive and its manifest version together, then verify byte ranges and a fresh browser load. The downtown 55-tile archive remains a small local review artifact.
The Sapporo corridor uses the 2 MiB and 16-tile limits by default. The measurement view can disable retention with `measure=1&cache=0`. The limit counts offscreen geometry array bytes, separate from the meshes currently drawn.

## E049 — MLT v2 meshes against Draco GLB in Muroran

Built a separate experiment with the same PLATEAU FY2022 V4 Muroran input, 261 matched E009 buildings at z16 and the all-city input at z13–16. All four matched addresses and all 534 citywide addresses match D. Per-feature ownership still differs: MLT uses the mesh bounding-box centre and D uses a footprint representative point. At z16 MLT keeps building identities and per-triangle parts and simplifies the source mesh. Lower zooms simplify, omit small buildings, or merge them into blocks. The byte results include these differences.

Used Rust 1.98.0, `mlt 0.9.0` with locked `mlt-core 0.25.0`, go-pmtiles 1.30.1, PMTiles.js 4.4.0, MapLibre GL JS 6.20.0 and Three.js 0.186.1. The official WASM 0.4.0 decoder read every tile. WASM 0.3.0 failed on the same fixture at a v2 stream encoding byte (`0x91`), and JS `@maplibre/mlt` 1.4.0 could not decode the mesh. The v2 layout is experimental and can change without a version bump. Pin the reader and writer to a tested pair. See the [MLT v2 specification](https://maplibre.org/maplibre-tile-spec/specification/v2/) and the [PMTiles v3 specification](https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md).

### Conversion and geometry

The 261 allowlisted members retain the original PLATEAU namespaces, extensions and `lod1Solid`. Their envelope uses EPSG:6697. The tuples in the source are latitude, longitude and metres above the source vertical datum. The CLI treats 6697 as horizontal CRS 6668, swaps the geographic axes for reprojection and keeps source Z in metres before choosing local ground. All 261 original `gml:id` values survived. The matched output contains 4,370 triangles (2,707 wall, 831 roof, 832 ground). D contains 4,502 triangles. The LOD1 source contains no explicit terrain-intersection curves or semantic ground surfaces in this fixture. Each MLT ground reference was the lowest LOD1 vertex, 2.31–14.33 m. All decoded mesh minima were zero. The largest residual in roof height from the ground reference was 0.004 m on the 1 cm grid. The per-ID report is generated by `scripts/mlt/ground.py`.

The CLI reported four tiles from one file in 0.02 s wall time, and 534 tiles from 100 files in 1.74 s with `--verify` on Apple M1. z16 holds all 55,906 buildings. z13 holds 24,538 features, of which 24,522 have no building ID. A feature count at that zoom can include blocks.

### Archive sizes

| Input | Addresses | D archive | Raw MLT archive | Gzip MLT archive |
| --- | ---: | ---: | ---: | ---: |
| Matched LOD1 | 4 | 15,005 B | 22,739 B | 18,692 B |
| Full city, z13–16 | 534 | 8,746,517 B | 12,584,101 B | 10,196,291 B |

Gzip MLT is 24.6% larger in the matched test and 16.6% larger for the full city. At z13 the generalised MLT payload is smaller. Other sampled zooms favour D.

| Zoom | Tiles | D GLB payload | Raw MLT payload | Gzip MLT payload | MLT features |
| --- | ---: | ---: | ---: | ---: | ---: |
| 13 | 13 | 1,736,928 B | 1,062,842 B | 607,596 B | 24,538 |
| 14 | 38 | 1,983,424 B | 2,618,034 B | 2,168,079 B | 35,837 |
| 15 | 114 | 2,289,568 B | 4,069,933 B | 3,486,541 B | 54,590 |
| 16 | 369 | 2,734,944 B | 4,831,623 B | 3,932,434 B | 55,906 |

The CLI's CityGML path writes XYZ directories. The packaging script stages the tiles in MBTiles for go-pmtiles, with metadata `format: mlt`. The PMTiles tile-type field is 6. Raw and gzip compression both passed go-pmtiles verification. A PMTiles.js HTTP 206 read returned bytes identical to the raw files for both matched archives and all 534 tiles of the gzip city archive. The gzip archive hashes are `c6fdb783c7a3ed0c3f564bfed203072157269ad1b84371ceeb69f2381af92033` (matched) and `601781050778069c054360fe3b416df05e99a40fefc34ad12e07aac063e10fac` (city).

### Browser comparison

Flat ground and the same basemap, map camera and renderer in each pair. MLT uses [MapLibre blue](https://maplibre.org/brand-assets/) walls and light-blue roofs, with part colours passed into the plugin. D draws the original absolute source heights. MLT uses the ground-relative height at a flat altitude of zero. Terrain placement is outside this experiment. The 1,264 × 1,610 framebuffer in the in-app Chromium browser used Apple M1. Each P95 covers a five-second settled run.

| View | Format | Loaded tiles | Sum of tile decode spans | First upload-triggering render CPU | Frame interval P95 | Draw calls / triangles |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Matched z16.5 | MLT | 4 | 1.8 ms | 8.9 ms | 17.7 ms | 12 / 4,370 |
| Matched z16.5 | D | 4 | 120.5 ms | 8.3 ms | 17.7 ms | 4 / 4,502 |
| City z16.3 | MLT | 31 | 18.2 ms | 8.4 ms | 17.6 ms | 30 / 24,458 |
| City z16.3 | D | 31 | 117.2 ms | 8.8 ms | 17.7 ms | 11 / 26,512 |
| City z13.8 | MLT | 13 | 53.6 ms | 16.0 ms | 18.9 ms | 16 / 129,580 |
| City z13.8 | D | 13 | 2,145.9 ms | 48.0 ms | 18.5 ms | 8 / 756,508 |

Matched view: `#map=16.5/42.3125/140.9715/-18/58`. City views: `#map=16.3/42.319/140.978/-18/58` and `#map=13.8/42.330/140.989/-18/58`. Load order was MLT then D in each pair. Decode spans exclude Range retrieval and gzip decompression and can overlap. D includes async Draco worker setup and decode. MLT includes WASM column decode and Three geometry assembly. The first upload-triggering CPU pass also includes rendering and shader setup. Buffer bytes submitted by the measured matched draws were 84,924 B for MLT and 87,312 B for D. The city z13.8 run submitted 3,100,560 B for MLT and 14,595,432 B for D, with 0.4 ms and 4.1 ms inside the CPU calls respectively. CPU time inside the eight `bufferData` calls in each matched run was below the browser clock resolution. Isolated GPU upload time remains unmeasured. These runs compare the implemented delivery paths and do not isolate codec throughput.

### Reproduce

Run from the experiment worktree. Start with the E009 matched GeoJSON, its original CityGML and the E013 citywide D archive. Large files stay in ignored `build/`.

```sh
python3 scripts/mlt/fixture.py SOURCE.gml MATCHED.geojson build/mlt-v2/source/muroran.gml
mlt convert build/mlt-v2/source/muroran.gml build/mlt-v2/matched-raw \
  --mlt-version 2 --min-zoom 16 --max-zoom 16 --lod 1 --verify
mlt convert FULL_BUILDING_DIRECTORY build/mlt-v2/city-raw \
  --mlt-version 2 --min-zoom 13 --max-zoom 16 --lod 1 --verify
python3 scripts/mlt/package.py build/mlt-v2/matched-raw build/mlt-v2/matched-mlt.pmtiles --gzip
python3 scripts/mlt/package.py build/mlt-v2/city-raw build/mlt-v2/city-mlt.pmtiles --gzip
npm --prefix demo/mlt ci
npm --prefix demo/mlt run dev -- --host 127.0.0.1 --port 8021
```

For D, copy the matched and citywide reference archives as `build/mlt-v2/{matched,city}-d.pmtiles`. The adjacent JSON needs a `tiles` array of `[z,x,y]` addresses from the corresponding D manifest. Use the same named pairs for `node --experimental-wasm-modules demo/mlt/audit.mjs RAW_DIRECTORY HTTP_ARCHIVE_URL ID_MAP.json`. Omit the ID map for the whole-city check. Run `python3 scripts/mlt/ground.py FILTERED.gml AUDIT.json REPORT.json` to record the matched ground references. The handoff viewer is local at port 8021. The fixture, packaging and MapLibre adapter belong to this experiment.

## E050 — A small Sapporo LOD2 follow-up

Used nine features in the TV Tower area from the official PLATEAU FY2020 V4 mesh `64414278` (SHA-256 `04b24a82f803fbe488d77c2c9d173e17dd14efffba7d19f37c6029201a63dba3`). The IDs are in `scripts/mlt/sapporo-tower.ids`. Both paths use LOD2 at XYZ `16/58501/24065`. The D build had zero LOD1 fallbacks. The MLT tile keeps all nine GML IDs and has 3,224 triangles (1,844 wall, 1,308 roof, 72 ground). D has 3,794 triangles. The tower mesh reaches 146.34 m above its local ground in MLT. E029 records the source name discrepancy and the available LOD. See the [official Sapporo package](https://www.geospatial.jp/ckan/dataset/plateau-01100-sapporo-shi-2020).

| Gzip MLT encoder profile | Sapporo archive | Full Muroran archive |
| --- | ---: | ---: |
| Default | 10,194 B | 10,196,291 B |
| `min_size` | 10,161 B | 10,194,193 B |
| `web` | 10,113 B | 10,034,572 B |
| D control | 8,978 B | 8,746,517 B |

The Web profile is 1.13× D in Sapporo and 1.15× D in Muroran before adding public attribution. It kept the parts and IDs. Compare compression on the same raw tiles: Node 22.19.0 Brotli quality 11 saved 8.4% over Node gzip level 9 in Sapporo and 7.8% in Muroran. Zstd level 19 saved 2.6% and 3.3% respectively. These are per-tile payload sums. Use gzip for the published trial and the pinned PMTiles.js reader. The Brotli and Zstd options still need a compared browser decoder path.

The one-tile browser check at `#map=17.4/43.06153/141.35666/-18/58` showed the blue LOD2 tower and surrounding buildings. On Apple M1, parse and assembly took 1.8 ms for MLT and 21.9 ms for Draco GLB including worker setup. Frame P95 over 300 intervals was 17.8 and 18.5 ms respectively. The fixed view omits terrain to match E049. Published assets carry part colours and no photo textures.

### Publication and next checks

The Source Cooperative objects use PMTiles type 6, gzip and MLIT attribution. Both returned HTTP 206 with CORS for the Pages origin and matched the local files byte for byte. Both rendered in the browser through HTTPS Range requests. The experimental viewer can read these archives with `?source=coop` and its local tile index.

| Public object | Bytes | SHA-256 |
| --- | ---: | --- |
| [Muroran z13–16](https://data.source.coop/smartmaps/foil4gr1/murorantiles/muroran-mlt-v2.pmtiles) | 10,034,637 | `d6c488f48d4db34efe478794e480623be8e1a204c3b9a8b4ee279b63a8c61124` |
| [Sapporo TV Tower z16](https://data.source.coop/smartmaps/foil4gr1/murorantiles/sapporo-tower-mlt-v2.pmtiles) | 10,183 | `9fc543dea50d86912c6a5b6a7d6164fdabcd085ad76dfd8c9fe4a1a64c7cf3b9` |

Product integration can use the same adapter once the index is delivered with the archive. Check attribute value before dropping `gml_id`; compare the same tiles with and without that column. MLT v2 can carry custom UV columns as vertex M-values. To try textures, pair the tower with its existing E042 image atlas, preserve distinct UVs across seams and compare total image and geometry bytes. glTF has a standard texture path. An MLT image binding would be an experiment convention.

### Reproduce

```sh
python3 scripts/mlt/fixture.py 64414278_bldg_6697_op.gml scripts/mlt/sapporo-tower.ids build/mlt-v2/source/sapporo.gml
mlt convert build/mlt-v2/source/sapporo.gml build/mlt-v2/sapporo-web \
  --mlt-version 2 --min-zoom 16 --max-zoom 16 --lod 2 --profile web --verify
python3 scripts/mlt/package.py build/mlt-v2/sapporo-web build/mlt-v2/sapporo-mlt.pmtiles --gzip
python3 scripts/build_m1.py --input 64414278_bldg_6697_op.gml \
  --output-dir build/mlt-v2/sapporo-m1 --bbox 141.3555 43.0606 141.3583 43.0627 \
  --zooms 16 --building-ids scripts/mlt/sapporo-tower.ids --prefer-lod2 --gltfpack gltfpack
python3 scripts/build_m2.py --input-dir build/mlt-v2/sapporo-m1 \
  --output-dir build/mlt-v2/sapporo-m2 --variants D --gltf-pipeline gltf-pipeline
python3 scripts/package_m2_pmtiles.py --input-dir build/mlt-v2/sapporo-m2/D \
  --output build/mlt-v2/sapporo-d.pmtiles --metrics build/mlt-v2/sapporo-m2/metrics.json \
  --m1-metrics build/mlt-v2/sapporo-m1/metrics.json --zooms 16
```

Write the D tile manifest as described in E049 and select `Sapporo TV Tower` in the viewer.

## E051 — Textured Sapporo TV Tower and a Pages entry point

The sample still has nine LOD2 buildings at XYZ `16/58501/24065`. The tower is rebuilt from the official LOD2 polygons and the `sapo0003.jpg` appearance bindings. The other eight meshes come from E050. Both codecs receive the same 3,530 triangles and the same 512 × 256 steel JPEG at quality 80. For UV seams, retain distinct position/UV pairs. Both start from 12-bit normalized UVs. The Draco control uses 14 position bits and 12 UV bits. It embeds the JPEG. The MLT archive uses gzip and refers to the same JPEG through its `texture` metadata. The image binding belongs to this viewer. The UVs are standard v2 vertex M-values. There is no feature ID, `gml_id` or other feature property in the release. A one-byte triangle value distinguishes walls, roofs and textured faces. The JPEG maps to 1,268 tower triangles.

| Delivery | Shape-only PMTiles | Textured PMTiles | Separate image | Textured total |
| --- | ---: | ---: | ---: | ---: |
| MLT v2 | 12,716 B | 16,957 B | 30,106 B | 47,063 B |
| Draco GLB | 14,058 B | 48,755 B | embedded | 48,755 B |

MLT is 3.5% smaller by total file bytes in this sample. The texture dominates both totals. For the shape-only control, omit the UVs and JPEG and keep the three surface groups. Archive sizes include directory and metadata, while HTTP headers and shared JavaScript are outside the count. Both versions showed the same tower photo placement from `#map=17.15/43.06137/141.35652/-25/56` in the local viewer. No matched GPU timing was collected. The stripped Muroran candidate preserves 534 tile addresses and is 8,165,561 B, down 18.6% from E050's published 10,034,637 B. The production D archive is 8,746,517 B. Its tile geometry and ownership still differ from MLT. Across all 534 Muroran MLT tiles, the decoded triangles and roof flags match before and after stripping. The stripped Muroran candidate is local.

Reproduce after E050. Use Python 3.9.6, Pillow 11.3.0, GDAL, Rust 1.98, mlt-core 0.25.0, go-pmtiles 1.30.1 and gltf-pipeline 4.3.1. The atlas source is the PLATEAU image next to the original GML. Put PMTiles 1.30.1 first on PATH.

```sh
root=build/mlt-v2/tower-release
mkdir -p "$root/tiles/16/58501" "$root/draco/16/58501"
python3 scripts/mlt/tower.py 64414278_bldg_6697_op.gml sapo0003.jpg "$root"
cargo build --release --locked --manifest-path scripts/mlt/mesh-release/Cargo.toml
scripts/mlt/mesh-release/target/release/mesh-release \
  build/mlt-v2/sapporo-web/16/58501/24065.mlt \
  "$root/tiles/16/58501/24065.mlt" "$root/tower.json"
atlas=sapporo-tower-steel-512-$(shasum -a 256 "$root/sapporo-tower-steel-512.jpg" | cut -c1-12).jpg
cp "$root/sapporo-tower-steel-512.jpg" "$root/$atlas"
python3 scripts/mlt/package.py "$root/tiles" "$root/sapporo-tower-mlt-v2.pmtiles" \
  --gzip --attribution 'MLIT Project PLATEAU, Sapporo FY2020 V4' --texture "$atlas"
python3 scripts/mlt/draco_control.py "$root/tiles/16/58501/24065.json" "$root/textured.gltf" \
  --atlas "$root/$atlas"
gltf-pipeline -i "$root/textured.gltf" -o "$root/draco/16/58501/24065.glb" \
  -d --draco.quantizePositionBits 14 --draco.quantizeTexcoordBits 12
python3 scripts/package_m2_pmtiles.py --input-dir "$root/draco" \
  --output "$root/sapporo-textured-d.pmtiles" \
  --m1-metrics build/mlt-v2/sapporo-m1/metrics.json \
  --metrics build/mlt-v2/sapporo-m2/metrics.json
printf '{"tiles":[[16,58501,24065]]}\n' > "$root/sapporo-textured-d-index.json"
npm --prefix demo/mlt ci
npm --prefix demo/mlt run dev -- --port 8023
```

Use `?area=sapporo&texture=1` in the local comparison viewer. Append `--shape-only` to the Rust command and omit `--texture` and `--atlas` for the shape-only control. The source photo SHA-256 is `16a9b88fced280c5916f44cc4ab8cc982bcb2a109b2a7ac16641afe7b00e879d`. For the static Pages output, run `npm --prefix demo/mlt run build:pages`. Commit the generated HTML and its referenced JavaScript in `docs/mlt/`, plus the compact XYZ indices in `docs/mlt/data/`. Each index carries the first 12 hex digits of the public archive's SHA-256 as a cache key. The static viewer fetches both archives from Source Cooperative. The overwritten Sapporo PMTiles SHA-256 is `182e845af3b893406f2df50f7389fc6cab81fa465b43f3a78896d0933cba214c`. The public archive returned HTTP 206, and its byte hash and the public JPEG hash matched the build. GitHub Pages serves only the experiment interface and tile indices. Use the no-tower command form (`mesh-release IN.mlt OUT.mlt`) tile by tile for the stripped Muroran run.
