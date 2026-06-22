---
name: astrophotography-planner-equipment-configurator
description: Computes optimal camera settings for each target — ISO, exposure time via NPF Rule, filter selection, stacking plan, and guiding requirements — grounded in SNR models and equipment-specific sensor physics.
---

## Purpose

This sub-skill is the camera-physics engine of the Astrophotography Planner. It translates the user's equipment specs, sky conditions (Bortle class, seeing), and target characteristics into precise, actionable camera settings — not generic advice.

Every numerical recommendation is derived from a named, computable formula:
- **Exposure time:** NPF Rule (Edelmann formula) for star-trail avoidance; sky-background model for maximum sky-limited sub exposure
- **ISO:** unity-gain range from sensor specs; histogram-target method for sky background fill
- **Filter:** Bortle class × emission type matrix (from SECOND-KNOWLEDGE-BRAIN.md)
- **Stacking:** statistical method selection based on sub-frame count and noise characteristics
- **Total integration:** SNR model calibrated to target image quality level

The sub-skill gracefully degrades if pixel pitch is UNCONFIRMED (flagged by sub-profile-intake): it uses a conservative generic value (5.0µm) and clearly marks affected calculations as ESTIMATED.

---

## Inputs

From the validated profile object and upstream sub-skills:
- `equipment.camera.pixel_pitch_um` (critical — may be UNCONFIRMED)
- `equipment.camera.read_noise_e`, `equipment.camera.full_well_e`, `equipment.camera.unity_gain`
- `equipment.telescope.focal_length_mm`, `equipment.telescope.focal_ratio`
- `equipment.mount.type`, `equipment.mount.guiding` (true/false)
- `equipment.filters[]`
- `targets[].dec_deg` and `targets[].type` (from sub-celestial-planner output)
- `conditions.bortle_class`, `conditions.seeing_pickering`, `conditions.transparency_score` (from sub-conditions-analyzer)
- `profile.experience_level`

---

## Workflow

### Step 1 — Validate Pixel Pitch

Check `equipment.camera.pixel_pitch_um` status:
- If confirmed and > 0: proceed normally
- If UNCONFIRMED: set `pixel_pitch_um = 5.0` (conservative generic value); append WARNING: "Pixel pitch unconfirmed — NPF exposure times are estimated using 5.0µm generic value. Verify your camera's actual pixel pitch before applying."

Record: `npf_pixel_pitch_used = {value}µm`, `npf_pixel_pitch_status = CONFIRMED | ESTIMATED`

### Step 2 — Apply NPF Rule (Per Target)

For each target in the shooting plan:

**Formula:**
```
t_max_npf (seconds) = (35 × p) / (f × cos(δ))
```
Where:
- `p` = pixel pitch in µm (from Step 1)
- `f` = focal length in mm
- `δ` = target declination in degrees (absolute value)

**Calculate:**
1. Compute `t_max_npf` for each target
2. If mount is tracked (`mount.type = equatorial_tracked`) with autoguider (`mount.guiding = true`):
   - Increase by guiding correction factor: `t_max_guided = t_max_npf × 3.0` (guided tracking reduces apparent pixel drift)
   - Cap at 600s for thermal/dark current reasons
3. If mount is tracked but unguided:
   - Use `t_max_npf` directly (periodic error may limit further; add caveat if PE > 5 arcsec)
4. If mount is untracked (alt-az, tripod):
   - `t_max = min(t_max_npf, 30s)` regardless of formula (mount drift dominates)
   - Add STRONG WARNING: "Untracked mount severely limits deep-sky imaging quality."

**Example calculation (display in output):**
```
Camera: ZWO ASI2600MC (pixel_pitch = 3.76µm)
Telescope: Sky-Watcher 80ED (focal_length = 480mm)
Target: Eagle Nebula (dec = -13.78°)

t_max_npf = (35 × 3.76) / (480 × cos(-13.78°))
          = 131.6 / (480 × 0.9714)
          = 131.6 / 466.3
          = 0.28s  ← This is untracked exposure limit

With EQ6-R Pro tracked (no guiding):
t_max_tracked = 0.28 × 60 (mount arc-minute rule) → use NPF tracking formula:
```

**NPF Rule for tracked mounts (accurate form):**
```
t_max_tracked = (35 × p) / (f × (cos(δ) + (drift_arcsec_per_min / pixel_scale_arcsec)))
```
Where `pixel_scale_arcsec = 206.265 × p / f` (plate scale formula).

For typical tracked mounts with PE < 10 arcsec, the practical t_max for a tracked equatorial mount is:
```
t_max_tracked ≈ (NPF_untracked × 60) limited by: sub-frame SNR and sky saturation
```
In practice, tracked exposures are sky-background limited (Step 3), not NPF-limited.

### Step 3 — Sky-Background-Limited Exposure

Calculate the maximum exposure before the sky background fills more than 1/3 of the sensor's full well capacity:

**Approximate sky background flux (photoelectrons/pixel/second):**
```
N_sky ≈ sky_surface_brightness_ADU_per_sec × QE_fraction
```

