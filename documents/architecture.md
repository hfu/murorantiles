# Architecture

MuroranTiles turns PLATEAU building geometry into compact, ordinary XYZ-addressed GLB tiles, packages them in PMTiles, and renders them with MapLibre GL JS. This is a working proposal, not a tile standard.

## Product path

Official CityGML building files
→ read LOD0 footprints and LOD1 solids
→ select all buildings in the fixed city bounds
→ project vertices to EPSG:3857 and tile-local metres
→ assign each complete building to one deterministic tile per zoom
→ write one plain GLB per occupied tile
→ quantize and Draco-compress the GLB
→ package the unchanged GLB bytes in PMTiles v3
→ fetch by XYZ and render in a MapLibre custom layer.

The reproducible entry point is scripts/build_citywide_d.py. The script fetches only the 100 building GML members when absent, builds all requested zooms in one source pass, compresses D, packages/verifies the archive, and writes the viewer's tile index. Source data and intermediate meshes stay under ignored data/ and build/ paths.

## Current Muroran configuration

- Source: PLATEAU Muroran City, 2022 fiscal year, CityGML v4 / product specification 4.1.
- Horizontal/vertical source coordinates: EPSG:6697, axis order inspected in the actual GML. Source Z is carried through without datum correction.
- Buildings: 55,906 usable LOD1 solids. GML inner rings are retained and triangulated.
- Tile ownership: a building's representative footprint point selects its XYZ tile. The full building stays in one tile; no mesh clipping.
- Product data zooms: z13 (13 tiles), z14 (38), z15 (114), and z16 (369). z12 remains a comparison control and is excluded from the product archive. The viewer selects the corresponding data tier at map zooms 13–16 and reuses z16 through display zoom 22.
- Display: buildings fade from transparent at z13 to opaque at z13.8; below 13 the basemap supplies 2D context. The current display maxzoom is z22; data z16 is reused for display z17–22. This extends the camera's flight range, not the source geometry detail.
- Local coordinates use +X east, +Y up, +Z south, in metres relative to the Web Mercator tile centre. The renderer swaps the model axes once into MapLibre's east/south/up frame.
- GLB has merged geometry and no per-building IDs or semantic properties.

## Container and payload

The archive is standard PMTiles v3, tile type Unknown (0), tile compression None. Each tile is the GLB binary unchanged. JSON metadata labels the application payload as MuroranTiles GLB. This convention uses the existing PMTiles container; it does not extend its specification.

GLB is standard glTF 2.0 with KHR_draco_mesh_compression. Three.js GLTFLoader and DRACOLoader currently decode it inside a small MapLibre custom layer. A smaller renderer can replace this boundary after a measured benefit. Cesium loading remains possible in principle but has not been tested.

## Browser and hosting

The product page is docs/index.html and the D-only map is docs/citywide.html. The map reads the D PMTiles archive directly through the PMTiles JS reader. The Stars bvmap-koicha-nightsky style and Mapterhorn Japan Bridge elevation tiles provide context.

The current four-tier archive is 8.34 MiB. GitHub Pages fits the Muroran prototype. The source repository blocks individual files over 100 MiB and Pages sites are limited to 1 GB with a soft 100 GB/month bandwidth limit. Measure Sapporo before choosing whether to move its archive to Source Cooperative or serve it through Stars Martin.

## Experiment history

MVT extrusion A and the B/C/D compression variants remain documented as comparison evidence in documents/experiments.md. The product build produces D only. E011 compares A and D for whole-city z16; E012 records the original z12 control; E013 records the repaired geometry, z13–16 tier measurements and precision analysis. Durable choices are in documents/decisions.md.
