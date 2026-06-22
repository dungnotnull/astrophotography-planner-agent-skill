---
name: astrophotography-planner-conditions-analyzer
description: Analyzes and scores all observing-condition factors — Bortle sky class, NELM, atmospheric seeing, transparency, jet stream — and produces a composite Session Quality Score with real-time data from authoritative forecast sources.
---

## Purpose

Sky conditions are the single variable the astrophotographer cannot control, but they are the most frequently underestimated planning factor. This sub-skill provides a rigorous, multi-factor conditions assessment anchored to established astronomical classification scales (Bortle, Antoniadi, Pickering) and real-time data from the most accurate forecasting services available.

The sub-skill produces a **Conditions Scorecard** — a transparent, cited assessment of every conditions factor that a photographer needs to make a go/no-go decision. When real-time data is unavailable, the sub-skill switches to DEGRADED DATA mode using climatological averages from SECOND-KNOWLEDGE-BRAIN.md and clearly labels every affected output.

---

## Inputs

From the validated profile:
- `location.lat`, `location.lon`, `location.elevation_m`
- `dates[]`: specific night(s) to analyze

---

## Workflow

### Step 1 — Fetch Bortle Class for Location

**Primary method:**
1. WebFetch the light pollution map: `https://www.lightpollutionmap.info/#zoom=8&lat={lat}&lng={lon}&state=eyJ2IjoiY2lhLWJvcnRsZSJ9`
2. Extract the Bortle class overlay value for the user's coordinates
3. Record source as `lightpollutionmap.info` with access timestamp

**Secondary method (if primary fetch fails):**
1. WebSearch: `"{city/region name}" Bortle class light pollution site:lightpollutionmap.info OR site:darksky.org`
2. Cross-reference with IDA dark-sky designations if available

**Tertiary fallback (DEGRADED):**
Use Falchi et al. (2016) global atlas estimates based on nearest population center:
- Metro area > 1M pop: Bortle 7–9
- City 100K–1M: Bortle 6–7
- Town 10K–100K: Bortle 5–6
- Rural suburb: Bortle 4–5
- Rural farmland: Bortle 3–4
- Dark countryside: Bortle 1–3

Label result as DEGRADED — ESTIMATED FROM POPULATION DENSITY.

### Step 2 — Estimate NELM from Bortle Class

Using the empirical formula from SECOND-KNOWLEDGE-BRAIN.md Section 1.1:
```
NELM (mag) ≈ 8.0 - 0.5 × (Bortle - 1)
```

| Bortle | NELM |
|--------|------|
| 1 | 7.5–8.0 |
| 2 | 7.0–7.5 |
| 3 | 6.5–7.0 |
| 4 | 6.0–6.5 |
| 5 | 5.5–6.0 |
| 6 | 5.0–5.5 |
| 7 | 4.5–5.0 |
| 8 | 4.0–4.5 |
| 9 | < 4.0 |

Compute `sky_darkness_score = max(0, 10 - (bortle_class - 1) × 10/8)`

### Step 3 — Fetch Atmospheric Seeing Forecast

Atmospheric seeing determines the apparent size of point sources (stars) as broadened by turbulence. Poor seeing blurs detail even with perfect optical systems.

**Primary sources (try in order):**

1. **Astrospheric** (North America, Europe): `https://astrospheric.com/?Latitude={lat}&Longitude={lon}`
   - Extracts: Pickering seeing index (1–10) forecast for each hour
   - Extracts: Antoniadi class equivalent
   - WebFetch the page and parse the seeing forecast table

2. **Clear Outside** (UK, Europe): `https://clearoutside.com/forecast/{lat}/{lon}`
   - Extracts: seeing rating (Poor/Average/Good/Excellent)
   - Maps to Pickering scale: Excellent=9, Good=7, Average=5, Poor=3

3. **Clear Dark Sky** (North America): `https://www.cleardarksky.com/csk/` + nearest chart link
   - Extracts: seeing color-coded scale (blue=best, red=worst)

