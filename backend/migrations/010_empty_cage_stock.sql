CREATE TABLE cage_positions (
    code text PRIMARY KEY,
    room text NOT NULL,
    rail_width_mm integer NOT NULL CHECK(rail_width_mm BETWEEN 150 AND 1200),
    rail_family text NOT NULL CHECK(rail_family IN ('hook','slide')),
    empty_confirmed boolean NOT NULL
);
CREATE TABLE stock_dividers (
    code text PRIMARY KEY,
    divider_width_mm integer NOT NULL CHECK(divider_width_mm BETWEEN 150 AND 1200),
    rail_family text NOT NULL CHECK(rail_family IN ('hook','slide')),
    mounting_clips integer NOT NULL CHECK(mounting_clips IN (4,6)),
    stock_ref text NOT NULL UNIQUE
);
CREATE TABLE clean_load_references (
    reference text PRIMARY KEY,
    rail_family text NOT NULL CHECK(rail_family IN ('hook','slide')),
    fixture_n integer NOT NULL CHECK(fixture_n=30),
    deflection_mm numeric(7,3) NOT NULL CHECK(deflection_mm>0),
    sanitation_batch text NOT NULL
);
