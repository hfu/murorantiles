import { decodeTileColumns, mValueSlice } from '@maplibre/mlt-wasm';
import * as THREE from 'three';

export type Address = [number, number, number];
type Part = string | number;

export function decodeMesh(data: ArrayBuffer, [z, x, y]: Address, partIndex: (part: Part) => number,
  materials: THREE.Material[], groundAt?: (lngLat: [number, number]) => number | null) {
  const scene = new THREE.Group();
  let features = 0;
  let triangles = 0;
  const span = 2 ** -z;
  const latitude = Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + 0.5) * span)));
  const tileMetres = 2 * Math.PI * 6378137 * span * Math.cos(latitude);
  try {
    for (const layer of decodeTileColumns(new Uint8Array(data)).layers) {
      const geometry = layer.geometry;
      if (geometry.layout !== 'meshes') continue;
      if (layer.version !== 2 || geometry.dimension !== 3 || geometry.heightMode !== 'relativeToGround' || !geometry.indexBuffer) {
        throw new Error('Expected a v2 ground-relative mesh');
      }

      const metres = tileMetres / layer.extent;
      const zStep = 10 ** geometry.zStep;
      const vertices = new Float32Array(geometry.vertices.length);
      for (let i = 0; i < vertices.length; i += 3) {
        vertices[i] = (geometry.vertices[i] - layer.extent / 2) * metres;
        vertices[i + 1] = geometry.vertices[i + 2] * zStep;
        vertices[i + 2] = (geometry.vertices[i + 1] - layer.extent / 2) * metres;
      }

      let groundedFeatures = 0;
      let flatFeatures = groundAt ? 0 : layer.featureCount;
      if (groundAt) {
        if (!geometry.geometryOffsets || geometry.geometryOffsets.length !== layer.featureCount + 1) {
          throw new Error('Missing per-feature mesh boundaries for terrain placement');
        }
        const worldTiles = 2 ** z;
        for (let f = 0; f < layer.featureCount; f++) {
          const start = geometry.geometryOffsets[f];
          const end = geometry.geometryOffsets[f + 1];
          if (start === end) continue;
          let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
          for (let i = start; i < end; i++) {
            const px = geometry.vertices[i * 3];
            const py = geometry.vertices[i * 3 + 1];
            minX = Math.min(minX, px); maxX = Math.max(maxX, px);
            minY = Math.min(minY, py); maxY = Math.max(maxY, py);
          }
          const centreX = x + (minX + maxX) / (2 * layer.extent);
          const centreY = y + (minY + maxY) / (2 * layer.extent);
          const lng = centreX / worldTiles * 360 - 180;
          const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * centreY / worldTiles))) * 180 / Math.PI;
          const elevation = groundAt([lng, lat]);
          if (elevation === null || !Number.isFinite(elevation)) {
            flatFeatures++;
            continue;
          }
          for (let i = start; i < end; i++) vertices[i * 3 + 1] += elevation;
          groundedFeatures++;
        }
      }

      const part = layer.triangleValues.find(column => column.name === 'part');
      const u = layer.vertexValues.find(column => column.name === 'u');
      const v = layer.vertexValues.find(column => column.name === 'v');
      const uvs = u && v && geometry.geometryOffsets ? new Float32Array(vertices.length / 3 * 2) : undefined;
      const bins = new Map<number, number[]>();
      let triangle = 0;
      for (let f = 0; f < layer.featureCount; f++) {
        const end = geometry.triangleOffsets![f + 1];
        const values = part && mValueSlice(part, f);
        const us = u && mValueSlice(u, f);
        const vs = v && mValueSlice(v, f);
        if (uvs && us && vs) {
          const start = geometry.geometryOffsets![f];
          const count = geometry.geometryOffsets![f + 1] - start;
          if (us.length !== count || vs.length !== count) throw new Error('Atlas UV count differs from the mesh');
          for (let i = 0; i < count; i++) {
            uvs[(start + i) * 2] = Number(us[i]) / 4095;
            uvs[(start + i) * 2 + 1] = Number(vs[i]) / 4095;
          }
        }
        for (let j = 0; triangle < end; j++, triangle++) {
          const value = values?.[j];
          const material = partIndex(typeof value === 'string' || typeof value === 'number' ? value : '');
          let indices = bins.get(material);
          if (!indices) bins.set(material, indices = []);
          const a = triangle * 3;
          indices.push(geometry.indexBuffer[a], geometry.indexBuffer[a + 1], geometry.indexBuffer[a + 2]);
        }
      }
      if (triangle * 3 !== geometry.indexBuffer.length) throw new Error('Unexpected mesh triangle offsets');

      const mesh = new THREE.BufferGeometry();
      const indices = new Uint32Array(geometry.indexBuffer.length);
      let offset = 0;
      for (const [material, bin] of bins) {
        indices.set(bin, offset);
        mesh.addGroup(offset, bin.length, material);
        offset += bin.length;
      }
      mesh.setAttribute('position', new THREE.BufferAttribute(vertices, 3));
      if (uvs) mesh.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
      mesh.setIndex(new THREE.BufferAttribute(indices, 1));
      scene.add(new THREE.Mesh(mesh, materials));
      features += layer.featureCount;
      triangles += triangle;
      scene.userData.groundedFeatures = (scene.userData.groundedFeatures ?? 0) + groundedFeatures;
      scene.userData.flatFeatures = (scene.userData.flatFeatures ?? 0) + flatFeatures;
    }
    if (!scene.children.length) throw new Error('No v2 mesh layer');
    scene.userData.mltFeatures = features;
    scene.userData.mltTriangles = triangles;
    return { scene, features, triangles };
  } catch (error) {
    scene.traverse(node => { if (node instanceof THREE.Mesh) node.geometry.dispose(); });
    throw error;
  }
}
