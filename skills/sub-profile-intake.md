---
name: astrophotography-planner-profile-intake
description: Collects and validates user location, equipment specs, target objects, available dates, and experience level to build the planning profile for the Astrophotography Planner.
---

## Purpose

This sub-skill is the entry point for all astrophotography planning sessions. It gathers, validates, and normalizes the user's planning inputs into a structured profile object that all downstream sub-skills can consume without ambiguity. Missing or invalid inputs are caught here — not downstream — preventing wasted computation and misleading outputs.

The profile object is the single source of truth for a planning session. It encodes everything known about the user's physical context (location, elevation), equipment inventory, observing intentions (targets, dates), and skill level (which affects how technical the output recommendations should be).

---

## Inputs

The user must provide (at minimum):

| Field | Required | Format | Example |
|-------|----------|--------|---------|
| Location | Yes | Place name or decimal lat/lon | "Asheville, NC" or "35.5N, -82.6W" |
| Telescope / Lens | Yes | Model name or focal length + aperture | "Sky-Watcher 80ED (f=480mm, aperture=80mm)" |
| Camera | Yes | Model name or sensor specs (pixel pitch) | "ZWO ASI2600MC" or "pixel pitch=3.76µm" |
| Mount Type | Yes | Tracked or untracked, type | "EQ6-R Pro (equatorial tracked)" |
| Primary Target(s) | Yes | Object name or catalog number | "M42, NGC 7000" |
| Planned Date(s) | Yes | ISO date or date range | "2026-07-15" or "July 2026 (best night)" |
| Available Filters | Recommended | Filter types in collection | "CLS-CCD, Ha 7nm, OIII 7nm" |
| Experience Level | Recommended | Beginner / Intermediate / Advanced | "Intermediate" |
| Site Elevation | Optional | Meters above sea level | "850m" |

**Optional but useful:**
- Mount periodic error (arcsec peak-to-peak)
- Autoguider in use (yes/no + guide scope focal length)
- Temperature at planned shoot time (affects dark current estimates)
- Any specific compositional or technical goals ("I want to capture H-alpha emission," "I want a 2-panel mosaic")

---

## Workflow

### Step 1 — Receive User Inputs
Prompt the user for any missing required fields. Acceptable input formats:
- Natural language ("I'm shooting from rural Vermont")
- Structured ("lat=44.2, lon=-72.8, elevation=350m")
- Equipment model names (the sub-skill resolves to specs via SECOND-KNOWLEDGE-BRAIN.md equipment database)

### Step 2 — Geocode Location (if Place Name Provided)
If the user provides a place name rather than decimal coordinates:
1. Use WebSearch to geocode: query "{place name} latitude longitude"
2. Verify the result is unambiguous (e.g., "Springfield" needs state/country clarification)
3. Record the geocoded lat/lon and source

Fallback: if geocoding fails, prompt the user for decimal coordinates explicitly.

### Step 3 — Resolve Equipment Specifications
If the user provides an equipment model name:
1. Look up the camera in SECOND-KNOWLEDGE-BRAIN.md Section 8 (Equipment Reference Database)
2. Extract: pixel pitch (µm), full well capacity (e), read noise (e RMS), typical unity-gain ISO
3. Look up the telescope/lens: aperture (mm), focal length (mm), focal ratio
4. If model is not found in database → prompt user for manual specs (pixel pitch is critical for NPF Rule)

Flag any unresolved equipment specs as UNCONFIRMED in the profile — downstream sub-skills must handle UNCONFIRMED specs by prompting rather than assuming.

### Step 4 — Validate All Fields

Run the following validation checks:

| Check | Pass Condition | Failure Action |
|-------|---------------|----------------|
| Latitude range | -90 ≤ lat ≤ 90 | Prompt user to re-enter |
| Longitude range | -180 ≤ lon ≤ 180 | Prompt user to re-enter |
| Focal length | focal_length_mm > 0 | Prompt user |
| Pixel pitch | pixel_pitch_µm > 0 and < 20 | Prompt user; flag if unrealistic |
| Target names | At least 1 recognized object name or catalog number | Suggest common objects if blank |
| Dates | At least 1 date in the future (relative to today) | Warn if date is in the past |
| Experience level | One of: beginner, intermediate, advanced | Default to "intermediate" if not specified |

