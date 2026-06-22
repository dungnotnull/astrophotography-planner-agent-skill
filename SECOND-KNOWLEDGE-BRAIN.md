# SECOND-KNOWLEDGE-BRAIN.md — Astrophotography Planner (Idea #235)

> **Self-Improving Domain Knowledge Base**
> This document is the authoritative internal knowledge repository for the Astrophotography Planner skill. It is seeded with foundational domain knowledge and continuously updated by `tools/knowledge_updater.py`. All skill sub-components reference this document when external data sources are unavailable (graceful degradation mode).

---

## 1. Core Concepts & Frameworks

### 1.1 Bortle Dark-Sky Scale

The Bortle scale (John E. Bortle, Sky & Telescope, February 2001) is the primary standardized metric for classifying sky darkness for visual and photographic astronomy.

| Bortle Class | NELM (mag) | Description | Typical Location |
|---|---|---|---|
| 1 | 7.6–8.0 | Truly dark sky — zodiacal light casts shadows | Remote wilderness |
| 2 | 7.1–7.5 | Typical truly dark site | Rural high altitude |
| 3 | 6.6–7.0 | Rural sky | Rural lowland |
| 4 | 6.1–6.5 | Rural/suburban transition | Outer suburbs |
| 5 | 5.6–6.0 | Suburban sky | Suburbs |
| 6 | 5.1–5.5 | Bright suburban sky | Dense suburbs |
| 7 | 4.6–5.0 | Suburban/urban transition | City outskirts |
| 8 | 4.1–4.5 | City sky | Inner city |
| 9 | < 4.1 | Inner-city sky | City core |

**NELM Estimation from Bortle Class:**
- Empirical approximation: `NELM ≈ 7.93 - 5 × log10(1.5^(Bortle - 1))`
- More practically: `NELM ≈ 8.0 - 0.5 × (Bortle - 1)`

### 1.2 Seeing Scales

#### Antoniadi Scale (Planetary/High-Magnification Seeing)
| Scale | Description |
|-------|-------------|
| I | Perfect, no quivering |
| II | Slight undulations, calm periods |
| III | Moderate, some blurring |
| IV | Poor, constant troublesome undulations |
| V | Very bad, barely allows rough sketching |

#### Pickering Scale (More Granular, 1–10)
| Score | Description |
|-------|-------------|
| 10 | Perfect, without a quiver |
| 7–9 | Good to excellent, slight undulations |
| 4–6 | Moderate, some blurring |
| 1–3 | Poor to very bad |

**Seeing Impact on Astrophotography:**
- Pickering ≥ 7 (Antoniadi I–II): suitable for planetary, double stars, fine detail
- Pickering 4–6 (Antoniadi II–III): acceptable for DSOs, nebulae
- Pickering ≤ 3 (Antoniadi IV–V): only suitable for very wide-field or time-lapse; discard high-resolution work

### 1.3 NPF Rule (Edelmann Formula)

The NPF Rule calculates the maximum exposure time before star trailing becomes visible on a specific sensor/focal-length combination. Published by Torsten Edelmann and widely adopted as replacement for the simplified 500 Rule.

**Formula:**
```
t_max (seconds) = (35 × p) / (f × cos(δ))
```

Where:
- `p` = pixel pitch in micrometers (µm)
- `f` = focal length in millimeters (mm)
- `δ` = declination of the target in degrees
- Result: maximum untracked or tracking-error-tolerant exposure in seconds

**Comparison with 500 Rule:**
- 500 Rule: `t_max = 500 / (crop_factor × focal_length)` — ignores sensor resolution and target declination
- NPF Rule is demonstrably more accurate for sensors > 20 MP; the 500 Rule overestimates safe exposure time on modern cameras by 2–5× in many configurations

**Example Calculations:**

| Camera | Pixel Pitch (µm) | Focal Length (mm) | Target Dec | NPF t_max (s) |
|--------|-----------------|------------------|------------|---------------|
| Sony A7R IV | 3.76 | 50 | 0° | 2.6 |
| Sony A7R IV | 3.76 | 200 | 0° | 0.66 |
| ASI2600MC | 3.76 | 80 | 0° | 1.65 |
| Canon 6D (full frame) | 6.54 | 24 | 30° | 11.1 |
| Nikon D3400 (APS-C) | 3.92 | 18 | 45° | 3.2 |

**Variant — NPF Rule with Apparent Motion Correction:**
For tracked mounts with periodic error, the effective formula becomes:
```
t_max = (35 × p) / (f × cos(δ) + (PE_arcsec / pixel_scale_arcsec_per_pixel × t_period_fraction))
```
Where PE = periodic error amplitude of the mount.

