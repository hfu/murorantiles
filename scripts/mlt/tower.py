"""Extract PLATEAU tower UVs and build a steel atlas for the Sapporo sample."""
import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_m1 as m1

TOWER = "bldg_b0ed7abd-582a-429e-9ce4-ef7494211e23"
IMAGE = "sapo0003.jpg"
APP = "{http://www.opengis.net/citygml/appearance/2.0}"
TILE = (16, 58501, 24065)
UV_SCALE = 4095


def read_tower(source):
    polygons = rings = None
    appearance = {}
    for _, elem in ET.iterparse(source, events=("end",)):
        if elem.tag == f"{{{m1.B}}}Building":
            if elem.get(f"{{{m1.G}}}id") == TOWER:
                solid = elem.find(f"{{{m1.B}}}lod2Solid")
                polygons = list(m1.solid_polygons(elem, solid, 2))
                rings = m1.read_solid(elem, 2)
            elem.clear()
        elif elem.tag == APP + "ParameterizedTexture":
            if Path(elem.findtext(APP + "imageURI")).name == IMAGE:
                for target in elem.findall(APP + "target"):
                    appearance[target.attrib["uri"][1:]] = {
                        node.attrib["ring"][1:]: list(map(float, node.text.split()))
                        for node in target.iter(APP + "textureCoordinates")
                    }
            elem.clear()
    if not polygons or not appearance:
        raise ValueError("Missing tower LOD2 or PLATEAU appearance")
    return polygons, rings, appearance


def build(source, photo, output):
    polygons, rings, appearance = read_tower(source)
    lon, lat = m1.tile_center(TILE)
    points = sorted({point for face in rings for point in m1.face_points(face)})
    projected = m1.project_points(points + [(lon, lat, 0)])
    x0, y0, _ = projected[-1]
    ground = min(p[2] for p in projected[:-1])
    extent = 32768
    span = 2 * math.pi * 6378137 / 2 ** TILE[0]
    local = dict(zip(points, projected[:-1]))
    vertices, uv, parts, triangles = [], [], [], []
    indices = {}
    for polygon, face in zip(polygons, rings):
        mapping = appearance.get(polygon.attrib[f"{{{m1.G}}}id"])
        coordinates = {}
        if mapping:
            boundaries = list(polygon.iter(f"{{{m1.G}}}LinearRing"))
            if len(face) != len(boundaries):
                raise ValueError("Appearance ring count differs from geometry")
            for ring, boundary in zip(face, boundaries):
                values = mapping[boundary.attrib[f"{{{m1.G}}}id"]]
                if len(values) != 2 * len(ring):
                    raise ValueError("Appearance vertex count differs from geometry")
                for point, u, v in zip(ring, values[::2], values[1::2]):
                    if not (-1e-5 <= u <= 1.00001 and -1e-5 <= v <= 1.00001):
                        raise ValueError(f"Unexpected atlas coordinate {u}, {v}")
                    packed = (round(min(1, max(0, u)) * UV_SCALE), round(min(1, max(0, v)) * UV_SCALE))
                    if point in coordinates and coordinates[point] != packed:
                        raise ValueError("Ambiguous UV within one polygon")
                    coordinates[point] = packed
        texture = {local[p]: pair for p, pair in coordinates.items()}
        for triangle in m1.triangulate_face([[local[p] for p in ring] for ring in face]):
            row = []
            for x, y, z in triangle:
                position = (round((x - x0) * extent / span + extent / 2),
                            round((y0 - y) * extent / span + extent / 2),
                            round((z - ground) * 100))
                pair = texture.get((x, y, z), (0, 0))
                key = (position, pair)
                if key not in indices:
                    indices[key] = len(vertices)
                    vertices.append(position)
                    uv.append(pair)
                row.append(indices[key])
            if len(set(row)) == 3:
                triangles.append(row)
                parts.append(2 if mapping else 0)
    if 2 not in parts:
        raise ValueError("No textured triangles")
    output.mkdir(parents=True, exist_ok=True)
    mesh = {"extent": extent, "z_step": -2, "vertices": vertices, "triangles": triangles, "part": parts, "uv": uv}
    (output / "tower.json").write_text(json.dumps(mesh, separators=(",", ":")))
    with Image.open(photo) as image:
        image.thumbnail((512, 512), Image.Resampling.LANCZOS)
        steel = ImageOps.colorize(ImageOps.grayscale(image), "#151922", "#dfe8f5")
        steel.save(output / "sapporo-tower-steel-512.jpg", quality=80)
    print(f"{ground:.2f} m base; {len(triangles)} triangles, {parts.count(2)} with UVs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gml", type=Path)
    parser.add_argument("atlas", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.gml, args.atlas, args.output)
