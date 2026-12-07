// Run with Node 22.19+ and --experimental-wasm-modules.
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { registerHooks } from 'node:module';
import { join } from 'node:path';
import { PMTiles, TileType } from 'pmtiles';

// The published WASM wrapper uses extensionless ESM imports for bundlers.
registerHooks({
  resolve(specifier, context, next) {
    if (context.parentURL?.includes('/@maplibre/mlt-wasm/dist/') &&
        /^\.\/[\w-]+$/.test(specifier)) return next(specifier + '.js', context);
    return next(specifier, context);
  }
});
const { decodeTileColumns, columnValue, mValueSlice, toElevation } = await import('@maplibre/mlt-wasm');
const { decodeTile: decodeJs } = await import('@maplibre/mlt');
const [dir, url, idFile] = process.argv.slice(2);
if (!dir || !url) throw new Error('Pass the raw tile directory, an HTTP PMTiles URL, and optionally the matched ID map');
const requests = new Set();
const fetchRange = globalThis.fetch;
globalThis.fetch = async (resource, init) => {
  const response = await fetchRange(resource, init);
  if (new Headers(init?.headers).has('range')) requests.add(response.status);
  return response;
};
const archive = new PMTiles(url);
const header = await archive.getHeader();
assert.equal(header.tileType, TileType.Mlt);
const metadata = await archive.getMetadata();
assert.equal(metadata.format, 'mlt');

const summary = { header: { tileType: header.tileType, tileCompression: header.tileCompression }, tiles: 0,
  levels: {}, matched: null, js: null, meshRanges: {} };
const identities = new Set();
for (const file of (await readdir(dir, { recursive: true })).filter(file => file.endsWith('.mlt'))) {
  const xyz = file.slice(0, -4).split('/').map(Number);
  const ref = await readFile(join(dir, file));
  const tile = await archive.getZxy(...xyz);
  assert.deepEqual(Buffer.from(tile.data), ref, file);
  summary.tiles++;
  const [z, x, y] = xyz;
  const level = summary.levels[z] ??= { features: 0, triangles: 0, part: {}, addresses: 0, withoutId: 0 };
  level.addresses++;
  const layers = decodeTileColumns(ref).layers;
  if (summary.js === null) {
    try {
      const control = decodeJs(ref);
      summary.js = { layers: Object.keys(control.layers ?? {}) };
    } catch (error) {
      summary.js = { error: error.message };
    }
  }
  for (const l of layers) {
    const g = l.geometry;
    assert.equal(l.version, 2);
    assert.equal(g.layout, 'meshes');
    assert.equal(g.heightMode, 'relativeToGround');
    assert.equal(g.dimension, 3);
    assert.equal(g.indexBuffer.length % 3, 0);
    level.features += l.featureCount;
    level.triangles += g.indexBuffer.length / 3;
    const parts = l.triangleValues.find(c => c.name === 'part');
    const ids = l.properties.find(c => c.name === 'gml_id');
    for (let i = 0; i < l.featureCount; i++) {
      for (const part of parts ? (mValueSlice(parts, i) ?? []) : []) {
        level.part[part] = (level.part[part] ?? 0) + 1;
      }
      const id = ids && columnValue(ids, i);
      if (id === undefined) level.withoutId++;
      if (idFile && z === header.maxZoom && typeof id === 'string') {
        assert(!identities.has(id), id);
        identities.add(id);
        let min = Infinity, max = -Infinity;
        for (let j = g.geometryOffsets[i]; j < g.geometryOffsets[i + 1]; j++) {
          const height = toElevation(g.vertices[j * 3 + 2], g.zStep);
          min = Math.min(min, height);
          max = Math.max(max, height);
        }
        summary.meshRanges[id] = { min, max, xyz: [z, x, y] };
      }
    }
  }
}
assert.deepEqual([...requests], [206]);
if (idFile) {
  const expected = Object.values(JSON.parse(await readFile(idFile)));
  assert.deepEqual([...identities].sort(), expected.sort());
  summary.matched = identities.size;
}
console.log(JSON.stringify(summary, null, 2));
