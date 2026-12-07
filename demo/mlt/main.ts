import * as maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import { meshLayer } from './plugin/layer';
import type { Address } from './plugin/decode';

const area = document.querySelector<HTMLSelectElement>('#area')!;
const format = document.querySelector<HTMLSelectElement>('#format')!;
const stats = document.querySelector<HTMLOutputElement>('#stats')!;
const measure = document.querySelector<HTMLButtonElement>('#measure')!;
declare const __ASSETS__: string;
const assets = __ASSETS__;
const query = new URLSearchParams(location.search);
area.value = query.get('area') === 'city' ? 'city' : 'matched';
format.value = query.get('format') === 'd' ? 'd' : 'mlt';
maplibregl.setWorkerUrl(workerUrl);
const map = new maplibregl.Map({
  container: 'map', style: 'https://stars.optgeo.org/style/bvmap-koicha-nightsky', hash: 'map',
  center: area.value === 'city' ? [141.00443, 42.34316] : [140.9715, 42.3125],
  zoom: area.value === 'city' ? 15.4 : 16.5, pitch: 58, bearing: -18,
  attributionControl: { compact: true, customAttribution: 'Building data: MLIT PLATEAU, Muroran FY2022' }
});
map.addControl(new maplibregl.NavigationControl(), 'top-right');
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
  const wanted = all.filter(([z, x, y]) => z === level && (area.value === 'matched' ||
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
  const stem = assets + area.value + '-' + format.value;
  const response = await fetch(stem + '.json');
  if (!response.ok) throw new Error('Build the local ' + area.value + ' archive first');
  const manifest = await response.json();
  if (token !== request) return;
  all = manifest.tiles;
  current = meshLayer({ url: new URL(stem + '.pmtiles', location.href).href, mlt,
    palette: mlt ? { default: '#285daa', wall: '#285daa', roof: '#95befa' } : { default: '#a6b5c9' } });
  map.addLayer(current.layer, map.getStyle().layers.find(layer => layer.type === 'symbol')?.id);
  await showTiles();
}

function report(metrics: ReturnType<typeof meshLayer>['metrics'], timing?: { frameP95Ms: number; drawCpuP95Ms: number; frames: number; canvas: number[] }) {
  stats.dataset.metrics = JSON.stringify({ ...metrics, ...timing });
  const bytes = (metrics.decodedTileBytes / 1024).toFixed(1);
  stats.textContent = metrics.activeTiles + ' tiles / ' + bytes + ' KiB decoded / ' + metrics.decodeMs.toFixed(1) + ' ms';
  if (timing) stats.textContent += '\nFrame P95 ' + timing.frameP95Ms.toFixed(1) +
    ' ms / Buildings CPU P95 ' + timing.drawCpuP95Ms.toFixed(1) + ' ms';
}

function refresh() { select().catch(error => { stats.textContent = String(error); }); }
map.on('load', () => {
  const attribution = map.getContainer().querySelector('.maplibregl-ctrl-attrib');
  if (attribution instanceof HTMLDetailsElement) attribution.open = false;
  map.on('moveend', showTiles);
  format.addEventListener('change', refresh);
  area.addEventListener('change', () => {
    map.jumpTo(area.value === 'city' ? { center: [141.00443, 42.34316], zoom: 15.4 } :
      { center: [140.9715, 42.3125], zoom: 16.5 });
    refresh();
  });
  refresh();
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
