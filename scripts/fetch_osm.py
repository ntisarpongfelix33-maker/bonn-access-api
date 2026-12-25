"""Download places in Bonn from OpenStreetMap: python scripts/fetch_osm.py

Uses the free Overpass API. Please run it rarely and keep the saved file.
"""

import json
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://overpass.private.coffee/api/interpreter"
OUTPUT = Path("data/bonn_places.geojson")
KINDS = "cafe|restaurant|toilets|library|pharmacy|doctors|bank|cinema|theatre"
QUERY = f"""
[out:json][timeout:60];
area["boundary"="administrative"]["admin_level"="6"]["name"="Bonn"]->.bonn;
nwr["amenity"~"^({KINDS})$"](area.bonn);
out center tags;
"""


def to_feature(element: dict) -> dict:
    """Convert one Overpass element. Ways and relations use their centre point."""
    position = element.get("center", element)
    tags = element["tags"]
    wheelchair = tags.get("wheelchair", "unknown")
    if wheelchair == "designated":  # built for wheelchair users, so accessible
        wheelchair = "yes"
    if wheelchair not in {"yes", "limited", "no"}:
        wheelchair = "unknown"
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [position["lon"], position["lat"]]},
        "properties": {
            "osm_id": f"{element['type']}/{element['id']}",
            "name": tags.get("name"),
            "kind": tags["amenity"],
            "wheelchair": wheelchair,
        },
    }


def main() -> None:
    request = urllib.request.Request(
        URL,
        data=urllib.parse.urlencode({"data": QUERY}).encode(),
        headers={"User-Agent": "bonn-access-api (student project)"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        elements = json.load(response)["elements"]
    collection = {"type": "FeatureCollection", "features": [to_feature(e) for e in elements]}
    OUTPUT.write_text(json.dumps(collection, ensure_ascii=False), encoding="utf-8")
    print(f"saved {len(elements)} places to {OUTPUT}")


if __name__ == "__main__":
    main()