Sky surface brightness in e⁻/pixel/second by Bortle class (from SECOND-KNOWLEDGE-BRAIN.md empirical data):

| Bortle | Approx Sky Background (e⁻/pixel/s at f/6, 5µm pixel) |
|--------|------------------------------------------------------|
| 1 | 0.01 |
| 2 | 0.02 |
| 3 | 0.05 |
| 4 | 0.10 |
| 5 | 0.20 |
| 6 | 0.40 |
| 7 | 0.80 |
| 8 | 1.50 |
| 9 | 3.00 |

Scale by focal ratio: `N_sky_adjusted = N_sky_table × (6 / focal_ratio)²`
Scale by pixel size: `N_sky_adjusted × (p / 5.0)²`

**Sky-limited maximum exposure:**
```
t_sky_limited = (full_well_e × 0.33) / N_sky_adjusted
```
(Fill 33% of full well with sky background = safe headroom for bright stars)

### Step 4 — Recommend Sub-Exposure

```
t_sub = min(t_max_npf_tracked, t_sky_limited, 300)
```

Additional rules:
- `t_sub ≥ t_min_read_noise_limited` where `t_min = (10 × read_noise_e²) / N_sky_adjusted`
  - If t_sub < t_min: WARNING — "Sub-exposures are read-noise limited. Increase ISO or use longer focal ratio to improve sky background signal."
- For narrowband filters: increase t_sub by 4–8× (narrowband passes ~1% of broadband sky flux); re-run sky-limited calculation with `N_sky_narrowband = N_sky_broadband × 0.02` for 7nm Ha filter
- For planetary targets: override with `t_sub = max(1/500s, seeing_smear_limit)`; planetary imaging uses video-mode high frame rate, not long exposure

### Step 5 — Recommend ISO / Gain

**For DSLR cameras:**
- Recommend unity-gain ISO (where sensor gain = 1 e⁻/ADU, minimizing read noise while not compressing DR)
- Typical range: ISO 800–3200 for modern full-frame; ISO 400–1600 for APS-C
- Rule: expose so sky background ADU is at ~1/3 of histogram peak in a 30-second test frame

**For dedicated astronomy cameras (ASI, QHY, Atik):**
- Recommend the published unity-gain value (from SECOND-KNOWLEDGE-BRAIN.md equipment table)
- For cooled cameras: run at manufacturer's recommended cooling setpoint (typically -10°C to -20°C below ambient) to minimize dark current
- For uncooled CMOS: note dark current is significant; recommend shorter sub-exposures (< 120s) and bias/dark calibration

**ISO Recommendation Table:**

| Camera Type | Bortle 1–3 | Bortle 4–6 | Bortle 7–9 |
|-------------|-----------|-----------|-----------|
| Full-frame DSLR | ISO 1600–3200 | ISO 800–1600 | ISO 400–800 |
| APS-C DSLR | ISO 800–1600 | ISO 400–800 | ISO 200–400 |
| Dedicated mono ASI | Unity gain setting | Unity gain | Unity gain |
| Dedicated color ASI | Unity gain | Unity gain | Unity gain |

### Step 6 — Filter Recommendation

Using the Bortle class × emission type matrix from SECOND-KNOWLEDGE-BRAIN.md Section 1.7:

**Decision Logic:**
```
IF target.type = "emission_nebula":
    IF bortle >= 7: MANDATORY narrowband (Ha, OIII)
    IF bortle 5-6: RECOMMENDED narrowband; ACCEPTABLE broadband + LP
    IF bortle <= 4: OPTIONAL narrowband; broadband RGB works well

IF target.type = "reflection_nebula" OR target.type = "galaxy":
    IF bortle >= 7: LP filter (CLS, L-Pro, L-eNhance) + broadband
    IF bortle 5-6: LP filter recommended
    IF bortle <= 4: broadband RGB; LP optional

IF target.type = "planetary_nebula":
    ALL bortle classes: narrowband (Ha + OIII minimum)

IF target.type = "open_cluster" OR target.type = "globular_cluster":
    ALL bortle classes: broadband RGB only (no nebulosity to filter)

IF target.type = "planet":
    Planetary-specific: IR-pass or colored filters (R, G, B); no LP/narrowband
```

**Match against available filters:** Cross-reference recommendation against `equipment.filters[]`. If recommended filter is not available, offer next-best alternative and note the imaging quality impact.

### Step 7 — Calculate Total Integration Time

**Target SNR for quality levels (empirical from astrophotography community benchmarks):**

| Quality Target | Minimum SNR (per pixel in brightest nebula regions) | Total Integration |
|----------------|---------------------------------------------------|-------------------|
| Presentable (social media) | SNR > 10 | ~2–4h (bright nebulae), ~6–10h (galaxies) |
| High quality (AstroBin top-75%) | SNR > 20 | ~6–10h (bright nebulae), ~15–25h (galaxies) |
| Publication / competition | SNR > 40 | ~15–30h (bright nebulae), >30h (faint DSOs) |

