"""Celestial mechanics: LST, alt/az, moon phase/separation, windows, ranking."""

import math
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .constants import moon_threshold
from .models import CelestialData, MountType, Target, TargetType, Window


def _rad(deg: float) -> float:
    return deg * math.pi / 180.0


def _deg(rad: float) -> float:
    return rad * 180.0 / math.pi


def _normalize_deg(angle: float) -> float:
    while angle < 0:
        angle += 360
    while angle >= 360:
        angle -= 360
    return angle


def julian_day(dt_utc: datetime) -> float:
    """Julian Day for a UTC datetime (Meeus algorithm)."""
    y = dt_utc.year
    m = dt_utc.month
    d = dt_utc.day + dt_utc.hour / 24.0 + dt_utc.minute / 1440.0 + dt_utc.second / 86400.0
    if m <= 2:
        y -= 1
        m += 12
    A = int(y / 100)
    B = 2 - A + int(A / 4)
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + B - 1524.5


def gmst_deg(jd: float) -> float:
    """Greenwich Mean Sidereal Time in degrees (low precision IAU formula)."""
    T = (jd - 2451545.0) / 36525.0
    gmst = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T * T - T * T * T / 38710000.0
    return _normalize_deg(gmst)


def lst_deg(jd: float, lon_deg: float) -> float:
    return _normalize_deg(gmst_deg(jd) + lon_deg)


def target_altaz(ra_hr: float, dec_deg: float, lat_deg: float, lon_deg: float, dt_utc: datetime) -> Tuple[float, float]:
    """Return (altitude, azimuth) for a target at a given UTC time.

    Azimuth is measured from north through east.
    """
    jd = julian_day(dt_utc)
    ha_deg = _normalize_deg(lst_deg(jd, lon_deg) - ra_hr * 15.0)
    if ha_deg > 180:
        ha_deg -= 360
    dec = _rad(dec_deg)
    lat = _rad(lat_deg)
    ha = _rad(ha_deg)
    sin_alt = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(ha)
    alt = math.asin(max(-1.0, min(1.0, sin_alt)))
    # Azimuth
    y = math.sin(ha)
    x = math.cos(ha) * math.sin(lat) - math.tan(dec) * math.cos(lat)
    az = math.atan2(y, x)
    return _deg(alt), _normalize_deg(_deg(az))


def angular_separation(ra1_hr: float, dec1_deg: float, ra2_hr: float, dec2_deg: float) -> float:
    """Great-circle angular separation in degrees."""
    d1 = _rad(dec1_deg)
    d2 = _rad(dec2_deg)
    dra = _rad((ra2_hr - ra1_hr) * 15.0)
    cos_sep = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(dra)
    return _deg(math.acos(max(-1.0, min(1.0, cos_sep))))


def sun_ra_dec(jd: float) -> Tuple[float, float]:
    """Low-precision geocentric equatorial coordinates of the Sun."""
    n = jd - 2451545.0
    L = _normalize_deg(280.460 + 0.9856474 * n)
    g = _rad(_normalize_deg(357.528 + 0.9856003 * n))
    lam = _rad(_normalize_deg(L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)))
    epsilon = _rad(23.439 - 0.0000004 * n)
    ra = math.atan2(math.sin(lam) * math.cos(epsilon), math.cos(lam))
    dec = math.asin(math.sin(epsilon) * math.sin(lam))
    # Normalize RA to 0..24h
    ra_hr = _deg(ra) / 15.0
    if ra_hr < 0:
        ra_hr += 24
    return ra_hr, _deg(dec)


def _eot_hours(jd: float) -> float:
    """Equation of time in hours (low precision)."""
    n = jd - 2451545.0
    C = (n / 365.25) * 2.0 * math.pi
    eot_min = (
        229.18
        * (
            0.000075
            + 0.001868 * math.cos(C)
            - 0.032077 * math.sin(C)
            - 0.014615 * math.cos(2 * C)
            - 0.040849 * math.sin(2 * C)
        )
    )
    return eot_min / 60.0


