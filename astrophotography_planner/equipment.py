"""Equipment configuration: NPF Rule, ISO, filters, integration, stacking, guiding."""

import math
from typing import Any, Dict, List, Optional, Tuple

from .constants import (
    BASE_INTEGRATION_HOURS,
    DSLR_ISO_TABLE,
    FILTER_MATRIX,
    SKY_BACKGROUND_FLUX,
    filter_bucket,
)
from .models import Camera, ConditionsScorecard, EquipmentConfig, MountType, Target, TargetType, Telescope


def npf_t_max_untracked(pixel_pitch_um: float, focal_length_mm: float, dec_deg: float) -> float:
    """Edelmann NPF Rule: maximum untracked exposure time before trailing."""
    return (35.0 * pixel_pitch_um) / (focal_length_mm * math.cos(math.radians(dec_deg)))


def pixel_scale_arcsec(pixel_pitch_um: float, focal_length_mm: float) -> float:
    return 206.265 * pixel_pitch_um / focal_length_mm


def _sky_background_flux(bortle: int, focal_ratio: float, pixel_pitch_um: float) -> float:
    base = SKY_BACKGROUND_FLUX.get(bortle, 0.5)
    return base * (6.0 / focal_ratio) ** 2 * (pixel_pitch_um / 5.0) ** 2


def _camera_format(camera: Camera) -> str:
    if not camera.sensor_width_mm:
        return "aps_c"
    width = camera.sensor_width_mm
    if width >= 35.0:
        return "full_frame"
    if width >= 17.0:
        return "aps_c"
    return "aps_c"


def iso_recommendation(camera: Camera, bortle: int) -> Tuple[Any, str]:
    """Recommend ISO/gain based on sensor type, unity gain, and sky brightness."""
    bkt = filter_bucket(bortle)
    model = camera.model.lower()
    # Dedicated astro cameras: unity gain
    if "asi" in model or "qhy" in model or "atik" in model:
        if camera.unity_gain:
            return camera.unity_gain, f"Unity gain for {camera.model}"
        return "Gain 100", f"Default unity gain for {camera.model}"
    # Smart scopes / phones
    if "smartphone" in model or "stellina" in model or "dwarf" in model:
        return "Auto / ISO 3200", "High-ISO mode for small sensor"
    # DSLR / mirrorless
    fmt = _camera_format(camera)
    lo, hi = DSLR_ISO_TABLE[fmt][bkt]
    # Prefer unity gain if known and in range
    iso = lo
    if camera.unity_gain and isinstance(camera.unity_gain, str) and camera.unity_gain.lower().startswith("iso"):
        try:
            unity_val = int(camera.unity_gain.split()[1])
            if lo <= unity_val <= hi:
                iso = unity_val
        except Exception:
            pass
    return iso, f"{fmt.replace('_', ' ').title()} DSLR, Bortle {bortle}, histogram target ~1/3"


def _narrowband_factor(filters: List[str]) -> float:
    narrow = {"ha", "halpha", "h-alpha", "oiii", "o3", "sii", "s2", "hbeta", "h-beta", "dual-narrowband"}
    lowered = {f.lower().replace(" ", "") for f in filters}
    if any(n in lowered for n in narrow):
        return 0.02
    return 1.0


def filter_recommendation(
    target: Target,
    bortle: int,
    available_filters: List[str],
) -> Tuple[str, str, bool]:
    """Return (recommendation, rationale, available_in_kit)."""
    type_key = target.type.value
    if type_key not in FILTER_MATRIX:
        type_key = "wide_field"
    rec = FILTER_MATRIX[type_key][filter_bucket(bortle)]

    # Match to available filters
    lowered = {f.lower() for f in available_filters}
    available = True
    if "narrowband" in rec.lower():
        has_narrow = any(k in lowered for k in {"ha", "halpha", "oiii", "sii", "narrowband", "l-enhance"})
        if not has_narrow:
            available = False
            rec = rec + " — recommended filter not in your kit; use longest subs possible."
    elif "lp filter" in rec.lower():
        has_lp = any(k in lowered for k in {"lp", "cls", "l-pro", "l-enhance"})
        if not has_lp:
            available = False
            rec = rec + " — LP filter not in your kit; expect lower contrast."

    rationale = f"{target.name} is a {target.type.value.replace('_', ' ')}; Bortle {bortle}"
    return rec, rationale, available


