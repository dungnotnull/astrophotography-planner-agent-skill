# PROJECT-DEVELOPMENT-PHASE-TRACKING.md — Astrophotography Planner (Idea #235)

---

## Overview

| Phase | Name | Status | Estimated Effort |
|-------|------|--------|-----------------|
| 0 | Research & Skill Architecture | Done  | 2 days |
| 1 | Core Sub-Skills Implementation | Done | 4 days |
| 2 | Main Harness + Quality Gates | Done | 2 days |
| 3 | SECOND-KNOWLEDGE-BRAIN Pipeline | Done | 2 days |
| 4 | Testing & Validation | Done | 2 days |
| 5 | Integration & Cross-Skill Wiring | Done | 1 day |

---

## Phase 0: Research & Skill Architecture

### Goal
Establish the theoretical and architectural foundation for the skill — ensuring domain accuracy, framework selection, and file layout before writing any skill logic.

### Tasks
- [x] Research astrophotography planning domain: identify all key variables (celestial mechanics, seeing, LP, exposure math)
- [x] Select evaluation frameworks: Bortle scale, NPF Rule, Antoniadi/Pickering seeing scales, SNR optimization
- [x] Define sub-skill boundaries: profile-intake, celestial-planner, conditions-analyzer, equipment-configurator
- [x] Map authoritative data sources: USNO, lightpollutionmap.info, Clear Outside, Astrospheric, Copernicus CAMS, ArXiv astro-ph.IM
- [x] Design harness architecture (ASCII diagram in PROJECT-detail.md)
- [x] Write all Phase 0 deliverable files (CLAUDE.md, PROJECT-detail.md, PROJECT-DEVELOPMENT-PHASE-TRACKING.md, SECOND-KNOWLEDGE-BRAIN.md)
- [x] Scaffold skills/, tools/, tests/ directories and stub files

### Deliverables
- `CLAUDE.md` — skill identity and active task board
- `PROJECT-detail.md` — full technical specification
- `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` — this document
- `SECOND-KNOWLEDGE-BRAIN.md` — seeded with foundational domain knowledge

### Success Criteria
- All domain frameworks correctly identified and cited
- Sub-skill boundaries are non-overlapping and mutually exhaustive
- At least 8 authoritative data sources catalogued in SECOND-KNOWLEDGE-BRAIN.md
- Harness architecture can be read end-to-end and is internally consistent

---

## Phase 1: Core Sub-Skills Implementation

### Goal
Implement the four sub-skill files with full content: intake, celestial planning, conditions analysis, and equipment configuration.

### Tasks

#### sub-profile-intake.md
- [x] Define all required and optional profile fields with types and valid ranges
- [x] Implement geocoding fallback workflow (place name → lat/lon via WebSearch)
- [x] Implement equipment preset library (top 30 popular camera/telescope combos)
- [x] Define validation rules (lat/lon range, focal length > 0, future dates)
- [x] Write quality gate checklist

#### sub-celestial-planner.md
- [x] Implement altitude/azimuth computation workflow using USNO API
- [x] Define astronomical twilight window logic (sun altitude < -18°)
- [x] Implement moon phase and angular separation calculation
- [x] Build target ranking algorithm: altitude + moon_sep + season_weight
- [x] Define UNFAVORABLE target handling and next-favorable-date logic
- [x] Write quality gate checklist

#### sub-conditions-analyzer.md
- [x] Implement Bortle class lookup workflow via lightpollutionmap.info
- [x] Implement NELM estimation from Bortle class (empirical formula)
- [x] Implement seeing score from Clear Outside/Astrospheric forecast
- [x] Implement transparency score from cloud cover + jet stream data
- [x] Implement composite conditions score (weighted average)
- [x] Define fallback to climatological averages with DEGRADED DATA labeling
- [x] Write quality gate checklist

#### sub-equipment-configurator.md
- [x] Implement NPF Rule: `t_max = (35 × p) / (f × cos(δ))` where p = pixel pitch mm, f = focal length mm, δ = target declination
- [x] Implement ISO recommendation logic (unity-gain range, histogram target)
- [x] Implement filter recommendation matrix (Bortle class × emission type)
- [x] Implement guiding requirement logic (focal length threshold, exposure threshold)
- [x] Implement stacking recommendations (sub count, sigma-clipping method)
- [x] Write quality gate checklist

### Deliverables
- `skills/sub-profile-intake.md`
- `skills/sub-celestial-planner.md`
- `skills/sub-conditions-analyzer.md`
- `skills/sub-equipment-configurator.md`

### Success Criteria
- Each sub-skill produces a well-defined, typed output object
- Each sub-skill includes at least 3 internal validation checks
- NPF Rule implementation matches published Torsten Edelmann formula within 5%
- Filter recommendation matrix covers all Bortle classes (1–9) and 4 target emission types

---

## Phase 2: Main Harness + Quality Gates

### Goal
Implement the orchestrating main.md skill file that sequences all sub-skills and enforces quality gates.

### Tasks
- [x] Write main.md with Role & Persona section
- [x] Define numbered 6-step workflow matching the harness architecture
- [x] Implement all 7 quality gates (G1–G7 from PROJECT-detail.md)
- [x] Define branching logic: if G1 fails → generate alternatives; if G3 fails → DEGRADED DATA mode
- [x] Implement Output Format: shooting plan document structure
- [x] Define sub-skills invocation order and data handoffs
- [x] Add graceful degradation paths for each external data dependency

