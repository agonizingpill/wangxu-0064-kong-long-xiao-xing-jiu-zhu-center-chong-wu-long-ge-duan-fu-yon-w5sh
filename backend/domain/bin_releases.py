"""Sign a reusable empty kit after latest fit, sanitation, load and clip evidence."""
from core.errors import DomainError
from domain.cage_stock import compatible, divider, position
from domain.clean_reference import fingerprint, rows
from domain.fixture_jobs import evidence
from domain.hardware_parts import verify_clips


def release(conn, code, request, actor):
    record, wipe, load = evidence(conn, code)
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
    if result["candidate"] != code or result["measurement"] != load["id"] or result["finding"] != "within_reference":
        raise DomainError(409, "Current divider load did not clear the same-rail reference")
    if result["reference_sha256"] != fingerprint(rows(conn, panel["rail_family"])):
        raise DomainError(409, "Clean load reference cohort changed after qualification")
    return conn.execute(
        """
        INSERT INTO divider_reuse_tags(candidate,position,divider,load_id,project_job,front_clips,back_clips,bin_tag,signed_by)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
        """, (code, cage["code"], panel["code"], load["id"], request.job_id,
              request.front_clips, request.back_clips, request.bin_tag, actor),
    ).fetchone()


def read(conn, code):
    return conn.execute("SELECT * FROM divider_reuse_tags WHERE candidate=%s", (code,)).fetchone()