def guiding_required(focal_length_mm: float, sub_exposure_sec: float) -> Tuple[bool, str]:
    if focal_length_mm >= 400 and sub_exposure_sec > 60:
        return (
            True,
            f"PHD2 or equivalent autoguider required at {focal_length_mm:.0f} mm with {sub_exposure_sec:.0f}s subs.",
        )
    if focal_length_mm > 400 or sub_exposure_sec > 60:
        return (
            False,
            f"Guiding recommended at {focal_length_mm:.0f} mm / {sub_exposure_sec:.0f}s subs for best results.",
        )
    return (
        False,
        f"Guiding not required at {focal_length_mm:.0f} mm with {sub_exposure_sec:.0f}s subs; good polar alignment sufficient.",
    )


def stacking_method(num_subs: int) -> str:
    if num_subs >= 30:
        return "Kappa-Sigma Clipping"
    if num_subs >= 15:
        return "Winsorized Sigma Clipping"
    return "Median Stack"


def calibration_frames(num_subs: int, sub_sec: float) -> Dict[str, Any]:
    return {
        "bias": 30 if num_subs > 0 else 0,
        "darks": f"20-30 at {sub_sec:.0f}s, matched temperature",
        "flats": "20-50 per filter",
    }


def configure_equipment(
    target: Target,
    camera: Camera,
    telescope: Telescope,
    mount: MountType,
    filters: List[str],
    conditions: ConditionsScorecard,
    window_duration_min: float,
    focal_length_mm: Optional[float] = None,
) -> EquipmentConfig:
    """Generate camera settings and stacking plan for a single target."""
    fl = focal_length_mm if focal_length_mm is not None else telescope.focal_length_mm
    p = camera.pixel_pitch_um
    dec = target.dec_deg
    f_ratio = telescope.focal_ratio if telescope.focal_ratio > 0 else fl / max(1, telescope.aperture_mm)
    full_well = camera.full_well_e or 50000.0
    read_noise = camera.read_noise_e or 2.0

    pixel_pitch_status = camera.pixel_pitch_status
    if pixel_pitch_status == "UNCONFIRMED":
        p = 5.0
        pixel_pitch_status = "ESTIMATED"

    npf_untracked = npf_t_max_untracked(p, fl, dec)

    # Planetary / lucky imaging override
    if target.type == TargetType.PLANET:
        iso, iso_note = iso_recommendation(camera, conditions.bortle_class)
        return EquipmentConfig(
            target=target,
            recommended_iso=iso,
            iso_note="High gain for fast planetary video capture",
            sub_exposure_sec=0.015,
            sub_exposure_method="Planetary lucky imaging: 5-20 ms frames, not NPF-limited",
            npf_t_max_untracked_sec=npf_untracked,
            npf_t_max_tracked_sec=None,
            npf_inputs={
                "pixel_pitch_um": p,
                "focal_length_mm": fl,
                "target_dec_deg": dec,
                "source": camera.specs_source,
                "status": pixel_pitch_status,
            },
            filter_recommendation="R, G, B, IR-pass captures",
            filter_rationale="Planetary imaging uses RGB/IR-pass filters, not LP/narrowband",
            filter_available=True,
            total_integration_target_hr=0.05,
            subs_for_target=12000,
            subs_available_tonight=12000,
            nights_to_complete=1,
            stacking_method="AutoStakkert!3 / PIPP best-frame selection",
            calibration_frames={},
            dithering="N/A for planetary video",
            guiding_required=False,
            guiding_note="Short video frames do not require guiding.",
            warnings=[],
        )

    # Meteor shower override
    if target.type == TargetType.METEOR_SHOWER:
        iso, iso_note = iso_recommendation(camera, conditions.bortle_class)
        return EquipmentConfig(
            target=target,
            recommended_iso=iso,
            iso_note="Maximum usable high-ISO for short meteor frames",
            sub_exposure_sec=20.0,
            sub_exposure_method="Wide-field meteor capture: 15-30s independent frames (star trails acceptable)",
            npf_t_max_untracked_sec=npf_untracked,
            npf_t_max_tracked_sec=None,
            npf_inputs={
                "pixel_pitch_um": p,
                "focal_length_mm": fl,
                "target_dec_deg": dec,
                "source": camera.specs_source,
                "status": pixel_pitch_status,
            },
            filter_recommendation="No filter",
            filter_rationale="Meteors are broad-spectrum; filters reduce signal",
            filter_available=True,
            total_integration_target_hr=0.0,
            subs_for_target=0,
            subs_available_tonight=int(window_duration_min * 60.0 / 25.0),
            nights_to_complete=1,
            stacking_method="Manual composite of frames containing meteors",
            calibration_frames={},
            dithering="N/A",
            guiding_required=False,
            guiding_note="Tripod only; meteors are not tracked.",
            warnings=[],
        )

    # Sky-limited exposure
    sky_flux = _sky_background_flux(conditions.bortle_class, f_ratio, p)
    narrow_factor = _narrowband_factor(filters)
    effective_sky_flux = sky_flux * narrow_factor
    t_sky_limited = (full_well * 0.33) / max(effective_sky_flux, 1e-6)
    t_read_noise_min = (10.0 * read_noise ** 2) / max(effective_sky_flux, 1e-6)

    # Tracked / untracked cap
    if mount == MountType.UNTRACKED_TRIPOD:
        t_cap = npf_untracked
        if target.type == TargetType.WIDE_FIELD and fl <= 200:
            # Wide-field practical rule: accept mild trailing up to ~25s
            t_cap = max(t_cap, min(25.0, npf_untracked * 10.0))
        method = f"Untracked cap (NPF Rule) = {npf_untracked:.2f}s"
        if target.type == TargetType.WIDE_FIELD and fl <= 200:
            method += f"; wide-field practical cap = {t_cap:.1f}s"
    elif mount in (MountType.STAR_TRACKER, MountType.EQUATORIAL_TRACKED):
        # Tracking removes field rotation; cap by sky background, thermal, or periodic error
        t_cap = min(t_sky_limited, 300.0)
        if mount == MountType.STAR_TRACKER and fl > 300:
            t_cap = min(t_cap, 120.0)
        method = f"Sky-limited at Bortle {conditions.bortle_class} = {t_sky_limited:.1f}s; capped for mount stability"
    else:
        t_cap = min(t_sky_limited, 60.0)
        method = f"Alt-az / integrated mount cap = {t_cap:.1f}s"

    t_sub = max(1.0, min(t_cap, t_sky_limited, 300.0))

    warnings: List[str] = []
    if t_sub < t_read_noise_min:
        warnings.append(
            f"Sub-exposure ({t_sub:.1f}s) may be read-noise limited; minimum ~{t_read_noise_min:.1f}s "
            "recommended for this sky brightness."
        )

    iso, iso_note = iso_recommendation(camera, conditions.bortle_class)

    rec_filter, rationale, filter_available = filter_recommendation(target, conditions.bortle_class, filters)

    # Total integration estimate
    base_hr = BASE_INTEGRATION_HOURS.get(target.type.value, 6.0)
    # Light pollution penalty for broadband targets
    lp_penalty = 1.0 + max(0, conditions.bortle_class - 4) * 0.2
    if target.type in (TargetType.EMISSION_NEBULA, TargetType.PLANETARY_NEBULA):
        lp_penalty = 1.0 + max(0, conditions.bortle_class - 6) * 0.3
    total_hr = base_hr * lp_penalty
    # Low altitude penalty handled in planner via caveats

    overhead_per_sub = 15.0  # seconds
    available_subs = int(max(0, window_duration_min * 60.0 / (t_sub + overhead_per_sub)))
    subs_needed = int(math.ceil(total_hr * 3600.0 / t_sub))
    nights = max(1, int(math.ceil(subs_needed / max(available_subs, 1))))

    guided, guiding_note = guiding_required(fl, t_sub)

    return EquipmentConfig(
        target=target,
        recommended_iso=iso,
        iso_note=iso_note,
        sub_exposure_sec=round(t_sub, 1),
        sub_exposure_method=method,
        npf_t_max_untracked_sec=round(npf_untracked, 3),
        npf_t_max_tracked_sec=round(min(t_sky_limited, 300.0), 1) if mount != MountType.UNTRACKED_TRIPOD else None,
        npf_inputs={
            "pixel_pitch_um": p,
            "focal_length_mm": fl,
            "target_dec_deg": dec,
            "source": camera.specs_source,
            "status": pixel_pitch_status,
        },
        filter_recommendation=rec_filter,
        filter_rationale=rationale,
        filter_available=filter_available,
        total_integration_target_hr=round(total_hr, 1),
        subs_for_target=subs_needed,
        subs_available_tonight=available_subs,
        nights_to_complete=nights,
        stacking_method=stacking_method(available_subs),
        calibration_frames=calibration_frames(available_subs, t_sub),
        dithering="Recommended: dither every 3 subs if guiding" if guided else "Optional for short exposures",
        guiding_required=guided,
        guiding_note=guiding_note,
        cooling_setpoint_c=-10 if "asi" in camera.model.lower() else None,
        warnings=warnings,
    )
