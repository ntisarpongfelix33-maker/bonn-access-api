"""Bonn Access API: find places in Bonn by their wheelchair accessibility."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from psycopg import Error as DatabaseError
from psycopg_pool import PoolTimeout

from app import queries
from app.db import pool

Wheelchair = Literal["yes", "limited", "no", "unknown"]
Limit = Annotated[int, Query(ge=1, le=1000)]


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Do not wait for the database here: /ready reports when it is reachable.
    pool.open(wait=False)
    yield
    pool.close()


app = FastAPI(title="Bonn Access API", version="0.1.0", lifespan=lifespan)


def to_geojson(rows: list[dict]) -> dict:
    """Turn database rows into a GeoJSON FeatureCollection (lon, lat order)."""
    features = []
    for row in rows:
        lon, lat = row.pop("lon"), row.pop("lat")
        if "distance_m" in row:
            row["distance_m"] = round(row["distance_m"], 1)
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": row,
            }
        )
    return {"type": "FeatureCollection", "features": features}


def fetch(sql: str, params: dict | None = None) -> list[dict]:
    with pool.connection() as conn:
        return conn.execute(sql, params).fetchall()


@app.get("/", include_in_schema=False)
def map_page() -> FileResponse:
    return FileResponse(Path(__file__).parent / "map.html")


@app.get("/health")
def health() -> dict:
    """Liveness: the process is running. Does not touch the database."""
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict:
    """Readiness: the API can really answer queries."""
    try:
        fetch("SELECT 1 FROM places LIMIT 1")
    except (DatabaseError, PoolTimeout) as error:
        raise HTTPException(503, "database not ready") from error
    return {"status": "ready"}


@app.get("/places")
def places_in_bbox(
    bbox: Annotated[str, Query(description="west,south,east,north in degrees")],
    wheelchair: Wheelchair | None = None,
    kind: str | None = None,
    limit: Limit = 500,
) -> dict:
    try:
        west, south, east, north = (float(part) for part in bbox.split(","))
    except ValueError as error:
        raise HTTPException(422, "bbox must be west,south,east,north") from error
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise HTTPException(422, "bbox is out of range or in the wrong order")
    return to_geojson(
        fetch(
            queries.IN_BBOX,
            {
                "west": west,
                "south": south,
                "east": east,
                "north": north,
                "wheelchair": wheelchair,
                "kind": kind,
                "limit": limit,
            },
        )
    )


@app.get("/places/nearby")
def places_nearby(
    lat: Annotated[float, Query(ge=-90, le=90)],
    lon: Annotated[float, Query(ge=-180, le=180)],
    radius: Annotated[float, Query(gt=0, le=10_000, description="metres")] = 500,
    wheelchair: Wheelchair | None = None,
    limit: Limit = 50,
) -> dict:
    return to_geojson(
        fetch(
            queries.NEARBY,
            {
                "lat": lat,
                "lon": lon,
                "radius": radius,
                "wheelchair": wheelchair,
                "limit": limit,
            },
        )
    )


@app.get("/summary")
def summary() -> list[dict]:
    """Number of places per kind, and how many are wheelchair accessible."""
    return fetch(queries.SUMMARY)
