# Architecture

MuroranTiles turns PLATEAU building geometry into compact, ordinary XYZ-addressed GLB tiles, packages them in PMTiles, and renders them with MapLibre GL JS. This is a working proposal, not a tile standard.

## Product path

Official CityGML building files
→ select buildings by LOD0 footprint
→ read LOD1 solids, or prefer a valid LOD2 solid when requested
→ project vertices to EPSG:3857 and tile-local metres
→ assign each complete building to one deterministic tile per zoom
→ write one plain GLB per occupied tile
→ quantize and Draco-compress the GLB
→ package the unchanged GLB bytes in PMTiles v3
→ fetch by XYZ and render in a MapLibre custom layer.

The reproducible entry point is scripts/build_citywide_d.py. The script fetches only the 100 building GML members when absent, shares extraction and projection across requested zooms, compresses D, packages/verifies the archive, and writes the viewer's tile index. Source data and intermediate meshes stay under ignored data/ and build/ paths.

## Current Muroran configuration

- Source: PLATEAU Muroran City, 2022 fiscal year, CityGML v4 / product specification 4.1.
- Horizontal/vertical source coordinates: EPSG:6697, axis order inspected in the actual GML. Source Z is carried through without datum correction.
- Buildings: 55,906 usable LOD1 solids. GML inner rings are retained and triangulated.
- Tile ownership: a building's representative footprint point selects its XYZ tile. The full building stays in one tile; no mesh clipping.
- Product data zooms: z13 (13 tiles), z14 (38), z15 (114), and z16 (369). z12 remains a comparison control and is excluded from the product archive. The viewer selects the corresponding data tier at map zooms 13–16 and reuses z16 through display zoom 22.
- Display: buildings fade from transparent at z13 to opaque at z13.8; below 13 the basemap supplies 2D context. The current display maxzoom is z22; data z16 is reused for display z17–22. This extends the camera's flight range, not the source geometry detail.
- Local coordinates use +X east, +Y up, +Z south, in metres relative to the Web Mercator tile centre. The renderer swaps the model axes once into MapLibre's east/south/up frame.
- GLB has merged geometry and no per-building IDs or semantic properties.

## Sapporo trial

Nine FY2020 building meshes cover the downtown sample. A further 24 meshes extend the measured corridor south to Makomanai. The converter checks LOD2 rings and faces, resolves local polygon references, and falls back to the complete LOD1 solid when LOD2 fails. The same LOD0 representative point governs tile ownership regardless of the rendered LOD. E023 and E026 record coverage and compare to LOD0 extrusion for the same building IDs.

The build reads footprints and solids in separate XML passes and holds projected geometry for the selection in memory. Limit the area for new tests until measured memory warrants batching. The external work directory holds GML and intermediate files, and the Pages sample needs only the verified PMTiles and its tile index.

## Container and payload

The archive is standard PMTiles v3, tile type Unknown (0), tile compression None. Each tile is the GLB binary unchanged. JSON metadata labels the application payload as MuroranTiles GLB. This convention uses the existing PMTiles container; it does not extend its specification.

GLB is standard glTF 2.0 with KHR_draco_mesh_compression. Three.js GLTFLoader and DRACOLoader currently decode it inside a small MapLibre custom layer. A smaller renderer can replace this boundary after a measured benefit. Cesium loading remains possible in principle but has not been tested.

## Browser and hosting

The entry page is `docs/index.html`. Both cities share `docs/citywide.html`; the Sapporo entry selects the single-tier downtown-to-Makomanai dataset. It loads the viewport plus one owner tile on each edge and limits concurrent tile jobs to six. It retains offscreen meshes up to 2 MiB of geometry arrays and 16 tiles, and disposes of the oldest entries when either limit is reached. The map reads the D PMTiles archive directly through the PMTiles JS reader. The Stars bvmap-koicha-nightsky style and Mapterhorn Japan Bridge elevation tiles provide context. The water fill stays visible across overzoom. The sky and water palette follow [Dorayaki](https://github.com/dwg7/dorayaki/blob/d63dfcf9e0c6e24e55c7534c56492ef788944938/demo/src/main.ts#L382-L412). The shared viewer contains a low, west-to-east Odori Park tour for the Sapporo sample.

The four-tier Muroran archive is 8.34 MiB. The Sapporo downtown archive is 1.09 MiB; the unhosted 33-mesh corridor is 2.50 MiB. Measure viewport-based delivery for larger city builds before choosing whether to move them to Source Cooperative or serve them through Stars Martin.

## Experiment history

MVT extrusion A and the B/C/D compression variants remain documented as comparison evidence in documents/experiments.md. The product build produces D only. E011 compares A and D for whole-city z16; E012 records the original z12 control; E013 records the repaired geometry, z13–16 tier measurements and precision analysis. Durable choices are in documents/decisions.md.

E028 compares a matched Odori sample with PLATEAU 3D Tiles in [Source Cooperative's xing catalog](https://source.coop/smartmaps/xing). The catalog contains Sapporo ward/LOD sets and B3DM 1.0 objects. We matched all 1,056 building IDs and LOD1 geometry from the official V3 CityGML source. D's PMTiles archive is 95,271 B; xing's tileset manifest plus three corresponding B3DM leaves total 7,918,909 B. D omits the per-building batch attributes. This is a single controlled sample, not a universal format ranking. Cold-view request bytes and decode behavior remain to be measured.
