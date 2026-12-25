# Bonn Access API

A small map service that answers: **which places in Bonn are wheelchair accessible, and how far away are they?**
It serves OpenStreetMap data from PostGIS through a REST API, with a web map on top.

[![CI](https://github.com/ntisarpongfelix33-maker/bonn-access-api/actions/workflows/ci.yml/badge.svg)](https://github.com/ntisarpongfelix33-maker/bonn-access-api/actions/workflows/ci.yml)

![Map of wheelchair access in Bonn](screenshot.png)
**Stack:** Python (FastAPI), PostgreSQL with PostGIS, Leaflet, Docker, Kubernetes, GitHub Actions

## Run it

You need Docker.

```bash
docker compose up --build
```

Then open the map at <http://localhost:8000> and the API documentation at <http://localhost:8000/docs>.

This starts with 60 **invented demo places**. To use real OpenStreetMap data:

```bash
python scripts/fetch_osm.py
PLACES_FILE=bonn_places.geojson docker compose up --build
```

## Endpoints

| Endpoint | What it returns |
| --- | --- |
| `GET /places?bbox=7.0,50.6,7.3,50.8&wheelchair=yes` | Places inside a map window, as GeoJSON |
| `GET /places/nearby?lat=50.7323&lon=7.1015&radius=500` | Places within a distance in metres, nearest first |
| `GET /summary` | Number of places and accessible places per type |
| `GET /health`, `GET /ready` | Status checks used by Kubernetes |

## How it works

```mermaid
flowchart LR
  OSM[OpenStreetMap] -->|fetch_osm.py| File[GeoJSON file] -->|load.py| DB[(PostGIS)]
  DB --> API[FastAPI] --> Map[Web map]
```

- **Distances in metres:** points are stored in longitude and latitude, and distance queries cast them to PostGIS `geography`.
- **Spatial indexes:** one GiST index serves the map window query and a second one serves the distance query.
- **Separate health checks:** if the database fails, Kubernetes stops sending traffic but does not restart healthy API pods.

## Pipeline

Every push runs linting and tests against a real PostGIS database, then deploys the app to a temporary Kubernetes cluster and calls it. Only then is the image published to the GitHub Container Registry.

## Run it on Kubernetes locally

You need [kind](https://kind.sigs.k8s.io/) and kubectl.

```bash
docker build -t bonn-access-api:dev .
kind create cluster --name bonn
kind load docker-image bonn-access-api:dev --name bonn
kubectl apply -k k8s
kubectl -n bonn-access rollout status deployment/api --timeout=240s
kubectl -n bonn-access port-forward service/api 8080:80   # http://localhost:8080
```

Remove it with `kind delete cluster --name bonn`.

## Tests

The tests empty the `places` table, so use a development database.

```bash
docker compose up -d db
pip install -r requirements-dev.txt
DATABASE_URL=postgresql://bonn:bonn@localhost:5432/bonn pytest
```

## Limits

- `unknown` means that OpenStreetMap has no wheelchair information, not that a place is inaccessible.
- The passwords in this repository are for local development only.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License.