def astronomical_twilight_times(
    day: date, lat_deg: float, lon_deg: float, twilight_alt_deg: float = -18.0
) -> Tuple[datetime, datetime]:
    """Return (evening astronomical twilight start, morning astronomical twilight end) in UTC.

    Uses a standard spherical-astronomy hour-angle solution.  The start is the
    moment the Sun crosses the requested altitude in the evening; the end is
    the next morning crossing.
    """
    jd_noon = julian_day(datetime(day.year, day.month, day.day, 12, 0, 0, tzinfo=timezone.utc))
    solar_ra, solar_dec = sun_ra_dec(jd_noon)
    cos_h = (
        math.sin(_rad(twilight_alt_deg)) - math.sin(_rad(lat_deg)) * math.sin(_rad(solar_dec))
    ) / (math.cos(_rad(lat_deg)) * math.cos(_rad(solar_dec)))
    if cos_h <= -1.0:
        # Astronomical twilight all night
        start = datetime(day.year, day.month, day.day, 0, 0, 0, tzinfo=timezone.utc)
        end = datetime(day.year, day.month, day.day, 23, 59, 59, tzinfo=timezone.utc)
        return start, end
    if cos_h >= 1.0:
        # No astronomical darkness
        start = datetime(day.year, day.month, day.day, 12, 0, 0, tzinfo=timezone.utc)
        end = datetime(day.year, day.month, day.day, 12, 0, 0, tzinfo=timezone.utc)
        return start, end
    h_deg = _deg(math.acos(cos_h))
    transit_utc = 12.0 - lon_deg / 15.0 - _eot_hours(jd_noon)
    transit_utc %= 24.0
    evening = datetime(day.year, day.month, day.day, tzinfo=timezone.utc) + timedelta(hours=transit_utc + h_deg / 15.0)
    morning = datetime(day.year, day.month, day.day, tzinfo=timezone.utc) + timedelta(
        hours=transit_utc - h_deg / 15.0 + 24.0
    )
    return evening, morning


def moon_phase_and_position(jd: float) -> Tuple[float, float, float]:
    """Return (illumination %, RA hours, Dec degrees) for the Moon.

    Uses the low-precision algorithm from Meeus, Ch. 49.
    """
    T = (jd - 2451545.0) / 36525.0
    L = 218.316 + 13.176396 * T
    M = 134.963 + 13.064993 * T
    F = 93.272 + 13.229350 * T
    D = 297.850 + 12.190749 * T

    L = _normalize_deg(L + 6.289 * math.sin(_rad(M)) + 1.274 * math.sin(_rad(2 * D - M)))
    L = _normalize_deg(L + 0.658 * math.sin(_rad(2 * D)) + 0.214 * math.sin(_rad(2 * M)))
    L = _normalize_deg(L - 0.186 * math.sin(_rad(F)) - 0.114 * math.sin(_rad(2 * F - 2 * D)))

    beta = (
        5.128 * math.sin(_rad(F))
        + 0.281 * math.sin(_rad(M + F))
        + 0.278 * math.sin(_rad(M - F))
        + 0.173 * math.sin(_rad(2 * D - F))
        + 0.055 * math.sin(_rad(2 * D + F - M))
    )
    epsilon = _rad(23.439 - 0.0000004 * (jd - 2451545.0))
    lam = _rad(L)
    beta = _rad(beta)
    ra = math.atan2(
        math.sin(lam) * math.cos(epsilon) - math.tan(beta) * math.sin(epsilon),
        math.cos(lam),
    )
    dec = math.asin(math.sin(beta) * math.cos(epsilon) + math.cos(beta) * math.sin(epsilon) * math.sin(lam))
    ra_hr = (_deg(ra) / 15.0) % 24.0

    # Illumination from phase angle
    phase_angle = _normalize_deg(180.0 - D - 6.289 * math.sin(_rad(M)) + 2.1 * math.sin(_rad(M)))
    illumination = (1.0 - math.cos(_rad(phase_angle))) / 2.0 * 100.0
    return illumination, ra_hr, _deg(dec)


def meridian_transit_utc(ra_hr: float, lat_deg: float, lon_deg: float, day: date) -> datetime:
    """Approximate UTC time when the target crosses the meridian nearest the night."""
    jd0 = julian_day(datetime(day.year, day.month, day.day, 0, 0, 0, tzinfo=timezone.utc))
    hours = ((ra_hr * 15.0 - gmst_deg(jd0) - lon_deg) / 15.0) % 24.0
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc) + timedelta(hours=hours)


