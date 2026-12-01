"""Spatial queries that run inside PostGIS."""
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