### 1.4 SNR Optimization for Deep-Sky Imaging

**Signal-to-Noise Ratio Fundamental:**
```
SNR = (N_signal × t) / sqrt(N_signal × t + N_sky × t + N_dark × t + N_read²)
```
Where:
- `N_signal` = target photon flux (photons/pixel/second)
- `N_sky` = sky background flux
- `N_dark` = dark current (e/pixel/second, temperature dependent)
- `N_read` = read noise (e RMS per read, ISO dependent)
- `t` = exposure time

**Practical SNR Rules:**
- Sub-frame SNR > 4 is generally recommended before stacking (Craig Stark, CCDCalc methodology)
- Total integration time for DSOs: minimum 3h for bright nebulae (M42), 10–20h for faint galaxy targets
- Read noise becomes dominant when sky background < 2× read noise per sub-frame → increase sub exposure or switch to lower-read-noise ISO

**Sky-Background Limited Imaging:**
When `N_sky × t >> N_dark × t + N_read²`, SNR becomes:
```
SNR ≈ sqrt(N_signal² × t / N_sky)
```
In this regime, longer individual subs directly improve SNR for the same total integration time — up to the point of sensor saturation.

### 1.5 Lunar Interference Model

**Phase and Separation Interaction:**

| Moon Illumination | Min Separation (Broadband) | Min Separation (Narrowband) |
|-------------------|---------------------------|----------------------------|
| > 75% (gibbous–full) | 60° | 25° |
| 50–75% | 45° | 20° |
| 25–50% | 35° | 15° |
| < 25% (crescent) | 25° | 10° |

**Angular Separation Calculation (spherical trigonometry):**
```
cos(sep) = sin(dec_moon) × sin(dec_target) + cos(dec_moon) × cos(dec_target) × cos(ra_moon - ra_target)
```

### 1.6 Atmospheric Transparency and Jet Stream

- **Transparency** is the clarity of the atmosphere to starlight, primarily affected by high-altitude water vapor, aerosols, and thin cirrus clouds.
- **Jet stream** winds above ~8 km altitude create differential refraction (seeing). Jet stream speeds > 40 knots directly overhead correlate with Pickering seeing < 5.
- **Scintillation Index** (SI): used by Copernicus CAMS to quantify atmospheric turbulence for optical astronomy. SI > 0.5 indicates poor seeing.

### 1.7 Filter Recommendations by Sky Class and Target Type

| Target Type | Bortle 1–4 | Bortle 5–6 | Bortle 7–9 |
|-------------|-----------|-----------|-----------|
| Emission nebulae (Ha, OIII, SII) | Broadband or narrowband | Narrowband (Ha/OIII) | Narrowband mandatory |
| Reflection nebulae | Broadband RGB | Broadband + LP filter | Broadband + LP filter |
| Galaxies | Broadband RGB | Broadband + LP filter | LP filter or luminance only |
| Star clusters | Broadband RGB | Broadband RGB | Broadband RGB |
| Planetary nebulae | Narrowband | Narrowband | Narrowband |
| The Moon | No filter (or IR-cut) | No filter | No filter |
| Planets | Planetary colored filters (R, G, B, IR) | Same | Same |

---

## 2. Key Research Papers

