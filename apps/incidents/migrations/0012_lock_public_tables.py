from django.db import migrations

LOCK_TABLES = """
DO $$
DECLARE
    item record;
BEGIN
    FOR item IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
        EXECUTE 'ALTER TABLE public.' || quote_ident(item.tablename)
                || ' ENABLE ROW LEVEL SECURITY';
    END LOOP;
END $$;
"""

# Current tables and ID sequences, then ones created later
REVOKE_ACCESS = [
    "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;",
    "REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon, authenticated;",
    "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM anon, authenticated;",
    "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM anon, authenticated;",
]


class Migration(migrations.Migration):

    dependencies = [
        ("incidents", "0011_barangay_boundary"),
        ("user_profile", "0004_profile_barangay"),
        ("user_settings", "0001_initial"),
        ("admin", "0001_initial"),
        ("sessions", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=[LOCK_TABLES, *REVOKE_ACCESS],
            # Never reopen public access automatically
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]