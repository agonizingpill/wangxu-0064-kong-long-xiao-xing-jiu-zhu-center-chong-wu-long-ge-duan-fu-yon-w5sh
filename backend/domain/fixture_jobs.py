"""Run a same-rail characterization for the latest clean measurement."""
from core.errors import DomainError
from core.jobs import enqueue
from domain.bench_loads import latest
from domain.cage_stock import divider
from domain.clean_reference import rows
from domain.load_distribution import compare
from domain.reuse_candidates import editable
from domain.sanitation_slips import require


def evidence(conn, code):
    candidate = editable(conn, code)
    wipe = require(conn, code)
    hold = latest(conn, code)
    if not hold or hold["wipe"] != wipe["id"]:
        raise DomainError(409, "Current 30 N load requires a measurement after the latest wipe")
    return candidate, wipe, hold


def submit(conn, code):
    _, _, measured = evidence(conn, code)
    return enqueue(conn, "screen_empty_cage_fixture", {"candidate": code, "measurement": measured["id"]})


def evaluate(conn, code, expected):
    candidate, _, measured = evidence(conn, code)
    if measured["id"] != expected:
        raise DomainError(409, "A newer current reading replaced the queued evidence")
    panel = divider(conn, candidate["divider"])
    # The cohort keeps one point per board, so a board remeasured in several
    # rounds cannot count as several independent samples.
    assessment = compare(rows(conn, panel["rail_family"]), float(measured["deflection_mm"]))
    return {"candidate": code, "measurement": expected, "rail_family": panel["rail_family"], **assessment}
