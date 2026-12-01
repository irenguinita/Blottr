from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("incidents", "0009_copy_station_location"),
    ]

    operations = [
        migrations.RemoveField(model_name="station", name="barangay"),
    ]