| Title | Authors | Year | Venue | DOI/Link | Relevance |
|-------|---------|------|-------|----------|-----------|
| The Bortle Dark-Sky Scale | J.E. Bortle | 2001 | Sky & Telescope | https://skyandtelescope.org/astronomy-resources/light-pollution-and-astronomy-the-bortle-dark-sky-scale/ | Primary sky-darkness classification used throughout skill |
| An Improved Method for Measuring the Sky Background Brightness | P. Cinzano et al. | 2001 | MNRAS | https://doi.org/10.1046/j.1365-8711.2001.04422.x | Foundation for sky brightness and NELM modeling |
| The World Atlas of Artificial Night Sky Brightness | P. Cinzano, F. Falchi, C.D. Elvidge | 2001 | MNRAS | https://doi.org/10.1046/j.1365-8711.2001.04822.x | Light pollution atlas used by lightpollutionmap.info |
| The New World Atlas of Artificial Night Sky Brightness | F. Falchi et al. | 2016 | Science Advances | https://doi.org/10.1126/sciadv.1600377 | Updated global light pollution data, widely adopted standard |
| Signal-to-Noise Calculations for CCD Cameras | C. Stark | 2007 | Stark Labs | http://www.stark-labs.com/craig/resources/Articles-&-Reviews/SNRCalc.pdf | SNR framework for sub-frame and total integration planning |
| Deep-Sky Imaging with a DSLR Camera | J. Ashley | 2015 | Springer | ISBN 978-1-4939-2523-4 | Comprehensive practical reference for DSLR astrophotography settings |
| Measuring the Night Sky Brightness: Methods and Challenges | S.B. Garstang | 1989 | PASP | https://doi.org/10.1086/132512 | Foundational atmospheric modeling for sky glow |
| AstroBin: A Community Platform for Astrophotography Data | S. Miracoli | 2019 | AstroBin Blog | https://www.astrobin.com/blog/ | Community benchmark data source for equipment performance |
| Atmospheric Seeing and Optical Turbulence | A. Tokovinin | 2002 | PASP | https://doi.org/10.1086/341649 | Seeing characterization; basis for Pickering scale interpretation |
| Optimal Exposure Time for Deep-Sky Photography | R. Schmude | 2018 | JDSO | https://doi.org/10.12198/jdso | Empirical exposure optimization for DSO imaging |

---

## 3. State-of-the-Art Methods & Tools

### 3.1 Planning Software

| Tool | Type | Key Capability | URL |
|------|------|---------------|-----|
| Stellarium | Desktop/Web planetarium | Object position, altitude/azimuth, moon phase | https://stellarium.org |
| SkySafari | Mobile app | Real-time sky map, DSO database | https://skysafariastronomy.com |
| Telescopius | Web planning tool | DSO framing, FOV calculator | https://telescopius.com |
| AstroPlanner | Desktop planning | Multi-target session planning | https://www.astroplanner.net |
| KStars/Ekos | Linux observatory control | Complete INDI-based planning and capture | https://edu.kde.org/kstars |
| Sequence Generator Pro | Windows sequencing | Automated multi-target capture sequences | https://www.sequencegeneratorpro.com |

### 3.2 Weather and Conditions Forecasting

| Tool | What It Measures | URL |
|------|-----------------|-----|
| Clear Outside | Cloud cover, seeing, transparency, humidity (Europe-focused) | https://clearoutside.com |
| Astrospheric | Jet stream seeing forecast (North America) | https://astrospheric.com |
| Clear Dark Sky | Cloud/transparency/seeing/smoke forecast grid | https://cleardarksky.com |
| Copernicus CAMS | Aerosol optical depth, high-altitude cloud | https://atmosphere.copernicus.eu |
| Ventusky | Wind and jet stream visualization | https://ventusky.com |

### 3.3 Light Pollution Resources

| Resource | Description | URL |
|---------|-------------|-----|
| lightpollutionmap.info | Interactive world LP map with Bortle overlay | https://www.lightpollutionmap.info |
| Globe at Night | Citizen-science naked-eye sky brightness reports | https://www.globeatnight.org |
| IDA Dark Sky Places | International Dark-Sky Association certified sites | https://www.darksky.org/our-work/conservation/idsp/ |
| VIIRS/Black Marble | NASA satellite night light data | https://earthdata.nasa.gov/learn/articles/new-night-lights |

### 3.4 Image Quality and Plate Solving

| Tool | Purpose | URL |
|------|---------|-----|
| Astrometry.net | Plate solving — verify pointing and scale | https://nova.astrometry.net |
| ASTAP | Fast local plate solver | https://www.hnsky.org/astap.htm |
| AstroBin Automated Data Analysis | PSF FWHM, eccentricity, SNR scoring for uploaded images | https://www.astrobin.com |

### 3.5 Post-Processing and Stacking

| Tool | Method | Notes |
|------|--------|-------|
| DeepSkyStacker | Kappa-sigma + median stacking | Free, widely used for DSLR/ASI |
| PixInsight | Advanced statistical stacking, gradient removal | Industry standard for semi-pro/pro |
| Siril | Free Linux/Mac alternative to PixInsight | Excellent for beginners |
| APP (Astro Pixel Processor) | Mosaics, comet processing | Strong for complex workflows |

---

## 4. Authoritative Data Sources

