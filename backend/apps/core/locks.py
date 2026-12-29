"""Locks for rules that must hold when several requests arrive at the same moment."""

from django.db import connection


def lock_name(name):
    """Wait until no other transaction holds this name; free again when the transaction ends.
    For things that have no row to lock yet, such as a new phone number (PostgreSQL)."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [name])
