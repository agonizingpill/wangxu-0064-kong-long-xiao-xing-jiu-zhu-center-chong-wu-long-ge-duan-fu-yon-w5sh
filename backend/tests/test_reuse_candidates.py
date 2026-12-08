"""Enrollment tests: a re-wiped board may return, and a repeated submit is one trial."""
from domain import reuse_candidates


class Result:
    def __init__(self, row):
        self._row = row

    def fetchone(self):
        return self._row


class EnrollConn:
    def __init__(self, *, existing=None, pending=None, previous=None, rounds=0):
        self.existing = existing
        self.pending = pending
        self.previous = previous
        self.rounds = rounds
        self.insert = None

    def execute(self, sql, params=None):
        text = " ".join(sql.split())
        if text.startswith("SELECT * FROM divider_candidates WHERE code=%s"):
            return Result(self.existing)
        if "FROM divider_candidates c WHERE (c.position=%s OR c.divider=%s)" in text:
            return Result(self.pending)
        if "FROM divider_reuse_tags t" in text and "UNION ALL" in text:
            return Result(self.previous)
        if text.startswith("SELECT coalesce(max(attempt_no), 0)"):
            return Result({"n": self.rounds})
        if "INSERT INTO divider_candidates" in text:
            code, position, divider, actor, attempt, previous = params
            self.insert = {"code": code, "position": position, "divider": divider,
                           "attempted_by": actor, "attempt_no": attempt, "previous_tag": previous}
            return Result(self.insert)
        raise AssertionError(f"unexpected SQL: {text[:60]}")


BODY = type("Body", (), {"code": "CAND-R2", "position": "LH-CAGE-01", "divider": "DIV-A390"})()


def wire(monkeypatch):
    monkeypatch.setattr(reuse_candidates, "position", lambda *_a, **_k: {"empty_confirmed": True})
    monkeypatch.setattr(reuse_candidates, "divider", lambda *_a, **_k: {"rail_family": "hook"})
    monkeypatch.setattr(reuse_candidates, "compatible", lambda *_a, **_k: None)


def test_repeated_submit_returns_the_same_dossier_instead_of_a_second_one(monkeypatch):
    wire(monkeypatch)
    same = {"code": "CAND-R2", "position": "LH-CAGE-01", "divider": "DIV-A390", "attempt_no": 2}
    conn = EnrollConn(existing=same)
    assert reuse_candidates.enroll(conn, BODY, "operator") == same
    assert conn.insert is None


def test_reused_code_for_another_board_is_rejected(monkeypatch):
    wire(monkeypatch)
    other = {"code": "CAND-R2", "position": "LH-CAGE-02", "divider": "DIV-B398", "attempt_no": 3}
    conn = EnrollConn(existing=other)
    conn.insert = None
    try:
        reuse_candidates.enroll(conn, BODY, "operator")
    except Exception as exc:  # DomainError
        assert getattr(exc, "status", None) == 409
    else:
        raise AssertionError("expected the code clash to be rejected")


def test_re_wiped_board_opens_a_new_round_and_links_the_previous_tag(monkeypatch):
    wire(monkeypatch)
    conn = EnrollConn(previous={"candidate": "CAND-1"}, rounds=1)
    row = reuse_candidates.enroll(conn, BODY, "operator")
    assert row["attempt_no"] == 2
    assert row["previous_tag"] == "CAND-1"


def test_pending_trial_on_the_same_board_is_still_blocked(monkeypatch):
    wire(monkeypatch)
    conn = EnrollConn(pending={"code": "OTHER"})
    try:
        reuse_candidates.enroll(conn, BODY, "operator")
    except Exception as exc:
        assert getattr(exc, "status", None) == 409
    else:
        raise AssertionError("a pending untagged dossier must block a second one")
