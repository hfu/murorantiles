import * as maplibregl from 'maplibre-gl';
import { meshLayer } from './plugin/layer';
import type { Address } from './plugin/decode';

const area = document.querySelector<HTMLSelectElement>('#area')!;
const format = document.querySelector<HTMLSelectElement>('#format')!;
const stats = document.querySelector<HTMLOutputElement>('#stats')!;
const measure = document.querySelector<HTMLButtonElement>('#measure')!;
const terrainToggle = document.querySelector<HTMLInputElement>('#terrain')!;
declare const __ASSETS__: string;
declare const __WORKER__: string;
declare const __PAGES__: boolean;
const assets = __ASSETS__;
const query = new URLSearchParams(location.search);
const views = {
  matched: { center: [140.9715, 42.3125], zoom: 16.5 },
  city: { center: [141.00443, 42.34316], zoom: 15.4 },
  sapporo: { center: [141.35652, 43.06137], zoom: 17.15, pitch: 56, bearing: -25 }
} satisfies Record<string, { center: [number, number]; zoom: number; pitch?: number; bearing?: number }>;
const pages = __PAGES__;
const published = { city: 'muroran-mlt-v2', sapporo: 'sapporo-tower-mlt-v2' } as const;
const coop = 'https://data.source.coop/smartmaps/foil4gr1/murorantiles/';
const selectedArea = query.get('area');
if (pages) {
  area.querySelector('[value="matched"]')?.remove();
  format.closest('label')?.remove();
}
area.value = selectedArea && Object.hasOwn(pages ? published : views, selectedArea) ? selectedArea : pages ? 'sapporo' : 'matched';
const view = () => ({ pitch: 58, bearing: -18, ...views[area.value as keyof typeof views] });
format.value = !pages && query.get('format') === 'd' ? 'd' : 'mlt';
if (__WORKER__) maplibregl.setWorkerUrl(__WORKER__);
const map = new maplibregl.Map({
  container: 'map', style: 'https://stars.optgeo.org/style/bvmap-koicha-nightsky', hash: 'map',
  ...view(),
  attributionControl: { compact: true, customAttribution: 'Building data: MLIT PLATEAU · Muroran FY2022 / Sapporo FY2020 · Elevation: Mapterhorn Japan Bridge / GSI Japan' }
});
map.addControl(new maplibregl.NavigationControl(), 'top-right');
const terrainSource = 'mapterhorn-dem';
const terrain = { source: terrainSource, exaggeration: 1 };
let current: ReturnType<typeof meshLayer> | undefined;
let all: Address[] = [];
let pending: AbortController;
let request = 0;

async function showTiles() {
  if (!current || !all.length) return;
  pending?.abort();
  const cancel = pending = new AbortController();
  const chosen = current;
  const zooms = [...new Set(all.map(([z]) => z))].sort((a, b) => a - b);
  const level = zooms.filter(z => z <= map.getZoom()).at(-1) ?? zooms[0];
  const bounds = map.getBounds();
  const nw = maplibregl.MercatorCoordinate.fromLngLat(bounds.getNorthWest());
  const se = maplibregl.MercatorCoordinate.fromLngLat(bounds.getSouthEast());
  const span = 2 ** level;
  const wanted = all.filter(([z, x, y]) => z === level && (area.value !== 'city' ||
    (x >= Math.floor(nw.x * span) - 1 && x <= Math.floor(se.x * span) + 1 &&
     y >= Math.floor(nw.y * span) - 1 && y <= Math.floor(se.y * span) + 1)));
  measure.disabled = true;
  stats.textContent = 'Loading ' + wanted.length + ' tiles…';
  try {
    await chosen.setTiles(wanted, cancel.signal);
    if (cancel.signal.aborted) return;
    measure.disabled = !wanted.length;
    report(chosen.metrics);
  } catch (error) {
    if (!cancel.signal.aborted) stats.textContent = String(error);
  }
}

