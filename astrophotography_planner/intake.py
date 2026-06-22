"""Profile intake: geocoding, equipment resolution, validation, normalization."""

import re
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from .constants import (
    CAMERA_DB,
    KNOWN_LOCATIONS,
    MOUNT_TYPE_MAP,
    PRESET_DB,
    TARGET_DB,
    TARGET_TYPE_ALIASES,
    TELESCOPE_DB,
)
from .exceptions import ValidationError
from .models import (
    Camera,
    ExperienceLevel,
    Location,
    Mount,
    MountType,
    Profile,
    Target,
    TargetType,
    Telescope,
)


def _today():
    return datetime.now(timezone.utc).date()


def _parse_date(value: Any) -> date:
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except ValueError:
                continue
    raise ValidationError(f"Unrecognized date format: {value!r}")


def resolve_location(
    name: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    elevation_m: Optional[float] = None,
    timezone: Optional[str] = None,
) -> Location:
    """Resolve a location from explicit coordinates or a known place name.

    In production, wire in a geocoding service (e.g., Nominatim, Google)
    for names that are not in the local cache.  The cache only covers
    built-in test locations so the engine is usable offline.
    """
    if lat is not None and lon is not None:
        return Location(
            name=name or f"{lat:.4f}, {lon:.4f}",
            lat=float(lat),
            lon=float(lon),
            elevation_m=float(elevation_m or 0),
            timezone=timezone or "UTC",
            geocode_source="user",
        )

    if name:
        key = next(
            (k for k in KNOWN_LOCATIONS if k.lower() in name.lower()),
            None,
        )
        if key:
            data = KNOWN_LOCATIONS[key]
            return Location(
                name=name,
                lat=data["lat"],
                lon=data["lon"],
                elevation_m=float(elevation_m or data.get("elevation_m", 0)),
                timezone=timezone or data.get("timezone", "UTC"),
                geocode_source="known_location_cache",
            )

    raise ValidationError(
        "Location could not be resolved. Provide decimal lat/lon or a known place name. "
        "For production, configure a geocoding provider."
    )


def _camera_format(camera_model: str) -> str:
    for key in CAMERA_DB:
        if key.lower() in camera_model.lower() or camera_model.lower() in key.lower():
            return key
    return camera_model


def resolve_camera(
    camera_model: Optional[str] = None,
    pixel_pitch_um: Optional[float] = None,
    **kwargs: Any,
) -> Camera:
    """Resolve camera sensor specs from the built-in database or explicit inputs."""
    if camera_model:
        matched = _camera_format(camera_model)
        db = CAMERA_DB.get(matched)
        if db:
            return Camera(
                model=camera_model,
                pixel_pitch_um=db["pixel_pitch_um"],
                sensor_width_mm=db.get("sensor_width_mm"),
                sensor_height_mm=db.get("sensor_height_mm"),
                full_well_e=db.get("full_well_e"),
                read_noise_e=db.get("read_noise_e"),
                unity_gain=db.get("unity_gain"),
                specs_source="SECOND-KNOWLEDGE-BRAIN",
                pixel_pitch_status="CONFIRMED",
            )
    if pixel_pitch_um:
        return Camera(
            model=camera_model or "User-specified camera",
            pixel_pitch_um=float(pixel_pitch_um),
            specs_source="USER_UNVERIFIED",
            pixel_pitch_status="UNCONFIRMED" if camera_model is None else "CONFIRMED",
            **kwargs,
        )
    raise ValidationError(
        "Camera could not be resolved. Provide a known camera model or pixel_pitch_um."
    )


def _telescope_format(telescope_model: str) -> str:
    for key in TELESCOPE_DB:
        if key.lower() in telescope_model.lower() or telescope_model.lower() in key.lower():
            return key
    return telescope_model


def resolve_telescope(
    telescope_model: Optional[str] = None,
    focal_length_mm: Optional[float] = None,
    aperture_mm: Optional[float] = None,
    focal_ratio: Optional[float] = None,
) -> Telescope:
    """Resolve telescope / lens specs from the built-in database or explicit inputs."""
    if telescope_model:
        matched = _telescope_format(telescope_model)
        db = TELESCOPE_DB.get(matched)
        if db:
            return Telescope(
                model=telescope_model,
                focal_length_mm=db["focal_length_mm"],
                aperture_mm=db["aperture_mm"],
                focal_ratio=db["focal_ratio"],
            )
    if focal_length_mm is None:
        raise ValidationError(
            "Telescope could not be resolved. Provide a known model or focal_length_mm."
        )
    fl = float(focal_length_mm)
    ap = float(aperture_mm) if aperture_mm else None
    fr = float(focal_ratio) if focal_ratio else (ap and fl / ap)
    if not fr:
        fr = 0.0
    return Telescope(
        model=telescope_model or "User-specified telescope",
        focal_length_mm=fl,
        aperture_mm=ap or 0.0,
        focal_ratio=fr,
    )


def resolve_mount(mount_str: Any, model: Optional[str] = None, guiding: bool = False) -> Mount:
    """Normalize a mount description string to a MountType."""
    if isinstance(mount_str, Mount):
        return mount_str
    s = str(mount_str).lower().strip() if mount_str else "untracked_tripod"
    mapped = MOUNT_TYPE_MAP.get(s)
    if not mapped:
        # Fuzzy substring match
        for alias, value in MOUNT_TYPE_MAP.items():
            if alias in s:
                mapped = value
                break
    mapped = mapped or "untracked_tripod"
    return Mount(type=MountType(mapped), model=model, guiding=bool(guiding))


