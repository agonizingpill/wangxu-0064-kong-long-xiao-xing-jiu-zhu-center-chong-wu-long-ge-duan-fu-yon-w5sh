"""Collect independent vacated-fixture evidence and issue the reuse-or-hold tag."""
from fastapi import APIRouter, Depends, Response

from core.access import allow
from core.db import transaction
from domain import bench_loads, bin_releases, fixture_jobs, reuse_candidates, reuse_decisions, sanitation_slips
from domain.contracts import CandidateInput, LoadInput, ReleaseInput, WipeInput

router = APIRouter(tags=["隔断试装、擦拭和复用签"])


@router.post("/divider-candidates", status_code=201)
def start(body: CandidateInput, response: Response, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        before = reuse_candidates.get_optional(conn, body.code)
        row = reuse_candidates.enroll(conn, body, actor["username"])
    response.status_code = 201 if before is None else 200
    return row


@router.get("/divider-candidates/{code}")
def evidence(code: str, _actor=Depends(allow())):
    with transaction() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return {"candidate": reuse_candidates.get(conn, code),
                "sanitation": sanitation_slips.latest(conn, code),
                "test_load": bench_loads.latest(conn, code),
                "tag": reuse_decisions.read(conn, code),
                "release": bin_releases.read(conn, code)}


@router.post("/divider-candidates/{code}/wipe-slips", status_code=201)
def wipe(code: str, body: WipeInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return sanitation_slips.confirm(conn, code, body, actor["username"])


@router.post("/divider-candidates/{code}/bench-loads", status_code=201)
def load(code: str, body: LoadInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return bench_loads.measure(conn, code, body, actor["username"])


@router.post("/divider-candidates/{code}/distribution-screen", status_code=202)
def screen(code: str, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return fixture_jobs.submit(conn, code)


@router.post("/divider-candidates/{code}/reuse-tag")
def tag(code: str, response: Response, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        existing = reuse_decisions.frozen(conn, code)
        row = reuse_decisions.settle(conn, code, actor["username"])
    response.status_code = 200 if existing else 201
    return row


@router.get("/divider-candidates/{code}/reuse-tag")
def read_tag(code: str, _actor=Depends(allow())):
    with transaction() as conn:
        return reuse_decisions.read(conn, code)


@router.post("/divider-candidates/{code}/reuse-release", status_code=201)
def sign(code: str, body: ReleaseInput, actor=Depends(allow("admin"))):
    with transaction() as conn:
        return bin_releases.release(conn, code, body, actor["username"])
