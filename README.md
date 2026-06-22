# Astrophotography Planner (Idea #235)

A production-grade, evidence-based astrophotography planning engine for the science-industry skill cluster.

## What it does

Given a location, equipment inventory, target list and candidate dates, the planner computes:

- **Celestial windows** — target altitude/azimuth, meridian transit, moon phase and angular separation.
- **Sky conditions** — Bortle class, NELM estimate, seeing, transparency and jet-stream score.
- **Camera settings** — NPF Rule exposure cap, ISO/gain, filter recommendation, total integration time, stacking method, guiding requirement.
- **Quality gates** — G1–G7 validation with explicit warnings and alternatives.

The engine is **offline-first**. Real-time providers (USNO, lightpollutionmap.info, Clear Outside, Astrospheric, Copernicus CAMS) can be wired in by injecting provider objects; built-in fallbacks keep the planner usable without network access.

## Quick start

```bash
# Run the full pipeline from a JSON profile
python -m astrophotography_planner.cli --profile examples/profile.json --output plan.md

# Or get JSON output
python -m astrophotography_planner.cli --profile examples/profile.json --format json --output plan.json
```

## Run tests

```bash
python -m pytest tests -q
```

## Update the knowledge base

```bash
python tools/knowledge_updater.py --dry-run
python tools/knowledge_updater.py
```

## Project layout

```
astrophotography_planner/   # Production Python planning engine
skills/                     # Codex skill markdown files
tools/                      # knowledge_updater.py crawl pipeline
tests/                      # pytest validation suite
PROJECT-detail.md           # Full technical specification
PROJECT-DEVELOPMENT-PHASE-TRACKING.md   # Phase roadmap (100% done)
SECOND-KNOWLEDGE-BRAIN.md   # Domain knowledge base
progression.json            # Idea #235 completion status
```

## License

Open-source — ready for community contribution.
