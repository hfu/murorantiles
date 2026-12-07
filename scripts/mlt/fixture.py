"""Keep the CityGML members selected by the existing matched GeoJSON."""
import argparse
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_m0 import BLDG, GML, building_id

MEMBER = "{http://www.opengis.net/citygml/2.0}cityObjectMember"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("matched", type=Path, help="Matched GeoJSON or a .ids file")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    selection = args.matched.read_text()
    if args.matched.suffix == ".ids":
        ids = set(selection.split())
    else:
        ids = {f["properties"]["buildingID"] for f in json.loads(selection)["features"]}
    if not ids:
        raise ValueError("No buildings selected")
    for _, namespace in ET.iterparse(args.source, events=("start-ns",)):
        ET.register_namespace(*namespace)
    tree = ET.parse(args.source)
    root = tree.getroot()
    identifiers = {}
    for member in root.findall(MEMBER):
        building = member.find(f"{{{BLDG}}}Building")
        ident = building_id(building) if building is not None else None
        if ident not in ids:
            root.remove(member)
            continue
        native_id = building.attrib[f"{{{GML}}}id"]
        if ident in identifiers:
            raise ValueError(f"Repeated building identity: {ident}")
        identifiers[ident] = native_id
    if identifiers.keys() != ids or len(set(identifiers.values())) != len(ids):
        raise ValueError("The selected CityGML IDs do not match the reference")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tree.write(args.output, encoding="UTF-8", xml_declaration=True)
    args.output.with_suffix(".ids.json").write_text(json.dumps(identifiers, indent=2) + "\n")
    print(f"{len(ids)} buildings")


if __name__ == "__main__":
    main()
