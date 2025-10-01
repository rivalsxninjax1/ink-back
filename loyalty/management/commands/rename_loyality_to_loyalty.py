from __future__ import annotations

from typing import Sequence

from django.core.management.base import BaseCommand
from django.db import connection, transaction


RENAME_MAP = {
    "loyality_loyaltyrank": "loyalty_loyaltyrank",
    "loyality_loyaltyprofile": "loyalty_loyaltyprofile",
    "loyality_loyaltypointsledger": "loyalty_loyaltypointsledger",
}


class Command(BaseCommand):
    help = (
        "Rename legacy 'loyality' tables and content types to 'loyalty'. "
        "This is a one-time operation prior to switching AppConfig.label to 'loyalty'."
    )

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only print planned SQL, do not execute")

    def _table_exists(self, cursor, name: str) -> bool:
        vendor = connection.vendor
        if vendor == "postgresql":
            cursor.execute(
                "SELECT to_regclass(%s)", [name]
            )
            return cursor.fetchone()[0] is not None
        elif vendor == "sqlite":
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=%s", [name]
            )
            return cursor.fetchone() is not None
        elif vendor == "mysql":
            cursor.execute("SHOW TABLES LIKE %s", [name])
            return cursor.fetchone() is not None
        else:
            # best-effort generic information_schema
            cursor.execute(
                "SELECT 1 FROM information_schema.tables WHERE table_name=%s", [name]
            )
            return cursor.fetchone() is not None

    def _rename_table_sql(self, old: str, new: str) -> str:
        vendor = connection.vendor
        if vendor in ("postgresql", "sqlite"):
            return f"ALTER TABLE {old} RENAME TO {new};"
        elif vendor == "mysql":
            return f"RENAME TABLE {old} TO {new};"
        return f"ALTER TABLE {old} RENAME TO {new};"

    def _exec_many(self, cursor, stmts: Sequence[str], dry_run: bool) -> None:
        for sql in stmts:
            if not sql:
                continue
            self.stdout.write(sql)
            if not dry_run:
                cursor.execute(sql)

    def handle(self, *args, **opts):
        dry = bool(opts.get("dry_run"))
        stmts: list[str] = []

        with connection.cursor() as cursor:
            # Table renames
            for old, new in RENAME_MAP.items():
                if old == new:
                    continue
                if self._table_exists(cursor, old) and not self._table_exists(cursor, new):
                    stmts.append(self._rename_table_sql(old, new))

            # Update django_content_type app_label
            stmts.append(
                "UPDATE django_content_type SET app_label='loyalty' WHERE app_label='loyality';"
            )

            # Update django_migrations app labels so Django sees migrations as applied
            stmts.append(
                "UPDATE django_migrations SET app='loyalty' WHERE app='loyality';"
            )

            if dry:
                self.stdout.write("-- DRY RUN -- No changes executed")
                for s in stmts:
                    self.stdout.write(s)
                return

            with transaction.atomic():
                self._exec_many(cursor, stmts, dry_run=False)

        self.stdout.write(self.style.SUCCESS("Rename complete. You can now switch AppConfig.label to 'loyalty'."))

