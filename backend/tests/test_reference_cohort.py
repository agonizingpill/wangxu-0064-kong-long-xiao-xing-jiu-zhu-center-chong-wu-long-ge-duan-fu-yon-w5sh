"""Pure cohort de-duplication for same-rail reference readings."""
from datetime import datetime, timedelta, timezone

from domain.clean_reference import cohort

NOW = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)


def row(reference, board, days_ago, mm):
    return {"reference": reference, "divider_ref": board,
            "observed_at": NOW - timedelta(days=days_ago), "deflection_mm": mm,
            "rail_family": "hook"}


def test_same_board_across_rounds_counts_once_at_its_latest_reading():
    records = [row("R-01", "DIV-A", 9, 2.0), row("R-02", "DIV-A", 2, 1.7)]
    kept = cohort(records)
    assert [item["reference"] for item in kept] == ["R-02"]


def test_backfilled_older_reading_never_replaces_the_current_sample():
    records = [row("R-02", "DIV-A", 2, 1.7), row("R-00", "DIV-A", 20, 9.9)]
    kept = cohort(records)
    assert [item["reference"] for item in kept] == ["R-02"]


def test_distinct_boards_stay_separate_samples():
    records = [row("R-01", "DIV-A", 4, 1.8), row("R-02", "DIV-B", 3, 1.9)]
    assert len(cohort(records)) == 2


def test_identityless_legacy_rows_each_count_once():
    records = [row("OLD-1", None, 5, 1.8), row("OLD-2", None, 5, 1.8)]
    assert len(cohort(records)) == 2
