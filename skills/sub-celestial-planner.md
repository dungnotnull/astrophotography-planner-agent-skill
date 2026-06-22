---
name: astrophotography-planner-celestial
description: Calculates optimal shooting windows for each target by computing altitude/azimuth, meridian transit, moon phase, and angular separation — returning a ranked, time-stamped shooting schedule.
---

## Purpose

The celestial planner is the astronomical engine of the Astrophotography Planner skill. It transforms a validated user profile into a precise, time-indexed shooting schedule. Every window recommendation is derived from ephemeris data and quantitative celestial mechanics — never from general rules of thumb.

The planner enforces two hard constraints before recommending any window:
1. Target altitude > 20° (below this, atmospheric extinction exceeds 3 air masses and image quality degrades severely)
2. Moon angular separation meets the minimum threshold for the user's filter setup (broadband vs. narrowband)

When no window satisfies both constraints on the requested date, the planner does not silently produce a suboptimal plan — it flags the target as UNFAVORABLE and calculates the next favorable opportunity, preserving the user's photons for nights that will actually work.

---

## Inputs

From the validated profile object (sub-profile-intake output):
- `location.lat`, `location.lon`, `location.elevation_m`, `location.timezone`
- `targets[]`: array of `{name, catalog, type, ra_hr, dec_deg}`
- `dates[]`: array of ISO date strings
- `equipment.filters[]`: to determine broadband vs. narrowband constraint mode

---

## Workflow

### Step 1 — Fetch Astronomical Twilight Times

For each date in `dates[]`:
1. Use WebFetch to query USNO API: `https://aa.usno.navy.mil/rstt/oneday?ID=AA&year={Y}&month={M}&day={D}&lat={lat}&lon={lon}&label=site`
2. Extract: sunset, astronomical twilight start (sun altitude = -18°), astronomical twilight end (morning), sunrise
3. The valid imaging window is from `astro_twilight_evening` to `astro_twilight_morning`
4. Record all times in UTC with timezone offset for display

**Fallback:** If USNO API is unavailable, use the simplified approximation:
- Astronomical twilight start ≈ civil sunset + 60–90 min (depending on latitude and season)
- Use SECOND-KNOWLEDGE-BRAIN.md table of astronomical twilight durations by latitude and month
- Label result as DEGRADED — APPROXIMATE TWILIGHT TIMES

### Step 2 — Compute Target Altitude & Azimuth

For each target on each date, compute altitude (Alt) and azimuth (Az) at 30-minute intervals throughout the imaging window:

**Hour Angle (HA) calculation:**
```
HA = LST - RA_target
```
where LST = Local Sidereal Time at the observer's longitude and the given UTC time.

**Altitude from HA and Dec:**
```
sin(Alt) = sin(lat) × sin(dec) + cos(lat) × cos(dec) × cos(HA)
```

**Azimuth:**
```
cos(Az) = (sin(dec) - sin(Alt) × sin(lat)) / (cos(Alt) × cos(lat))
```

Compute at: T = astro_twilight_evening, T+30min, T+60min, ..., T = astro_twilight_morning

**WebFetch method (preferred):** Query Stellarium Web or the USNO Object Rise/Transit/Set API for the target's altitude curve. Parse the tabular output.

**Internal calculation method (fallback):** Implement the spherical trig formulas above using the target's RA/Dec and the observer's lat/lon, computing LST from date + UT + longitude.

### Step 3 — Identify Meridian Transit

Meridian transit (highest altitude) occurs when HA = 0:
```
Transit_UTC = (RA_target - longitude/15) mod 24 hours, adjusted for sidereal day
```

Transit altitude:
```
Alt_transit = 90° - |lat - dec|
```
(if lat and dec have the same sign and lat > dec, otherwise use the complement formula)

For targets that never rise above 20° from the observer's latitude:
```
Circumpolar condition: dec > lat - 70° (varies by exact latitude)
Never-visible condition: dec < lat - 90°
```

### Step 4 — Fetch Moon Data

For each date:
1. WebFetch USNO moonrise/moonset and phase API: `https://aa.usno.navy.mil/moon/phases`
2. Extract: `moon_phase_pct` (0–100% illumination), `moonrise_utc`, `moonset_utc`, `moon_ra_hr`, `moon_dec_deg`
3. For each imaging window hour, compute whether the moon is above the horizon

**Compute moon RA/Dec from phase angle (simplified):**
If USNO position data unavailable, estimate moon RA as approximately Sun RA + (phase_angle × 24/360) hours.

### Step 5 — Compute Angular Separation (Moon to Target)

For each target at each time step in the imaging window:
```
cos(sep) = sin(dec_moon) × sin(dec_target) + cos(dec_moon) × cos(dec_target) × cos((ra_moon - ra_target) × 15 × π/180)
sep_degrees = arccos(cos(sep)) × 180/π
```

Compute at each 30-minute interval. Record minimum separation during the imaging window as `moon_sep_min_deg` and the separation at the optimal window center.

### Step 6 — Determine Filter Mode and Moon Threshold