**Map to Pickering Scale:**
- Excellent (Clear Outside) → Pickering 8–10 → Antoniadi I–II
- Good → Pickering 6–7 → Antoniadi II–III
- Average → Pickering 4–5 → Antoniadi III
- Poor → Pickering 1–3 → Antoniadi IV–V

Compute `seeing_score`:
```
seeing_score = pickering_forecast × 1.0  (already on 0–10 scale)
```

**Fallback (DEGRADED):**
Use climatological seeing averages from SECOND-KNOWLEDGE-BRAIN.md by latitude band and month:

| Latitude Band | Summer Seeing (Pickering avg) | Winter Seeing (Pickering avg) |
|---|---|---|
| Equatorial (0–15°) | 6–7 | 6–7 |
| Tropical (15–30°) | 6–8 | 7–8 |
| Mid-latitude (30–50°) | 4–6 | 5–7 |
| Polar (50–70°) | 3–5 | 4–6 |

Label as DEGRADED — CLIMATOLOGICAL AVERAGE.

### Step 4 — Fetch Transparency Forecast

Transparency reflects the clarity of the atmosphere — affected by water vapor, aerosols, high-altitude thin cirrus, and smoke. High transparency = more photons reach the sensor.

**Primary sources:**

1. **Clear Outside** transparency rating (fetch alongside seeing data): Clear/Good/Average/Poor/Very Poor
   - Maps to score: Clear=10, Good=8, Average=6, Poor=4, Very Poor=2

2. **Astrospheric transparency** (same fetch as seeing): 5-level scale
   - Maps to score: Excellent=10, Good=8, Average=5, Poor=3, Bad=1

3. **Cloud cover %** from any standard weather API (fallback):
   - Score: `transparency_score = 10 × (1 - cloud_cover_fraction)`

**Compute `transparency_score`**: average available ratings if multiple sources; flag source disagreement (> 2 points difference) as UNCERTAIN.

### Step 5 — Fetch Jet Stream Data

High-altitude jet stream winds (typically 8–12 km) are the primary driver of poor astronomical seeing. Jet stream directly overhead = turbulent seeing; jet stream 500+ km away = stable seeing.

**Primary sources:**

1. **Ventusky**: `https://www.ventusky.com/?p={lat};{lon};5&l=jet-stream` (wind at 250 hPa level)
   - Extract: jet stream wind speed at user's location (knots)
   - Threshold: < 30 knots overhead → good seeing likely; > 60 knots overhead → poor seeing certain

2. **Copernicus CAMS**: `https://atmosphere.copernicus.eu/` — download scintillation index forecast if available

**Jet Stream Impact Score:**
```
IF jet_speed_knots < 30: jet_score = 10
IF jet_speed_knots 30-60: jet_score = 10 - (jet_speed - 30) / 30 × 6  (linear 10→4)
IF jet_speed_knots > 60: jet_score = max(0, 4 - (jet_speed - 60) / 30 × 4)  (4→0)
```

**Fallback (DEGRADED):** Skip jet stream analysis; use seeing forecast from Step 3 as proxy.

### Step 6 — Integrated Conditions Score

Compute the **Composite Session Quality Score** using the weighted formula from SECOND-KNOWLEDGE-BRAIN.md Section 5.1:

```
Session_Score = (sky_darkness_score × 0.25) + (seeing_score × 0.25) + (transparency_score × 0.20) + (moon_score_placeholder × 0.20) + (altitude_score_placeholder × 0.10)
```

**Note:** `moon_score` and `altitude_score` are placeholders set to 5.0 (neutral) here — they are filled in by the main harness after sub-celestial-planner runs. The conditions sub-skill computes only the static site and atmospheric factors.

**Conditions-only score (for reporting):**
```
Conditions_Score = (sky_darkness_score × 0.33) + (seeing_score × 0.33) + (transparency_score × 0.34)
```

