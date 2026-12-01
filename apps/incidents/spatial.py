"""Spatial queries that run inside PostGIS."""
import json
from django.db import connection

# %s placeholders keep user input separate from the SQL (prevents SQL injection)
NEARBY_SQL = """
SELECT other.id,
       extensions.ST_Distance(other.location_point, base.location_point) AS distance_m
FROM incidents_incidentreport AS base
JOIN incidents_incidentreport AS other
  ON other.id <> base.id
 AND extensions.ST_DWithin(other.location_point, base.location_point, %s)
WHERE base.id = %s
  AND other.barangay_id = ANY(%s)
ORDER BY distance_m
LIMIT 50
"""


def nearby_distances(incident_id, barangay_ids, radius_m):
    """Return [(incident_id, distance_in_meters), ...], closest first."""
    if not barangay_ids:
        return []
    with connection.cursor() as cursor:
        cursor.execute(NEARBY_SQL, [radius_m, incident_id, list(barangay_ids)])
        return cursor.fetchall()


# Allowed distance outside a border, because the outlines are simplified
BORDER_TOLERANCE_M = 50

PIN_CHECK_SQL = """
SELECT boundary_geometry IS NULL
    OR extensions.ST_DWithin(
        boundary_geometry::extensions.geography,
        extensions.ST_SetSRID(
            extensions.ST_MakePoint(%s, %s), 4326
        )::extensions.geography,
        %s
    )
FROM incidents_barangay
WHERE id = %s
"""


def pin_inside_barangay(barangay_id, latitude, longitude):
    """True if the pin is inside (or very near) the barangay's boundary."""
    with connection.cursor() as cursor:
        # PostGIS takes longitude first
        cursor.execute(
            PIN_CHECK_SQL,
            [longitude, latitude, BORDER_TOLERANCE_M, barangay_id],
        )
        return cursor.fetchone()[0]


BOUNDARY_SQL = """
SELECT id, name, extensions.ST_AsGeoJSON(boundary_geometry)
FROM incidents_barangay
WHERE boundary_geometry IS NOT NULL
  AND id = ANY(%s)
ORDER BY name
"""


def boundaries_geojson(barangay_ids, own_ids=()):
    """Build a GeoJSON FeatureCollection that Leaflet can draw."""
    features = []
    ids = list(barangay_ids)
    if ids:
        with connection.cursor() as cursor:
            cursor.execute(BOUNDARY_SQL, [ids])
            for pk, name, geometry in cursor.fetchall():
                features.append({
                    "type": "Feature",
                    "properties": {"id": pk, "name": name, "own": pk in own_ids},
                    "geometry": json.loads(geometry),
                })
    return {"type": "FeatureCollection", "features": features}