async function select() {
  const token = ++request;
  pending?.abort();
  if (current) map.removeLayer(current.layer.id);
  current = undefined;
  measure.disabled = true;
  const mlt = format.value === 'mlt';
  const key = area.value as keyof typeof published;
  const release = mlt && (pages || query.get('source') === 'coop') && published[key];
  const texturedD = !mlt && key === 'sapporo' && query.get('texture') === '1';
  const localRelease = mlt && key === 'sapporo' && query.get('texture') === '1';
  const stem = assets + (texturedD ? 'tower-release/sapporo-textured-d' :
    localRelease ? 'tower-release/sapporo-tower-mlt-v2' : release || area.value + '-' + format.value);
  const response = await fetch(stem + (texturedD ? '-index' : '') + '.json');
  if (!response.ok) throw new Error('Tile index unavailable for ' + area.value);
  const manifest = await response.json();
  if (token !== request) return;
  all = manifest.tiles;
  const url = release
    ? coop + release + '.pmtiles' + (manifest.version ? '?v=' + manifest.version : '')
    : new URL(stem + '.pmtiles', location.href).href;
  current = meshLayer({ url, mlt, preserveMaterials: texturedD,
    terrain: terrainToggle.checked,
    palette: mlt ? { default: '#285daa', wall: '#285daa', roof: '#95befa' } : { default: '#a6b5c9' } });
  map.addLayer(current.layer, map.getStyle().layers.find(layer => layer.type === 'symbol')?.id);
  await showTiles();
}

function report(metrics: ReturnType<typeof meshLayer>['metrics'], timing?: { frameP95Ms: number; drawCpuP95Ms: number; frames: number; canvas: number[] }) {
  stats.dataset.metrics = JSON.stringify({ ...metrics, ...timing });
  const bytes = (metrics.decodedTileBytes / 1024).toFixed(1);
  const count = metrics.activeTiles;
  stats.textContent = count + (count === 1 ? ' tile / ' : ' tiles / ') + bytes + ' KiB decoded / ' + metrics.decodeMs.toFixed(1) + ' ms';
  if (format.value === 'mlt') stats.textContent += '\nTerrain placement ' + metrics.terrainPlaced + ' / ' + metrics.mltFeatures +
    ' buildings / flat fallback ' + metrics.flatFallbacks;
  if (timing) stats.textContent += '\nFrame P95 ' + timing.frameP95Ms.toFixed(1) +
    ' ms / Buildings CPU P95 ' + timing.drawCpuP95Ms.toFixed(1) + ' ms';
}

function refresh() { select().catch(error => { stats.textContent = String(error); }); }
map.on('load', () => {
  map.addSource(terrainSource, {
    type: 'raster-dem', url: 'https://stars.optgeo.org/mapterhorn-japan-bridge',
    tileSize: 512, encoding: 'terrarium',
    attribution: '国土地理院 (GSI Japan). Processed with Mapterhorn (japan-bridge, interim).'
  });
  map.setTerrain(terrain);
  const attribution = map.getContainer().querySelector('.maplibregl-ctrl-attrib');
  if (attribution instanceof HTMLDetailsElement) attribution.open = false;
  map.on('moveend', showTiles);
  format.addEventListener('change', refresh);
  terrainToggle.addEventListener('change', () => {
    map.setTerrain(terrainToggle.checked ? terrain : null);
    map.once('idle', refresh);
  });
  area.addEventListener('change', () => {
    map.jumpTo(view());
    refresh();
  });
  map.once('idle', refresh);
});

measure.addEventListener('click', () => {
  if (!current) return;
  measure.disabled = area.disabled = format.disabled = true;
  const chosen = current;
  const frames: number[] = [];
  const cpu: number[] = [];
  const start = performance.now();
  let previous: number | undefined;
  function rendered() {
    const now = performance.now();
    if (previous !== undefined) frames.push(now - previous);
    previous = now;
    cpu.push(chosen.metrics.drawCpuMs);
    if (now - start < 5000) {
      map.triggerRepaint();
      return;
    }
    map.off('render', rendered);
    const p95 = (values: number[]) => values.sort((a, b) => a - b)[Math.ceil(values.length * 0.95) - 1];
    report(chosen.metrics, { frames: frames.length,
      frameP95Ms: p95(frames), drawCpuP95Ms: p95(cpu), canvas: [map.getCanvas().width, map.getCanvas().height] });
    measure.disabled = area.disabled = format.disabled = false;
  }
  map.on('render', rendered);
  map.triggerRepaint();
});
