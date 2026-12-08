"""Maintain individual empty, wipe and rinse observations for intake evidence."""
from core.errors import DomainError
from domain.reuse_candidates import editable


def confirm(conn, code, body, actor):
    editable(conn, code)
    return conn.execute(
        """
        INSERT INTO empty_wipe_slips(candidate,station_ref,empty_seen,wipe_completed,
                                     rinse_completed,verified_by,occurred_at)
        VALUES (%s,%s,%s,%s,%s,%s,COALESCE(%s, now())) RETURNING *
        """, (code, body.station_ref, body.empty_seen, body.wipe_completed,
              body.rinse_completed, actor, body.occurred_at),
    ).fetchone()


def latest(conn, code):
    """The current slip is the latest by when it happened, not when it was filed."""
    return conn.execute(
        """
        SELECT * FROM empty_wipe_slips WHERE candidate=%s
        ORDER BY occurred_at DESC, id DESC LIMIT 1
        """, (code,),
    ).fetchone()


def require(conn, code):
    slip = latest(conn, code)
    if not slip or not (slip["empty_seen"] and slip["wipe_completed"] and slip["rinse_completed"]):
        raise DomainError(409, "A current empty-cage wiping and rinsing sign-off is required")
    return slip
