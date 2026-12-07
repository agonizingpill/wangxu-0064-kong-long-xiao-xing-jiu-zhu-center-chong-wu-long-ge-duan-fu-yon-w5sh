"""Inputs for vacant cage positions, dry load tests and clean stock tags."""
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Key = Annotated[str, Field(min_length=2, max_length=54, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]+$")]
Deflection = Annotated[float, Field(gt=0, le=25, multiple_of=.001)]


class RailFamily(StrEnum):
    HOOK = "hook"
    SLIDE = "slide"


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CageInput(Input):
    code: Key
    room: str = Field(min_length=3, max_length=100)
    rail_width_mm: int = Field(ge=150, le=1200)
    rail_family: RailFamily
    empty_confirmed: bool


class DividerInput(Input):
    code: Key
    divider_width_mm: int = Field(ge=150, le=1200)
    rail_family: RailFamily
    mounting_clips: int = Field(ge=4, le=6)
    stock_ref: Key


class CandidateInput(Input):
    code: Key
    position: Key
    divider: Key


class WipeInput(Input):
    station_ref: Key
    empty_seen: bool
    wipe_completed: bool
    rinse_completed: bool


class LoadInput(Input):
    gauge_ref: Key
    fixture_n: Literal[30]
    deflection_mm: Deflection


class ReferenceInput(Input):
    reference: Key
    rail_family: RailFamily
    deflection_mm: Deflection
    sanitation_batch: Key


class ReleaseInput(Input):
    job_id: int = Field(gt=0)
    bin_tag: Key
    front_clips: int = Field(ge=1, le=4)
    back_clips: int = Field(ge=1, le=4)
