"""Typed domain models used across the planner."""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class MountType(Enum):
    UNTRACKED_TRIPOD = "untracked_tripod"
    STAR_TRACKER = "star_tracker"
    EQUATORIAL_TRACKED = "equatorial_tracked"
    ALT_AZ = "alt_az"
    INTEGRATED = "integrated"


class TargetType(Enum):
    EMISSION_NEBULA = "emission_nebula"
    REFLECTION_NEBULA = "reflection_nebula"
    GALAXY = "galaxy"
    OPEN_CLUSTER = "open_cluster"
    GLOBULAR_CLUSTER = "globular_cluster"
    PLANETARY_NEBULA = "planetary_nebula"
    PLANET = "planet"
    MOON = "moon"
    METEOR_SHOWER = "meteor_shower"
    COMET = "comet"
    DOUBLE_STAR = "double_star"
    WIDE_FIELD = "wide_field"
    UNKNOWN = "unknown"


class ExperienceLevel(Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


@dataclass
class Location:
    name: str
    lat: float
    lon: float
    elevation_m: float = 0.0
    timezone: str = "UTC"
    geocode_source: str = "user"


@dataclass
class Camera:
    model: str
    pixel_pitch_um: float
    sensor_width_mm: Optional[float] = None
    sensor_height_mm: Optional[float] = None
    full_well_e: Optional[float] = None
    read_noise_e: Optional[float] = None
    unity_gain: Optional[Any] = None
    specs_source: str = "user"
    pixel_pitch_status: str = "CONFIRMED"


@dataclass
class Telescope:
    model: str
    focal_length_mm: float
    aperture_mm: float
    focal_ratio: float


@dataclass
class Mount:
    type: MountType
    model: Optional[str] = None
    periodic_error_arcsec: Optional[float] = None
    guiding: bool = False


@dataclass
class Target:
    name: str
    catalog: str
    type: TargetType
    ra_hr: float
    dec_deg: float
    angular_size_arcmin: Optional[float] = None
    emission_type: Optional[str] = None

    @property
    def is_solar(self):
        return self.type in (TargetType.PLANET, TargetType.MOON, TargetType.COMET)


@dataclass
class Window:
    start_utc: datetime
    end_utc: datetime
    center_alt_deg: float
    center_az_deg: float
    center_moon_sep_deg: float
    duration_min: float


@dataclass
class CelestialData:
    target: Target
    transit_time_utc: Optional[datetime]
    altitude_at_transit_deg: Optional[float]
    optimal_window: Optional[Window]
    moon_phase_pct: float
    moon_above_horizon_during_window: bool
    angular_separation_at_window_center_deg: float
    filter_mode: str
    visibility: str
    priority_score: float
    priority_rank: int
    next_favorable: Optional[Dict[str, Any]] = None
    caveats: List[str] = field(default_factory=list)


@dataclass
class ConditionsScorecard:
    bortle_class: int
    bortle_source: str
    nelm_estimate_mag: float
    sky_darkness_score: float
    seeing_pickering: float
    seeing_antoniadi: str
    seeing_source: str
    seeing_score: float
    transparency_description: str
    transparency_score: float
    transparency_source: str
    jet_stream_speed_knots: Optional[float]
    jet_stream_source: str
    jet_score: float
    conditions_score: float
    conditions_rating: str
    data_mode: str
    data_age_hours: Optional[float]
    forecast_freshness: str
    session_go_recommendation: str
    caveats: List[str] = field(default_factory=list)


@dataclass
class EquipmentConfig:
    target: Target
    recommended_iso: Any
    iso_note: str
    sub_exposure_sec: float
    sub_exposure_method: str
    npf_t_max_untracked_sec: float
    npf_t_max_tracked_sec: Optional[float]
    npf_inputs: Dict[str, Any]
    filter_recommendation: str
    filter_rationale: str
    filter_available: bool
    total_integration_target_hr: float
    subs_for_target: int
    subs_available_tonight: int
    nights_to_complete: int
    stacking_method: str
    calibration_frames: Dict[str, Any]
    dithering: str
    guiding_required: bool
    guiding_note: str
    cooling_setpoint_c: Optional[float] = None
    warnings: List[str] = field(default_factory=list)


@dataclass
class QualityGateResult:
    gate: str
    passed: bool
    severity: str
    message: str


@dataclass
class Profile:
    location: Location
    equipment: Dict[str, Any]
    targets: List[Target]
    dates: List[date]
    experience_level: ExperienceLevel
    user_goals: List[str] = field(default_factory=list)


@dataclass
class ShootingPlan:
    generated_at: datetime
    location: Location
    dates: List[date]
    bortle_class: int
    session_score: float
    conditions: ConditionsScorecard
    targets: List[Dict[str, Any]]
    alternatives: List[Dict[str, Any]]
    quality_gates: List[QualityGateResult]
    caveats: List[str]
    citations: List[str]
