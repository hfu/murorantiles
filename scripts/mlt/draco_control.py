"""Build glTF from the same grid, triangles and atlas as the MLT sample."""
import argparse
import json
import math
import struct
from pathlib import Path


def write_gltf(meshes, output, photo):
    binary = bytearray()
    views, accessors, primitives = [], [], []
    lat = math.atan(math.sinh(math.pi * (1 - 2 * 24065.5 / 65536)))
    step = 2 * math.pi * 6378137 * math.cos(lat) / 65536 / 32768

    def accessor(rows, code, bounds=False):
        width = len(rows[0])
        begin = len(binary)
        binary.extend(struct.pack(f"<{len(rows) * width}{code}", *(v for row in rows for v in row)))
        views.append({"buffer": 0, "byteOffset": begin, "byteLength": len(binary) - begin})
        entry = {"bufferView": len(views) - 1, "componentType": 5126 if code == "f" else 5125,
                 "count": len(rows), "type": "SCALAR" if width == 1 else f"VEC{width}"}
        if bounds:
            entry["min"] = list(map(min, zip(*rows)))
            entry["max"] = list(map(max, zip(*rows)))
        accessors.append(entry)
        return len(accessors) - 1

    for role in (0, 1, 2):
        remap, positions, uvs, indices = {}, [], [], []
        for mi, mesh in enumerate(meshes):
            for triangle, part in zip(mesh["triangles"], mesh["part"]):
                if part != role:
                    continue
                for i in triangle:
                    key = (mi, i)
                    if key not in remap:
                        remap[key] = len(positions)
                        x, y, z = mesh["vertices"][i]
                        positions.append(((x - 16384) * step, z * 0.01, (y - 16384) * step))
                        if role == 2 and photo:
                            u, v = mesh["uv"][i]
                            uvs.append((u / 4095, 1 - v / 4095))
                    indices.append((remap[key],))
        if indices:
            attributes = {"POSITION": accessor(positions, "f", bounds=True)}
            if uvs:
                attributes["TEXCOORD_0"] = accessor(uvs, "f")
            primitives.append({"attributes": attributes, "indices": accessor(indices, "I"), "material": role})

    colors = [[0.023, 0.11, 0.4, 1], [0.3, 0.51, 0.96, 1], [1, 1, 1, 1]]
    materials = [{"doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": color,
                  "metallicFactor": 0, "roughnessFactor": 0.8}} for color in colors]
    model = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
             "nodes": [{"mesh": 0}], "meshes": [{"primitives": primitives}], "materials": materials,
             "accessors": accessors, "bufferViews": views,
             "buffers": [{"uri": output.with_suffix(".bin").name, "byteLength": len(binary)}]}
    if photo:
        model["materials"][2]["pbrMetallicRoughness"]["baseColorTexture"] = {"index": 0}
        model["images"] = [{"uri": photo.name}]
        model["textures"] = [{"source": 0}]
    output.write_text(json.dumps(model, separators=(",", ":")))
    output.with_suffix(".bin").write_bytes(binary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--atlas", type=Path, help="Atlas in the output directory")
    args = parser.parse_args()
    write_gltf(json.loads(args.geometry.read_text()), args.output, args.atlas)