### Step 5 — Normalize Target Names
For each target:
1. Resolve common names to catalog designations: "Andromeda Galaxy" → M31; "Orion Nebula" → M42
2. Identify target type: emission nebula, reflection nebula, galaxy, open cluster, globular cluster, planetary nebula, planet, double star
3. Record approximate RA/Dec from SECOND-KNOWLEDGE-BRAIN.md or WebSearch if unknown
4. Flag any target that is a solar system object (planets, comets, moon) — these require specialized ephemeris handling in sub-celestial-planner

### Step 6 — Emit Validated Profile

Output the following profile structure (pass to all downstream sub-skills):

```json
{
  "location": {
    "name": "Asheville, NC, USA",
    "lat": 35.55,
    "lon": -82.55,
    "elevation_m": 660,
    "timezone": "US/Eastern"
  },
  "equipment": {
    "telescope": {
      "model": "Sky-Watcher 80ED",
      "focal_length_mm": 480,
      "aperture_mm": 80,
      "focal_ratio": 6.0
    },
    "camera": {
      "model": "ZWO ASI2600MC",
      "pixel_pitch_um": 3.76,
      "sensor_width_mm": 28.3,
      "sensor_height_mm": 19.0,
      "full_well_e": 50000,
      "read_noise_e": 1.0,
      "unity_gain": 100,
      "specs_source": "SECOND-KNOWLEDGE-BRAIN.md"
    },
    "mount": {
      "type": "equatorial_tracked",
      "model": "Sky-Watcher EQ6-R Pro",
      "periodic_error_arcsec": null,
      "guiding": false
    },
    "filters": ["CLS-CCD", "Ha 7nm", "OIII 7nm"]
  },
  "targets": [
    {
      "name": "Eagle Nebula",
      "catalog": "M16",
      "type": "emission_nebula",
      "ra_hr": 18.313,
      "dec_deg": -13.783
    }
  ],
  "dates": ["2026-07-15", "2026-07-16"],
  "experience_level": "intermediate",
  "user_goals": ["narrowband Ha imaging", "first emission nebula attempt"]
}
```

---

## Equipment Preset Library (Top 30 Popular Camera/Telescope Combos)

If the user gives only a kit nickname or a common camera+scope pair, resolve it to the full specs below by exact or fuzzy match. Each preset includes the resolved camera sensor specs, telescope focal length/aperture, typical mount class, and recommended default filter set.