def _moon_alt(ra_hr: float, dec_deg: float, lat_deg: float, lon_deg: float, dt_utc: datetime) -> float:
    alt, _ = target_altaz(ra_hr, dec_deg, lat_deg, lon_deg, dt_utc)
    return alt


def _time_steps(start: datetime, end: datetime, step_min: int = 30) -> Iterable[datetime]:
    t = start
    while t <= end:
        yield t
        t += timedelta(minutes=step_min)


def _filter_mode(filters: List[str]) -> str:
    narrow = {"ha", "halpha", "h-alpha", "oiii", "o3", "sii", "s2", "hbeta", "h-beta", "narrowband"}
    lowered = {f.lower().replace(" ", "").replace("nm", "") for f in filters}
    if any(n in lowered for n in narrow):
        return "narrowband"
    return "broadband"


def _has_narrowband(filters: List[str]) -> bool:
    return _filter_mode(filters) == "narrowband"


def _season_score(target: Target, month: int) -> float:
    """Peak season = target transits near midnight (RA ~ LST at month)."""
    # RA 0h peaks in December, RA 12h in June
    optimal_month = int(round(((target.ra_hr / 24.0) * 12.0 + 12.0) % 12))
    if optimal_month == 0:
        optimal_month = 12
    diff = abs(month - optimal_month)
    diff = min(diff, 12 - diff)
    if diff <= 2:
        return 10.0
    if diff <= 4:
        return 5.0
    return 0.0


def _equipment_match_score(target: Target, focal_length_mm: float, pixel_pitch_um: float) -> float:
    """FOV suitability: target angular size should be 0.3x to 3x the camera FOV."""
    if target.angular_size_arcmin is None:
        return 7.5
    if focal_length_mm <= 0 or pixel_pitch_um <= 0:
        return 5.0
    pixel_scale = 206.265 * pixel_pitch_um / focal_length_mm
    # assume square FOV approx 1000 pixels -> 16.7 arcmin at 1"/px
    fov_arcmin = pixel_scale * 1000.0 / 60.0
    if fov_arcmin <= 0:
        return 5.0
    ratio = target.angular_size_arcmin / fov_arcmin
    if 0.3 <= ratio <= 3.0:
        return 10.0
    if 0.1 <= ratio <= 5.0:
        return 6.0
    return 3.0