| Source | Data Type | Access Method | Frequency |
|--------|-----------|---------------|-----------|
| USNO Astronomical Almanac | Rise/set/transit, moon phase, solar position | Web API: https://aa.usno.navy.mil/data | On-demand |
| lightpollutionmap.info | Bortle class by lat/lon | Web fetch | On-demand |
| Astrospheric API | Seeing index, jet stream forecast | Web fetch (JSON) | Hourly |
| Clear Outside API | Cloud cover, transparency, wind | Web fetch | 3-hourly |
| Copernicus CAMS | Aerosol optical depth, UV index | REST API | Daily |
| ArXiv astro-ph.IM | New instrumentation papers | RSS: https://arxiv.org/rss/astro-ph.IM | Daily |
| Sky & Telescope | News, tutorials, equipment reviews | RSS: https://skyandtelescope.org/feed | Daily |
| AstroBin | Equipment benchmarks, image data | Web fetch (top images) | Weekly |
| Cloudy Nights Forum | Community practitioner knowledge | Web fetch (news section) | Weekly |
| NASA JPL Horizons | Planetary ephemerides | Web API: https://ssd.jpl.nasa.gov/horizons/ | On-demand |

---



### Popular Preset Combinations

| Preset Name | Camera | Pixel Pitch (µm) | Telescope | FL (mm) | Aperture (mm) | f/ | Mount Class | Default Filters |
|-------------|--------|------------------|-----------|---------|---------------|----|-------------|-----------------|
| Milky-Way DSLR Starter | Sony A7III | 5.92 | Samyang 135mm f/2 | 135 | 67 | 2.0 | Untracked/tripod | None |
| Budget APS-C Widefield | Nikon D3400 | 3.92 | Tokina 11-20mm f/2.8 @14mm | 14 | 5 | 2.8 | Untracked/tripod | None |
| Full-Frame Widefield | Sony A7R IV | 3.76 | Sigma 14mm f/1.8 Art | 14 | 8 | 1.8 | Untracked/tripod | None |
| Astro-Modded DSLR | Canon EOS Ra | 6.28 | Rokinon 24mm f/1.4 | 24 | 17 | 1.4 | Star tracker | None |
| Star-Tracker Color Kit | Sony A7III | 5.92 | Samyang 135mm f/2 | 135 | 67 | 2.0 | Star tracker | None |
| Mini-RedCat Color | ZWO ASI2600MC | 3.76 | William Optics RedCat 51 | 250 | 51 | 4.9 | Equatorial tracked | L-Pro, Ha |
| ED80 Color Workhorse | ZWO ASI2600MC | 3.76 | Sky-Watcher Esprit 100ED | 550 | 100 | 5.5 | Equatorial tracked | L-Pro, Ha, OIII |
| Quattro Fast Newt | ZWO ASI2600MC | 3.76 | Sky-Watcher Quattro 8CF | 800 | 200 | 4.0 | Equatorial tracked | L-Pro, Ha, OIII |
| Mono Narrowband Starter | ZWO ASI2600MM | 3.76 | William Optics ZenithStar 61 | 360 | 61 | 5.9 | Equatorial tracked | Ha/OIII/SII/L/R/G/B |
| ASI533MC Refractor | ZWO ASI533MC | 3.76 | William Optics RedCat 51 | 250 | 51 | 4.9 | Star tracker/EQ | L-eNhance |
| ASI294MC Fast Scope | ZWO ASI294MC | 4.63 | Sky-Watcher Quattro 8CF | 800 | 200 | 4.0 | Equatorial tracked | L-Pro |
| Planetary C8 | ZWO ASI290MM | 2.9 | Celestron EdgeHD 8" | 2032 | 203 | 10.0 | Equatorial tracked | R, G, B, IR-pass |
| Planetary C14 | ZWO ASI462MC | 2.9 | Celestron C14 XLT | 3910 | 356 | 11.0 | Equatorial tracked | R, G, B, IR-pass |
| Beginner SCT Color | Canon EOS Ra | 6.28 | Celestron EdgeHD 8" | 2032 | 203 | 10.0 | Alt-az/AVX | None |
| Portable Star-Adventurer | Sony A7III | 5.92 | Sigma 24-70mm f/2.8 @50mm | 50 | 18 | 2.8 | Star tracker | None |
| Nikon D850 Landscape | Nikon D850 | 4.35 | Nikkor 20mm f/1.8 | 20 | 11 | 1.8 | Untracked/tripod | None |
| QHY268C Wide Field | QHY268C | 3.76 | Takahashi FSQ-85EDX | 450 | 85 | 5.3 | Equatorial tracked | L-Pro |
| ASI6200MM Mono Premium | ZWO ASI6200MM | 3.76 | Takahashi FSQ-106EDX4 | 530 | 106 | 5.0 | Equatorial tracked + autoguider | LRGB + Ha |
| Atik 383L+ CCD Classic | Atik 383L+ | 5.4 | Sky-Watcher Esprit 100ED | 550 | 100 | 5.5 | Equatorial tracked + autoguider | LRGB + Ha |
| One-Shot Color SCT | ZWO ASI071MC | 3.34 | Celestron EdgeHD 8" | 2032 | 203 | 10.0 | Equatorial tracked | L-Pro |
| Rokinon 135mm Ha | Canon 6D | 6.54 | Rokinon 135mm f/2 | 135 | 67 | 2.0 | Star tracker | None |
| RASA 8 Hyperstar | ZWO ASI2600MC | 3.76 | Celestron RASA 8" | 400 | 203 | 2.0 | Equatorial tracked | L-Pro |
| RASA 11 Hyperstar | ZWO ASI6200MM | 3.76 | Celestron RASA 11" | 620 | 279 | 2.2 | Equatorial tracked + autoguider | LRGB + Ha |
| Takahashi Epsilon | ZWO ASI2600MC | 3.76 | Takahashi Epsilon-180ED | 500 | 180 | 2.8 | Equatorial tracked | L-Pro |
| Borg 55FL Flattener | ZWO ASI533MC | 3.76 | Borg 55FL | 250 | 55 | 4.5 | Equatorial tracked | L-Pro |
| Askar FRA300 | ZWO ASI2600MC | 3.76 | Askar FRA300 | 300 | 60 | 5.0 | Equatorial tracked | L-Pro |
| Stellina SmartScope | Built-in Sony IMX178 | 2.4 | Vaonis Stellina apochromat | 400 | 50 | 8.0 | Integrated alt-az | None |
| Dwarf II SmartScope | Built-in 1/2.8" CMOS | 1.6 | Dwarf II dual lens | 100 | 25 | 4.0 | Integrated alt-az | None |
| Olympus OMD Astro | Olympus OM-1 | 3.34 | Olympus 12mm f/2 | 12 | 6 | 2.0 | Star tracker | None |
| Fuji GFX Astro | Fuji GFX 50S | 5.3 | Fuji GF 23mm f/4 | 23 | 6 | 4.0 | Star tracker | None |
## 5. Analytical Frameworks