| Preset Name | Camera | Pixel Pitch (µm) | Full Well (e⁻) | Read Noise (e⁻) | Unity Gain | Telescope | FL (mm) | Aperture (mm) | f/ | Mount Class | Default Filters |
|-------------|--------|------------------|----------------|-----------------|------------|-----------|---------|---------------|----|-------------|-----------------|
| Milky-Way DSLR Starter | Sony A7III | 5.92 | 51,200 | 2.3 | ISO 640 | Samyang 135mm f/2 | 135 | 67 | 2.0 | Untracked/tripod | None |
| Budget APS-C Widefield | Nikon D3400 | 3.92 | 22,000 | 3.5 | ISO 400 | Tokina 11-20mm f/2.8 @ 14mm | 14 | 5 | 2.8 | Untracked/tripod | None |
| Full-Frame Widefield | Sony A7R IV | 3.76 | 61,440 | 2.33 | ISO 320 | Sigma 14mm f/1.8 Art | 14 | 8 | 1.8 | Untracked/tripod | None |
| Astro-Modded DSLR | Canon EOS Ra | 6.28 | 98,304 | 2.7 | ISO 400 | Rokinon 24mm f/1.4 | 24 | 17 | 1.4 | Star tracker | None |
| Star-Tracker Color Kit | Sony A7III | 5.92 | 51,200 | 2.3 | ISO 640 | Samyang 135mm f/2 | 135 | 67 | 2.0 | Star tracker | None |
| Mini-RedCat Color | ZWO ASI2600MC | 3.76 | 50,000 | 1.0 | Gain 100 | William Optics RedCat 51 | 250 | 51 | 4.9 | Equatorial tracked | L-Pro, Ha |
| ED80 Color Workhorse | ZWO ASI2600MC | 3.76 | 50,000 | 1.0 | Gain 100 | Sky-Watcher Esprit 100ED | 550 | 100 | 5.5 | Equatorial tracked | L-Pro, Ha, OIII |
| Quattro Fast Newt | ZWO ASI2600MC | 3.76 | 50,000 | 1.0 | Gain 100 | Sky-Watcher Quattro 8CF | 800 | 200 | 4.0 | Equatorial tracked | L-Pro, Ha, OIII |
| Mono Narrowband Starter | ZWO ASI2600MM | 3.76 | 50,000 | 1.0 | Gain 100 | William Optics ZenithStar 61 | 360 | 61 | 5.9 | Equatorial tracked | Ha 7nm, OIII 7nm, SII 7nm, L, R, G, B |
| ASI533MC Refractor | ZWO ASI533MC | 3.76 | 50,000 | 0.8 | Gain 101 | William Optics RedCat 51 | 250 | 51 | 4.9 | Star tracker/EQ | L-eNhance |
| ASI294MC Fast Scope | ZWO ASI294MC | 4.63 | 63,700 | 1.2 | Gain 120 | Sky-Watcher Quattro 8CF | 800 | 200 | 4.0 | Equatorial tracked | L-Pro |
| Planetary C8 | ZWO ASI290MM | 2.9 | 14,000 | 1.0 | Gain 400 | Celestron EdgeHD 8" | 2032 | 203 | 10.0 | Equatorial tracked | R, G, B, IR-pass |
| Planetary C14 | ZWO ASI462MC | 2.9 | 13,500 | 0.9 | Gain 350 | Celestron C14 XLT | 3910 | 356 | 11.0 | Equatorial tracked | R, G, B, IR-pass |
| Beginner SCT Color | Canon EOS Ra | 6.28 | 98,304 | 2.7 | ISO 400 | Celestron EdgeHD 8" | 2032 | 203 | 10.0 | Alt-az/AVX | None |
| Portable Star-Adventurer | Sony A7III | 5.92 | 51,200 | 2.3 | ISO 640 | Sigma 24-70mm f/2.8 @ 50mm | 50 | 18 | 2.8 | Star tracker | None |
| Nikon D850 Landscape | Nikon D850 | 4.35 | 80,640 | 2.8 | ISO 64 | Nikkor 20mm f/1.8 | 20 | 11 | 1.8 | Untracked/tripod | None |
| QHY268C Wide Field | QHY268C | 3.76 | 50,000 | 1.2 | Gain 56 | Takahashi FSQ-85EDX | 450 | 85 | 5.3 | Equatorial tracked | L-Pro |
| ASI6200MM Mono Premium | ZWO ASI6200MM | 3.76 | 51,300 | 1.5 | Gain 100 | Takahashi FSQ-106EDX4 | 530 | 106 | 5.0 | Equatorial tracked + autoguider | Ha, OIII, SII, L, R, G, B |
| Atik 383L+ CCD Classic | Atik 383L+ | 5.4 | 25,500 | 10.0 | Native | Sky-Watcher Esprit 100ED | 550 | 100 | 5.5 | Equatorial tracked + autoguider | LRGB + Ha |
| One-Shot Color SCT | ZWO ASI071MC | 3.34 | 46,000 | 2.3 | Gain 90 | Celestron EdgeHD 8" | 2032 | 203 | 10.0 | Equatorial tracked | L-Pro |
| Rokinon 135mm Ha | Canon 6D | 6.54 | 79,000 | 3.6 | ISO 1600 | Rokinon 135mm f/2 | 135 | 67 | 2.0 | Star tracker | None |
| RASA 8 Hyperstar | ZWO ASI2600MC | 3.76 | 50,000 | 1.0 | Gain 100 | Celestron RASA 8" | 400 | 203 | 2.0 | Equatorial tracked | L-Pro |
| RASA 11 Hyperstar | ZWO ASI6200MM | 3.76 | 51,300 | 1.5 | Gain 100 | Celestron RASA 11" | 620 | 279 | 2.2 | Equatorial tracked + autoguider | LRGB + Ha |
| Takahashi Epsilon | ZWO ASI2600MC | 3.76 | 50,000 | 1.0 | Gain 100 | Takahashi Epsilon-180ED | 500 | 180 | 2.8 | Equatorial tracked | L-Pro |
| Borg 55FL Flattener | ZWO ASI533MC | 3.76 | 50,000 | 0.8 | Gain 101 | Borg 55FL | 250 | 55 | 4.5 | Equatorial tracked | L-Pro |
| Askar FRA300 | ZWO ASI2600MC | 3.76 | 50,000 | 1.0 | Gain 100 | Askar FRA300 | 300 | 60 | 5.0 | Equatorial tracked | L-Pro |
| Stellina SmartScope | Built-in Sony IMX178 | 2.4 | 32,000 | 2.2 | Gain auto | Vaonis Stellina apochromat | 400 | 50 | 8.0 | Integrated alt-az | None |
| Dwarf II SmartScope | Built-in 1/2.8" CMOS | 1.6 | 10,000 | 3.0 | Gain auto | Dwarf II dual lens | 100 | 25 | 4.0 | Integrated alt-az | None |
| Olympus OMD Astro | Olympus OM-1 | 3.34 | 40,000 | 2.0 | ISO 800 | Olympus 12mm f/2 | 12 | 6 | 2.0 | Star tracker | None |
| Fuji GFX Astro | Fuji GFX 50S | 5.3 | 70,000 | 3.0 | ISO 1600 | Fuji GF 23mm f/4 | 23 | 6 | 4.0 | Star tracker | None |

