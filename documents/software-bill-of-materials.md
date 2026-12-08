# MuroranTiles software bill of materials

This compact inventory covers the tools and browser libraries used for the Muroran D build and viewer, using the E013 and E023 environments. It is a project-level inventory, not a generated SPDX/CycloneDX file or a complete transitive dependency audit. Build tools were used locally; MuroranTiles does not redistribute those executables.

## Direct components

| Component | Version used | Role | License |
| --- | --- | --- | --- |
| Python | 3.9.6 | Build scripts and local static server | PSF-2.0 |
| Shapely | 2.0.7 | CityGML geometry operations | BSD-3-Clause |
| GEOS | 3.14.1 | Geometry engine; constrained Delaunay triangulation via system C API | LGPL-2.1 |
| GDAL | 3.13.1 | Coordinate transformation through `gdaltransform` | MIT-style; this system build may include separately licensed dependencies |
| gltfpack / meshoptimizer | v0.19 source tag (reports 0.18 in E023) | OBJ-to-GLB conversion and mesh processing | MIT |
| gltf-pipeline | 4.3.0 / 4.3.1 | Draco compression of GLB | Apache-2.0 |
| PMTiles CLI (`go-pmtiles`) | 1.28.0 | Archive creation, verification and tile extraction | BSD-3-Clause |
| MapLibre GL JS | 6.20.0 | Map, basemap and WebGL2 custom-layer host | BSD-3-Clause |
| Three.js | 0.186.1 | GLB loading and rendering in MapLibre's WebGL2 context | MIT |
| PMTiles JS | 3.2.0 | HTTP Range reads from the building archive | BSD-3-Clause |
| Michiyuki | 0.1.0 | Camera playback in the Sapporo viewer and offline shot compilation | CC0-1.0 |
| Draco Web decoder | `https://www.gstatic.com/draco/v1/decoders/` | Decode the GLB Draco extension in the browser | Version is not pinned by this URL; see reduction notes |

The repository's `LICENSE` is CC0 1.0 for project materials. It does not relicense PLATEAU data or third-party software. PLATEAU source data has separate use terms and attribution requirements.

## Reduction and follow-up

- **Keep the format path.** MapLibre, PMTiles JS, GLTFLoader, Draco decoding, and a renderer each serve a distinct current role. Replacing the PMTiles reader with custom Range/PMTiles code would add format maintenance without a demonstrated benefit.
- **Measure before replacing Three.js.** Three.js is the largest obvious browser-side simplification candidate, but a native WebGL path would need to parse GLB, decode Draco, upload buffers, handle depth/state, and preserve the current view. Compare transferred bytes and frame/decode behavior before taking that on.
- **Inspect the build tool install footprint.** `gltf-pipeline` depends on Cesium and other Node packages. The E023 temporary install used about 142 MiB in node_modules, excluding the package cache. Test a narrower Draco encoder against E023 output before replacing it.
- **Pin the Draco decoder.** The browser URL does not identify an explicit Draco release. Pinning and self-hosting the matching decoder would improve reproducibility, subject to measuring its transfer and hosting cost.
- **Do not count experiment-only tools as product runtime dependencies.** Tippecanoe and the MVT A scripts support historical comparison, not the D browser path. Mago3DTiler is a reference, not a runtime dependency.

## Upstream license references

- [Shapely](https://github.com/shapely/shapely/blob/main/LICENSE.txt)
- [GEOS](https://github.com/libgeos/geos/blob/main/COPYING)
- [GDAL](https://github.com/OSGeo/gdal/blob/master/LICENSE.TXT)
- [meshoptimizer](https://github.com/zeux/meshoptimizer/blob/master/LICENSE.md)
- [gltf-pipeline](https://github.com/CesiumGS/gltf-pipeline/blob/main/LICENSE.md)
- [PMTiles reference implementations](https://github.com/protomaps/PMTiles)
- [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt)
- [Three.js](https://github.com/mrdoob/three.js/blob/dev/LICENSE)
- [Michiyuki](https://github.com/dwg7/michiyuki/blob/v0.1.0/LICENSE)
