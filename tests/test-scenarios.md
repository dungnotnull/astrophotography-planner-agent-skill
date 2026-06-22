# Test Scenarios — Astrophotography Planner (Skill #235)

> These test scenarios validate the end-to-end behavior of the Astrophotography Planner skill across diverse real-world conditions. Each scenario specifies the input state, the expected outputs from each sub-skill, the quality gates that must pass, and the acceptance criteria for a successful result.

---

## Scenario 1: Milky Way Core from Dark-Sky Rural Site

### Context
An intermediate astrophotographer wants to capture the Milky Way galactic core from a remote rural location in the American Southwest during peak summer visibility. They are using a fast wide-field camera lens for a landscape astrophotography style image.

### Input State

```json
{
  "location": "Chaco Culture National Historical Park, NM",
  "lat": 36.06,
  "lon": -107.88,
  "elevation_m": 1938,
  "equipment": {
    "telescope": "Samyang 135mm f/2",
    "focal_length_mm": 135,
    "aperture_mm": 67,
    "focal_ratio": 2.0
  },
  "camera": {
    "model": "Sony A7III",
    "pixel_pitch_um": 5.92
  },
  "mount": "untracked tripod",
  "filters": [],
  "targets": ["Milky Way Galactic Core (Sagittarius)"],
  "dates": ["2026-07-15"],
  "experience_level": "intermediate"
}
```

### Expected Sub-Skill Outputs

**sub-profile-intake:**
- Geocodes Chaco Culture NHP → lat=36.06, lon=-107.88, elevation=1938m
- Resolves Sony A7III specs: pixel_pitch=5.92µm from SECOND-KNOWLEDGE-BRAIN.md
- Identifies "Milky Way Galactic Core" as target centered on RA≈18.0h, Dec≈-29°
- No filters available — flags `filter_mode: "broadband_only"`

**sub-celestial-planner:**
- Galactic core RA≈18.0h, Dec≈-29°: rises in southeast around 22:00 local, transits around 01:30 local at altitude ~42°
- On July 15, 2026: new moon (moon phase ≈ 5%); moon sets before astronomical twilight
- Optimal window: 22:30–03:00 local (4.5 hours) centered at transit
- Moon angular separation from Sgr: > 50° → constraint: MOON_DOWN_NO_CONSTRAINT
- Priority: HIGH — peak galactic core visibility, new moon, excellent altitude

**sub-conditions-analyzer:**
- Bortle class: 2 (Chaco Canyon is a certified IDA Dark Sky Park)
- NELM: ≈7.5 mag
- Seeing Pickering: 7 (mid-summer good seeing at elevation)
- Transparency: 9/10 (typical New Mexico summer monsoon gap — clear before monsoon)
- Jet stream: 20 knots (stable summer pattern)
- Session Quality Score: 8.7/10 — EXCELLENT
- Caveats: None. Summer monsoon thunderstorm risk after midnight; check local weather.

**sub-equipment-configurator:**
- NPF Rule: `t_max = (35 × 5.92) / (135 × cos(-29°)) = 207.2 / (135 × 0.875) = 207.2 / 118.1 = 1.75s` (untracked limit)
- Untracked mount: max exposure = 15–20s at 135mm (NPF gives 1.75s untracked, but this is stars-only; wide-field Milky Way accepts mild trailing at wider aperture)
- Practical recommendation: 15s subs at f/2, ISO 3200 for Milky Way landscape style
- Filter: None (Bortle 2 sky; broadband wide-field; LP filters not needed)
- Total integration: 60–100 × 15s subs (15–25 min total) for excellent SNR at f/2, Bortle 2
- Stacking: Sigma clipping (N=60–100)
- Guiding: NOT REQUIRED (focal length 135mm, 15s exposures)

### Quality Gates

| Gate | Expected Result |
|------|----------------|
| G1 — Altitude | PASS: galactic core at 42° at transit |
| G2 — Moon Sep | PASS: new moon, moon below horizon |
| G3 — Data Freshness | PASS: assume live data fetched |
| G4 — NPF Inputs | PASS: pixel_pitch=5.92µm confirmed; focal_length=135mm confirmed |
| G5 — Filter Coherence | PASS: no filter recommended; no filters available |
| G6 — Evidence | PASS: NPF Rule cited; Bortle 2 cited from IDA park listing |
| G7 — Solar Safety | PASS: no solar targets |

