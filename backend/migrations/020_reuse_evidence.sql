CREATE TABLE divider_candidates (
    code text PRIMARY KEY,
    position text NOT NULL REFERENCES cage_positions(code),
    divider text NOT NULL REFERENCES stock_dividers(code),
    attempted_by text NOT NULL REFERENCES users(username)
);
CREATE TABLE empty_wipe_slips (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    candidate text NOT NULL REFERENCES divider_candidates(code),
    station_ref text NOT NULL UNIQUE,
    empty_seen boolean NOT NULL,
    wipe_completed boolean NOT NULL,
    rinse_completed boolean NOT NULL,
    verified_by text NOT NULL REFERENCES users(username)
);
CREATE TABLE load_measurements (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    candidate text NOT NULL REFERENCES divider_candidates(code),
    wipe bigint NOT NULL REFERENCES empty_wipe_slips(id),
    gauge_ref text NOT NULL UNIQUE,
    fixture_n integer NOT NULL CHECK(fixture_n=30),
    deflection_mm numeric(7,3) NOT NULL CHECK(deflection_mm>0),
    measured_by text NOT NULL REFERENCES users(username)
);
CREATE INDEX candidate_wipes ON empty_wipe_slips(candidate,id DESC);
CREATE INDEX candidate_loads ON load_measurements(candidate,id DESC);
