# PROJECT-detail.md — Astrophotography Planner (Idea #235)

---

## Executive Summary

The Astrophotography Planner skill transforms the chaotic, multi-variable problem of night-sky photography planning into a structured, evidence-based workflow. The skill ingests user-provided location, equipment specs, and target objects, then applies a rigorous analytical pipeline — celestial mechanics, Bortle-scale sky classification, NPF Rule exposure calculation, atmospheric seeing indices, and real-time weather transparency — to produce a professional, session-ready shooting plan. The plan includes an optimal shooting window, per-target camera settings, a sky-conditions scorecard, and a ranked list of alternative targets if primary targets are unfavorable.

---

## Problem Statement

### Why Planning Matters for Astrophotography

Astrophotography is uniquely unforgiving: a single miscalculation can invalidate an entire night's data collection. Key failure modes include:

1. **Object below horizon:** Targets selected without altitude/azimuth modeling will be obstructed by terrain or atmosphere at the planned shoot time.
2. **Moon interference:** The moon within 40–60° of a target and above 20% illumination will wash out faint DSO (Deep Sky Object) detail, rendering exposures unusable regardless of equipment quality.
3. **Atmospheric seeing collapse:** Poor jet-stream positioning creates turbulent seeing (Antoniadi IV–V), blurring detail even at short focal lengths. The difference between Antoniadi I and V can equate to 2–3 arcseconds of PSF broadening.
4. **Light pollution mismatch:** Planning a 20-hour narrowband mosaic from a Bortle 7 site (suburban sky) without LP filters is inefficient; the same time from a Bortle 3 site (rural) with a broadband setup yields far superior SNR.
5. **Incorrect exposure parameters:** Applying the simplified 500 Rule instead of the NPF Rule for a specific sensor/focal length combination produces unacceptable star trailing, wasting exposures.
6. **Weather transparency ignorance:** High-altitude cloud cover invisible to ground observers can still scatter enough light to degrade images by 1–2 magnitudes of limiting magnitude.

Professional-grade planning tools (Stellarium, AstroPlanner, Nightscape) exist but require significant domain expertise to configure. This skill democratizes expert-level planning by automating the analytical pipeline while remaining accessible to intermediate and advanced amateurs.

---

## Target Users & Use Cases

### Primary Users
- **Intermediate amateurs** (1–3 years experience): own a tracked mount and DSLR/mirrorless or dedicated astronomy camera; comfortable with stacking software but lack systematic planning practice.
- **Advanced amateurs / semi-professionals**: operate observatory setups; need rapid multi-target scheduling for limited clear nights.
- **Astrophotography educators**: need repeatable, citation-backed planning rationale for teaching materials.

### Trigger Examples

| User Says | Skill Does |
|-----------|-----------|
| "Plan a Milky Way core shoot from lat 35.5N, lon -82.6W on June 28" | Runs full pipeline: galactic core altitude window, moon check, Bortle class for location, NPF Rule for user's lens/sensor, outputs 3-hour optimal window |
| "Best nights this month for the Orion Nebula from rural France?" | Computes meridian transit windows for M42 across the month, ranks by moon phase separation and forecasted seeing |
| "What ISO and exposure should I use for the Andromeda Galaxy with my ASI2600MC and 80mm refractor?" | Runs sub-equipment-configurator: sensor size, pixel pitch, focal length → NPF Rule exposure max, SNR-optimal ISO range, suggested sub-frame count |
| "My sky is Bortle 6 — should I use an LP filter for the Crab Nebula?" | Runs conditions analysis + equipment config: recommends narrowband (Ha/OIII) or LP filter based on target emission characteristics and sky class |
| "Show me alternatives if Andromeda is too low tonight" | Celestial planner ranks all DSOs by altitude, moon separation, and SNR potential for the user's equipment and sky class |

---

