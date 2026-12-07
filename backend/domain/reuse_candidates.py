"""Enroll a single physical cage-divider pair and lock location before release."""
from core.errors import DomainError
from domain.cage_stock import compatible, divider, position


def enroll(conn, body, actor):
    cage, panel = position(conn, body.position, lock=True), divider(conn, body.divider, lock=True)
    compatible(cage, panel)
    taken = conn.execute(
        """
        SELECT 1 FROM divider_candidates WHERE position=%s OR divider=%s LIMIT 1
        """, (body.position, body.divider),
    ).fetchone()
    if taken:
        raise DomainError(409, "Cage position or serialized divider already belongs to a measured reuse dossier")
    return conn.execute(
        "INSERT INTO divider_candidates(code,position,divider,attempted_by) VALUES (%s,%s,%s,%s) RETURNING *",
        (body.code, body.position, body.divider, actor),
    ).fetchone()


def get(conn, code, lock=False):
    query = "SELECT * FROM divider_candidates WHERE code=%s"
    if lock:
        query += " FOR UPDATE"
    result = conn.execute(query, (code,)).fetchone()
    if not result:
        raise DomainError(404, "Divider reuse candidacy record not found")
    return result


def editable(conn, code):
    result = get(conn, code, lock=True)
    if conn.execute("SELECT 1 FROM divider_reuse_tags WHERE candidate=%s", (code,)).fetchone():
        raise DomainError(409, "The storage release has sealed this candidate's measurement")
    return result
