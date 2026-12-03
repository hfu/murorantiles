#!/usr/bin/env python3
"""Fetch selected building meshes from the official Sapporo FY2020 CityGML."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import shutil
from urllib.request import Request, urlopen


def fetch(code: str, output: Path):
    api = f"https://api.plateauview.mlit.go.jp/datacatalog/citygml/mm:{code}?types=bldg"
    with urlopen(api, timeout=30) as response:
        cities = json.load(response)["cities"]
    matches = [file for city in cities
               if (city["cityCode"], city["year"], city["spec"]) == ("01100", 2020, "4.1")
               for file in city["files"]["bldg"] if file["code"] == code]
    if len(matches) != 1:
        raise ValueError(f"Expected one FY2020 Sapporo building file for {code}: {matches}")
    record = matches[0]
    target = output / f"{code}_bldg_6697_op.gml"
    if not record["url"].endswith("/" + target.name):
        raise ValueError(f"Unexpected building file: {record['url']}")
    partial = target.with_suffix(".part")
    request = Request(record["url"], headers={"Accept-Encoding": "gzip"})
    try:
        with urlopen(request, timeout=90) as response, partial.open("wb") as out:
            if response.headers.get("Content-Encoding") == "gzip":
                with gzip.GzipFile(fileobj=response) as decoded:
                    shutil.copyfileobj(decoded, out)
            else:
                shutil.copyfileobj(response, out)
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return dict(record, expanded_bytes=target.stat().st_size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("codes", nargs="+")
    args = parser.parse_args()
    codes = sorted(set(args.codes))
    if any(len(code) != 8 or not code.isascii() or not code.isdecimal() for code in codes):
        parser.error("mesh codes must have eight digits")
    args.output.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(lambda code: fetch(code, args.output), codes))
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