## Harness Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    /astrophotography-planner                      │
│                    (main.md — Harness Entry Point)               │
└──────────────────────────┬──────────────────────────────────────┘
                           │
            ┌──────────────▼──────────────┐
            │   Stage 1: Profile Intake    │
            │   sub-profile-intake.md      │
            │   Inputs: location, equip,   │
            │   targets, dates, experience  │
            │   Output: validated profile  │
            └──────────────┬──────────────┘
                           │
            ┌──────────────▼──────────────┐
            │  Stage 2: Celestial Planning │
            │  sub-celestial-planner.md    │
            │  Inputs: profile + targets   │
            │  Tools: USNO almanac,        │
            │  WebSearch, ephemeris data   │
            │  Output: visibility windows, │
            │  transit times, moon data    │
            └──────────────┬──────────────┘
                           │
            ┌──────────────▼──────────────┐
            │ Stage 3: Conditions Analysis │
            │ sub-conditions-analyzer.md   │
            │ Inputs: location + dates     │
            │ Tools: WebFetch forecasts,   │
            │ lightpollutionmap.info       │
            │ Output: Bortle class, seeing │
            │ score, transparency rating  │
            └──────────────┬──────────────┘
                           │
            ┌──────────────▼──────────────┐
            │ Stage 4: Equipment Config    │
            │ sub-equipment-configurator   │
            │ Inputs: profile + conditions │
            │ Tools: NPF Rule calculator,  │
            │ SNR models, filter DB        │
            │ Output: ISO, exposure, f/#,  │
            │ filter stack, stacking plan  │
            └──────────────┬──────────────┘
                           │
            ┌──────────────▼──────────────┐
            │  Stage 5: Quality Gate       │
            │  Validate all outputs        │
            │  Check evidence citations    │
            │  Verify altitude > 20°       │
            │  Verify moon sep > 40°       │
            │  Confirm settings are safe   │
            └──────────────┬──────────────┘
                           │
            ┌──────────────▼──────────────┐
            │  Stage 6: Plan Synthesis     │
            │  Assemble shooting plan doc  │
            │  Include scorecard, settings,│
            │  alternatives, citations     │
            └─────────────────────────────┘
```

---

## Full Sub-Skill Catalog

### 1. sub-profile-intake

| Attribute | Detail |
|-----------|--------|
| **Purpose** | Collect, validate, and normalize all user-provided inputs required for downstream planning calculations |
| **Inputs** | Location (lat/lon or place name), equipment specs (telescope, camera, mount, filters), target objects, available night(s), experience level |
| **Outputs** | Validated JSON-like profile: `{location, lat, lon, elevation, equipment: {telescope, camera, sensor_size, pixel_pitch, focal_length, mount_type, filters[]}, targets[], dates[], experience_level}` |
| **Tools Used** | WebSearch (geocoding if place name given), Read (SECOND-KNOWLEDGE-BRAIN equipment DB) |
| **Quality Gate** | Lat/lon must be numeric and within valid range; at least one target must be named; at least one date must be in the future; equipment focal length must be > 0 |

### 2. sub-celestial-planner

| Attribute | Detail |
|-----------|--------|
| **Purpose** | Calculate when and where each target is optimally positioned, accounting for moon interference |
| **Inputs** | Validated profile from sub-profile-intake |
| **Outputs** | Per-target data: `{target, ra, dec, transit_time_utc, altitude_at_transit, visibility_window_start, visibility_window_end, moon_phase_pct, moon_angular_separation_deg, optimal_window_utc, priority_rank}` |
| **Tools Used** | WebFetch (USNO API, Stellarium Web, ephemeris sources), WebSearch, Read (SECOND-KNOWLEDGE-BRAIN almanac data) |
| **Quality Gate** | Object altitude at planned time must exceed 20° (atmospheric extinction threshold); moon separation must exceed 30° minimum (40° recommended for broadband); transit time must fall within astronomical twilight window |

### 3. sub-conditions-analyzer

| Attribute | Detail |
|-----------|--------|
| **Purpose** | Assess and score all sky-condition factors: light pollution, atmospheric seeing, transparency, and weather |
| **Inputs** | Location (lat/lon), date(s) from profile |
| **Outputs** | `{bortle_class, nelm_estimate, seeing_antoniadi, seeing_pickering, transparency_rating, jet_stream_altitude_km, forecast_source, conditions_score_0_to_10, caveats[]}` |
| **Tools Used** | WebFetch (lightpollutionmap.info, Clear Outside, Astrospheric, Copernicus CAMS), WebSearch |
| **Quality Gate** | Bortle class must be sourced from authoritative map or verified measurement; conditions score must flag any value below 4/10 as HIGH-RISK; forecast must include a data-freshness timestamp |

### 4. sub-equipment-configurator

| Attribute | Detail |
|-----------|--------|
| **Purpose** | Compute optimal camera settings and stacking strategy for each target given equipment and sky conditions |
| **Inputs** | Equipment profile + conditions score + per-target data |
| **Outputs** | Per-target settings: `{target, recommended_iso, max_exposure_npf_sec, recommended_sub_exposure_sec, aperture_f_ratio, filter_recommendation, total_integration_time_hr, stack_count, dithering, guiding_required, notes[]}` |
| **Tools Used** | Read (SECOND-KNOWLEDGE-BRAIN NPF tables, SNR models), WebSearch (AstroBin benchmarks for equipment) |
| **Quality Gate** | NPF Rule calculation must cite sensor pixel pitch and focal length; ISO recommendation must be within the camera's unity-gain range or explicitly justify deviation; filter recommendation must match sky class and target emission type |

---

## E2E Execution Flow

```
1. User invokes /astrophotography-planner [optional: target, location, date]

