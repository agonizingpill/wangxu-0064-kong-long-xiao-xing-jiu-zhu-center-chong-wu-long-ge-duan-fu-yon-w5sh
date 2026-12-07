"""Identify known vacant cages and match a physical divider's rail dimensions."""
from core.errors import DomainError


def position(conn, code, lock=False):
    query = "SELECT * FROM cage_positions WHERE code=%s"
    if lock:
        query += " FOR UPDATE"
    result = conn.execute(query, (code,)).fetchone()
    if not result:
        raise DomainError(404, "Cage position not found")
    return result


def divider(conn, code, lock=False):
    query = "SELECT * FROM stock_dividers WHERE code=%s"
    if lock:
        query += " FOR UPDATE"
    result = conn.execute(query, (code,)).fetchone()
    if not result:
        raise DomainError(404, "Separator stock divider not found")
    return result


def compatible(cage, panel):
    if not cage["empty_confirmed"]:
        raise DomainError(409, "Only a verified empty cage position can enter a reuse trial")
    if cage["rail_family"] != panel["rail_family"] or abs(cage["rail_width_mm"] - panel["divider_width_mm"]) > 2:
        raise DomainError(409, "Divider width or rail family does not physically fit this empty cage")


def register_divider(conn, body):
    if body.mounting_clips not in (4, 6):
        raise DomainError(422, "Divider must be one of the supported four- or six-clip configurations")
    return conn.execute(
        """
        INSERT INTO stock_dividers(code,divider_width_mm,rail_family,mounting_clips,stock_ref)
        VALUES(%s,%s,%s,%s,%s) RETURNING *
        """, (body.code, body.divider_width_mm, body.rail_family, body.mounting_clips, body.stock_ref),
    ).fetchone()



def register_position(conn, body):
    return conn.execute(
        """
        INSERT INTO cage_positions(code,room,rail_width_mm,rail_family,empty_confirmed)
        VALUES(%s,%s,%s,%s,%s) RETURNING *
        """, (body.code, body.room, body.rail_width_mm, body.rail_family, body.empty_confirmed),
    ).fetchone()
