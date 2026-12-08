import * as maplibregl from 'maplibre-gl';
import type { CustomLayerInterface } from 'maplibre-gl';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { PMTiles } from 'pmtiles';
import { decodeMesh, type Address } from './decode';

type Options = {
  url: string;
  mlt: boolean;
  terrain: boolean;
  preserveMaterials?: boolean;
  palette: Record<string, string> & { default: string };
};

export function meshLayer(options: Options) {
  const archive = new PMTiles(options.url);
  const tiles = new Map<string, THREE.Group>();
  const scene = new THREE.Scene();
  const camera = new THREE.Camera();
  const anchorFrame = new THREE.Matrix4();
  const draco = new DRACOLoader().setDecoderPath('https://www.gstatic.com/draco/v1/decoders/');
  const gltf = new GLTFLoader().setDRACOLoader(draco);
  const parts = Object.keys(options.palette);
  const materials = parts.map(part => new THREE.MeshStandardMaterial({
    color: options.palette[part], flatShading: true, side: THREE.DoubleSide, roughness: 0.8
  }));
  const fallback = parts.indexOf('default');
  const roof = parts.indexOf('roof');
  const photo = new THREE.MeshStandardMaterial({
    color: '#ffffff', flatShading: true, side: THREE.DoubleSide, roughness: 0.8
  });
  const photoIndex = materials.push(photo) - 1;
  let atlas: Promise<void> | undefined;
  let disposed = false;
  async function loadAtlas() {
    const { texture } = await archive.getMetadata() as { texture?: string };
    if (typeof texture !== 'string' || !/^[\w-]+\.jpg$/.test(texture)) throw new Error('Missing atlas name in PMTiles metadata');
    const image = await new THREE.TextureLoader().loadAsync(new URL(texture, options.url).href);
    if (disposed) {
      image.dispose();
      return;
    }
    image.colorSpace = THREE.SRGBColorSpace;
    photo.map = image;
    photo.needsUpdate = true;
  }
  const partIndex = (part: string | number) => {
    if (part === 2) return photoIndex;
    if (part === 1 && roof >= 0) return roof;
    const index = parts.indexOf(String(part));
    return index < 0 ? fallback : index;
  };
  scene.add(new THREE.HemisphereLight(0xe4ebff, 0x505b6b, 2));
  const key = new THREE.DirectionalLight(0xffffff, 2);
  key.position.set(-2, 4, -1);
  scene.add(key);
  const metrics = { decodeMs: 0, parsedTiles: 0, activeTiles: 0, decodedTileBytes: 0, uploadedBytes: 0,
    mltFeatures: 0, mltTriangles: 0, terrainPlaced: 0, flatFallbacks: 0,
    uploadSubmitCalls: 0, uploadSubmitMs: 0, firstUploadFrameMs: 0, drawCpuMs: 0, drawCalls: 0, triangles: 0 };
  let renderer: THREE.WebGLRenderer;
  let map: maplibregl.Map;

  function disposeTile(group: THREE.Group) {
    scene.remove(group);
    group.traverse(node => {
      if (!(node instanceof THREE.Mesh)) return;
      node.geometry.dispose();
      if (options.preserveMaterials) {
        node.material.map?.dispose();
        node.material.dispose();
      }
    });
  }

  async function setTiles(addresses: Address[], signal: AbortSignal) {
    const wanted = new Set(addresses.map(address => address.join('/')));
    const staged = new Map<string, THREE.Group>();
    let next = 0;
    async function load() {
      while (!signal.aborted && next < addresses.length) {
        const xyz = addresses[next++];
        const id = xyz.join('/');
        if (tiles.has(id) || staged.has(id)) continue;
        const tile = await archive.getZxy(...xyz, signal);
        if (signal.aborted) return;
        if (!tile) throw new Error('Missing tile ' + id);
        metrics.decodedTileBytes += tile.data.byteLength;
        const started = performance.now();
        const groundAt = options.terrain && options.mlt ? (lngLat: [number, number]) =>
          map.queryTerrainElevation(lngLat, { exaggerated: false }) ?? null : undefined;
        const decoded = options.mlt ? decodeMesh(tile.data, xyz, partIndex, materials, groundAt) : await gltf.parseAsync(tile.data, options.url);
        const group = decoded.scene;
        if ('triangles' in decoded) {
          group.userData.mltFeatures = decoded.features;
          group.userData.mltTriangles = decoded.triangles;
        }
        metrics.decodeMs += performance.now() - started;
        metrics.parsedTiles++;
        if (options.mlt && group.children.some(node =>
          node instanceof THREE.Mesh && node.geometry.groups.some(group => group.materialIndex === photoIndex))) {
          try {
            await (atlas ??= loadAtlas().catch(error => { atlas = undefined; throw error; }));
          } catch (error) {
            disposeTile(group);
            throw error;
          }
        }
        group.traverse(node => {
          if (!(node instanceof THREE.Mesh)) return;
          if (!options.preserveMaterials) {
            if (!options.mlt) node.material.dispose();
            node.material = options.mlt ? materials : materials[fallback];
          } else {
            node.material.flatShading = true;
          }
          for (const attr of [node.geometry.index, ...Object.values(node.geometry.attributes)]) {
            const buffer = attr?.isInterleavedBufferAttribute ? attr.data : attr;
            if (buffer) buffer.onUpload(() => { metrics.uploadedBytes += buffer.array.byteLength; });
          }
        });
        if (signal.aborted) {
          disposeTile(group);
          return;
        }
        const [z, x, y] = xyz;
        const span = 2 ** -z;
        const lng = (x + 0.5) * span * 360 - 180;
        const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + 0.5) * span))) * 180 / Math.PI;
        group.userData.origin = maplibregl.MercatorCoordinate.fromLngLat([lng, lat], 0);
        group.matrixAutoUpdate = false;
        staged.set(id, group);
      }
    }
    const results = await Promise.allSettled(Array.from({ length: Math.min(6, addresses.length) }, load));
    const failed = results.find(result => result.status === 'rejected');
    if (signal.aborted || failed) {
      for (const group of staged.values()) disposeTile(group);
      if (failed && !signal.aborted) throw failed.reason;
      return;
    }

    // Keep the current coverage visible until the complete replacement is ready.
    for (const [id, group] of tiles) {
      if (wanted.has(id)) continue;
      metrics.mltFeatures -= group.userData.mltFeatures ?? 0;
      metrics.mltTriangles -= group.userData.mltTriangles ?? 0;
      metrics.terrainPlaced -= group.userData.groundedFeatures ?? 0;
      metrics.flatFallbacks -= group.userData.flatFeatures ?? 0;
      disposeTile(group);
      tiles.delete(id);
    }
    for (const [id, group] of staged) {
      if (!wanted.has(id)) {
        disposeTile(group);
        continue;
      }
      tiles.set(id, group);
      scene.add(group);
      metrics.mltFeatures += group.userData.mltFeatures ?? 0;
      metrics.mltTriangles += group.userData.mltTriangles ?? 0;
      metrics.terrainPlaced += group.userData.groundedFeatures ?? 0;
      metrics.flatFallbacks += group.userData.flatFeatures ?? 0;
    }
    metrics.activeTiles = tiles.size;
    map.triggerRepaint();
  }

  const layer: CustomLayerInterface = {
    id: 'experimental-buildings', type: 'custom', renderingMode: '3d',
    onAdd(instance, gl) {
      map = instance;
      renderer = new THREE.WebGLRenderer({ canvas: map.getCanvas(), context: gl });
      renderer.autoClear = false;
    },
    render(gl, args) {
      const started = performance.now();
      const uploaded = metrics.uploadedBytes;
      const anchor = maplibregl.MercatorCoordinate.fromLngLat(map.getCenter(), 0);
      const scale = anchor.meterInMercatorCoordinateUnits();
      anchorFrame.set(scale, 0, 0, anchor.x, 0, scale, 0, anchor.y, 0, 0, scale, 0, 0, 0, 0, 1);
      camera.projectionMatrix.fromArray(args.defaultProjectionData.mainMatrix).multiply(anchorFrame);
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      for (const group of tiles.values()) {
        const origin: maplibregl.MercatorCoordinate = group.userData.origin;
        const factor = origin.meterInMercatorCoordinateUnits() / scale;
        group.matrix.set(factor, 0, 0, (origin.x - anchor.x) / scale,
          0, 0, factor, (origin.y - anchor.y) / scale, 0, factor, 0, 0, 0, 0, 0, 1);
        group.matrixWorldNeedsUpdate = true;
      }
      renderer.resetState();
      const original = gl.bufferData;
      gl.bufferData = function (...args: Parameters<typeof gl.bufferData>) {
        const start = performance.now();
        Reflect.apply(original, this, args);
        metrics.uploadSubmitCalls++;
        metrics.uploadSubmitMs += performance.now() - start;
      } as typeof gl.bufferData;
      try {
        renderer.render(scene, camera);
      } finally {
        gl.bufferData = original;
      }
      metrics.drawCpuMs = performance.now() - started;
      metrics.drawCalls = renderer.info.render.calls;
      metrics.triangles = renderer.info.render.triangles;
      if (metrics.uploadedBytes > uploaded && !metrics.firstUploadFrameMs) metrics.firstUploadFrameMs = metrics.drawCpuMs;
    },
    onRemove() {
      disposed = true;
      photo.map?.dispose();
      for (const group of tiles.values()) disposeTile(group);
      tiles.clear();
      for (const material of materials) material.dispose();
      draco.dispose();
      renderer.dispose();
    }
  };
  return { layer, setTiles, metrics };
}