Based on `equipment.filters[]`:
- If any narrowband filter (Ha, OIII, SII, Hb) is present: `filter_mode = "narrowband"`; minimum moon separation = 15° (gibbous) to 25° (full)
- If only broadband or LP filters: `filter_mode = "broadband"`; minimum moon separation = 35° (quarter) to 60° (full)

Apply the lunar interference model from SECOND-KNOWLEDGE-BRAIN.md Section 1.5:

| Moon Illumination | Min Sep Broadband | Min Sep Narrowband |
|---|---|---|
| > 75% | 60° | 25° |
| 50–75% | 45° | 20° |
| 25–50% | 35° | 15° |
| < 25% | 25° | 10° |

### Step 7 — Identify Optimal Shooting Windows

For each target on each date, scan the 30-minute altitude/moon-separation grid:
1. Find all intervals where `alt > 20° AND moon_sep > threshold AND moon_above_horizon_only_if_sep_check_fails`
2. Select the longest continuous such interval that includes the meridian transit (or closest to it)
3. This is the `optimal_window`: `{start_utc, end_utc, center_utc, center_alt_deg, center_moon_sep_deg}`

**Edge cases:**
- Moon below horizon during entire window: moon separation constraint is satisfied unconditionally → `moon_constraint: "MOON_DOWN_NO_CONSTRAINT"`
- Target altitude never exceeds 20°: flag as `visibility: "BELOW_HORIZON_LIMIT"` → calculate next favorable date
- Target barely meets altitude constraint (20–25°): add caveat WARNING about atmospheric extinction at low altitude

### Step 8 — Handle UNFAVORABLE Targets

If no window satisfies both constraints on any requested date:
1. Compute the next date where the window is favorable (extend search up to 60 days forward)
2. Report: `{next_favorable_date, window, notes}`
3. Mark the original date attempt as UNFAVORABLE with reason code:
   - `MOON_TOO_BRIGHT` — moon illumination exceeds filter-mode threshold
   - `MOON_TOO_CLOSE` — angular separation below minimum
   - `BELOW_HORIZON` — target altitude < 20° all night
   - `WINDOW_TOO_SHORT` — optimal window < 90 minutes (insufficient for meaningful session)

### Step 9 — Rank Targets by Priority

For all targets with a valid optimal window, compute the priority score:

```
Priority = (altitude_score × 0.35) + (moon_score × 0.30) + (season_score × 0.20) + (equipment_match × 0.15)
```

- `altitude_score` = (alt_at_window_center - 20) / (90 - 20) clamped to [0, 1], scaled to 10
- `moon_score` = (moon_sep - threshold) / (90 - threshold) clamped to [0, 1], scaled to 10; adjust for illumination
- `season_score` = 10 if target within 2 months of optimal visibility; 5 if 3–4 months; 0 if past peak
- `equipment_match` = based on field of view match: FOV within 0.5×–2× of target angular size scores 10; outside range degrades proportionally

Output targets in descending priority order.

---

## Outputs

For each target, return:

```json
{
  "target": "Eagle Nebula (M16)",
  "catalog": "M16",
  "ra_hr": 18.313,
  "dec_deg": -13.783,
  "transit_time_utc": "2026-07-16T02:15:00Z",
  "altitude_at_transit_deg": 47.8,
  "optimal_window": {
    "start_utc": "2026-07-16T01:00:00Z",
    "end_utc": "2026-07-16T03:30:00Z",
    "duration_min": 150,
    "center_alt_deg": 47.5,
    "center_az_deg": 183.2
  },
  "moon": {
    "phase_pct": 18,
    "moonrise_utc": "2026-07-16T04:45:00Z",
    "moon_above_horizon_during_window": false,
    "angular_separation_at_window_center_deg": 87.0,
    "moon_constraint": "MOON_DOWN_NO_CONSTRAINT"
  },
  "filter_mode": "narrowband",
  "visibility": "FAVORABLE",
  "priority_score": 8.6,
  "priority_rank": 1,
  "season_note": "M16 at peak visibility June–August; this session is optimal",
  "imaging_window_utc": ["2026-07-16T01:00:00Z", "2026-07-16T03:30:00Z"],
  "caveats": []
}
```

---

## Quality Gate

Before passing celestial data to `sub-conditions-analyzer` and `sub-equipment-configurator`:

- [ ] Every target has an `altitude_at_transit_deg` value (not null)
- [ ] Every window has `start_utc` and `end_utc` that fall within the astronomical twilight window
- [ ] Every FAVORABLE target has `center_alt_deg > 20`
- [ ] Every FAVORABLE target has `angular_separation_at_window_center_deg > moon_threshold` OR `moon_above_horizon_during_window = false`
- [ ] At least one target is FAVORABLE OR the response includes UNFAVORABLE explanations with next-favorable-date
- [ ] Priority scores sum-to-weight: confirm all factors are applied (not all zeros)
- [ ] Twilight times are sourced (USNO or labeled DEGRADED if estimated)
- [ ] All UTC times include explicit timezone context
