"""Tests for the frozen reuse-or-hold tag: one per candidate, based on current evidence."""
import pytest

from domain import reuse_decisions
from tests.fakes import CANDIDATE, FakeConn, load_row, panel, wipe_row

GOOD_HISTORY = [
    {"reference": f"H-{i:02}", "divider_ref": f"REF-DIV-{i:02}", "rail_family": "hook",
     "sanitation_batch": f"WIPE-B{i % 3}", "observed_at": None,
     "deflection_mm": 1.2 + .04 * i} for i in range(36)
]


@pytest.fixture
def wired(monkeypatch):
    state = {"existing": None, "history": GOOD_HISTORY}

    def fake_frozen(_conn, _code):
        return state["existing"]

    monkeypatch.setattr(reuse_decisions, "frozen", fake_frozen)
    monkeypatch.setattr(reuse_decisions, "divider", lambda _conn, _code: panel())
    monkeypatch.setattr(reuse_decisions.sanitation_slips, "latest", lambda _conn, _code: state["wipe"])
    monkeypatch.setattr(reuse_decisions.bench_loads, "latest", lambda _conn, _code: state["load"])
    monkeypatch.setattr(reuse_decisions.clean_reference, "rows",
                        lambda _conn, _family: state["history"])
    return state


def run(state, monkeypatch=None):
    conn = FakeConn(CANDIDATE, state["wipe"], state["load"], state["history"], state["existing"])
    row = reuse_decisions.settle(conn, CANDIDATE["code"], "admin")
    state["existing"] = row
    return row


def test_clean_board_within_reference_gets_reuse_tag(wired, monkeypatch):
    wired.update(wipe=wipe_row(), load=load_row())
    row = run(wired, monkeypatch)
    assert row["decision"] == "reuse"
    assert row["previous_tag"] == "CAND-1"
    assert row["reference_sha256"]
    assert row["assessment"]["finding"] == "within_reference"


def test_missing_rinse_holds_instead_of_blocking(wired, monkeypatch):
    wired.update(wipe={"id": 11, "empty_seen": True, "wipe_completed": True, "rinse_completed": False},
                 load=load_row())
    row = run(wired, monkeypatch)
    assert row["decision"] == "hold"
    assert row["reason"].startswith("A current empty-cage wiping")


def test_reading_before_latest_wipe_holds(wired, monkeypatch):
    wired.update(wipe=wipe_row(), load=load_row(wipe=99))
    row = run(wired, monkeypatch)
    assert row["decision"] == "hold"
    assert "after the latest wipe" in row["reason"]


def test_out_of_reference_reading_is_held_not_released(wired, monkeypatch):
    wired.update(wipe=wipe_row(), load={"id": 22, "wipe": 11, "deflection_mm": 8.0})
    row = run(wired, monkeypatch)
    assert row["decision"] == "hold"


def test_tag_freezes_the_cohort_it_was_judged_against(wired, monkeypatch):
    wired.update(wipe=wipe_row(), load=load_row())
    row = run(wired, monkeypatch)
    assert row["assessment"]["cohort"]
    assert len(row["assessment"]["cohort"]) == len(wired["history"])
    assert row["assessment"]["cohort"][0]["reference"] == wired["history"][0]["reference"]


def test_retry_reads_the_same_tag_and_never_inserts_another(wired, monkeypatch):
    wired.update(wipe=wipe_row(), load=load_row())
    first = run(wired, monkeypatch)
    conn = FakeConn(CANDIDATE, wired["wipe"], wired["load"], wired["history"], wired["existing"])
    second = reuse_decisions.settle(conn, CANDIDATE["code"], "operator")
    assert second == first
    assert conn.inserts == []


def test_untagged_candidate_still_evaluates_after_references_arrive(wired, monkeypatch):
    wired.update(wipe=wipe_row(), load=load_row())
    wired["history"] = GOOD_HISTORY + [
        {"reference": f"H-NEW-{i}", "divider_ref": f"REF-NEW-{i}", "rail_family": "hook",
         "sanitation_batch": "WIPE-B9", "observed_at": None,
         "deflection_mm": 1.3 + .03 * i} for i in range(6)
    ]
    conn = FakeConn(CANDIDATE, wired["wipe"], wired["load"], wired["history"])
    row = reuse_decisions.settle(conn, CANDIDATE["code"], "admin")
    assert row["decision"] == "reuse"
    assert len(conn.inserts) == 1


def test_reference_shortage_fails_closed_as_hold(wired, monkeypatch):
    wired.update(wipe=wipe_row(), load=load_row())
    wired["history"] = GOOD_HISTORY[:10]
    conn = FakeConn(CANDIDATE, wired["wipe"], wired["load"], wired["history"])
    row = reuse_decisions.settle(conn, CANDIDATE["code"], "admin")
    assert row["decision"] == "hold"
    assert "18 varied" in row["reason"]
