"""Sign a reusable empty kit after latest fit, sanitation, load and clip evidence."""
from core.errors import DomainError
from domain.cage_stock import compatible, divider, position
from domain.hardware_parts import verify_clips
from domain.reuse_candidates import get
from domain.reuse_decisions import REUSE, frozen


def _row(conn, table, row_id):
    return conn.execute(f"SELECT * FROM {table} WHERE id=%s", (row_id,)).fetchone()


def release(conn, code, request, actor):
    existing = read(conn, code)
    if existing:
        # One physical release per candidate; a retry reads the signed tag back.
        return existing
    record = get(conn, code)
    # The reuse tag froze its wipe and reading when it was issued. Later appended
    # references or a late-arriving older reading cannot reopen a tagged board.
    decision = frozen(conn, code)
    if decision is None or decision["decision"] != REUSE:
        raise DomainError(409, "A reuse tag clearing the same-rail reference is required first")
    wipe = _row(conn, "empty_wipe_slips", decision["wipe"])
    load = _row(conn, "load_measurements", decision["load_id"])
    if not wipe or not load or load["wipe"] != wipe["id"]:
        raise DomainError(409, "The reuse tag's wiping and load evidence is incomplete")
    cage = position(conn, record["position"], lock=True)
    panel = divider(conn, record["divider"], lock=True)
    compatible(cage, panel)
    verify_clips(panel, request)
    if wipe["verified_by"] == actor or load["measured_by"] == actor:
        raise DomainError(409, "Independent supervisor must sign the physical reuse check")
    job = conn.execute("SELECT kind,status,result FROM jobs WHERE id=%s", (request.job_id,)).fetchone()
    if not job or job["kind"] != "screen_empty_cage_fixture" or job["status"] != "succeeded":
        raise DomainError(409, "A completed cleaned-fixture assessment is required")
    result = job["result"]
    if result["candidate"] != code or result["measurement"] != load["id"]:
        raise DomainError(409, "The submitted assessment does not match this tag's reading")
    return conn.execute(
        """
        INSERT INTO divider_reuse_tags(candidate,position,divider,load_id,project_job,front_clips,back_clips,bin_tag,signed_by)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
        """, (code, cage["code"], panel["code"], load["id"], request.job_id,
              request.front_clips, request.back_clips, request.bin_tag, actor),
    ).fetchone()


def read(conn, code):
    return conn.execute("SELECT * FROM divider_reuse_tags WHERE candidate=%s", (code,)).fetchone()