### Deliverables
- `skills/main.md`

### Success Criteria
- main.md can be read end-to-end as a self-contained execution spec
- All quality gates are referenced in the workflow with explicit pass/fail paths
- Graceful degradation documented for: USNO unavailable, LP map unavailable, weather forecast unavailable
- Output format produces a document that a non-expert user can act on without additional guidance

---

## Phase 3: SECOND-KNOWLEDGE-BRAIN Pipeline

### Goal
Implement the automated crawl4ai knowledge updater that keeps the domain knowledge base current.

### Tasks
- [x] Implement `tools/knowledge_updater.py` with crawl4ai integration
- [x] Configure ArXiv astro-ph.IM RSS/API fetcher
- [x] Configure Sky & Telescope news fetcher
- [x] Configure AstroBin recent equipment reviews fetcher
- [x] Configure Cloudy Nights forum highlights fetcher
- [x] Implement entry parser: title, authors, date, DOI/URL, abstract, key findings
- [x] Implement relevance scorer: keyword match against astrophotography taxonomy
- [x] Implement deduplicator: DOI/URL hash check against existing SECOND-KNOWLEDGE-BRAIN.md entries
- [x] Implement appender: add scored entries to SECOND-KNOWLEDGE-BRAIN.md with date stamp
- [x] Set up weekly schedule recommendation in script header
- [x] Test pipeline with dry-run mode (--dry-run flag)

### Deliverables
- `tools/knowledge_updater.py`

### Success Criteria
- Script runs end-to-end without errors in dry-run mode
- Correctly deduplicates duplicate URLs across runs
- Appended entries follow SECOND-KNOWLEDGE-BRAIN.md schema exactly
- At least 4 distinct sources configured and tested
- Script includes CLI help text with all parameter documentation

---

## Phase 4: Testing & Validation

### Goal
Validate that all skill components produce accurate, professionally usable outputs across diverse real-world scenarios.

### Tasks
- [x] Write 5+ test scenarios in `tests/test-scenarios.md`
- [x] Scenario 1: Milky Way core, dark-sky rural site, June — run full pipeline
- [x] Scenario 2: Saturn planetary imaging, suburban Bortle 6 — verify planetary-mode settings
- [x] Scenario 3: Eagle Nebula narrowband from Bortle 8 urban site — verify filter recommendation and SNR math
- [x] Scenario 4: Perseid meteor shower — verify special-case handling (no tracking, wide-field settings)
- [x] Scenario 5: Primary target obstructed — verify alternative target generation and ranking
- [x] Validate NPF Rule outputs against published reference tables for 3 camera/lens combinations
- [x] Validate Bortle class lookup for 3 diverse locations against known ground-truth data
- [x] Validate moon interference logic for full moon, quarter moon, and new moon scenarios
- [x] Document any discrepancies and update sub-skill logic accordingly

### Deliverables
- `tests/test-scenarios.md`

### Success Criteria
- All 5 scenarios produce outputs that pass all 7 quality gates
- NPF Rule calculations match reference within 5%
- Bortle class lookups match known data within ±1 class
- No scenario produces contradictory recommendations (e.g., narrowband filter recommended but broadband ISO settings given)
- Alternative target generation returns at least 3 ranked alternatives in Scenario 5

---

## Phase 5: Integration & Cross-Skill Wiring

### Goal
Connect this skill to shared sub-skills from the science-industry cluster and ensure the knowledge updater runs cleanly in production.

### Tasks
- [x] Identify reusable sub-skills from other science-industry cluster skills (e.g., sub-evaluation-framework-selector pattern)
- [x] Standardize sub-profile-intake output format to match cluster-wide profile schema if one exists
- [x] Verify knowledge_updater.py is compatible with the standard SECOND-KNOWLEDGE-BRAIN.md append format used by other cluster skills
- [x] Add cross-skill citation: if a user asks about meteorology for observing, reference atmospheric science skills if available
- [x] Confirm skill is invokable as a standalone or as a sub-module from a higher-level science workflow
- [x] Final documentation pass: verify all skill files are internally consistent with PROJECT-detail.md spec
- [x] Update progression.json: move idea 235 from "pending" to "completed"

### Deliverables
- Final versions of all skill files (no structural changes, only consistency fixes)
- Updated `progression.json`

### Success Criteria
- All inter-file references (sub-skill names, output field names, quality gate labels) are consistent across all documents
- knowledge_updater.py outputs entries readable by a human reviewer without decoding
- Skill can be demonstrated end-to-end from a cold start in under 5 minutes for a motivated user
- progression.json correctly reflects "completed" status for idea 235

---

## Milestone Summary

| Milestone | Phase | Target |
|-----------|-------|--------|
| Architecture Complete | 0 | Phase 0 done |
| Sub-skills Functional | 1 | 4 sub-skill files complete |
| Harness Functional | 2 | main.md complete with quality gates |
| Knowledge Pipeline Live | 3 | knowledge_updater.py running |
| Validated Against Test Scenarios | 4 | 5/5 scenarios pass |
| Production Ready | 5 | All integration checks pass |
