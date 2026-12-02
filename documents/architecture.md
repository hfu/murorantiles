# Architecture

Status: proposal for the first Muroran experiment. This is not a specification.

## Goal

Distribute 3D building geometry in familiar XYZ map tiles, package the tile payloads in one PMTiles file, and render the tiles in a browser without a dedicated 3D tileset server.

The project deliberately does not attempt to preserve all CityGML semantics. Compactness, predictable tile access, portability, and browser rendering take priority.

## Conceptual pipeline

```text
Muroran CityGML
      |
      v
CityGML reader / geometry extraction
      |
      +-------------------------------+
      |                               |
      v                               v
MVT baseline                     Building meshes
      |                               |
      v                               v
MVT tiles                       XYZ assignment
      |                               |
      v                               v
PMTiles (MVT)                   GLB per tile
                                      |
                                      v
                              GLB optimization
                            (quantization / meshopt / Draco)
                                      |
                                      v
                              PMTiles (Unknown)
      |                               |
      +---------------+---------------+
                      |
                      v
              Browser map + renderer
```

The MVT and GLB archives remain separate at first. This keeps each archive's PMTiles tile type unambiguous and lets the browser choose the rendering path.

## Source data: Muroran

Candidate dataset: PLATEAU 2022 Muroran City, latest catalogue entry V4.

Current catalogue facts to verify against the downloaded package:

- CityGML archive: approximately 238 MB.
- Building models: LOD0 and LOD1.
- LOD1 coverage: approximately 81.01 km².
- The catalogue also lists an approximately 62 MB 3D Tiles/MVT package. Its building LOD1 layer is 3D Tiles; MVT is used for other themes such as transport and land use. Therefore it is not the building-MVT baseline required by Variant A.

The first downloaded archive should be recorded with its exact URL, checksum, download date, internal file list, and data catalogue version. The CityGML files' metadata and `srsName` values must be inspected before choosing a coordinate transformation.

PLATEAU documentation describes its standard spatial reference as JGD2011 geographic coordinates with heights referenced to Tokyo Peil / Tokyo Bay mean sea level (a compound horizontal/vertical reference). Do not assume every input file follows this without checking its metadata.

## Tile addressing

- Use standard XYZ / Web Mercator addressing (`z/x/y`).
- Tile address is external to GLB; it is known from the PMTiles directory and request URL.
- Choose the initial zoom after inspecting Muroran building density and target tile size. Use one zoom for the first GLB prototype; add lower-zoom generalization only after measurement.
- Use deterministic tile ownership. The first candidate is whole-building ownership by a representative point (e.g. centroid or an interior point), not mesh clipping.
- A building may extend across a tile boundary. Its full mesh remains in its owner tile. The renderer must request the neighbouring tile(s) needed for the view, or the ownership strategy must be revised if seams are visible.

This borrows Dorayaki's principle that spatial address and tile payload are separate. It does not require reusing its point-cloud voxelization logic.

## Coordinate frame and GLB

Do not store global-scale coordinates directly in vertex positions.

For each tile:

1. Determine a deterministic local origin from the tile address, preferably the tile centre or north-west corner in a defined projected/metric frame.
2. Transform source coordinates into a local metric frame with east, north/south, and up axes.
3. Store vertex positions relative to that origin.
4. Record the origin, coordinate reference, and vertical reference in archive-level metadata or a small tile placement record.
5. Convert axis conventions explicitly. glTF uses a right-handed coordinate system with Y up; the chosen local convention and conversion must be documented and tested.

The exact transformation must be selected only after inspecting the actual CityGML CRS. If source coordinates are geographic, use a proper projection or a tile-local tangent/metric frame; do not apply a single flat approximation over the whole city without measuring its error.

## MVT baseline (Variant A)

Generate a building polygon layer from the same selected CityGML building population used for the GLB experiment.

Minimum useful attributes:

- `height` in metres, suitable for MapLibre `fill-extrusion-height`;
- optionally `min_height` if the source has a meaningful base elevation;
- optionally a stable feature identifier for diagnostics, not as a semantic preservation goal.

Use MapLibre fill-extrusion for display. Keep MVT properties minimal. Test whether the MVT is generated by PLATEAU GIS Converter or by a simpler conversion pipeline; choose by reproducibility, geometry correctness, and output size.

MVT extrusion is a baseline, not a claim of visual equivalence to the full LOD1 geometry. Report geometry differences explicitly.

## GLB payload

Each GLB tile contains the complete meshes assigned to that XYZ tile. No MLT envelope is required.

Initial optimization variants:

- B: plain GLB;
- C: GLB with position quantization and meshopt compression;
- D: GLB with position quantization and Draco compression.

The exact encoder and extension combinations are experimental. Verify that each target browser renderer supports the extensions used. A GLB loader parses the file and prepares GPU buffers; it is not a raw shader input.

Texture compression is out of the first experiment unless the source dataset actually contains textures relevant to the selected building LOD. Avoid paying for an unnecessary texture pipeline.

## PMTiles packaging

Proposed archive convention:

- PMTiles version: 3;
- tile type: `Unknown` (0);
- tile compression: `None`;
- tile bytes: the GLB file bytes, unchanged;
- archive metadata: identifies `murorantiles` payload, format `glb`, convention version, XYZ scheme, source dataset/version, coordinate reference, vertical reference, and build parameters.

This is not a new PMTiles tile type and not a change to the PMTiles specification. It is a convention for interpreting unknown binary tile payloads. Confirm that the selected PMTiles reader, server, and HTTP Range path pass the bytes through unchanged.

Keep the MVT archive separate and use the standard MVT tile type.

## Browser path

- MapLibre GL JS provides the basemap, camera, and MVT baseline.
- The GLB path fetches PMTiles tiles by z/x/y using a PMTiles reader API.
- A glTF loader and Three.js (or another established renderer) load and render the GLB content.
- Integrate the 3D renderer through a MapLibre custom layer or a clearly separated overlay with a shared camera transform.
- Do not build a custom GLB decoder or mesh shader in the first implementation.

## ABCD benchmark protocol

Use the same city area, source buildings, tile addresses, camera viewpoints, browser, and device for all variants.

| Variant | Representation |
| --- | --- |
| A | MVT footprint + height extrusion |
| B | Plain GLB |
| C | Quantized GLB + meshopt |
| D | Quantized GLB + Draco |

Record:

- total PMTiles archive bytes;
- number of tiles and tile-size median / p95 / maximum;
- bytes fetched for fixed camera paths and views;
- parse/decode time;
- GPU upload time;
- time to first useful frame;
- frame rate / frame time during fixed interactions;
- visual defects, including tile-edge gaps and orientation/height errors.

Also retain the official Muroran 3D Tiles package as an external reference, but do not mix its different packaging, hierarchy, or content into the controlled ABCD comparison.

## Reuse from Dorayaki

Candidate concepts or modules to inspect and selectively reuse:

- PMTiles v3 writer and streaming file writer;
- XYZ address / tile geometry utilities;
- deterministic tile-local coordinate-frame approach;
- build manifests, resumable staged builds, and byte/size reporting;
- browser tile selection, streaming, and MapLibre custom-layer lifecycle patterns.

Do not reuse Dorayaki's MLT frame, Surfel Block, Gaussian fitting, voxel accumulation, or surfel GPU renderer. Those solve a different payload problem.

Avoid premature shared packages. Copying a small, well-understood module with attribution and license compliance is preferable to creating a shared abstraction before both projects demonstrate the same need.
