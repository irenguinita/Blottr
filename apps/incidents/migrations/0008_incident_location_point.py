from django.db import migrations

ADD_COLUMN = """
ALTER TABLE incidents_incidentreport
ADD COLUMN location_point extensions.geography(Point, 4326)
GENERATED ALWAYS AS (
    extensions.ST_SetSRID(
        extensions.ST_MakePoint(longitude, latitude), 4326
    )::extensions.geography
) STORED;
"""

ADD_INDEX = """
CREATE INDEX incident_location_point_idx
ON incidents_incidentreport
USING GIST (location_point);
"""


class Migration(migrations.Migration):

    dependencies = [
        ("incidents", "0007_enable_postgis"),
    ]

    operations = [
        migrations.RunSQL(
            sql=ADD_COLUMN,
            reverse_sql="ALTER TABLE incidents_incidentreport DROP COLUMN location_point;",
        ),
        migrations.RunSQL(
            sql=ADD_INDEX,
            reverse_sql="DROP INDEX incident_location_point_idx;",
        ),
    ]