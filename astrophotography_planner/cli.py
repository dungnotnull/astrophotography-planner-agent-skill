"""Command-line entry point for generating a shooting plan from a JSON profile."""

import argparse
import json
import sys
from datetime import date, datetime
from enum import Enum
from pathlib import Path

from .planner import build_plan


def _main(argv=None):
    parser = argparse.ArgumentParser(
        prog="astrophotography-planner",
        description="Generate an evidence-based astrophotography shooting plan from a JSON profile.",
    )
    parser.add_argument("--profile", "-p", required=True, help="Path to JSON profile file")
    parser.add_argument("--output", "-o", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown", help="Output format")
    args = parser.parse_args(argv)

    profile_path = Path(args.profile)
    if not profile_path.exists():
        print(f"ERROR: profile file not found: {profile_path}", file=sys.stderr)
        return 1

    raw = json.loads(profile_path.read_text(encoding="utf-8-sig"))
    plan = build_plan(raw)

    if args.format == "json":
        out = _plan_to_json(plan)
    else:
        out = _plan_to_markdown(plan)

    if args.output:
        Path(args.output).write_text(out, encoding="utf-8-sig")
        print(f"Shooting plan written to {args.output}")
    else:
        print(out)
    return 0


def _plan_to_json(plan) -> str:
    import dataclasses

    def serialize(obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        if dataclasses.is_dataclass(obj):
            return {k: serialize(v) for k, v in dataclasses.asdict(obj).items()}
        if isinstance(obj, Enum):
            return obj.value
        return obj

    data = {
        "generated_at": plan.generated_at.isoformat(),
        "location": {
            "name": plan.location.name,
            "lat": plan.location.lat,
            "lon": plan.location.lon,
            "elevation_m": plan.location.elevation_m,
            "timezone": plan.location.timezone,
        },
        "dates": [d.isoformat() for d in plan.dates],
        "bortle_class": plan.bortle_class,
        "session_score": plan.session_score,
        "conditions": {
            "bortle_class": plan.conditions.bortle_class,
            "nelm_estimate_mag": plan.conditions.nelm_estimate_mag,
            "seeing_pickering": plan.conditions.seeing_pickering,
            "seeing_antoniadi": plan.conditions.seeing_antoniadi,
            "transparency_score": plan.conditions.transparency_score,
            "conditions_score": plan.conditions.conditions_score,
            "conditions_rating": plan.conditions.conditions_rating,
            "data_mode": plan.conditions.data_mode,
            "caveats": plan.conditions.caveats,
            "session_go_recommendation": plan.conditions.session_go_recommendation,
        },
        "targets": plan.targets,
        "alternatives": plan.alternatives,
        "quality_gates": [
            {"gate": g.gate, "passed": g.passed, "severity": g.severity, "message": g.message}
            for g in plan.quality_gates
        ],
        "caveats": plan.caveats,
        "citations": plan.citations,
    }
    return json.dumps(data, indent=2, default=serialize)


def _plan_to_markdown(plan) -> str:
    lines = [
        "# Astrophotography Shooting Plan",
        f"Generated: {plan.generated_at.strftime('%Y-%m-%d %H:%M UTC')} | "
        f"Location: {plan.location.name} | Bortle Class: {plan.bortle_class} | "
        f"Session Quality Score: {plan.session_score}/10",
        "",
        "## Session Overview",
        f"- Date(s): {', '.join(d.isoformat() for d in plan.dates)}",
        f"- Location: {plan.location.lat:.4f}°, {plan.location.lon:.4f}° (elevation {plan.location.elevation_m:.0f} m)",
        f"- Conditions Score: {plan.conditions.conditions_score}/10 ({plan.conditions.conditions_rating})",
        f"- Seeing: Pickering {plan.conditions.seeing_pickering} / Antoniadi {plan.conditions.seeing_antoniadi}",
        f"- Transparency: {plan.conditions.transparency_description} ({plan.conditions.transparency_score}/10)",
        f"- Data mode: {plan.conditions.data_mode}",
        "",
        "## Primary Targets",
        "",
    ]

    for t in plan.targets:
        win = t["optimal_window_utc"]
        lines.extend(
            [
                f"### {t['target']} ({t['catalog']}) — {t['visibility']}",
                f"- RA/Dec: {t['ra_hr']:.3f}h / {t['dec_deg']:.2f}°",
                f"- Optimal window (UTC): {win['start']} – {win['end']} ({win['duration_min']:.0f} min)",
                f"- Altitude at center: {win['center_alt_deg']}°",
                f"- Moon phase: {t['moon']['phase_pct']}% | separation: {t['moon']['angular_separation_deg']}°",
                f"- ISO/Gain: {t['camera_settings']['recommended_iso']}",
                f"- Sub-exposure: {t['camera_settings']['sub_exposure_sec']}s — {t['camera_settings']['sub_exposure_method']}",
                f"- Filter: {t['camera_settings']['filter']}",
                f"- Total integration: {t['camera_settings']['total_integration_target_hr']}h "
                f"({t['camera_settings']['subs_for_target']} subs)",
                f"- Stacking: {t['camera_settings']['stacking_method']}",
                f"- Guiding: {'Required' if t['camera_settings']['guiding_required'] else 'Not required'} — {t['camera_settings']['guiding_note']}",
                "",
            ]
        )

    if plan.alternatives:
        lines.extend(["## Alternative Targets", ""])
        lines.append("| Rank | Target | Type | Window (UTC) | Altitude | Moon Sep | Priority |")
        lines.append("|------|--------|------|--------------|----------|----------|----------|")
        for a in plan.alternatives:
            w = a["optimal_window_utc"]
            lines.append(
                f"| {a['rank']} | {a['target']} | {a['type']} | {w['start']}–{w['end']} | "
                f"{a['center_alt_deg']}° | {a['moon_sep_deg']}° | {a['priority_score']} |"
            )
        lines.append("")

    if plan.caveats:
        lines.extend(["## Warnings & Caveats", ""])
        for c in plan.caveats:
            lines.append(f"- [WARN] {c}")
        lines.append("")

    lines.extend(["## Quality Gates", ""])
    for g in plan.quality_gates:
        symbol = "[OK]" if g.passed else "[WARN]"
        lines.append(f"- {symbol} **{g.gate}** ({g.severity}): {g.message}")
    lines.append("")

    lines.extend(["## Citations", ""])
    for c in plan.citations:
        lines.append(f"- {c}")
    lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(_main())
