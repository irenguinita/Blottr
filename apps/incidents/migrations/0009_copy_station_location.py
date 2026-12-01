from django.db import migrations


def copy_location_to_address(apps, schema_editor):
    Station = apps.get_model("incidents", "Station")
    for station in Station.objects.select_related("barangay"):
        if not station.address:
            location = f"{station.barangay.name}, {station.barangay.city}"
            station.address = location[:255]
            station.save(update_fields=["address"])


class Migration(migrations.Migration):

    dependencies = [
        ("incidents", "0008_incident_location_point"),
    ]

    operations = [
        migrations.RunPython(copy_location_to_address, migrations.RunPython.noop),
    ]