def compute_celestial(
    target: Target,
    day: date,
    lat_deg: float,
    lon_deg: float,
    filters: List[str],
    elevation_m: float = 0.0,
    search_forward: bool = True,
) -> CelestialData:
    """Compute visibility window, moon interference and priority for a target/date."""
    narrowband = _has_narrowband(filters)
    filter_mode = "narrowband" if narrowband else "broadband"

    if target.type.value == "meteor_shower":
        # Special-case handling: radiant height, no fixed target altitude constraint
        evening, morning = astronomical_twilight_times(day, lat_deg, lon_deg)
        radiant_alt_evening = _moon_alt(target.ra_hr, target.dec_deg, lat_deg, lon_deg, evening)
        # Look for first time radiant > 30°
        radiant_high_start = evening
        for t in _time_steps(evening, morning, 30):
            alt, _ = target_altaz(target.ra_hr, target.dec_deg, lat_deg, lon_deg, t)
            if alt >= 30.0:
                radiant_high_start = t
                break
        peak_start = max(radiant_high_start, evening + timedelta(hours=2))
        peak_end = min(peak_start + timedelta(hours=3), morning)
        moon_illum, moon_ra, moon_dec = moon_phase_and_position(julian_day(peak_start + timedelta(hours=1.5)))
        moon_sep = angular_separation(target.ra_hr, target.dec_deg, moon_ra, moon_dec)
        window = Window(
            start_utc=peak_start,
            end_utc=peak_end,
            center_alt_deg=45.0,
            center_az_deg=0.0,
            center_moon_sep_deg=moon_sep,
            duration_min=(peak_end - peak_start).total_seconds() / 60.0,
        )
        return CelestialData(
            target=target,
            transit_time_utc=None,
            altitude_at_transit_deg=None,
            optimal_window=window,
            moon_phase_pct=moon_illum,
            moon_above_horizon_during_window=_moon_alt(moon_ra, moon_dec, lat_deg, lon_deg, window.start_utc) > 0,
            angular_separation_at_window_center_deg=moon_sep,
            filter_mode=filter_mode,
            visibility="FAVORABLE",
            priority_score=7.0,
            priority_rank=1,
            caveats=[
                "Meteor shower planning: point at any dark-sky direction; radiant is a reference only."
            ],
        )

    evening, morning = astronomical_twilight_times(day, lat_deg, lon_deg)
    if morning <= evening:
        # No astronomical darkness at this latitude/date
        transit = meridian_transit_utc(target.ra_hr, lat_deg, lon_deg, day)
        return CelestialData(
            target=target,
            transit_time_utc=transit,
            altitude_at_transit_deg=90.0 - abs(lat_deg - target.dec_deg),
            optimal_window=None,
            moon_phase_pct=0.0,
            moon_above_horizon_during_window=False,
            angular_separation_at_window_center_deg=0.0,
            filter_mode=filter_mode,
            visibility="NO_ASTRONOMICAL_DARKNESS",
            priority_score=0.0,
            priority_rank=0,
            caveats=[
                "Astronomical darkness does not occur at this latitude/date. "
                "Consider a darker season or lower latitude."
            ],
        )

    transit = meridian_transit_utc(target.ra_hr, lat_deg, lon_deg, day)
    transit_alt = 90.0 - abs(lat_deg - target.dec_deg)

    # Sample grid
    steps = list(_time_steps(evening, morning, 30))
    moon_illum, moon_ra, moon_dec = moon_phase_and_position(julian_day(steps[len(steps) // 2]))
    threshold = moon_threshold(moon_illum, narrowband)

    valid_intervals: List[List[datetime]] = []
    current: List[datetime] = []
    for t in steps:
        alt, _ = target_altaz(target.ra_hr, target.dec_deg, lat_deg, lon_deg, t)
        moon_alt = _moon_alt(moon_ra, moon_dec, lat_deg, lon_deg, t)
        sep = angular_separation(target.ra_hr, target.dec_deg, moon_ra, moon_dec)
        moon_ok = moon_alt <= 0 or sep >= threshold
        if alt > 20.0 and moon_ok:
            current.append(t)
        else:
            if current:
                valid_intervals.append(current)
                current = []
    if current:
        valid_intervals.append(current)

    if not valid_intervals:
        next_info = _next_favorable(target, day, lat_deg, lon_deg, narrowband, filters) if search_forward else None
        next_msg = f"Next favorable: {next_info.get('date', 'unknown')}." if next_info else "No forward search performed."
        return CelestialData(
            target=target,
            transit_time_utc=transit,
            altitude_at_transit_deg=transit_alt,
            optimal_window=None,
            moon_phase_pct=moon_illum,
            moon_above_horizon_during_window=any(
                _moon_alt(moon_ra, moon_dec, lat_deg, lon_deg, t) > 0 for t in steps
            ),
            angular_separation_at_window_center_deg=0.0,
            filter_mode=filter_mode,
            visibility="UNFAVORABLE",
            priority_score=0.0,
            priority_rank=0,
            next_favorable=next_info,
            caveats=[f"No 30-min window with alt > 20 deg and moon sep >= {threshold:.0f} deg. {next_msg}"],
        )

    # Pick longest interval closest to transit
    def interval_score(interval: List[datetime]) -> float:
        center = interval[len(interval) // 2]
        dist_to_transit = abs((center - transit).total_seconds())
        return len(interval) * 1000 - dist_to_transit

    best = max(valid_intervals, key=interval_score)
    center = best[len(best) // 2]
    center_alt, center_az = target_altaz(target.ra_hr, target.dec_deg, lat_deg, lon_deg, center)
    moon_sep = angular_separation(target.ra_hr, target.dec_deg, moon_ra, moon_dec)
    moon_above = _moon_alt(moon_ra, moon_dec, lat_deg, lon_deg, center) > 0
    window = Window(
        start_utc=best[0],
        end_utc=best[-1] + timedelta(minutes=30),
        center_alt_deg=center_alt,
        center_az_deg=center_az,
        center_moon_sep_deg=moon_sep,
        duration_min=(best[-1] - best[0]).total_seconds() / 60.0 + 30.0,
    )

    # Priority score components
    altitude_score = max(0.0, min(10.0, (center_alt - 20.0) / 70.0 * 10.0))
    moon_score = max(0.0, min(10.0, (moon_sep - threshold) / (90.0 - threshold) * 10.0))
    if moon_illum < 25:
        moon_score = min(10.0, moon_score * 1.2)
    season_score = _season_score(target, day.month)
    eq_score = _equipment_match_score(target, 0.0, 0.0)
    priority = altitude_score * 0.35 + moon_score * 0.30 + season_score * 0.20 + eq_score * 0.15

    visibility = "FAVORABLE"
    caveats: List[str] = []
    if center_alt < 25:
        caveats.append("Target is low (20-25°); expect increased atmospheric extinction.")
    if window.duration_min < 90:
        visibility = "NARROW_WINDOW"
        caveats.append("Window is shorter than 90 minutes; integration time will be limited.")

    return CelestialData(
        target=target,
        transit_time_utc=transit,
        altitude_at_transit_deg=transit_alt,
        optimal_window=window,
        moon_phase_pct=moon_illum,
        moon_above_horizon_during_window=moon_above,
        angular_separation_at_window_center_deg=moon_sep,
        filter_mode=filter_mode,
        visibility=visibility,
        priority_score=priority,
        priority_rank=1,
        caveats=caveats,
    )


def _next_favorable(
    target: Target,
    start_day: date,
    lat_deg: float,
    lon_deg: float,
    narrowband: bool,
    filters: List[str],
    max_days: int = 60,
) -> Dict[str, Any]:
    """Search forward up to max_days for the next date with a valid window."""
    for offset in range(1, max_days + 1):
        d = start_day + timedelta(days=offset)
        data = compute_celestial(target, d, lat_deg, lon_deg, filters, search_forward=False)
        if data.visibility == "FAVORABLE" and data.optimal_window:
            return {
                "date": d.isoformat(),
                "window_start": data.optimal_window.start_utc.isoformat(),
                "window_end": data.optimal_window.end_utc.isoformat(),
                "moon_phase_pct": data.moon_phase_pct,
            }
    return {"date": None, "reason": "No favorable date found within 60 days"}


def rank_targets(celestial_results: List[CelestialData]) -> List[CelestialData]:
    """Assign priority ranks by descending priority score; unfavorable targets are ranked last."""
    def sort_key(c: CelestialData):
        favorable = c.visibility in ("FAVORABLE", "NARROW_WINDOW")
        return (0 if favorable else 1, -c.priority_score)

    sorted_results = sorted(celestial_results, key=sort_key)
    for i, c in enumerate(sorted_results, start=1):
        c.priority_rank = i
    return sorted_results


def generate_alternatives(
    primary_target: Target,
    day: date,
    lat_deg: float,
    lon_deg: float,
    filters: List[str],
    focal_length_mm: float,
    pixel_pitch_um: float,
    top_n: int = 5,
) -> List[CelestialData]:
    """Rank alternative DSO targets from the built-in catalog for the same night."""
    from .constants import TARGET_DB

    candidates: List[CelestialData] = []
    for catalog, info in TARGET_DB.items():
        if catalog == primary_target.catalog:
            continue
        t = Target(
            name=info["name"],
            catalog=catalog,
            type=TargetType(info["type"]),
            ra_hr=info["ra_hr"],
            dec_deg=info["dec_deg"],
            angular_size_arcmin=info.get("angular_size_arcmin"),
        )
        data = compute_celestial(t, day, lat_deg, lon_deg, filters, search_forward=False)
        if data.visibility in ("FAVORABLE", "NARROW_WINDOW"):
            # Recompute equipment-match score with real focal length
            data.priority_score = (
                data.priority_score * 0.85
                + _equipment_match_score(t, focal_length_mm, pixel_pitch_um) * 0.15
            )
            candidates.append(data)
    candidates.sort(key=lambda c: c.priority_score, reverse=True)
    for i, c in enumerate(candidates[:top_n], start=1):
        c.priority_rank = i
    return candidates[:top_n]
