CREATE TABLE divider_reuse_tags (
    candidate text PRIMARY KEY REFERENCES divider_candidates(code),
    position text NOT NULL UNIQUE REFERENCES cage_positions(code),
    divider text NOT NULL UNIQUE REFERENCES stock_dividers(code),
    load_id bigint NOT NULL REFERENCES load_measurements(id),
    project_job bigint NOT NULL REFERENCES jobs(id),
    front_clips integer NOT NULL CHECK(front_clips BETWEEN 1 AND 4),
    back_clips integer NOT NULL CHECK(back_clips BETWEEN 1 AND 4),
    bin_tag text NOT NULL UNIQUE,
    signed_by text NOT NULL REFERENCES users(username),
    signed_at timestamptz NOT NULL DEFAULT now()
);
