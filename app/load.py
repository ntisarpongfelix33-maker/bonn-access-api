"""Create the table and load a GeoJSON file: python -m app.load data/file.geojson"""

import json
import sys
from pathlib import Path

from app import queries
from app.db import pool

SCHEMA = Path(__file__).parent.parent / "db" / "schema.sql"


def read_places(path: Path) -> list[dict]:
    rows = []
    for feature in json.loads(path.read_text(encoding="utf-8"))["features"]:
        lon, lat = feature["geometry"]["coordinates"]
        rows.append({**feature["properties"], "lon": lon, "lat": lat})
    return rows


def load(path: Path) -> int:
    """Make the table match the file. Safe to run twice."""
    rows = read_places(path)
    with pool.connection() as conn:  # one transaction: all rows or none
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
        with conn.cursor() as cursor:
            cursor.executemany(queries.UPSERT, rows)
            # Remove places that are not in this file, such as the demo data.
            cursor.execute(
                "DELETE FROM places WHERE osm_id <> ALL(%s)", ([row["osm_id"] for row in rows],)
            )
    return len(rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m app.load <file.geojson>")
    pool.open()
    pool.wait(timeout=60)  # the database may still be starting
    print(f"loaded {load(Path(sys.argv[1]))} places")
    pool.close()
