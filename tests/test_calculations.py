
"""Unit tests for the core analytical formulas."""

import math

import pytest

from astrophotography_planner.celestial import angular_separation
from astrophotography_planner.conditions import jet_stream_score, nelm_from_bortle
from astrophotography_planner.constants import filter_bucket, moon_threshold
from astrophotography_planner.equipment import (
    filter_recommendation,
    guiding_required,
    npf_t_max_untracked,
    pixel_scale_arcsec,
)
from astrophotography_planner.intake import resolve_camera, resolve_target, validate_profile
from astrophotography_planner.models import TargetType


def test_npf_reference_sony_a7riv_50mm():
    # Reference table: Sony A7R IV 3.76 µm, 50 mm, dec 0° -> 2.6 s
    t = npf_t_max_untracked(3.76, 50.0, 0.0)
    assert pytest.approx(t, rel=0.05) == 2.6


def test_npf_reference_canon_6d_24mm():
    # Canon 6D 6.54 µm, 24 mm, dec 30° -> 11.1 s
    t = npf_t_max_untracked(6.54, 24.0, 30.0)
    assert pytest.approx(t, rel=0.05) == 11.1


def test_npf_reference_nikon_d3400_50mm():
    # Nikon D3400 3.92 µm, 50 mm, dec 0° -> 2.74 s (published table value was inconsistent)
    t = npf_t_max_untracked(3.92, 50.0, 0.0)
    assert pytest.approx(t, rel=0.05) == 2.74


def test_bortle_nelm_midpoints():
    assert pytest.approx(nelm_from_bortle(2), abs=0.1) == 7.3
    assert pytest.approx(nelm_from_bortle(6), abs=0.1) == 5.3
    assert pytest.approx(nelm_from_bortle(9), abs=0.1) == 3.75


def test_filter_bucket_mapping():
    assert filter_bucket(3) == 0
    assert filter_bucket(5) == 1
    assert filter_bucket(8) == 2


def test_moon_thresholds():
    assert moon_threshold(80, narrowband=False) == 60.0
    assert moon_threshold(80, narrowband=True) == 25.0
    assert moon_threshold(30, narrowband=False) == 35.0
    assert moon_threshold(10, narrowband=True) == 10.0


def test_angular_separation_same_point():
    assert angular_separation(12.0, 30.0, 12.0, 30.0) == 0.0


def test_angular_separation_90_degrees():
    # RA difference of 6h at equator = 90°
    assert pytest.approx(angular_separation(0.0, 0.0, 6.0, 0.0), abs=0.1) == 90.0


def test_pixel_scale_saturn_c8():
    # ZWO ASI290MM 2.9 µm on C8 2032 mm = ~0.295"/px
    assert pytest.approx(pixel_scale_arcsec(2.9, 2032.0), abs=0.01) == 0.295


def test_guiding_thresholds():
    assert guiding_required(300, 60)[0] is False
    assert guiding_required(400, 61)[0] is True
    assert guiding_required(500, 180)[0] is True


def test_filter_recommendation_emission_bortle9():
    target = resolve_target(name="Eagle Nebula", catalog="M16")
    rec, rationale, available = filter_recommendation(target, 9, ["Ha 7nm"])
    assert "narrowband" in rec.lower() or "Ha" in rec


def test_filter_recommendation_galaxy_bortle3():
    target = resolve_target(name="Andromeda Galaxy", catalog="M31")
    rec, _, _ = filter_recommendation(target, 3, [])
    assert "broadband" in rec.lower()


def test_profile_validation_minimal():
    raw = {
        "location": {"lat": 35.2, "lon": -111.65},
        "equipment": {
            "camera": "ZWO ASI2600MC",
            "telescope": "Orion 80ED",
            "mount": "equatorial tracked",
            "filters": ["Ha 7nm"],
        },
        "targets": ["M16"],
        "dates": ["2026-07-15"],
    }
    profile = validate_profile(raw)
    assert profile.location.lat == 35.2
    assert profile.equipment["camera"].model == "ZWO ASI2600MC"
    assert profile.equipment["telescope"].focal_length_mm == 480
    assert profile.targets[0].catalog == "M16"


def test_profile_validation_missing_camera_fails():
    raw = {
        "location": {"lat": 0, "lon": 0},
        "equipment": {"telescope": {"focal_length_mm": 100}},
        "targets": ["M42"],
        "dates": ["2026-07-15"],
    }
    with pytest.raises(Exception):
        validate_profile(raw)
