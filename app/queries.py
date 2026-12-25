"""All SQL lives here. Values are always passed as parameters, never formatted in."""

COLUMNS = """
    osm_id, name, kind, wheelchair,
    ST_X(geom) AS lon, ST_Y(geom) AS lat
"""

# "&&" compares bounding boxes and can use the GiST index on geom.
IN_BBOX = f"""
    SELECT {COLUMNS}
    FROM places
    WHERE geom && ST_MakeEnvelope(%(west)s, %(south)s, %(east)s, %(north)s, 4326)
      AND (%(wheelchair)s::text IS NULL OR wheelchair = %(wheelchair)s)
      AND (%(kind)s::text IS NULL OR kind = %(kind)s)
    ORDER BY osm_id
    LIMIT %(limit)s
"""

# Casting to geography makes PostGIS measure in metres instead of degrees.
NEARBY = f"""
    SELECT {COLUMNS},
           ST_Distance(geom::geography, origin.point) AS distance_m
    FROM places,
         (SELECT ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326)::geography AS point) AS origin
    WHERE ST_DWithin(geom::geography, origin.point, %(radius)s)
      AND (%(wheelchair)s::text IS NULL OR wheelchair = %(wheelchair)s)
    ORDER BY distance_m
    LIMIT %(limit)s
"""

SUMMARY = """
    SELECT kind,
           count(*) AS total,
           count(*) FILTER (WHERE wheelchair = 'yes') AS accessible,
           count(*) FILTER (WHERE wheelchair = 'unknown') AS unknown
    FROM places
    GROUP BY kind
    ORDER BY total DESC, kind
"""

UPSERT = """
    INSERT INTO places (osm_id, name, kind, wheelchair, geom)
    VALUES (%(osm_id)s, %(name)s, %(kind)s, %(wheelchair)s,
            ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326))
    ON CONFLICT (osm_id) DO UPDATE
    SET name = EXCLUDED.name,
        kind = EXCLUDED.kind,
        wheelchair = EXCLUDED.wheelchair,
        geom = EXCLUDED.geom
"""
