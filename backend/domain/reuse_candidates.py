"""Enroll a physical divider pair, allowing a re-wiped board to try again."""
from core.errors import DomainError
from domain.cage_stock import compatible, divider, position


def _previous_tag(conn, divider, position):
    """Most recent tag on this board or slot, of either kind, for the paper trail."""
    return conn.execute(
        """
        SELECT candidate FROM (
            SELECT t.candidate, t.signed_at AS signed_at
            FROM divider_reuse_tags t
            JOIN divider_candidates c ON c.code = t.candidate
            WHERE c.divider=%s OR c.position=%s
            UNION ALL
            SELECT d.candidate, d.decided_at
            FROM divider_reuse_decisions d
            JOIN divider_candidates c ON c.code = d.candidate
            WHERE c.divider=%s OR c.position=%s
        ) tagged
        ORDER BY signed_at DESC, candidate DESC LIMIT 1
        """, (divider, position, divider, position),
    ).fetchone()


def _rounds(conn, column, value):
    return conn.execute(
        f"SELECT coalesce(max(attempt_no), 0) AS n FROM divider_candidates WHERE {column}=%s",
        (value,),
    ).fetchone()["n"]


def enroll(conn, body, actor):
    cage, panel = position(conn, body.position, lock=True), divider(conn, body.divider, lock=True)
    compatible(cage, panel)
    retry = get_optional(conn, body.code, lock=True)
    if retry is not None:
        if retry["position"] == body.position and retry["divider"] == body.divider:
            # The same code re-submitted for the same board and slot is one trial.
            return retry
        raise DomainError(409, "Candidate code already names a different board or slot")
    existing = conn.execute(
        """
        SELECT c.* FROM divider_candidates c
        WHERE (c.position=%s OR c.divider=%s)
          AND NOT EXISTS (SELECT 1 FROM divider_reuse_decisions d WHERE d.candidate = c.code)
          AND NOT EXISTS (SELECT 1 FROM divider_reuse_tags t WHERE t.candidate = c.code)
        LIMIT 1
        """, (body.position, body.divider),
    ).fetchone()
    if existing is not None:
        raise DomainError(409, "Cage position or serialized divider already belongs to a pending measured dossier")

    previous = _previous_tag(conn, body.divider, body.position)
    attempt = max(_rounds(conn, "divider", body.divider), _rounds(conn, "position", body.position)) + 1
    return conn.execute(
        """
        INSERT INTO divider_candidates(code,position,divider,attempted_by,attempt_no,previous_tag)
        VALUES (%s,%s,%s,%s,%s,%s) RETURNING *
        """, (body.code, body.position, body.divider, actor, attempt,
              previous["candidate"] if previous else None),
    ).fetchone()


def get_optional(conn, code, lock=False):
    query = "SELECT * FROM divider_candidates WHERE code=%s"
    if lock:
        query += " FOR UPDATE"
    return conn.execute(query, (code,)).fetchone()


def get(conn, code, lock=False):
    result = get_optional(conn, code, lock)
    if not result:
        raise DomainError(404, "Divider reuse candidacy record not found")
    return result


def editable(conn, code):
    # Evidence is append-only. A tag, once issued, ignores later readings, but
    # a late record may still be filed against the candidate's paper trail.
    return get(conn, code, lock=True)
