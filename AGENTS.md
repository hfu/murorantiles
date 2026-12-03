# Working guidance for MuroranTiles

## Purpose

Build and test a simple way to distribute compact 3D building geometry in ordinary XYZ map tiles, using GLB payloads inside a PMTiles archive. The initial testbed is Muroran, Hokkaido.

This is an experiment, not a standard. Prefer a working, measurable implementation over speculative abstractions.

## Principles

1. **Make space.** Reduce the infrastructure and operational burden of publishing 3D geospatial data.
2. **Delete before inventing.** Reuse GLB/glTF, MVT, PMTiles, HTTP Range Requests, and existing geometry tooling. Do not create a new mesh codec or envelope without measured need.
3. **MVT is the baseline.** Establish a conventional 2D/2.5D implementation before optimizing the GLB path.
4. **Optimize for delivered bytes and usable rendering.** Report archive size, tile size distribution, transferred bytes, decode time, GPU upload time, and visual/frame performance.
5. **Keep experiments comparable.** Use the same geographic area, source buildings, tile addressing, camera views, and test machine when comparing variants. State when representations are not geometrically equivalent.
6. **Keep the pipeline reproducible.** Record source URLs, dataset version, checksums, tool versions, commands, and configuration.
7. **Keep responsibilities separate.** CityGML ingestion, geometry conversion, XYZ assignment, GLB optimization, PMTiles writing, tile loading, and rendering should be independently testable.
8. **Do not over-preserve semantics.** Keep only the metadata needed to identify, position, and render tiles unless a concrete use case justifies more.
9. **Do not over-generalize.** Start with Muroran and one useful LOD/zoom configuration. Generalize only after a second dataset or use case demonstrates the need.
10. **Record decisions, then compact.** Put durable choices and their reasons in `documents/decisions.md`; put measurements in `documents/experiments.md`. Git history preserves superseded approaches, so remove dead code and obsolete prose when they stop helping.

## Implementation guidance

- Prefer established tools and libraries over custom parsers and geometry algorithms.
- Treat CityGML coordinates and vertical reference carefully. Inspect metadata and per-file `srsName`; do not infer CRS or height datum from a filename.
- Use tile-local coordinates for GLB geometry to avoid large global vertex coordinates and floating-point precision loss.
- Keep the XYZ tile address outside the GLB payload; it is already known from the URL/PMTiles directory.
- Initially assign each complete building to one tile using a deterministic representative point. Do not clip meshes at tile boundaries in the first prototype. Measure boundary visibility and request neighbouring tiles where needed.
- Keep MVT and GLB in separate PMTiles archives initially. Each PMTiles archive has one tile type.
- For a GLB archive, the current proposal is PMTiles v3 tile type `Unknown` (0), no PMTiles tile compression, and direct GLB bytes as each tile payload. Put a clear format identifier and version in JSON metadata. Confirm reader behaviour with real PMTiles implementations before treating this as stable.
- Do not call this a PMTiles specification extension. It is a MuroranTiles payload convention over PMTiles.
- A GLB is not passed verbatim to a shader. A glTF loader parses it, decodes any required extensions, uploads GPU buffers, and the renderer draws those buffers.
- Benchmark meshopt and Draco rather than assuming one is better. Include decode time and GPU upload time, not only compressed byte size.
- Keep generated datasets, archives, and large binaries out of Git unless there is a specific reason to version a small fixture.

## Initial milestones

- **M0 — MVT baseline:** derive building footprints and a minimal height property from Muroran CityGML; package as PMTiles; render with MapLibre extrusion.
- **M1 — GLB tiles:** convert the same selected buildings to one GLB per XYZ tile, initially at one zoom and one LOD.
- **M2 — ABCD benchmark:** compare MVT, plain GLB, quantized+meshopt GLB, and quantized+Draco GLB.
- **M3 — PMTiles GLB archive:** store GLB bytes directly in PMTiles tiles and read them by z/x/y with HTTP Range Requests.
- **M4 — Browser renderer:** render GLB tiles in a MapLibre custom layer, using an established glTF renderer.

## Language

Use simple English in the site, project docs, code comments, and commit messages. Keep official names, identifiers, and source quotations as given.

## Working style

Use short prototype-measure-review loops. Avoid building a generic framework before the Muroran case works. When a result changes a decision, update the decision log and the relevant implementation/documentation in the same change.
