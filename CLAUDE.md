# CLAUDE.md — Astrophotography Planner Skill (Idea #235)

## Skill Identity

- **Skill Name:** astrophotography-planner
- **Tagline:** Precision night-sky shooting plans — from your coordinates to camera settings, in minutes.
- **Current Phase:** Phase 0 — Research & Skill Architecture
- **Source Idea:** #235 (ideas.md)
- **Cluster:** science-industry

---

## Problem This Skill Solves

Astrophotography success depends on the precise convergence of dozens of variables — celestial object position and altitude, lunar phase and angular separation, local light pollution class, atmospheric seeing and transparency, and equipment-specific exposure parameters. Most amateur and semi-professional astrophotographers plan sessions informally, losing clear nights to miscalculated settings, objects below the horizon, or unexpected moon interference. This skill acts as an expert planning assistant that ingests the user's location, equipment inventory, target objects, and available night windows, then automatically calculates the optimal shooting schedule, camera parameters (ISO, aperture, exposure time via the NPF Rule, filter selection), and a ranked sky-conditions score anchored to the Bortle Dark-Sky Scale, seeing indices, and real-time weather transparency data — producing a professional, print-ready shooting plan document.

---

## Harness Flow Summary

```
/astrophotography-planner invoked
  ├── Step 1 → sub-profile-intake        : Gather location, equipment, targets, experience, dates
  ├── Step 2 → sub-celestial-planner     : Compute object windows, altitude/azimuth, meridian transit, moon interference
  ├── Step 3 → sub-conditions-analyzer   : Score sky conditions (Bortle, seeing, transparency, weather)
  ├── Step 4 → sub-equipment-configurator: Recommend ISO, exposure, focal ratio, filters, stacking params
  ├── Step 5 → Quality Gate Review       : Validate all outputs against evidence hierarchy and safety thresholds
  └── Step 6 → Synthesize Shooting Plan  : Assemble and emit final professional plan document
```

---

## Sub-Skills List

| File | Description |
|------|-------------|
| `skills/sub-profile-intake.md` | Collects and validates user profile: coordinates, equipment specs, target objects, available nights, experience level |
| `skills/sub-celestial-planner.md` | Calculates optimal windows: object altitude, azimuth, meridian transit, moon phase, angular separation, seasonal visibility |
| `skills/sub-equipment-configurator.md` | Recommends camera settings: ISO, exposure time (NPF Rule), focal length, filter stack, stacking strategy, guiding requirements |
| `skills/sub-conditions-analyzer.md` | Analyzes and scores observing conditions: Bortle class, NELM, Antoniadi/Pickering seeing, jet stream data, light pollution maps |

---

## Tools Required

- **WebSearch** — query sky-condition forecasts, light pollution databases, lunar calendars, authoritative sources
- **WebFetch** — retrieve Clear Outside / Astrospheric forecasts, lightpollutionmap.info data, USNO almanac tables
- **Read** — access SECOND-KNOWLEDGE-BRAIN.md and user-provided equipment profiles
- **Write** — emit final shooting plan document, update knowledge brain entries
- **Bash** — run knowledge_updater.py pipeline; invoke astronomical calculation scripts if available

---

## Knowledge Sources

| Source | Domain | URL / ArXiv Category |
|--------|--------|----------------------|
| ArXiv astro-ph.IM | Instrumentation & Methods | https://arxiv.org/list/astro-ph.IM/recent |
| Sky & Telescope | News & Tutorials | https://skyandtelescope.org |
| AstroBin | Equipment benchmarks & community | https://www.astrobin.com |
| Cloudy Nights Forum | Practitioner knowledge | https://www.cloudynights.com |
| Copernicus CAMS | Atmospheric data | https://atmosphere.copernicus.eu |
| lightpollutionmap.info | Light pollution / Bortle data | https://www.lightpollutionmap.info |
| Clear Outside | Seeing & transparency forecasts | https://clearoutside.com |
| Astrospheric | Seeing index forecasts | https://astrospheric.com |
| USNO Astronomical Almanac | Official celestial data | https://aa.usno.navy.mil |

---

## Supporting Python Tools

- `tools/knowledge_updater.py` — crawl4ai pipeline: fetches ArXiv astro-ph.IM, Sky & Telescope, AstroBin, and Cloudy Nights; parses entries; deduplicates by DOI/URL hash; appends scored entries to SECOND-KNOWLEDGE-BRAIN.md

---

## Active Development Tasks

- [ ] Phase 0: Finalize skill architecture and domain research
- [ ] Phase 1: Implement sub-profile-intake and sub-celestial-planner
- [ ] Phase 1: Implement sub-conditions-analyzer and sub-equipment-configurator
- [ ] Phase 2: Build main.md harness with quality gates
- [ ] Phase 3: Implement knowledge_updater.py crawl4ai pipeline
- [ ] Phase 4: Execute all 5+ test scenarios and validate outputs
- [ ] Phase 5: Wire shared cluster sub-skills (science-industry cluster reuse)

---

## Reference Documents

- `PROJECT-detail.md` — Full technical specification
- `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` — Phase-by-phase build roadmap
- `SECOND-KNOWLEDGE-BRAIN.md` — Self-improving domain knowledge base