2. sub-profile-intake activated:
   a. If location is a place name → WebSearch geocode to lat/lon
   b. Prompt for missing required fields (location, equipment, target, date)
   c. Validate all fields against known constraints
   d. If equipment model is recognized → load preset specs from SECOND-KNOWLEDGE-BRAIN
   e. Emit validated profile → pass to Step 3

3. sub-celestial-planner activated:
   a. Fetch ephemeris data for each target on each date (USNO or equivalent)
   b. Calculate altitude/azimuth throughout the night at 30-min intervals
   c. Identify astronomical twilight start and end
   d. Compute moon phase and position for each date
   e. Calculate angular separation between moon and each target at each hour
   f. Identify optimal window: target altitude > 20°, moon sep > 40°, in twilight window
   g. If no optimal window → flag target as UNFAVORABLE, suggest next favorable date
   h. Rank targets by combined score (altitude at transit + moon separation + seasonal bonus)
   i. Emit per-target celestial data → pass to Step 4

4. sub-conditions-analyzer activated:
   a. Fetch Bortle class for user's location from lightpollutionmap.info
   b. Fetch seeing forecast from Clear Outside or Astrospheric for each date
   c. Fetch jet stream altitude data from Copernicus CAMS or equivalent
   d. Compute NELM estimate from Bortle class: NELM ≈ 7.93 - 5×log10(1.5^(Bortle-1))
   e. Score transparency (0–10) from cloud cover forecast + jet stream position
   f. Score seeing (0–10) from Antoniadi/Pickering indices
   g. Flag high-risk nights (overall conditions < 4/10) with explicit warning
   h. If real-time data unavailable → fall back to climatological averages from SECOND-KNOWLEDGE-BRAIN, add DEGRADED DATA caveat
   i. Emit conditions scorecard → pass to Step 5

5. sub-equipment-configurator activated:
   a. Retrieve pixel pitch and sensor size for user's camera
   b. Apply NPF Rule: max_exposure = (35 × pixel_pitch_mm) / (focal_length_mm × cos(dec))
   c. Adjust for seeing: if seeing score < 5, tighten exposure to avoid blurring
   d. Recommend ISO: target sky background to fill 1/3 of histogram; typical unity-gain range
   e. Calculate SNR per sub-frame and total integration time needed for target SNR target
   f. Recommend filter: broadband for Bortle ≤ 4; LP filter for Bortle 5–6; narrowband for Bortle ≥ 7
   g. Specify stacking: sigma-clipping for subs > 30; Winsorized sigma for fewer
   h. Flag guiding requirement: necessary if focal length > 400mm or max_exposure > 60s
   i. Emit per-target equipment configuration

