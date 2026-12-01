from django.db import migrations

ADD_BOUNDARY = """
ALTER TABLE incidents_barangay
ADD COLUMN boundary_geometry extensions.geometry(MultiPolygon, 4326);
"""

ADD_INDEX = """
CREATE INDEX barangay_boundary_idx
ON incidents_barangay
USING GIST (boundary_geometry);
"""


class Migration(migrations.Migration):

    dependencies = [
        ("incidents", "0010_remove_station_barangay"),
    ]

    operations = [
        migrations.RunSQL(
            sql=ADD_BOUNDARY,
            reverse_sql="ALTER TABLE incidents_barangay DROP COLUMN boundary_geometry;",
        ),
        migrations.RunSQL(
            sql=ADD_INDEX,
            reverse_sql="DROP INDEX barangay_boundary_idx;",
        ),
    ]