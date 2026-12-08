-- A re-wiped divider returns to intake carrying the tag it was signed under.
-- The same physical board and cage position may appear in several rounds.
ALTER TABLE divider_candidates ADD COLUMN attempt_no integer NOT NULL DEFAULT 1;
ALTER TABLE divider_candidates ADD COLUMN previous_tag text;
CREATE INDEX candidate_divider_rounds ON divider_candidates(divider, attempt_no DESC, code);
CREATE INDEX candidate_position_rounds ON divider_candidates(position, attempt_no DESC, code);

-- Separate when a wipe / reading happened from when it was recorded, so a
-- backfilled older reading cannot displace the current round.
ALTER TABLE empty_wipe_slips ADD COLUMN occurred_at timestamptz NOT NULL DEFAULT now();
ALTER TABLE load_measurements ADD COLUMN occurred_at timestamptz NOT NULL DEFAULT now();
CREATE INDEX candidate_wipes_occurred ON empty_wipe_slips(candidate, occurred_at DESC, id DESC);
CREATE INDEX candidate_loads_occurred ON load_measurements(candidate, occurred_at DESC, id DESC);

-- Board identity on reference rows. The same reusable board may be measured in
-- several rounds; the cohort keeps one sample per board (its latest reading).
ALTER TABLE clean_load_references ADD COLUMN divider_ref text;
ALTER TABLE clean_load_references ADD COLUMN observed_at timestamptz NOT NULL DEFAULT now();
CREATE INDEX reference_family_board
    ON clean_load_references(rail_family, divider_ref, observed_at DESC);

-- A board that returns after re-wiping may be released into reuse again, so
-- ownership of a cage position or a divider is unique per round, not forever.
ALTER TABLE divider_reuse_tags DROP CONSTRAINT IF EXISTS divider_reuse_tags_position_key;
ALTER TABLE divider_reuse_tags DROP CONSTRAINT IF EXISTS divider_reuse_tags_divider_key;

-- One frozen reuse-or-hold tag per candidate; retries read it back, never add one.
CREATE TABLE divider_reuse_decisions (
    candidate text PRIMARY KEY REFERENCES divider_candidates(code),
    decision text NOT NULL CHECK (decision IN ('reuse', 'hold')),
    reason text NOT NULL,
    previous_tag text,
    rail_family text NOT NULL CHECK (rail_family IN ('hook', 'slide')),
    wipe bigint REFERENCES empty_wipe_slips(id),
    load_id bigint REFERENCES load_measurements(id),
    assessment jsonb,
    reference_sha256 text,
    decided_by text NOT NULL REFERENCES users(username),
    decided_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX decisions_previous ON divider_reuse_decisions(previous_tag);
