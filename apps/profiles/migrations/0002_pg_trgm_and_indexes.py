"""
apps/profiles/migrations/0002_pg_trgm_and_indexes.py

Enable the pg_trgm extension and add GIN trigram indexes on
platform_username and display_name for fast fuzzy search.
Module 1.3 — Search System.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('profiles', '0001_initial'),
    ]

    operations = [
        # Enable pg_trgm extension (requires superuser or appropriate privileges)
        migrations.RunSQL(
            sql="CREATE EXTENSION IF NOT EXISTS pg_trgm;",
            reverse_sql="-- pg_trgm extension left in place on reverse",
        ),
        # GIN trigram index on platform_username
        migrations.RunSQL(
            sql="""
                CREATE INDEX IF NOT EXISTS profiles_reportedprofile_username_trgm_idx
                ON profiles_reportedprofile
                USING GIN (platform_username gin_trgm_ops);
            """,
            reverse_sql="""
                DROP INDEX IF EXISTS profiles_reportedprofile_username_trgm_idx;
            """,
        ),
        # GIN trigram index on display_name
        migrations.RunSQL(
            sql="""
                CREATE INDEX IF NOT EXISTS profiles_reportedprofile_display_name_trgm_idx
                ON profiles_reportedprofile
                USING GIN (display_name gin_trgm_ops);
            """,
            reverse_sql="""
                DROP INDEX IF EXISTS profiles_reportedprofile_display_name_trgm_idx;
            """,
        ),
    ]