6. Quality Gate Review:
   a. Verify each target has altitude > 20° in the recommended window
   b. Verify moon separation meets minimum thresholds
   c. Verify NPF Rule inputs (pixel_pitch, focal_length) are sourced, not assumed
   d. Verify conditions score is current (data age < 24h) or clearly flagged as stale
   e. Verify filter recommendation matches emission type of target
   f. Check for internal consistency (e.g., ISO recommendation matches LP filter use)
   g. All quality gate failures → surface as explicit caveats in the final plan

7. Shooting Plan Synthesis:
   a. Assemble final document (see Output Format)
   b. Include all citations with URL or standard reference
   c. Include alternative targets ranked by feasibility
   d. Include contingency recommendations for unfavorable conditions
   e. Present to user
```

---

## Quality Gates Definition

| Gate | Criterion | Failure Action |
|------|-----------|---------------|
| G1 — Altitude | Target altitude > 20° during planned window | Mark target UNFAVORABLE; provide next favorable date |
| G2 — Moon Separation | Moon angular separation ≥ 30° (broadband) or ≥ 15° (narrowband) | Warn user; recommend narrowband filter; add to caveats |
| G3 — Data Freshness | Conditions forecast data age < 24h | Flag as STALE; use climatological fallback with caveat |
| G4 — NPF Inputs Sourced | Pixel pitch and focal length explicitly confirmed | Request user confirmation; do not estimate silently |
| G5 — Filter Coherence | Filter recommendation matches target emission type and Bortle class | Surface inconsistency; offer alternative filter recommendation |
| G6 — Evidence Citations | All quantitative recommendations cite a method or source | Block output until citation is resolved |
| G7 — Safety Check | No claims about physical eye safety for solar or bright-object work | Always add solar safety disclaimer if solar targets mentioned |

---

## Test Scenarios

See `tests/test-scenarios.md` for full scenario definitions.

**Summary (5 required):**
1. Milky Way core planning from dark-sky rural site
2. Planetary imaging (Saturn) from suburban Bortle 6 location
3. Deep-sky nebula (Eagle Nebula) with narrowband filter from light-polluted city
4. Meteor shower (Perseids) observation planning
5. Alternative target generation when primary target is obstructed

---

## Key Design Decisions

1. **NPF Rule over 500 Rule:** The NPF Rule (incorporating pixel pitch and declination) produces significantly more accurate maximum exposure times for modern high-resolution sensors. The 500 Rule is only mentioned for context/comparison.

2. **Bortle scale as primary sky classifier:** The Bortle 1–9 scale is the most widely recognized standardized sky-darkness classification among amateur astronomers and is directly mappable to NELM estimates and filter recommendations.

3. **Graceful degradation for real-time data:** When Clear Outside, Astrospheric, or Copernicus CAMS are unavailable, the skill falls back to SECOND-KNOWLEDGE-BRAIN climatological data for the location (monthly average seeing, typical jet stream position by season) and clearly labels the plan as using DEGRADED DATA.

4. **Filter recommendation anchored to Bortle and emission type:** Broadband RGB is recommended for Bortle ≤ 4; Light Pollution (LP/CLS) filters for Bortle 5–6 reflection nebulae and galaxies; narrowband (Ha, OIII, SII) for emission nebulae regardless of Bortle class, and exclusively for Bortle ≥ 7.

5. **Moon interference model:** The skill applies a two-factor moon interference test: (a) angular separation from target and (b) lunar illumination percentage. A full moon (100%) requires 60°+ separation; a quarter moon (50%) requires 40°+ for broadband, 20°+ for narrowband.

6. **Sub-skill composability:** All four sub-skills can be invoked independently (e.g., "just give me the camera settings for my ASI2600MC") without running the full harness, enabling power-user workflows.

7. **AstroBin benchmark integration:** Where equipment benchmarks are needed (e.g., sensor noise floor, read noise at specific ISO), the knowledge updater pulls verified data from AstroBin imaging analytics and Cloudy Nights test reports.
