
"""End-to-end scenario tests matching tests/test-scenarios.md."""

import json
from datetime import date

import pytest

from astrophotography_planner import build_plan


def _load(json_str: str):
    return json.loads(json_str)


def test_scenario_1_milky_way_dark_sky():
    raw = _load("""
    {
      "location": {"name": "Chaco Culture National Historical Park, NM", "lat": 36.06, "lon": -107.88, "elevation_m": 1938},
      "equipment": {
        "camera": "Sony A7III",
        "telescope": "Samyang 135mm f/2",
        "mount": "untracked tripod",
        "filters": []
      },
      "targets": ["Milky Way Galactic Core"],
      "dates": ["2026-07-15"],
      "experience_level": "intermediate"
    }
    """)
    plan = build_plan(raw)
    assert plan.bortle_class == 2
    assert plan.conditions.sky_darkness_score >= 7.5
    target = plan.targets[0]
    assert target["camera_settings"]["sub_exposure_sec"] >= 10.0
    assert target["camera_settings"]["sub_exposure_sec"] <= 30.0
    assert target["camera_settings"]["recommended_iso"] in (1600, 3200, "ISO 1600", "ISO 3200")
    assert "No filter" in target["camera_settings"]["filter"] or target["camera_settings"]["filter"] == "No filter"
    assert target["camera_settings"]["guiding_required"] is False


def test_scenario_2_saturn_planetary():
    raw = _load("""
    {
      "location": {"name": "Naperville, IL", "lat": 41.77, "lon": -88.15, "elevation_m": 210},
      "equipment": {
        "camera": "ZWO ASI290MM",
        "telescope": "Celestron EdgeHD 8\\\"",
        "mount": "equatorial tracked",
        "filters": ["R", "G", "B", "IR-pass 685nm"]
      },
      "targets": ["Saturn"],
      "dates": ["2026-08-20"],
      "experience_level": "advanced"
    }
    """)
    plan = build_plan(raw)
    assert plan.bortle_class == 6
    target = plan.targets[0]
    assert target["type"] == "planet"
    # Planetary mode: short video frames
    assert target["camera_settings"]["sub_exposure_sec"] < 1.0
    assert "RGB" in target["camera_settings"]["filter"] or "IR-pass" in target["camera_settings"]["filter"]
    assert target["camera_settings"]["guiding_required"] is False
    assert "autostakkert" in target["camera_settings"]["stacking_method"].lower()


def test_scenario_3_m16_london_narrowband():
    raw = _load("""
    {
      "location": {"name": "London, UK", "lat": 51.51, "lon": -0.13, "elevation_m": 11},
      "equipment": {
        "camera": "ZWO ASI533MC",
        "telescope": "William Optics Z61",
        "mount": "star tracker",
        "filters": ["Ha 7nm dual-narrowband L-eNhance"]
      },
      "targets": ["Eagle Nebula (M16)"],
      "dates": ["2026-07-20"],
      "experience_level": "beginner"
    }
    """)
    plan = build_plan(raw)
    assert plan.bortle_class >= 7
    assert plan.conditions.conditions_score <= 4.5
    target = plan.targets[0]
    assert "narrowband" in target["camera_settings"]["filter"].lower() or "Ha" in target["camera_settings"]["filter"]
    assert target["camera_settings"]["sub_exposure_sec"] <= 150.0


def test_scenario_4_perseids_meteor_shower():
    raw = _load("""
    {
      "location": {"name": "Rural Vermont, USA", "lat": 44.0, "lon": -72.5, "elevation_m": 450},
      "equipment": {
        "camera": "Smartphone Generic",
        "telescope": "Smartphone clip lens 24mm",
        "mount": "untracked tripod",
        "filters": []
      },
      "targets": ["Perseid Meteor Shower"],
      "dates": ["2026-08-12"],
      "experience_level": "beginner"
    }
    """)
    plan = build_plan(raw)
    target = plan.targets[0]
    assert target["type"] == "meteor_shower"
    assert target["camera_settings"]["sub_exposure_sec"] >= 10.0
    assert target["camera_settings"]["sub_exposure_sec"] <= 30.0
    assert "manual" in target["camera_settings"]["stacking_method"].lower()
    assert target["camera_settings"]["guiding_required"] is False


def test_scenario_5_m31_flagstaff_alternatives():
    raw = _load("""
    {
      "location": {"name": "Flagstaff, AZ", "lat": 35.2, "lon": -111.65, "elevation_m": 2100},
      "equipment": {
        "camera": "ZWO ASI2600MC",
        "telescope": "Orion 80ED",
        "mount": "equatorial tracked",
        "filters": ["Ha 7nm", "OIII 7nm", "CLS-CCD"]
      },
      "targets": ["Andromeda Galaxy (M31)"],
      "dates": ["2026-06-28"],
      "experience_level": "intermediate"
    }
    """)
    plan = build_plan(raw)
    assert plan.bortle_class == 3
    assert len(plan.alternatives) >= 3
    alt_names = [a["target"].lower() for a in plan.alternatives]
    assert all("andromeda" not in n for n in alt_names)
    # Expect either summer Sagittarius nebulae or other high-altitude June targets
    expected = ["eagle nebula", "lagoon nebula", "trifid nebula", "omega nebula", "wild duck", "bode", "dumbbell", "perseid"]
    assert any(name in n for n in alt_names for name in expected)


def test_scenario_6_guiding_threshold():
    from astrophotography_planner.equipment import guiding_required

    assert guiding_required(300, 60)[0] is False
    assert guiding_required(400, 61)[0] is True
    assert guiding_required(500, 180)[0] is True
