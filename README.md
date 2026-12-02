# MuroranTiles

**3D Tiles for the rest of us.**

Make space.

An experiment in distributing compact 3D building models in ordinary `z/x/y` map tiles, packaged as a single PMTiles archive and rendered in a browser.

No dedicated 3D tile server. No complex tileset hierarchy. Just GLB, PMTiles, HTTP Range Requests, and a browser.

**MuroranTiles is an experiment, not a standard.**

## The idea

Horizontal addressing uses ordinary XYZ map tiles. The contents of a 3D tile are a GLB payload.

- **MVT first:** establish a 2D/2.5D baseline from the same city-model data.
- **GLB next:** generate one compact GLB payload per XYZ tile.
- **PMTiles:** package the tile bytes into one static archive.
- **Browser:** fetch only the tiles needed for the current view and render them alongside a MapLibre map.
- **Measure:** compare MVT extrusion with uncompressed and compressed GLB variants before adding complexity.

The initial testbed is **Muroran, Hokkaido, Japan**, using the PLATEAU city model as the candidate source dataset.

## What this is — and is not

MuroranTiles is not an attempt to reproduce the full semantics of CityGML or to replace OGC 3D Tiles.

It explores a smaller distribution path for people who want to publish and consume 3D city geometry without operating a dedicated 3D tiling service.

The GLB payload is stored directly as the bytes of a PMTiles tile. The archive uses PMTiles v3 tile type `Unknown` (0), tile compression `None`, and metadata that identifies the GLB payload. This is an application-level convention, **not a change to the PMTiles specification**.

MLT is not required as an envelope. There is no new mesh codec in the initial design.

## M2 result: A control, D primary

ABCD used the same **261 building IDs**, fixed Muroran area, z16, and four occupied tiles. The experiment supports D as the primary GLB candidate for this area, with A retained as the MVT control.

| Variant | Four-tile payload | Browser parse + decode (warm) | Outcome |
| --- | ---: | ---: | --- |
| A · MVT extrusion | 17,894 B tile payload; 21,190 B PMTiles archive | MapLibre processing not isolated | Keep as control |
| B · plain GLB | 62,860 B | 0.001 s median | Retired from active viewer |
| C · quantized + meshopt | 21,128 B | 0.002 s median | Faster decode, 30.8% larger than D |
| D · quantized + Draco | 14,616 B | 0.043 s median | **Primary GLB candidate** |
| D′ · 24-bit Draco diagnostic | 23,232 B | 0.042 s median | Retired; no useful visible improvement |

D is 76.8% smaller than B and 30.8% smaller than C. Its first observed parse+decode was 0.546 s; subsequent observations were 0.038–0.043 s, and first-use decoder work was not isolated. D's 14-bit vertex error is P95 0.0138 m / max 0.0164 m relative to plain B, far below a screen pixel at z16 in this test. D′ is 59% larger and did not look better in the same view.

The A and D shapes are not geometrically equivalent: A extrudes LOD0 footprints using LOD1 height extents, while D contains full LOD1 surfaces. After packaging, D is 15,005 B versus A's 21,190 B archive for the same four z16 tiles, a 29.2% smaller archive in this area. This is a useful storage comparison, not a geometrically equivalent representation comparison.

At pitch 70° with terrain enabled, a matched five-second zoom capture sampled A over z16.29–16.78: **36/36** events showed building pixels and MVT features, with **0** white or empty samples. D over the same zoom range sampled **39/39** events with building pixels and **0** white or empty samples. The probe samples MapLibre render events and a central pixel patch, not every display refresh; it did not reproduce the reported flicker.

