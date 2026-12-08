"""Issue the single reuse-or-hold tag for a candidate from its current evidence.

The tag is frozen against the evidence and reference cohort that produced it.
References added later and backfilled older readings can therefore only steer
candidates that have not been tagged yet; retrying one candidate reads the stored
tag back instead of writing another.
"""
from psycopg.types.json import Jsonb

from core.errors import DomainError
from domain import bench_loads, clean_reference, sanitation_slips
from domain.cage_stock import divider
from domain.load_distribution import compare

REUSE = "reuse"
HOLD = "hold"


def frozen(conn, code):
    return conn.execute(
        "SELECT * FROM divider_reuse_decisions WHERE candidate=%s", (code,),
    ).fetchone()


def _record(conn, code, decision, reason, candidate, wipe, load, assessment, family, actor):
    written = conn.execute(
        """
        INSERT INTO divider_reuse_decisions(
            candidate,decision,reason,previous_tag,rail_family,wipe,load_id,
            assessment,reference_sha256,decided_by)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (candidate) DO NOTHING RETURNING *
        """, (code, decision, reason, candidate["previous_tag"], family,
              wipe["id"] if wipe else None, load["id"] if load else None,
              Jsonb(assessment) if assessment else None,
              assessment["reference_sha256"] if assessment else None, actor),
    ).fetchone()
    return written if written else frozen(conn, code)


def settle(conn, code, actor):
    """Compute and store this candidate's tag once; later calls return the same row."""
    existing = frozen(conn, code)
    if existing is not None:
        return existing

    candidate = conn.execute(
        "SELECT * FROM divider_candidates WHERE code=%s FOR UPDATE", (code,),
    ).fetchone()
    if candidate is None:
        raise DomainError(404, "Divider reuse candidacy record not found")
    panel = divider(conn, candidate["divider"])
    wipe = sanitation_slips.latest(conn, code)
    load = bench_loads.latest(conn, code)
    family = panel["rail_family"]

    if wipe is None or not (wipe["empty_seen"] and wipe["wipe_completed"] and wipe["rinse_completed"]):
        return _record(conn, code, HOLD, "A current empty-cage wiping and rinsing sign-off is required",
                       candidate, wipe, load, None, family, actor)
    if load is None or load["wipe"] != wipe["id"]:
        return _record(conn, code, HOLD, "A 30 N load reading after the latest wipe is required",
                       candidate, wipe, load, None, family, actor)

    history = clean_reference.rows(conn, family)
    try:
        assessment = compare(history, float(load["deflection_mm"]))
    except DomainError as exc:
        return _record(conn, code, HOLD, exc.detail, candidate, wipe, load, None, family, actor)

    # Freeze the cohort the tag was judged against, so its original basis stays
    # readable even after later reference rows join the same rail family.
    assessment["cohort"] = [
        {"reference": row["reference"], "divider_ref": row["divider_ref"],
         "deflection_mm": str(row["deflection_mm"]),
         "sanitation_batch": row["sanitation_batch"],
         "observed_at": str(row.get("observed_at"))}
        for row in history
    ]
    if assessment["finding"] == "within_reference":
        return _record(conn, code, REUSE, "Cleared the same-rail reference at the current 30 N reading",
                       candidate, wipe, load, assessment, family, actor)
    return _record(conn, code, HOLD, "Current 30 N reading falls outside the same-rail reference",
                   candidate, wipe, load, assessment, family, actor)


def read(conn, code):
    """Everything the tag was based on, kept available after later references arrive."""
    decision = frozen(conn, code)
    if decision is None:
        return None
    load = None
    if decision["load_id"]:
        load = conn.execute(
            "SELECT * FROM load_measurements WHERE id=%s", (decision["load_id"],),
        ).fetchone()
    prior_decision = prior_release = None
    if decision["previous_tag"]:
        prior_decision = conn.execute(
            "SELECT * FROM divider_reuse_decisions WHERE candidate=%s", (decision["previous_tag"],),
        ).fetchone()
        prior_release = conn.execute(
            "SELECT * FROM divider_reuse_tags WHERE candidate=%s", (decision["previous_tag"],),
        ).fetchone()
    return {"tag": decision, "load": load,
            "previous_tag": prior_decision, "previous_release": prior_release}