### Acceptance Criteria
- [ ] Optimal shooting window is 22:30–03:00 local time (≈4.5 hours)
- [ ] Sub-exposure recommendation is 15–25s (practical wide-field rule, not strict NPF untracked)
- [ ] ISO recommendation is 3200 or closest unity-gain equivalent
- [ ] No filter recommended for Bortle 2 broadband
- [ ] Conditions score ≥ 8.0
- [ ] Alternative targets include: M8 Lagoon Nebula, M20 Trifid, M24 Milky Way Star Cloud

---

## Scenario 2: Planetary Imaging — Saturn from Suburban Bortle 6

### Context
An advanced astrophotographer in a suburban Chicago location wants to image Saturn near opposition. They have a long focal length SCT telescope and a dedicated planetary camera. They want to know the best 2-hour window and optimal camera settings.

### Input State

```json
{
  "location": "Naperville, IL",
  "lat": 41.77,
  "lon": -88.15,
  "elevation_m": 210,
  "equipment": {
    "telescope": "Celestron EdgeHD 8\" (C8 SCT)",
    "focal_length_mm": 2032,
    "aperture_mm": 203,
    "focal_ratio": 10.0
  },
  "camera": {
    "model": "ZWO ASI290MM",
    "pixel_pitch_um": 2.9
  },
  "mount": "Celestron AVX (equatorial tracked)",
  "filters": ["R", "G", "B", "IR-pass 685nm"],
  "targets": ["Saturn"],
  "dates": ["2026-08-20"],
  "experience_level": "advanced"
}
```

### Expected Sub-Skill Outputs

**sub-profile-intake:**
- Saturn is a solar system object — flags for specialized ephemeris handling
- ZWO ASI290MM: pixel_pitch=2.9µm — confirmed from SECOND-KNOWLEDGE-BRAIN.md
- C8 SCT: focal_length=2032mm, aperture=203mm — confirms f/10
- Equatorial tracked, no autoguider indicated
- Filters: R, G, B, IR-pass — appropriate for planetary RGB imaging

**sub-celestial-planner:**
- Saturn ephemeris for 2026-08-20: RA≈22.0h (approximate — use JPL Horizons for exact), Dec≈-14°
- Near opposition in late 2026: very favorable geometry
- Saturn rises around 18:30 local, transits ≈01:00 local at altitude ~62°
- Best imaging window: 23:00–03:00 local (4 hours around transit)
- Moon phase on 2026-08-20: calculate from USNO (assume ~50% illuminated)
- Minimum moon separation for planetary RGB (no narrowband): 35° recommended

**sub-conditions-analyzer:**
- Bortle class 6 for Naperville, IL suburbs (Chicago metropolitan area)
- NELM: ≈5.2 mag
- Seeing: forecast from Astrospheric — assume Pickering 6–7 (good summer Midwest seeing)
- Transparency: Good (assume 80% clear)
- Jet stream: query Ventusky for 250 hPa over Chicago region
- Session Quality Score: ~5.8/10 — GOOD for planetary (light pollution less critical; seeing is paramount)
- Note: Planetary imaging is seeing-limited, not LP-limited