**Current direction:** use D for the next GLB/PMTiles prototype and keep A as a control. The D archive is byte-for-byte checked and browser-loaded through PMTiles.js from a local Range-capable server. Cold-start latency, GPU upload and broader-area behavior remain open before treating this as a general format winner. Full reasoning and limits are in [E009](documents/experiments.md#e009--abcd-narrowed-to-a-and-d) and [E010](documents/experiments.md#e010--first-d-glb-pmtiles-archive).

## Development status

- **M0:** reproducible MVT building baseline from one pinned Muroran CityGML file; displayed with MapLibre extrusion.
- **M1/M2:** four z16 GLB tiles from matched LOD1 buildings; the model-to-MapLibre axis transform is corrected and the active comparison is narrowed to A/D.
- **M3 prototype:** D is packaged as `docs/murorantiles.pmtiles` (15,005 B), and matched A as `docs/muroran-mvt.pmtiles` (21,190 B). The static demo under `docs/` reads both with PMTiles.js. These two small archives are intentionally versioned to make GitHub Pages self-contained; source GML and intermediates remain ignored. Configure GitHub Pages to deploy from the selected branch's `/docs` directory. Verify hosted Range behavior before relying on the published viewer; if needed, keep the page on Pages and serve archive bytes through Source Cooperative or Stars Martin. The DEM remains on Stars XYZ/TileJSON, not a PMTiles client path.

The hosting choice is separate from the PMTiles reader choice: moving the file between Source Cooperative and Stars does not by itself change how a browser decodes PMTiles. GitHub Pages is the requested initial target; [PMTiles' hosting guide](https://docs.protomaps.com/pmtiles/cloud-storage#github-pages) lists it as suitable under the repository limit, while [a PMTiles discussion](https://github.com/protomaps/PMTiles/discussions/582) reports intermittent browser range-cache problems. Test the actual Pages URL before relying on it; if it fails, keep the site there and serve archive bytes elsewhere. See [E007](documents/experiments.md#e007--terrain-and-shared-depth-isolation), [E009](documents/experiments.md#e009--abcd-narrowed-to-a-and-d), and [D020](documents/decisions.md).

### Run the M0 prototype

Requirements: Python 3.9+, Shapely (see `requirements.txt`), Tippecanoe, and the PMTiles CLI. The browser preview uses the Stars `bvmap-koicha-nightsky` style as its background.

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build_m0.py
python3 scripts/serve_demo.py
```

Open `http://127.0.0.1:8000/docs/`. The build downloads and SHA-256 verifies one official building GML file if it is not already present. Source data and intermediate archives stay under ignored `data/` and `build/`; the two small matched A/D PMTiles files in `docs/` are versioned for the static demo.

### Run the M1 GLB prototype

Requirements: the M0 Python dependencies, GDAL's `gdaltransform`, and `gltfpack` 0.19.x.

```sh
python3 scripts/build_m1.py
```

This writes one local-coordinate GLB per occupied z16 tile under `build/m1/`; it reads the same pinned CityGML file and uses whole-building representative-point ownership. Tool versions, measurements, terrain notes, and the Mago3DTiler feasibility review are in [Experiments](documents/experiments.md).

### Build the M2 comparison data

Requirements: the M1 output, `gltfpack` 0.19.x, `gltf-pipeline` 4.3.x, and the Khronos glTF validator if validating the extensions.

```sh
python3 scripts/build_m2.py
python3 scripts/package_m2_pmtiles.py
python3 scripts/serve_demo.py
```

Open `http://127.0.0.1:8000/docs/abcd.html` to compare **D · Draco GLB** with **A · MVT extrusion**. D is fetched by z/x/y from `docs/murorantiles.pmtiles`; matched MVT A is a separate archive in `docs/`. B and C builds remain reproducible as historical M2 candidates but are no longer in the active viewer. The browser renderer uses Three.js GLTFLoader in one custom layer; MapLibre core does not currently expose a native GLTF layer. Reconsider a smaller renderer after the D archive path works, guided by measured dependency and startup costs.

The current D tiles contain no images or texture coordinates; the viewer uses a Muroran industrial-furnace amber-gold material with strong warm key lighting and a cool rim. glTF supports embedded images and UV texture coordinates, while MVT extrusion can use a style sprite pattern. Neither format makes photorealistic facades appear without source textures or a texture-generation step. Texture bytes and mapping work are outside this M2 comparison. See the [glTF 2.0 texture model](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) and [MapLibre `fill-extrusion-pattern`](https://maplibre.org/maplibre-style-spec/layers/#fill-extrusion-pattern).

The default fixed area, zoom, data provenance, measurements, and known limitations are recorded in [Experiments](documents/experiments.md). The packaging script writes an intermediate ignored MBTiles file for the official PMTiles CLI, then sets explicit `Unknown` and `None` header values because the CLI does not infer the GLB-specific no-compression convention from the custom MBTiles format label.

### Rebuild the matched 261-building comparison

```sh
python3 scripts/build_m2_matched_mvt.py
python3 scripts/build_m1.py --require-measured-height --output-dir build/m2/matched-m1
python3 scripts/build_m2.py \
  --input-dir build/m2/matched-m1 \
  --output-dir build/m2/matched \
  --m0-dir build/m2/matched-a
```

If `gltfpack` and `gltf-pipeline` are not on `PATH`, supply `--gltfpack` and `--gltf-pipeline` with their executable paths. Matched payloads are recorded in [E004](documents/experiments.md#e004--matched-261-building-abcd-control-and-terrain-datum-check), the axis correction in [E008](documents/experiments.md#e008--glb-model-to-maplibre-axis-correction), and the final A/D comparison in [E009](documents/experiments.md#e009--abcd-narrowed-to-a-and-d).

See:

- [Architecture](documents/architecture.md)
- [Decisions](documents/decisions.md)
- [Experiments](documents/experiments.md)
- [Agent guidance](AGENTS.md)

## Acknowledgements

Mago3DTiler by Gaia3D was considered during the M1 feasibility review; no source was copied. Its source is MPL-2.0 and any future reuse will be handled under those terms. The MapLibre GLTF example informs the viewer integration, and Cesium's model API is a reference for a higher-level loader boundary. These implementations are study references, not project dependencies. The preview uses Japan Terrain Tiles — Mapterhorn Bridge by UN Smart Maps Group; see its product page and attribution in [Experiments](documents/experiments.md).

## Data

The inspected source is **3D都市モデル（Project PLATEAU）室蘭市（2022年度）**, CityGML v4. For the fixed prototype area the repository fetches only `63403777_bldg_6697_op.gml` from the official package, verifies its pinned SHA-256, and does not download the full approximately 238 MB ZIP. The actual GML reports EPSG:6697. PLATEAU attribution terms apply to source and derived data separately from this repository's CC0 license. The selected file, height-field meaning, coordinate handling, and checksum are documented in [Experiments](documents/experiments.md).

- [PLATEAU Muroran dataset catalogue](https://search.ckan.jp/datasets/www.geospatial.jp__ckan__dataset%3Aplateau-01205-muroran-shi-2022)
- [PLATEAU CityGML distribution documentation](https://docs.plateauview.mlit.go.jp/datasets/citygml/)

## License

The repository includes a `LICENSE` file containing the **CC0 1.0 Universal** legal code. This describes the project's own materials. It does not change the separate terms for PLATEAU source data. The Muroran dataset catalog identifies its terms as the PLATEAU Site Policy; retain the required source attribution when redistributing or displaying derived data.