**Resolution rule:** if a preset is selected, populate every field from the table above and set `specs_source: "PRESET_LIBRARY"`. If the user modifies one value (e.g., "ASI2600MC but on a RedCat 51"), override only the changed field and set `specs_source: "PRESET_LIBRARY_WITH_USER_OVERRIDE"`.


## Outputs

A single validated profile object (JSON-like structure) as described in Step 6. This object is the input to:
- `sub-celestial-planner` (uses location + targets + dates)
- `sub-conditions-analyzer` (uses location + dates)
- `sub-equipment-configurator` (uses equipment + targets + experience_level)

---

## Quality Gate

Before passing the profile to downstream sub-skills, verify:

- [ ] `lat` and `lon` are numeric and within valid global ranges
- [ ] At least one target has a resolved `catalog` designation and approximate `ra_hr` / `dec_deg`
- [ ] At least one date is in the future
- [ ] `focal_length_mm` is confirmed (not null, not zero)
- [ ] `pixel_pitch_um` is confirmed — if UNCONFIRMED, flag the profile with `pixel_pitch_status: "UNCONFIRMED"` and note that NPF Rule calculation will be BLOCKED until confirmed
- [ ] Experience level is set (defaults to "intermediate" if missing)
- [ ] All equipment model lookups that failed are flagged with `specs_source: "USER_UNVERIFIED"`

**Hard block:** If lat/lon or focal_length_mm cannot be resolved, do NOT pass the profile to sub-celestial-planner. Return to the user with a specific request for the missing data.

**Soft flag:** If pixel_pitch_um is UNCONFIRMED, pass the profile but mark it DEGRADED for equipment configuration — sub-equipment-configurator will use a conservative generic value (5.0µm) and flag the assumption explicitly.


## Canonical Profile Schema

The validated Profile object emitted by this sub-skill is the canonical schema for the science-industry cluster when no cluster-wide profile schema is present. All downstream sub-skills consume the same field names and types, ensuring the skill can be wired into higher-level workflows without translation.
