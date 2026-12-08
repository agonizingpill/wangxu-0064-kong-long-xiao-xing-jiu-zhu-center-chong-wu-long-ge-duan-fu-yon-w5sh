"""Store load history already linked to a cleaned, empty reference cohort."""
from hashlib import sha256
import json


def add(conn, item):
    """Append one reference reading; old rows stay readable as the original basis."""
    return conn.execute(
        """
        INSERT INTO clean_load_references(reference,rail_family,fixture_n,deflection_mm,
                                          sanitation_batch,divider_ref,observed_at)
        VALUES(%s,%s,30,%s,%s,%s,COALESCE(%s, now())) RETURNING *
        """, (item.reference, item.rail_family, item.deflection_mm, item.sanitation_batch,
              item.divider_ref, item.observed_at),
    ).fetchone()


def cohort(records):
    """One sample per reusable board -- its latest round -- so repeats are never independent.

    Rows without a ``divider_ref`` predate board identity and each count once.
    """
    latest = {}
    order = []
    for record in records:
        key = ("board", record["divider_ref"]) if record.get("divider_ref") else ("ref", record["reference"])
        if key not in latest:
            order.append(key)
            latest[key] = record
            continue
        current = latest[key]
        if (record.get("observed_at"), record["reference"]) >= (current.get("observed_at"), current["reference"]):
            latest[key] = record
    return sorted(latest.values(), key=lambda row: row["reference"])


def rows(conn, family):
    return cohort(conn.execute(
        "SELECT * FROM clean_load_references WHERE rail_family=%s ORDER BY reference", (family,),
    ).fetchall())


def fingerprint(history):
    return sha256(json.dumps(history, sort_keys=True, default=str).encode()).hexdigest()
