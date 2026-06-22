"""Astrophotography Planner — production-grade planning engine.

The package turns observer location, equipment, target list and candidate dates
into a professional, evidence-based shooting plan.  It is intentionally
offline-first: real-time data sources can be plugged in by supplying provider
objects, but every calculation also works with built-in fallbacks.
"""

from .models import (
    Camera,
    CelestialData,
    ConditionsScorecard,
    EquipmentConfig,
    ExperienceLevel,
    Location,
    Mount,
    MountType,
    Profile,
    QualityGateResult,
    ShootingPlan,
    Target,
    TargetType,
    Telescope,
    Window,
)
from .planner import build_plan
from .intake import validate_profile

__all__ = [
    "Camera",
    "CelestialData",
    "ConditionsScorecard",
    "EquipmentConfig",
    "ExperienceLevel",
    "Location",
    "Mount",
    "MountType",
    "Profile",
    "QualityGateResult",
    "ShootingPlan",
    "Target",
    "TargetType",
    "Telescope",
    "Window",
    "build_plan",
    "validate_profile",
]

__version__ = "1.0.0"
