from scripts.fetch_osm import to_feature


def test_node():
    feature = to_feature(
        {
            "type": "node",
            "id": 1,
            "lat": 50.7,
            "lon": 7.1,
            "tags": {"amenity": "cafe", "name": "Test", "wheelchair": "yes"},
        }
    )
    assert feature["geometry"]["coordinates"] == [7.1, 50.7]
    assert feature["properties"]["osm_id"] == "node/1"


def test_way_uses_centre_and_unusual_values_become_unknown():
    feature = to_feature(
        {
            "type": "way",
            "id": 2,
            "center": {"lat": 50.7, "lon": 7.1},
            "tags": {"amenity": "bank", "wheelchair": "maybe"},
        }
    )
    assert feature["properties"]["wheelchair"] == "unknown"
    assert feature["properties"]["name"] is None


def test_designated_counts_as_accessible():
    feature = to_feature(
        {
            "type": "node",
            "id": 3,
            "lat": 50.7,
            "lon": 7.1,
            "tags": {"amenity": "toilets", "wheelchair": "designated"},
        }
    )
    assert feature["properties"]["wheelchair"] == "yes"
