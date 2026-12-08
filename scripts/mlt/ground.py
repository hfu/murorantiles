"""Check the matched LOD1 fixture, which has no semantic ground or terrain curves."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

BLDG = "{http://www.opengis.net/citygml/building/2.0}"
GML = "{http://www.opengis.net/gml}"


def audit(source, decoded):
    counts = {}
    for building in ET.parse(source).iter(BLDG + "Building"):
        if any(node.tag.endswith(("TerrainIntersection", "}GroundSurface")) for node in building.iter()):
            raise ValueError("This fixture requires the lowest-vertex ground fallback")
        native_id = building.attrib[GML + "id"]
        solid = building.find(BLDG + "lod1Solid")
        heights = [float(z) for pos in solid.iter(GML + "posList") for z in pos.text.split()[2::3]]
        floor, roof = min(heights), max(heights)
        item = decoded[native_id]
        residual = round(roof - floor - item["max"], 9)
        if item["min"] != 0 or abs(residual) > 0.01:
            raise ValueError(f"Unexpected vertical range: {native_id}")
        counts[native_id] = {"source": "lowest LOD1 vertex", "ground_m": floor,
                             "max_height_residual_m": residual}
    if counts.keys() != decoded.keys():
        raise ValueError("Ground reference cannot be matched to every decoded building")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("audit", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    rows = audit(args.source, json.loads(args.audit.read_text())["meshRanges"])
    args.report.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"Checked the ground reference for {len(rows)} buildings")