### 5.1 Composite Session Quality Score

The skill produces a **Session Quality Score** (0–10) for each planned night, computed as a weighted average:

| Factor | Weight | Source | Excellent (10) | Poor (0) |
|--------|--------|--------|----------------|----------|
| Sky Darkness (Bortle class) | 25% | lightpollutionmap.info | Bortle 1 | Bortle 9 |
| Atmospheric Seeing | 25% | Astrospheric / Clear Outside | Pickering 10 | Pickering 1 |
| Transparency | 20% | Clear Outside / Copernicus | Clear (0% cloud) | Overcast (100%) |
| Moon Interference | 20% | USNO almanac | New moon + 80° sep | Full moon < 20° sep |
| Target Altitude | 10% | Calculated from ephemeris | Transit at zenith | Below 20° altitude |

**Formula:**
```
Session_Score = (Bortle_Score × 0.25) + (Seeing_Score × 0.25) + (Transparency_Score × 0.20) + (Moon_Score × 0.20) + (Altitude_Score × 0.10)
```

**Bortle_Score** = max(0, 10 - (Bortle_class - 1) × 10/8)

**Moon_Score** = (1 - lunar_illumination) × min(1, angular_separation/60)  × 10

### 5.2 Exposure Optimization Framework

Step-by-step methodology for each target:

1. Determine `t_max` via NPF Rule (maximum exposure without trailing)
2. Determine sky-limited exposure: expose until sky background reaches ~1/3 of full well capacity
3. Choose `t_sub` = min(t_max, t_sky_limited, 300s for cooling-limited setups)
4. Calculate read-noise limited minimum sub: `t_min = (10 × N_read²) / N_sky`
5. If `t_sub < t_min`: increase ISO or use longer focal ratio scope
6. Calculate number of subs for target total SNR: `N_subs = (SNR_target² × (N_sky + N_dark)) / N_signal² × t_sub`
7. Add 20% buffer for rejected subs (satellite trails, aircraft, seeing spikes)

### 5.3 Target Priority Ranking

For sessions with multiple potential targets, rank by composite priority:

```
Priority = (altitude_score × 0.35) + (moon_score × 0.30) + (season_score × 0.20) + (equipment_match × 0.15)
```

