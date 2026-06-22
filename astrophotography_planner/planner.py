"""Main harness: orchestrate intake, celestial, conditions, equipment, gates, synthesis."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .celestial import compute_celestial, generate_alternatives, rank_targets
from .conditions import (
    BortleProvider,
    JetStreamProvider,
    SeeingProvider,
    StaticBortleProvider,
    TransparencyProvider,
    analyze_conditions,
)
from .constants import CONDITIONS_WEIGHTS, KNOWN_LOCATIONS
from .equipment import configure_equipment
from .exceptions import DataUnavailableError, PlanningError, ValidationError
from .intake import validate_profile
from .models import (
    CelestialData,
    ConditionsScorecard,
    EquipmentConfig,
    MountType,
    Profile,
    QualityGateResult,
    ShootingPlan,
    Target,
)
from .quality_gates import evaluate_gates


def _bortle_provider_for_location(lat: float, lon: float) -> BortleProvider:
    """Build a static Bortle provider from the known-location cache."""
    mapping: Dict[str, Any] = {}
    for info in KNOWN_LOCATIONS.values():
        key = f"{info['lat']:.2f},{info['lon']:.2f}"
        mapping[key] = info["bortle"]
    return StaticBortleProvider(mapping)


def _session_score(
    conditions: ConditionsScorecard,
    best_altitude: float,
    best_moon_score: float,
) -> float:
    """Composite session score including conditions + best target altitude/moon."""
    altitude_score = max(0.0, min(10.0, (best_altitude - 20.0) / 70.0 * 10.0))
    moon_score = max(0.0, min(10.0, best_moon_score))
    return round(
        conditions.sky_darkness_score * CONDITIONS_WEIGHTS["sky_darkness"]
        + conditions.seeing_score * CONDITIONS_WEIGHTS["seeing"]
        + conditions.transparency_score * CONDITIONS_WEIGHTS["transparency"]
        + moon_score * CONDITIONS_WEIGHTS["moon"]
        + altitude_score * CONDITIONS_WEIGHTS["altitude"],
        1,
    )


def build_plan(
    raw_profile: Dict[str, Any],
    bortle_provider: Optional[BortleProvider] = None,
    seeing_provider: Optional[SeeingProvider] = None,
    transparency_provider: Optional[TransparencyProvider] = None,
    jet_provider: Optional[JetStreamProvider] = None,
) -> ShootingPlan:
    """Run the full planning pipeline and return a ShootingPlan."""
    profile = validate_profile(raw_profile)

    lat = profile.location.lat
    lon = profile.location.lon
    fl = profile.equipment["telescope"].focal_length_mm
    p = profile.equipment["camera"].pixel_pitch_um
    filters = profile.equipment["filters"]

    bortle_provider = bortle_provider or _bortle_provider_for_location(lat, lon)

    # Analyze conditions for the first planned date (extendable to multi-date)
    conditions = analyze_conditions(
        lat, lon, profile.dates[0], bortle_provider, seeing_provider, transparency_provider, jet_provider
    )

    target_results: List[CelestialData] = []
    equipment_configs: List[EquipmentConfig] = []
    all_caveats: List[str] = []

    for target in profile.targets:
        celestial = compute_celestial(target, profile.dates[0], lat, lon, filters, profile.location.elevation_m)
        window_min = 0.0
        if celestial.optimal_window:
            window_min = celestial.optimal_window.duration_min
        equip = configure_equipment(
            target,
            profile.equipment["camera"],
            profile.equipment["telescope"],
            profile.equipment["mount"].type,
            filters,
            conditions,
            window_min,
        )
        target_results.append(celestial)
        equipment_configs.append(equip)
        all_caveats.extend(celestial.caveats)
        all_caveats.extend(equip.warnings)

    target_results = rank_targets(target_results)

    # Generate alternatives if any primary target is unfavorable or window narrow
    alternatives: List[CelestialData] = []
    if any(c.visibility not in ("FAVORABLE", "NARROW_WINDOW") for c in target_results):
        alternatives = generate_alternatives(
            target_results[0].target,
            profile.dates[0],
            lat,
            lon,
            filters,
            fl,
            p,
            top_n=5,
        )
    elif len(target_results) == 1:
        # Always offer a few alternatives for single-target planning
        alternatives = generate_alternatives(
            target_results[0].target,
            profile.dates[0],
            lat,
            lon,
            filters,
            fl,
            p,
            top_n=3,
        )

    gates = evaluate_gates(profile, target_results, conditions, equipment_configs)
    all_caveats.extend(g.message for g in gates if not g.passed)
    all_caveats.extend(conditions.caveats)

    best_alt = max(
        (c.optimal_window.center_alt_deg for c in target_results if c.optimal_window),
        default=0.0,
    )
    best_moon = max(
        (c.angular_separation_at_window_center_deg for c in target_results if c.optimal_window),
        default=0.0,
    )
    session_score = _session_score(conditions, best_alt, best_moon)

    targets_out = []
    for cdata, equip in zip(target_results, equipment_configs):
        targets_out.append(_target_to_dict(cdata, equip, profile.dates[0]))

    alternatives_out = [_alternative_to_dict(a) for a in alternatives]

    citations = [
        "NPF Rule: Edelmann, T. 'Optimal Exposure Times for Star Photography' (2012)",
        "Bortle Scale: Bortle, J.E. Sky & Telescope, February 2001",
        "SNR framework: Stark, C. 'Signal-to-Noise Calculations for CCD Cameras' (2007)",
        "Moon interference model: Covington, M. Astrophotography for the Amateur (2nd ed.)",
        "Ephemeris: USNO Astronomical Applications Dept. algorithms / Meeus low-precision implementations",
    ]

    return ShootingPlan(
        generated_at=datetime.now(timezone.utc),
        location=profile.location,
        dates=profile.dates,
        bortle_class=conditions.bortle_class,
        session_score=session_score,
        conditions=conditions,
        targets=targets_out,
        alternatives=alternatives_out,
        quality_gates=gates,
        caveats=list(dict.fromkeys(all_caveats)),
        citations=citations,
    )


def _target_to_dict(cdata: CelestialData, equip: EquipmentConfig, day: Any) -> Dict[str, Any]:
    win = cdata.optimal_window
    return {
        "target": cdata.target.name,
        "catalog": cdata.target.catalog,
        "type": cdata.target.type.value,
        "ra_hr": cdata.target.ra_hr,
        "dec_deg": cdata.target.dec_deg,
        "visibility": cdata.visibility,
        "priority_rank": cdata.priority_rank,
        "priority_score": round(cdata.priority_score, 1),
        "optimal_window_utc": {
            "start": win.start_utc.isoformat() if win else None,
            "end": win.end_utc.isoformat() if win else None,
            "duration_min": round(win.duration_min, 1) if win else 0.0,
            "center_alt_deg": round(win.center_alt_deg, 1) if win else None,
            "center_az_deg": round(win.center_az_deg, 1) if win else None,
        },
        "transit_time_utc": cdata.transit_time_utc.isoformat() if cdata.transit_time_utc else None,
        "altitude_at_transit_deg": round(cdata.altitude_at_transit_deg, 1) if cdata.altitude_at_transit_deg else None,
        "moon": {
            "phase_pct": round(cdata.moon_phase_pct, 1),
            "angular_separation_deg": round(cdata.angular_separation_at_window_center_deg, 1),
            "above_horizon": cdata.moon_above_horizon_during_window,
        },
        "camera_settings": {
            "recommended_iso": equip.recommended_iso,
            "sub_exposure_sec": equip.sub_exposure_sec,
            "sub_exposure_method": equip.sub_exposure_method,
            "npf_t_max_untracked_sec": equip.npf_t_max_untracked_sec,
            "filter": equip.filter_recommendation,
            "filter_rationale": equip.filter_rationale,
            "total_integration_target_hr": equip.total_integration_target_hr,
            "subs_for_target": equip.subs_for_target,
            "subs_available_tonight": equip.subs_available_tonight,
            "nights_to_complete": equip.nights_to_complete,
            "stacking_method": equip.stacking_method,
            "guiding_required": equip.guiding_required,
            "guiding_note": equip.guiding_note,
            "dithering": equip.dithering,
        },
        "next_favorable": cdata.next_favorable,
        "caveats": cdata.caveats,
    }


def _alternative_to_dict(cdata: CelestialData) -> Dict[str, Any]:
    win = cdata.optimal_window
    return {
        "rank": cdata.priority_rank,
        "target": cdata.target.name,
        "catalog": cdata.target.catalog,
        "type": cdata.target.type.value,
        "optimal_window_utc": {
            "start": win.start_utc.isoformat() if win else None,
            "end": win.end_utc.isoformat() if win else None,
        },
        "center_alt_deg": round(win.center_alt_deg, 1) if win else None,
        "moon_sep_deg": round(cdata.angular_separation_at_window_center_deg, 1),
        "priority_score": round(cdata.priority_score, 1),
    }
