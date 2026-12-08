"""Expose empty cage positions, panel stock and reference fixtures."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import cage_stock, clean_reference
from domain.contracts import CageInput, DividerInput, RailFamily, ReferenceInput

router = APIRouter(tags=["空笼物资和已清洁参考"])


@router.get("/cage-divider-stock")
def inventory(_actor=Depends(allow())):
    with transaction() as conn:
        return {"cages": conn.execute("SELECT * FROM cage_positions ORDER BY code LIMIT 100").fetchall(),
                "dividers": conn.execute("SELECT * FROM stock_dividers ORDER BY code LIMIT 100").fetchall()}


@router.post("/cage-positions", status_code=201)
def cage(body: CageInput, _actor=Depends(allow("admin"))):
    with transaction() as conn:
        return cage_stock.register_position(conn, body)


@router.post("/stock-dividers", status_code=201)
def divider(body: DividerInput, _actor=Depends(allow("admin"))):
    with transaction() as conn:
        return cage_stock.register_divider(conn, body)


@router.get("/clean-load-references/{family}")
def reference(family: RailFamily, _actor=Depends(allow())):
    with transaction() as conn:
        history = clean_reference.rows(conn, family)
        return {"references": history, "cohort_sha256": clean_reference.fingerprint(history)}


@router.post("/clean-load-references", status_code=201)
def refer(body: ReferenceInput, _actor=Depends(allow("admin"))):
    with transaction() as conn:
        return clean_reference.add(conn, body)
