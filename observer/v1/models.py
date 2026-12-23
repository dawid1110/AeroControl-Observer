from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime

class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Fix(Contract):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    accuracy_m: float = Field(ge=0)
    observed_at: AwareDatetime
    source: Literal['gps','ha','static','demo']
    elevation_m: float | None = None
    elevation_ref: Literal['msl','ellipsoid','unknown'] = 'unknown'

class Sector(Contract):
    id: str
    start_deg: float = Field(ge=0, lt=360)
    end_deg: float = Field(ge=0, lt=360)
    full_circle: bool = False
    max_distance_m: float = Field(gt=0)
    max_height_m: float | None = None
    min_elevation_deg: float = Field(default=0, ge=-90, le=90)

class Location(Contract):
    id: str
    name: str
    kind: Literal['profile','static','follow_me']
    fix: Fix
    sectors: list[Sector] = Field(default_factory=list)

class Aircraft(Contract):
    id: str
    callsign: str | None = None
    registration: str | None = None
    type_code: str | None = None
    operator: str | None = None
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    altitude_m: float | None = None
    alt_ref: Literal['msl','ellipsoid','barometric','unknown'] = 'unknown'
    speed_mps: float | None = Field(default=None, ge=0)
    track_deg: float | None = Field(default=None, ge=0, lt=360)
    observed_at: AwareDatetime
    source: str

class SpottingRule(Contract):
    id: str
    priority: int = 0
    type_code: str | None = None
    category: str | None = None
    operator: str | None = None
    registration: str | None = None
    callsign: str | None = None
    lead_s: int = Field(ge=0)
    max_distance_m: float = Field(gt=0)
    max_height_m: float | None = None

class Prediction(Contract):
    aircraft_id: str
    location_id: str
    sector_id: str
    state: Literal['forecast','in_sector','invalid','unknown']
    entry_at: AwareDatetime | None = None
    exit_at: AwareDatetime | None = None
    cpa_m: float | None = Field(default=None, ge=0)
    slant_m: float | None = Field(default=None, ge=0)
    bearing_deg: float | None = Field(default=None, ge=0, lt=360)
    elevation_deg: float | None = Field(default=None, ge=-90, le=90)
    uncertainty_s: float | None = Field(default=None, ge=0)
    source_age_s: float = Field(ge=0)

class Weather(Contract):
    location_id: str
    observed_at: AwareDatetime | None = None
    source: str | None = None
    visibility_m: float | None = Field(default=None, ge=0)
    cloud_base_m: float | None = Field(default=None, ge=0)
    rating: Literal['good','limited','poor','night','unknown'] = 'unknown'
    reasons: list[str] = Field(default_factory=list)

class Observation(Contract):
    id: str
    aircraft_id: str
    location_id: str
    observed_at: AwareDatetime
    confirmed: bool = False
    notes: str | None = None

class Alert(Contract):
    event_id: str
    encounter_id: str
    aircraft_id: str
    location_id: str
    sector_id: str
    recipient_id: str
    stage: Literal['early','go_now','entered','cancelled']
    revision: int = Field(ge=0)
    created_at: AwareDatetime
    expires_at: AwareDatetime
    state: Literal['demo'] = 'demo'
    prediction: Prediction

class Snapshot(Contract):
    schema_version: Literal[1] = 1
    mode: Literal['demo'] = 'demo'
    stream_id: str
    sequence: int = Field(ge=0)
    generated_at: AwareDatetime
    aircraft: list[Aircraft] = Field(default_factory=list)
    predictions: list[Prediction] = Field(default_factory=list)
    locations: list[Location] = Field(default_factory=list)

class Delta(Contract):
    schema_version: Literal[1] = 1
    mode: Literal['demo'] = 'demo'
    stream_id: str
    base_sequence: int = Field(ge=0)
    sequence: int = Field(ge=1)
    upsert: list[Aircraft] = Field(default_factory=list)
    remove: list[str] = Field(default_factory=list)
