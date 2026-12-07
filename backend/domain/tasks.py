"""Dispatch Box-Cox deflection assessment for a named vacant fixture."""
from core.errors import DomainError
from domain.fixture_jobs import evaluate


def run(conn, kind, payload):
    if kind != "screen_empty_cage_fixture":
        raise DomainError(422, "Unknown empty-cage reuse task")
    return evaluate(conn, payload["candidate"], payload["measurement"])
