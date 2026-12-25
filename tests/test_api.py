"""Integration tests. They need a PostGIS database (see DATABASE_URL)."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import pool
from app.load import load
from app.main import app

SAMPLE = Path("data/sample_places.geojson")
BONN = "7.0,50.6,7.3,50.8"


@pytest.fixture(scope="session")
def client():
    # Tests empty the table, so refuse to run without an explicit database.
    if "DATABASE_URL" not in os.environ:
        pytest.exit("set DATABASE_URL to a test database first", returncode=2)
    with TestClient(app) as test_client:
        pool.wait(timeout=30)
        with pool.connection() as conn:
            conn.execute("DROP TABLE IF EXISTS places")
        load(SAMPLE)
        yield test_client


def test_health_and_ready(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200


def test_loading_twice_does_not_duplicate(client):
    load(SAMPLE)
    assert sum(row["total"] for row in client.get("/summary").json()) == 60


def test_loading_removes_places_missing_from_the_file(client):
    with pool.connection() as conn:
        conn.execute(
            "INSERT INTO places VALUES ('old/1', 'Old', 'cafe', 'yes', 'SRID=4326;POINT(7.1 50.7)')"
        )
    load(SAMPLE)
    assert sum(row["total"] for row in client.get("/summary").json()) == 60


def test_bbox_returns_geojson(client):
    body = client.get("/places", params={"bbox": BONN}).json()
    assert body["type"] == "FeatureCollection"
    assert len(body["features"]) == 60
    lon, lat = body["features"][0]["geometry"]["coordinates"]
    assert 7.0 < lon < 7.3 and 50.6 < lat < 50.8


def test_bbox_outside_bonn_is_empty(client):
    assert client.get("/places", params={"bbox": "13,52,14,53"}).json()["features"] == []


def test_filters(client):
    params = {"bbox": BONN, "wheelchair": "yes", "kind": "cafe"}
    features = client.get("/places", params=params).json()["features"]
    assert features
    for feature in features:
        assert feature["properties"]["wheelchair"] == "yes"
        assert feature["properties"]["kind"] == "cafe"


def test_nearby_is_sorted_and_within_radius(client):
    params = {"lat": 50.7323, "lon": 7.1015, "radius": 1500}
    features = client.get("/places/nearby", params=params).json()["features"]
    distances = [f["properties"]["distance_m"] for f in features]
    assert distances
    assert distances == sorted(distances)
    assert max(distances) <= 1500


@pytest.mark.parametrize("bbox", ["abc", "1,2,3", "8,50,7,51", "nan,50,7,51", "7,50,8,95"])
def test_bad_bbox_is_rejected(client, bbox):
    assert client.get("/places", params={"bbox": bbox}).status_code == 422


def test_sql_injection_is_treated_as_text(client):
    params = {"bbox": BONN, "kind": "cafe'; DROP TABLE places; --"}
    assert client.get("/places", params=params).json()["features"] == []
    assert client.get("/ready").status_code == 200
