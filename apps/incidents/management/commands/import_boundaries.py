import json

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.incidents.models import Barangay

CITY = "Cebu City"

# Converts GeoJSON text into a valid PostGIS MultiPolygon
UPDATE_SQL = """
UPDATE incidents_barangay
SET boundary_geometry = extensions.ST_Multi(
    extensions.ST_CollectionExtract(
        extensions.ST_MakeValid(
            extensions.ST_SetSRID(
                extensions.ST_GeomFromGeoJSON(%s::text), 4326
            )
        ), 3
    )
)
WHERE id = %s
"""


class Command(BaseCommand):
    help = "Import Cebu City barangay boundaries from a GeoJSON file."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--save", action="store_true", help="Write to the database")

    def handle(self, *args, **options):
        with open(options["path"], encoding="utf-8") as f:
            features = json.load(f).get("features", [])
        if not features:
            raise CommandError("No features found. Is this the right GeoJSON file?")

        properties = features[0]["properties"]
        if "adm4_en" not in properties:
            raise CommandError(f"No 'adm4_en' name field. Found: {list(properties)}")

        matched_ids = []
        file_names = set()
        # All changes are saved together, or none if something fails
        with transaction.atomic(), connection.cursor() as cursor:
            for feature in features:
                name = (feature["properties"].get("adm4_en") or "").strip()
                if not name or not feature.get("geometry"):
                    self.stdout.write(f"skipped  {name or '(no name)'}")
                    continue

                file_names.add(name.lower())
                barangay = Barangay.objects.filter(
                    name__iexact=name, city__iexact=CITY
                ).first()
                self.stdout.write(f"{'match' if barangay else 'new':>7}  {name}")
                if barangay:
                    matched_ids.append(barangay.pk)

                if options["save"]:
                    if barangay is None:
                        barangay = Barangay.objects.create(name=name, city=CITY)
                        matched_ids.append(barangay.pk)
                    cursor.execute(
                        UPDATE_SQL, [json.dumps(feature["geometry"]), barangay.pk]
                    )

        self.stdout.write(f"\n{len(file_names)} barangays in the file (expected 80).")
        for b in Barangay.objects.exclude(pk__in=matched_ids):
            self.stdout.write(f"Existing barangay with no match: {b.pk} | {b}")
        if not options["save"]:
            self.stdout.write("Dry run only. Nothing was saved.")