**Calculate subs needed:**
```
N_subs_min = ceil(SNR_target² × (N_sky + N_dark + N_read²/t_sub) / (N_signal² × t_sub))
```

For practical use, simplify to time-based estimate:
- Bright emission nebulae (M42, M16, M17): 3–5h for presentable, 8–12h for high quality
- Mid-brightness DSOs (M31, M51, M81): 8–15h for presentable, 20–30h for high quality
- Faint DSOs (NGC 891 edge-on, Horsehead standalone): 15h+ for presentable

Calculate available integration from window duration:
```
available_subs = floor(window_duration_min × 60 / (t_sub + overhead_per_sub_sec))
```
Where `overhead_per_sub_sec ≈ 15s` (download, dithering, guiding correction).

If available integration < minimum for quality target: add CAVEAT with recommendation to:
1. Add more nights
2. Use faster focal ratio
3. Lower quality target for this session

### Step 8 — Stacking and Calibration Recommendations

**Stacking method:**
- N ≥ 30 subs: Kappa-Sigma Clipping (removes hot pixels, satellite trails, cosmic rays efficiently)
- N = 15–29: Winsorized Sigma Clipping (more conservative; prevents over-rejection with small N)
- N < 15: Median stack (simple; robust with very few frames)

**Calibration frames required:**

| Frame Type | When Required | Quantity |
|-----------|--------------|----------|
| Bias frames | Always (DSLR) | 30–50 |
| Dark frames | Always (especially uncooled cameras) | 20–30 at same ISO/temp |
| Flat frames | Always | 20–50 per filter |
| Flat darks | If camera has amp glow | 20 at flat exposure time |

**Dithering:** Recommended always (especially for single-shot color cameras) — dithering between subs shifts the image by 3–10 pixels to randomize fixed-pattern noise. Requires guiding software (PHD2, N.I.N.A.) with dither commands.

### Step 9 — Guiding Requirements

| Condition | Guiding Required? | Recommendation |
|-----------|------------------|---------------|
| Focal length > 400mm AND t_sub > 60s | YES | Use autoguider; PHD2 + guide scope recommended |
| Focal length > 400mm AND t_sub ≤ 60s | RECOMMENDED | Drift alignment at minimum |
| Focal length 200–400mm | RECOMMENDED | Multi-star guiding preferred |
| Focal length < 200mm AND t_sub ≤ 30s | NOT REQUIRED | Good polar alignment sufficient |
| Untracked mount | N/A | Star trails inevitable above 15–30s at any focal length |

---

## Outputs

For each target, return:

```json
{
  "target": "Eagle Nebula (M16)",
  "recommended_iso": 1600,
  "iso_note": "Unity gain for ZWO ASI2600MC at Gain 100 ≈ ISO 1600 equivalent",
  "sub_exposure_sec": 180,
  "sub_exposure_method": "sky-limited (Bortle 4 × f/6 × 3.76µm pixel) = 210s; capped at 180s for safety margin",
  "npf_t_max_untracked_sec": 0.28,
  "npf_t_max_tracked_sec": "sky-limited (mount tracking error not limiting factor at 480mm)",
  "npf_inputs": {"pixel_pitch_um": 3.76, "focal_length_mm": 480, "target_dec_deg": -13.78, "source": "CONFIRMED — ASI2600MC spec + scope spec"},
  "filter_recommendation": "Ha 7nm",
  "filter_rationale": "M16 is an emission nebula; Bortle 4 sky — narrowband maximizes contrast",
  "filter_available": true,
  "total_integration_target": "6h (presentable quality)",
  "subs_for_target": 120,
  "subs_available_tonight": 47,
  "nights_to_complete": 3,
  "stacking_method": "Kappa-Sigma (N=47 subs)",
  "calibration_frames": {
    "bias": 30,
    "darks": "20 at 180s, matched temperature",
    "flats": "30 per filter"
  },
  "dithering": "RECOMMENDED — use PHD2 dither every 3 subs",
  "guiding_required": false,
  "guiding_note": "480mm focal length at 180s: polar alignment sufficient; guiding recommended for best results",
  "cooling_setpoint_C": -10,
  "warnings": []
}
```

---

## Quality Gate

Before passing equipment configuration to the plan synthesis step:

- [ ] NPF Rule calculation explicitly states `pixel_pitch_um`, `focal_length_mm`, and `dec_deg` in the output
- [ ] `sub_exposure_sec` is not greater than `t_sky_limited` for the Bortle class and focal ratio
- [ ] Filter recommendation is present for every non-planetary target
- [ ] Filter recommendation has been cross-checked against `equipment.filters[]` — if recommended filter is unavailable, a fallback is stated
- [ ] ISO recommendation is within the documented unity-gain range for the camera model, or explicitly justified
- [ ] Guiding requirement is stated (required / recommended / not required) for every target
- [ ] Stacking method corresponds to the computed number of available subs
- [ ] If pixel pitch is UNCONFIRMED, every affected output field is marked ESTIMATED
- [ ] No planetary target has been assigned LP or narrowband filter (incorrect application)
