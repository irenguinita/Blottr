from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("incidents", "0006_barangay_station_coverage"),
    ]

    operations = [
        migrations.RunSQL(
            sql="CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA extensions;",
            # Undoing this migration leaves the extension installed
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]