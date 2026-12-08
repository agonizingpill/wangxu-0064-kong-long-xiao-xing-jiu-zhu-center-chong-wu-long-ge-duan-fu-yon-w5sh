"""Prepare Luhua's vacated (or held) fixtures and reference divider measurements."""
from random import Random


def seed(conn):
    conn.execute(
        """
        INSERT INTO cage_positions(code,room,rail_width_mm,rail_family,empty_confirmed) VALUES
          ('LH-CAGE-01','芦花救助站后区空位',390,'hook',true),
          ('LH-CAGE-02','芦花救助站后区空位',398,'slide',true),
          ('LH-CAGE-HOLD','芦花救助站暂缓区',390,'hook',false) ON CONFLICT(code) DO NOTHING
        """
    )
    conn.execute(
        """
        INSERT INTO stock_dividers(code,divider_width_mm,rail_family,mounting_clips,stock_ref) VALUES
          ('DIV-A390',390,'hook',4,'DIV-RACK-48'),('DIV-B398',398,'slide',6,'DIV-RACK-55'),
          ('DIV-W410',410,'hook',4,'DIV-RACK-62') ON CONFLICT(code) DO NOTHING
        """
    )
    rng = Random(6403)
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO clean_load_references(reference,rail_family,fixture_n,deflection_mm,sanitation_batch,divider_ref)
            VALUES(%s,%s,30,%s,%s,%s) ON CONFLICT(reference) DO NOTHING
            """,
            [
                (f"{rail.upper()}-REF-{ix:02}", rail, round(1.15 + shift + rng.lognormvariate(-.17, .24), 3),
                 f"WIPE-B{ix % 3}", f"REF-DIV-{rail.upper()}-{ix:02}")
                for rail, shift in (("hook", 0), ("slide", .3)) for ix in range(36)
            ],
        )
