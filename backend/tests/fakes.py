"""Fake connection seams that let reuse_decisions.settle run without PostgreSQL."""
from datetime import datetime, timezone


class Result:
    def __init__(self, row):
        self._row = row

    def fetchone(self):
        return self._row


class FakeConn:
    def __init__(self, candidate, wipe, load, cohort, existing=None):
        self.candidate = candidate
        self.wipe = wipe
        self.load = load
        self.cohort = cohort
        self.existing = existing
        self.inserts = []

    def execute(self, sql, params=None):
        text = " ".join(sql.split())
        if "FROM divider_reuse_decisions WHERE candidate=%s" in text:
            return Result(self.existing)
        if "FROM divider_candidates WHERE code=%s FOR UPDATE" in text:
            return Result(self.candidate)
        if "INSERT INTO divider_reuse_decisions" in text:
            self.inserts.append(params)
            if self.existing is not None:
                return Result(None)  # ON CONFLICT DO NOTHING -> read stored row next
            (code, decision, reason, previous, family, wipe_id, load_id,
             assessment, sha, actor) = params
            assessment_raw = assessment.obj if hasattr(assessment, "obj") else assessment
            self.existing = {"candidate": code, "decision": decision, "reason": reason,
                             "previous_tag": previous, "rail_family": family, "wipe": wipe_id,
                             "load_id": load_id, "assessment": assessment_raw,
                             "reference_sha256": sha, "decided_by": actor,
                             "decided_at": datetime.now(timezone.utc)}
            return Result(dict(self.existing))
        raise AssertionError(f"unexpected SQL: {text[:60]}")


def wipe_row(ok=True):
    return {"id": 11, "empty_seen": ok, "wipe_completed": ok, "rinse_completed": ok}


def load_row(wipe=11, mm=1.8):
    return {"id": 21, "wipe": wipe, "deflection_mm": mm}


def panel():
    return {"code": "DIV-A390", "rail_family": "hook", "mounting_clips": 4}


CANDIDATE = {"code": "CAND-2", "position": "LH-CAGE-01", "divider": "DIV-A390",
             "attempt_no": 2, "previous_tag": "CAND-1", "attempted_by": "operator"}

COMPARE_HISTORY = [
    {"reference": f"H-{i:02}", "divider_ref": f"REF-DIV-{i:02}", "rail_family": "hook",
     "sanitation_batch": f"WIPE-B{i % 3}", "observed_at": None,
     "deflection_mm": 1.2 + .04 * i} for i in range(36)
]