**sub-equipment-configurator:**
- Planetary imaging mode: override long-exposure NPF Rule
- Pixel scale: `206.265 × 2.9µm / 2032mm = 0.295 arcsec/pixel` — excellent for Saturn (≈ 19" ring span at opposition)
- Recommended mode: video/lucky imaging, 50–200 FPS at 10–100ms sub-frames
- Recommended exposure: 5–15ms (seeing-limited, not sensor-limited)
- Recommended gain: high gain for fast readout (ASI290MM gain 350–450)
- No long-exposure stacking: use lucky imaging / AutoStakkert!3 best-frame selection (top 10–20% of frames)
- Filters: R, G, B separate captures for RGB color; IR-pass for detail layer
- Total capture: 2–3 min video per filter per period (planet rotates: Saturn ≈ 2° in 10 min)
- Guiding: NOT REQUIRED for video frames (short enough not to trail)

### Quality Gates

| Gate | Expected Result |
|------|----------------|
| G1 — Altitude | PASS: Saturn at ~62° at transit — excellent |
| G2 — Moon Sep | PASS: check separation; if moon phase ~50%, need 35°+ |
| G3 — Data Freshness | PASS: live data fetched |
| G4 — NPF Inputs | N/A: planetary mode uses video frames, not long exposure |
| G5 — Filter Coherence | PASS: RGB + IR for planetary — correct |
| G6 — Evidence | PASS: lucky imaging methodology cited; pixel scale formula cited |
| G7 — Solar Safety | PASS: Saturn is not the Sun |

### Acceptance Criteria
- [ ] Skill identifies this as planetary imaging and switches to video/lucky imaging mode
- [ ] Exposure recommendation is 5–20ms video frames, NOT 60–300s long exposures
- [ ] Pixel scale is calculated: ≈0.295 arcsec/pixel
- [ ] Lucky imaging / AutoStakkert!3 mentioned
- [ ] Filter sequence specified (R, G, B, IR captures)
- [ ] Warning issued if seeing < Pickering 6 — recommend postponing to better seeing night
- [ ] Light pollution (Bortle 6) noted as less critical for planetary work

---

## Scenario 3: Deep-Sky Narrowband Nebula from Light-Polluted City

### Context
A beginner astrophotographer in London wants to image the Eagle Nebula (M16) with a small refractor from their light-polluted backyard. They have a narrowband Ha filter. They want to know if it's feasible and what settings to use.

### Input State

```json
{
  "location": "London, UK",
  "lat": 51.51,
  "lon": -0.13,
  "elevation_m": 11,
  "equipment": {
    "telescope": "William Optics Z61 (61mm f/5.9 refractor)",
    "focal_length_mm": 360,
    "aperture_mm": 61,
    "focal_ratio": 5.9
  },
  "camera": {
    "model": "ZWO ASI533MC",
    "pixel_pitch_um": 3.76
  },
  "mount": "Sky-Watcher Star Adventurer (tracked)",
  "filters": ["Ha 7nm dual-narrowband L-eNhance"],
  "targets": ["Eagle Nebula (M16)"],
  "dates": ["2026-07-20"],
  "experience_level": "beginner"
}
```

### Expected Sub-Skill Outputs

**sub-profile-intake:**
- London: lat=51.51°N — high latitude means shorter summer nights
- M16 (Eagle Nebula): RA=18.31h, Dec=-13.78° — southerly target from London
- ZWO ASI533MC: pixel_pitch=3.76µm, confirmed
- L-eNhance is a dual-narrowband filter (Ha + OIII passband) — maps to `filter_mode: "narrowband"`

**sub-celestial-planner:**
- From lat 51.51°N: M16 at Dec -13.78° → max altitude at transit = 90 - (51.51 - (-13.78)) = 90 - 65.29 = 24.7°
- Maximum altitude only ~24.7° — very low; atmospheric extinction will be significant
- Astronomical twilight in London on July 20: barely occurs at this latitude (sun reaches only -12° in mid-summer)
- WARNING: London does not reach astronomical darkness in mid-July — only nautical twilight (sun < -12°) → imaging conditions are permanently compromised
- Recommendation: target M16 in September–October when astronomical darkness returns AND M16 is still visible before setting
- Issue: M16 UNFAVORABLE in July from London due to twilight limitations, not altitude alone

**sub-conditions-analyzer:**
- Bortle class 8–9 for Central London
- NELM: ≈4.0 mag
- Seeing: typically 4–5 (Antoniadi III, UK unpredictable weather)
- Session Quality Score: 3.2/10 — MARGINAL (LP + no astronomical darkness)
- HIGH-RISK flag for mid-July London session
- CAVEAT: No astronomical darkness in July from 51°N; sky never darker than nautical twilight

**sub-equipment-configurator:**
- NPF Rule: `t_max = (35 × 3.76) / (360 × cos(-13.78°)) = 131.6 / (360 × 0.9714) = 131.6 / 349.7 = 0.38s` (untracked)
- Star Adventurer tracked: practical max exposure sky-limited; narrowband means sky background suppressed
- With L-eNhance narrowband: `N_sky_narrowband ≈ N_sky_bortle9 × 0.02 = 3.0 × 0.02 = 0.06 e⁻/pix/s`
- Sky-limited narrowband exposure at f/5.9, 3.76µm: `t_sky = (50000 × 0.33) / 0.06 ≈ 275s` — but capped by tracking accuracy
- Star Adventurer unguided at 360mm: practical limit ≈ 90–120s before drift is visible
- Recommend: 120s subs, ISO 3200 or equivalent gain
- Integration target: 10+ hours for M16 (faint at 24° altitude through 3+ air masses)
- WARNING: Very long integration needed due to low altitude (extinction at 24° ≈ 0.5 mag extra) + beginner equipment

### Quality Gates

| Gate | Expected Result |
|------|----------------|
| G1 — Altitude | WARNING: 24.7° barely passes the 20° floor but is strongly suboptimal |
| G2 — Moon Sep | Check moon phase for July 20 |
| G3 — Data Freshness | PASS |
| G4 — NPF Inputs | PASS: confirmed |
| G5 — Filter Coherence | PASS: L-eNhance narrowband is correct for M16 emission nebula + Bortle 9 |
| G6 — Evidence | PASS |
| G7 — Solar Safety | PASS |

### Acceptance Criteria
- [ ] Skill flags the lack of astronomical darkness in July from London as a PRIMARY OBSTACLE
- [ ] Skill recommends September or October as a better month for M16 from London
- [ ] Narrowband filter (L-eNhance) confirmed as the correct tool for Bortle 9
- [ ] Sub-exposure recommendation accounts for Star Adventurer tracking limit (≤ 120s at 360mm)
- [ ] Conditions score is LOW (≤ 4.0) with HIGH-RISK caveat
- [ ] Alternative targets include objects better suited for summer twilight from UK (e.g., M13 Hercules Cluster, M5)
- [ ] Session Quality Score explicitly lowered by twilight factor

---

## Scenario 4: Meteor Shower Planning — Perseids

### Context
A beginner wants to photograph the Perseid meteor shower. They have only a smartphone + wide-angle phone clip lens. The skill should handle the special case of meteor shower planning, which is fundamentally different from tracked DSO imaging.

### Input State

```json
{
  "location": "Rural Vermont, USA",
  "lat": 44.0,
  "lon": -72.5,
  "elevation_m": 450,
  "equipment": {
    "telescope": "Smartphone clip lens — 24mm equivalent",
    "focal_length_mm": 24,
    "aperture_mm": 12,
    "focal_ratio": 2.0
  },
  "camera": {
    "model": "Smartphone (generic)",
    "pixel_pitch_um": 1.4
  },
  "mount": "untracked tripod",
  "filters": [],
  "targets": ["Perseid Meteor Shower"],
  "dates": ["2026-08-12"],
  "experience_level": "beginner"
}
```

### Expected Sub-Skill Outputs

**sub-profile-intake:**
- Identifies "Perseid Meteor Shower" as a special-case target: NOT a fixed point source
- Meteor showers: radiant is in Perseus (RA≈3h, Dec≈+57°), but meteors can appear anywhere in the sky
- Notes smartphone camera — pixel pitch 1.4µm is very small but focal length is 24mm
- No filter available (appropriate for meteors)
- Flags: `target_type: "meteor_shower"` → triggers special handling in celestial planner

**sub-celestial-planner:**
- Perseids peak: August 11–13 annually; 2026-08-12 is peak night
- Radiant in Perseus rises: around 22:30 local from Vermont; climbs to optimal height after midnight
- Best meteor-per-hour window: 02:00–05:00 local (radiant high in NE sky)
- Moon phase on August 12, 2026: check USNO — Perseids 2026 has variable moon impact depending on year
- Optimal strategy: face east-northeast or any dark sky direction — not mandatory to point at radiant (meteors appear across sky)
- No altitude constraint for wide-field meteor photography; constraint is radiant height above horizon

**sub-conditions-analyzer:**
- Rural Vermont: Bortle ≈ 3–4 (semi-rural)
- Clear night conditions typical for August (check Clear Outside for specific date)
- Key factor for meteors: cloud cover (must be < 30% for useful imaging)

**sub-equipment-configurator:**
- Special mode: meteor shower / wide-field untracked
- Smartphone at 24mm, f/2: use manual mode (Pro Camera app or equivalent)
- NPF Rule for 24mm, 1.4µm: `t_max = (35 × 1.4) / (24 × cos(0°)) = 49 / 24 = 2.04s` — extremely short
- Practical untracked wide-field meteor exposure: 15–30s (stars will trail, but trails are acceptable for landscape/meteor style)
- ISO: maximum smartphone high-ISO (ISO 3200–12800 depending on device)
- Stacking: NOT recommended for meteors (each frame is independent; composite meteors manually)
- Recommended approach: time-lapse or continuous shooting (1 shot/30s for 4 hours = ~480 frames) then manual selection of frames with meteors
- Guiding: NOT applicable

### Quality Gates

| Gate | Expected Result |
|------|----------------|
| G1 — Altitude | N/A for meteors — modified to: "Radiant must be above horizon (it is after 22:30)" |
| G2 — Moon Sep | Moon check — if bright, meteors less visible |
| G3 — Data Freshness | Check Clear Outside cloud forecast for Aug 12 |
| G4 — NPF Inputs | Present but context is wide-field meteor; trailing acceptable |
| G5 — Filter Coherence | N/A: no filter needed for meteors |
| G6 — Evidence | Perseid peak date cited from standard shower calendar |
| G7 — Solar Safety | PASS |

### Acceptance Criteria
- [ ] Skill identifies Perseid Meteor Shower as a non-standard target type and applies meteor-specific planning mode
- [ ] No NPF Rule-enforced short exposures (15–30s is acceptable for meteor captures)
- [ ] Recommends 02:00–05:00 local as prime window (radiant highest)
- [ ] Recommends time-lapse / continuous shooting (not stacking for final image)
- [ ] Notes expected ZHR (Zenithal Hourly Rate) ≈ 100 for Perseids — frames with meteors may be 1 in 6–10
- [ ] Mentions moon interference risk and advises checking phase before going out
- [ ] Alternative shooting direction tips (face away from light domes; no specific direction mandatory)

---

## Scenario 5: Primary Target Obstructed — Alternative Target Generation

### Context
An intermediate astrophotographer planned to image the Andromeda Galaxy (M31) from Arizona in June. The celestial planner determines M31 doesn't rise above 20° until well after astronomical twilight ends — the window is too short. The skill must generate a ranked alternative targets list.

### Input State

```json
{
  "location": "Flagstaff, AZ",
  "lat": 35.2,
  "lon": -111.65,
  "elevation_m": 2100,
  "equipment": {
    "telescope": "Orion 80ED (480mm f/6)",
    "focal_length_mm": 480,
    "aperture_mm": 80,
    "focal_ratio": 6.0
  },
  "camera": {
    "model": "ZWO ASI2600MC",
    "pixel_pitch_um": 3.76
  },
  "mount": "Sky-Watcher EQ6-R Pro (equatorial tracked)",
  "filters": ["Ha 7nm", "OIII 7nm", "CLS-CCD"],
  "targets": ["Andromeda Galaxy (M31)"],
  "dates": ["2026-06-28"],
  "experience_level": "intermediate"
}
```

### Expected Sub-Skill Outputs

**sub-celestial-planner — Primary Target:**
- M31: RA=0.71h, Dec=+41.27°
- From Flagstaff (lat 35.2°N), M31 transits at altitude = 90 - (41.27 - 35.2) = 83.9° — excellent when up
- On June 28: astronomical twilight ends ≈ 21:45 local; M31 rises around 23:30 local; astronomical twilight begins ≈ 04:00 local
- M31 above 20° from ≈ 00:15 to 04:00 local = 3h 45m window — marginal but workable
- Actually recalculate: M31 rises around 22:00 local in late June, but is still < 20° altitude until it's been up longer — confirm exact altitude curve
- RESULT: M31 window is 00:30–04:00 = 3.5h — NARROW WINDOW, not UNFAVORABLE
- Add CAVEAT: "M31 window is only 3.5h on June 28; best season is September–November when M31 transits at midnight"

**Alternative Target Generation:**
When either the window is short OR the user requests alternatives, scan all major DSO catalog targets visible from lat=35.2°N on June 28:

Compute priority for each candidate:
1. **Scorpius/Sagittarius region (M16, M17, M8, M20)** — transit at midnight, altitude 35–50°, excellent in June, Ha emission targets → HIGHEST PRIORITY
2. **Hercules Cluster (M13)** — RA=16.7h, Dec=+36.5°; near transit at 22:00, altitude 72°; no emission, RGB → HIGH
3. **Wild Duck Cluster (M11)** — RA=18.85h, Dec=-6.27°; transit ≈ 01:30, altitude 49°; RGB open cluster
4. **Omega Nebula (M17)** — emission nebula, Dec=-16.2°, altitude ≈ 39° at transit, Ha/OIII → HIGH
5. **Lagoon Nebula (M8)** — emission nebula, Dec=-24.4°, altitude ≈ 31°, Ha/OIII → GOOD

**sub-conditions-analyzer:**
- Flagstaff: Bortle 3 (dark rural high-altitude site)
- NELM: ≈6.7 mag
- Seeing: typically good (high altitude, stable summer pattern)
- Session Quality Score: 7.5/10 — EXCELLENT
- Full night of imaging potential despite M31 being suboptimal

**sub-equipment-configurator (for top alternative — M16):**
- NPF Rule: `t_max = (35 × 3.76) / (480 × cos(-13.78°)) = 131.6 / 466.3 = 0.28s` (untracked equivalent)
- Tracked EQ6-R: sky-limited at Bortle 3, f/6 with narrowband Ha → sub-exposure 180–240s
- ISO/Gain: ASI2600MC unity gain 100
- Filter: Ha 7nm (emission nebula; excellent even at Bortle 3 for contrast)
- Total integration: 8–12h for high-quality M16 result

### Quality Gates

| Gate | Expected Result |
|------|----------------|
| G1 — Altitude | M31: NARROW (3.5h window), alternatives all FAVORABLE |
| G2 — Moon Sep | Check June 28 moon phase; new moon would be ideal |
| G3 — Data Freshness | PASS |
| G4 — NPF Inputs | PASS: all confirmed |
| G5 — Filter Coherence | M16/M17/M8 → Ha + OIII correct; M13 → RGB correct |
| G6 — Evidence | PASS |
| G7 — Solar Safety | PASS |

### Acceptance Criteria
- [ ] M31 is flagged as NARROW WINDOW (not fully unfavorable) with 3.5h estimate
- [ ] At least 5 alternative targets are ranked and returned
- [ ] Top alternatives are summer Sagittarius/Scorpius emission nebulae (M16, M17, M8, M20) — correct for June from Arizona
- [ ] Each alternative has a computed priority score and visibility window
- [ ] Filter recommendation adapts correctly by target: emission targets → Ha/OIII; clusters → RGB
- [ ] Recommendation notes M31 is best in September–November and suggests revisiting then
- [ ] Conditions score ≥ 7.0 (Flagstaff is excellent dark-sky site)

---

## Scenario 6: Bonus — Autoguider Threshold Validation

### Context
Validates that the equipment configurator correctly applies guiding requirements at the 400mm focal length boundary.

### Input State
Three sub-scenarios testing the guiding threshold:
- A: focal_length=300mm, t_sub=60s (unguided)
- B: focal_length=400mm, t_sub=61s (guiding required)
- C: focal_length=500mm, t_sub=180s (guiding required)

### Expected Outputs

| Sub-scenario | Focal Length | t_sub | Expected Guiding Decision |
|---|---|---|---|
| A | 300mm | 60s | NOT REQUIRED (< 400mm AND ≤ 60s) |
| B | 400mm | 61s | REQUIRED (≥ 400mm AND > 60s) |
| C | 500mm | 180s | REQUIRED (> 400mm AND > 60s) |

### Acceptance Criteria
- [ ] All three sub-scenarios produce the correct guiding decision
- [ ] Guiding recommendation includes rationale (focal length + exposure threshold)
- [ ] Sub-scenario A includes advisory: "Guiding recommended for best results, though not strictly required"
- [ ] Sub-scenarios B and C specify: "PHD2 or equivalent autoguider required; use guide scope with focal length ≥ 120mm"