**Risk Flagging:**
- Conditions_Score ≥ 7: EXCELLENT — proceed with confidence
- Conditions_Score 5–6.9: GOOD — minor limitations; proceed with awareness of caveats
- Conditions_Score 3–4.9: MARGINAL — significant limitations; consider postponing for narrowband or bright-target work only
- Conditions_Score < 3: HIGH-RISK — strongly consider postponing; note: overcast (transparency = 0) scores 0

**Auto-generated Caveats by Condition:**
- If seeing < 4 (Antoniadi IV–V): "Poor seeing will significantly blur planetary detail and star PSF. DSO integration work is acceptable but expect soft stars."
- If transparency < 4: "Low transparency (cloud/haze) reduces effective collecting area; plan 30–50% additional integration time or postpone."
- If jet speed > 60 knots: "Jet stream directly overhead. Seeing will likely be poor to very poor (Pickering 1–3). Unsuitable for planetary or high-resolution work."
- If Bortle ≥ 7: "Severe light pollution detected. Narrowband imaging mandatory for emission nebulae. Broadband galaxy imaging will require LP filters and extended integration."

### Step 7 — Data Freshness Check

For each data source used:
1. Record the timestamp of the forecast data (not the access time — the data generation time)
2. If forecast data is > 24h old: flag as STALE — add caveat: "Forecast data older than 24 hours. Verify conditions before committing to the session."
3. If forecast is for a date > 72h in the future: add caveat: "Forecast reliability decreases significantly beyond 48–72 hours. Re-check within 24h of the planned session."

### Step 8 — Degraded Data Mode Handling

If one or more primary data sources are unavailable:
1. Apply fallbacks as described in Steps 1–5
2. Add to output: `data_mode: "DEGRADED"` with a list of which sources failed
3. Add to plan caveats: "Some or all conditions data is based on climatological averages or population-density estimates, not real-time measurements. Verify sky conditions with local reports (Clear Outside app, Cloudy Nights forum) before the session."

---

## Outputs

```json
{
  "bortle_class": 4,
  "bortle_source": "lightpollutionmap.info (2026-06-19T14:32Z)",
  "nelm_estimate_mag": 6.25,
  "sky_darkness_score": 6.25,
  
  "seeing_pickering": 7,
  "seeing_antoniadi": "II",
  "seeing_forecast_source": "Astrospheric (2026-06-19T12:00Z forecast for 2026-07-15T23:00Z)",
  "seeing_score": 7.0,
  
  "transparency_description": "Good",
  "transparency_score": 8.0,
  "transparency_source": "Clear Outside (2026-06-19T12:00Z)",
  
  "jet_stream_speed_knots": 25,
  "jet_stream_source": "Ventusky 250hPa (2026-06-19T14:00Z)",
  "jet_score": 10.0,
  
  "conditions_score": 7.1,
  "conditions_rating": "GOOD",
  
  "data_mode": "LIVE",
  "data_age_hours": 4.5,
  "forecast_freshness": "CURRENT",
  
  "caveats": [
    "Bortle 4 sky — narrowband filters will significantly improve contrast for emission nebulae"
  ],
  
  "session_go_recommendation": "GO — conditions are favorable. Minor light pollution limits broadband work; use available Ha filter for best results."
}
```

---

## Quality Gate

Before passing the conditions scorecard to the plan synthesis:

- [ ] `bortle_class` is a numeric value between 1–9
- [ ] `bortle_source` includes the data provider name and access timestamp
- [ ] `seeing_pickering` is present (may be ESTIMATED if in DEGRADED mode)
- [ ] `transparency_score` is present
- [ ] `conditions_score` is computed from the weighted formula (not a manual estimate)
- [ ] `data_mode` is explicitly `LIVE` or `DEGRADED`
- [ ] If `data_mode = DEGRADED`: at least one caveat explains which sources failed and what fallback was used
- [ ] If `conditions_score < 3`: the output includes a HIGH-RISK warning and a postponement recommendation
- [ ] `forecast_freshness` is evaluated: if data is stale (> 24h), a STALE caveat is included
- [ ] All numerical scores are on the 0–10 scale and within [0, 10]
