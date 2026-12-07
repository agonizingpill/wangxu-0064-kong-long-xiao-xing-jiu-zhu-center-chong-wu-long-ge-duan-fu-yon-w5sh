"""Store load history already linked to a cleaned, empty reference cohort."""
from hashlib import sha256
import json


def add(conn, item):
    return conn.execute(
        """
        INSERT INTO clean_load_references(reference,rail_family,fixture_n,deflection_mm,sanitation_batch)
        VALUES(%s,%s,30,%s,%s) RETURNING *
        """, (item.reference, item.rail_family, item.deflection_mm, item.sanitation_batch),
    ).fetchone()


def rows(conn, family):
    return conn.execute(
        "SELECT * FROM clean_load_references WHERE rail_family=%s ORDER BY reference LIMIT 500", (family,),
    ).fetchall()


def fingerprint(history):
    return sha256(json.dumps(history, sort_keys=True, default=str).encode()).hexdigest()