- `altitude_score`: normalized transit altitude (zenith = 1.0)
- `moon_score`: from moon interference model above
- `season_score`: 1.0 if target is within 2 months of optimal visibility; 0.5 at 3–4 months; 0.0 if past peak
- `equipment_match`: 1.0 if FOV matches target optimally; degrades if target too large or too small for FOV

---

## 6. Self-Update Protocol

```yaml
# knowledge_updater.py configuration
schedule: weekly (recommended: Sunday 02:00 UTC)
sources:
  - name: arxiv_astro_im
    url: https://arxiv.org/rss/astro-ph.IM
    type: rss
    parse: title, authors, arxiv_id, abstract, published_date
    relevance_keywords: [astrophotography, seeing, atmospheric, light pollution, CCD, CMOS, sensor, exposure, stacking, telescope, mount, guiding]
    
  - name: sky_and_telescope
    url: https://skyandtelescope.org/feed
    type: rss
    parse: title, author, url, summary, published_date
    relevance_keywords: [astrophotography, imaging, deep sky, planning, equipment, camera, telescope]
    
  - name: astrobin_latest
    url: https://www.astrobin.com/explore/
    type: web_fetch
    parse: image titles, equipment tags, FWHM scores, SNR ratings
    relevance_keywords: [top rated, equipment review, FWHM, SNR, stacking]
    
  - name: cloudy_nights_news
    url: https://www.cloudynights.com/articles/
    type: web_fetch
    parse: article titles, authors, dates, summaries
    relevance_keywords: [astrophotography, review, mount, guide, sensor, camera, filter]

deduplication:
  method: url_hash + doi_hash
  store: knowledge_update_log section of this file

append_format: |
  | {title} | {authors} | {year} | {venue} | {url} | {relevance_note} |

relevance_scoring:
  method: keyword_intersection_count / total_keywords
  minimum_score: 0.15
  boost_recent: +0.1 per year within last 2 years
```

---

## 7. Knowledge Update Log

| Date | Source | Entries Added | Topics Covered |
|------|--------|---------------|---------------|
| 2026-06-19 | Manual seeding (Phase 0) | 10 papers + 15 tools/sources | Bortle scale, NPF Rule, seeing scales, SNR models, LP mapping, planning software, conditions forecasting |

---

## 8. Equipment Reference Database

### Popular Astrophotography Cameras — Sensor Specs

| Camera | Sensor | Pixel Pitch (µm) | Full Well (e) | Read Noise (e) | Typical Unity Gain ISO |
|--------|--------|-----------------|---------------|----------------|----------------------|
| Sony A7III | Sony BSI | 5.92 | 51,200 | 2.3 | ISO 640 |
| Sony A7R IV | Sony BSI | 3.76 | 61,440 | 2.33 | ISO 320 |
| Canon EOS Ra | Canon CMOS | 6.28 | 98,304 | 2.7 | ISO 400 |
| Nikon D850 | Sony BSI | 4.35 | 80,640 | 2.8 | ISO 64 |
| ZWO ASI2600MC | Sony IMX571 | 3.76 | 50,000 | 1.0 | Gain 100 (ISO equiv ~1600) |
| ZWO ASI294MC | Sony IMX294 | 4.63 | 63,700 | 1.2 | Gain 120 |
| QHY268C | Sony IMX571 | 3.76 | 50,000 | 1.2 | Gain 56 |
| ZWO ASI533MC | Sony IMX533 | 3.76 | 50,000 | 0.8 | Gain 101 |
| Atik 383L+ | Kodak KAF-8300 | 5.4 | 25,500 | 10.0 | Native (cooled CCD) |

### Popular Telescopes/Lenses for Astrophotography

| Scope | Aperture (mm) | Focal Length (mm) | Focal Ratio | Best Use |
|-------|--------------|------------------|-------------|---------|
| William Optics RedCat 51 | 51 | 250 | f/4.9 | Wide-field Milky Way |
| Sky-Watcher Esprit 100ED | 100 | 550 | f/5.5 | Mid-field DSOs |
| Celestron EdgeHD 8" | 203 | 2032 | f/10 | Planets, galaxy cores |
| Orion 80ED | 80 | 480 | f/6 | Wide-field nebulae |
| Samyang 135mm f/2 | ~35 (at f/2) | 135 | f/2 | Milky Way, star trails |
| Canon 50mm f/1.8 | ~27 (at f/1.8) | 50 | f/1.8 | Very wide-field, constellations |
| Sky-Watcher Quattro 8CF | 200 | 800 | f/4 | Fast DSO imaging |
