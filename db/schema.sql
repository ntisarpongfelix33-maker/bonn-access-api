CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS places (
    osm_id     text PRIMARY KEY,          -- e.g. node/123, unique in OpenStreetMap
    name       text,
    kind       text NOT NULL,             -- the OSM amenity tag, e.g. cafe
    wheelchair text NOT NULL
        CHECK (wheelchair IN ('yes', 'limited', 'no', 'unknown')),
    geom       geometry(Point, 4326) NOT NULL
);

-- Used by the bounding box query.
CREATE INDEX IF NOT EXISTS places_geom_idx ON places USING gist (geom);
-- Used by the distance query, which works on geography (metres).
CREATE INDEX IF NOT EXISTS places_geog_idx ON places USING gist ((geom::geography));
