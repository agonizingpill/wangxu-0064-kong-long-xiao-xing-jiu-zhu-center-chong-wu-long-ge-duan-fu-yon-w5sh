"""Attach repeatable 30 N empty-fixture deflection to the current sanitation slip."""
from domain.reuse_candidates import editable
from domain.sanitation_slips import require


def measure(conn, code, body, actor):
    editable(conn, code)
    clean = require(conn, code)
    return conn.execute(
        """
        INSERT INTO load_measurements(candidate,wipe,gauge_ref,fixture_n,deflection_mm,measured_by)
        VALUES (%s,%s,%s,%s,%s,%s) RETURNING *
        """, (code, clean["id"], body.gauge_ref, body.fixture_n, body.deflection_mm, actor),
    ).fetchone()


def latest(conn, code):
    return conn.execute(
        "SELECT * FROM load_measurements WHERE candidate=%s ORDER BY id DESC LIMIT 1", (code,),
    ).fetchone()