def _normalize_type(type_str: Optional[str]) -> TargetType:
    if not type_str:
        return TargetType.UNKNOWN
    s = str(type_str).lower().strip()
    if s in TargetType._value2member_map_:
        return TargetType(s)
    mapped = TARGET_TYPE_ALIASES.get(s)
    if mapped:
        return TargetType(mapped)
    return TargetType.UNKNOWN


def resolve_target(
    name: str,
    catalog: Optional[str] = None,
    type_str: Optional[str] = None,
    ra_hr: Optional[float] = None,
    dec_deg: Optional[float] = None,
) -> Target:
    """Resolve a target name/catalog to coordinates and type.

    Uses the built-in catalog for common DSOs.  Solar-system objects are flagged
    so the planner can request external ephemerides.
    """
    if catalog is None:
        m = re.search(r"\((M|NGC|IC|Sh|Cr)\s*([0-9]+)\)", name, re.IGNORECASE)
        if m:
            catalog = f"{m.group(1).upper()}{m.group(2)}"
    lookup = catalog or name
    entry = TARGET_DB.get(lookup) or TARGET_DB.get(lookup.upper())
    if entry:
        return Target(
            name=name,
            catalog=catalog or lookup,
            type=_normalize_type(type_str or entry.get("type")),
            ra_hr=float(ra_hr or entry["ra_hr"]),
            dec_deg=float(dec_deg or entry["dec_deg"]),
            angular_size_arcmin=entry.get("angular_size_arcmin"),
        )
    if ra_hr is not None and dec_deg is not None:
        return Target(
            name=name,
            catalog=catalog or name,
            type=_normalize_type(type_str),
            ra_hr=float(ra_hr),
            dec_deg=float(dec_deg),
        )
    raise ValidationError(
        f"Target {name!r} could not be resolved. Provide a catalog number or explicit RA/Dec."
    )


def _apply_preset(equipment: Dict[str, Any]) -> Dict[str, Any]:
    preset_name = equipment.get("preset")
    if not preset_name or preset_name not in PRESET_DB:
        return equipment
    preset = PRESET_DB[preset_name]
    merged = dict(equipment)
    merged.setdefault("camera", preset["camera"])
    merged.setdefault("telescope", preset["telescope"])
    merged.setdefault("mount", preset["mount"])
    merged["specs_source"] = "PRESET_LIBRARY"
    return merged


def _extract_filters(filters: Any) -> List[str]:
    if filters is None:
        return []
    if isinstance(filters, str):
        return [f.strip() for f in filters.split(",") if f.strip()]
    return [str(f).strip() for f in filters if f]


def validate_profile(raw: Dict[str, Any]) -> Profile:
    """Validate and normalize the raw user profile into a typed Profile."""
    if not isinstance(raw, dict):
        raise ValidationError("Profile must be a JSON/dict object.")

    location = raw.get("location") or {}
    if isinstance(location, dict):
        loc = resolve_location(
            name=location.get("name"),
            lat=location.get("lat"),
            lon=location.get("lon"),
            elevation_m=location.get("elevation_m"),
            timezone=location.get("timezone"),
        )
    else:
        loc = resolve_location(name=str(location))

    if not (-90 <= loc.lat <= 90):
        raise ValidationError(f"Latitude {loc.lat} out of range [-90, 90].")
    if not (-180 <= loc.lon <= 180):
        raise ValidationError(f"Longitude {loc.lon} out of range [-180, 180].")

    eq = _apply_preset(raw.get("equipment") or {})
    camera = resolve_camera(
        camera_model=eq.get("camera") or eq.get("camera_model"),
        pixel_pitch_um=eq.get("pixel_pitch_um"),
    )
    telescope = resolve_telescope(
        telescope_model=eq.get("telescope") or eq.get("telescope_model"),
        focal_length_mm=eq.get("focal_length_mm"),
        aperture_mm=eq.get("aperture_mm"),
        focal_ratio=eq.get("focal_ratio"),
    )
    if telescope.focal_length_mm <= 0:
        raise ValidationError("Focal length must be > 0 mm.")
    if camera.pixel_pitch_um <= 0 or camera.pixel_pitch_um >= 50:
        raise ValidationError("Pixel pitch must be > 0 and < 50 µm.")

    mount = resolve_mount(
        eq.get("mount") or eq.get("mount_type"),
        model=eq.get("mount_model"),
        guiding=eq.get("guiding", False),
    )
    filters = _extract_filters(eq.get("filters"))

    equipment_obj = {
        "camera": camera,
        "telescope": telescope,
        "mount": mount,
        "filters": filters,
    }

    targets_raw = raw.get("targets") or []
    if not targets_raw:
        raise ValidationError("At least one target is required.")
    targets = []
    for t in targets_raw:
        if isinstance(t, str):
            t = {"name": t}
        targets.append(
            resolve_target(
                name=t["name"],
                catalog=t.get("catalog"),
                type_str=t.get("type"),
                ra_hr=t.get("ra_hr"),
                dec_deg=t.get("dec_deg"),
            )
        )

    dates_raw = raw.get("dates") or []
    if not dates_raw:
        raise ValidationError("At least one planned date is required.")
    dates = [_parse_date(d) for d in dates_raw]
    if not any(d >= _today() for d in dates):
        raise ValidationError("At least one planned date must be today or in the future.")

    exp = str(raw.get("experience_level", "intermediate")).lower()
    experience = ExperienceLevel(exp) if exp in ExperienceLevel._value2member_map_ else ExperienceLevel.INTERMEDIATE

    profile = Profile(
        location=loc,
        equipment=equipment_obj,
        targets=targets,
        dates=dates,
        experience_level=experience,
        user_goals=_extract_filters(raw.get("user_goals")),
    )
    return profile
