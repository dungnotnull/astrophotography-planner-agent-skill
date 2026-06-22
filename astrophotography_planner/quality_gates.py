"""Quality gate evaluation for the shooting plan."""

from datetime import datetime, timezone
from typing import Any, Dict, List

from .models import (
    Camera,
    CelestialData,
    ConditionsScorecard,
    EquipmentConfig,
    Profile,
    QualityGateResult,
    Target,
)


def evaluate_gates(
    profile: Profile,
    celestial_data: List[CelestialData],
    conditions: ConditionsScorecard,
    equipment_configs: List[EquipmentConfig],
) -> List[QualityGateResult]:
    """Evaluate G1-G7 quality gates across the plan."""
    results: List[QualityGateResult] = []
    now = datetime.now(timezone.utc)

    solar_targets = [t for t in profile.targets if t.is_solar]

    for cdata, equip in zip(celestial_data, equipment_configs):
        target = cdata.target

        # G1 - Altitude
        if cdata.optimal_window:
            if cdata.optimal_window.center_alt_deg > 20:
                results.append(
                    QualityGateResult(
                        gate="G1-Altitude",
                        passed=True,
                        severity="OK",
                        message=f"{target.name} center altitude {cdata.optimal_window.center_alt_deg:.1f}° > 20°.",
                    )
                )
            else:
                results.append(
                    QualityGateResult(
                        gate="G1-Altitude",
                        passed=False,
                        severity="BLOCK",
                        message=f"{target.name} center altitude {cdata.optimal_window.center_alt_deg:.1f}° ≤ 20° — target unusable.",
                    )
                )
        else:
            results.append(
                QualityGateResult(
                    gate="G1-Altitude",
                    passed=False,
                    severity="BLOCK",
                    message=f"{target.name} has no usable window on the requested date.",
                )
            )

        # G2 - Moon separation
        if cdata.optimal_window:
            threshold = 15.0 if cdata.filter_mode == "narrowband" else 25.0
            if cdata.angular_separation_at_window_center_deg >= threshold:
                results.append(
                    QualityGateResult(
                        gate="G2-MoonSeparation",
                        passed=True,
                        severity="OK",
                        message=f"{target.name} moon separation {cdata.angular_separation_at_window_center_deg:.1f}° ≥ {threshold:.0f}°.",
                    )
                )
            else:
                results.append(
                    QualityGateResult(
                        gate="G2-MoonSeparation",
                        passed=False,
                        severity="WARNING",
                        message=f"{target.name} moon separation {cdata.angular_separation_at_window_center_deg:.1f}° < {threshold:.0f}° — add caveat.",
                    )
                )

        # G4 - NPF inputs sourced
        if equip.npf_inputs.get("status") != "ESTIMATED":
            results.append(
                QualityGateResult(
                    gate="G4-NPFInputsSourced",
                    passed=True,
                    severity="OK",
                    message=f"{target.name} NPF inputs sourced from {equip.npf_inputs.get('source')}.",
                )
            )
        else:
            results.append(
                QualityGateResult(
                    gate="G4-NPFInputsSourced",
                    passed=False,
                    severity="WARNING",
                    message=f"{target.name} pixel pitch estimated — verify before applying exposures.",
                )
            )

        # G5 - Filter coherence
        if target.type.value in ("planet", "meteor_shower", "wide_field"):
            results.append(
                QualityGateResult(
                    gate="G5-FilterCoherence",
                    passed=True,
                    severity="OK",
                    message=f"{target.name} filter choice is appropriate for target type.",
                )
            )
        elif equip.filter_available:
            results.append(
                QualityGateResult(
                    gate="G5-FilterCoherence",
                    passed=True,
                    severity="OK",
                    message=f"{target.name} recommended filter matches available kit.",
                )
            )
        else:
            results.append(
                QualityGateResult(
                    gate="G5-FilterCoherence",
                    passed=False,
                    severity="WARNING",
                    message=f"{target.name} recommended filter not in kit; quality impact expected.",
                )
            )

    # G3 - Data freshness
    if conditions.data_mode == "LIVE" and conditions.data_age_hours is not None and conditions.data_age_hours <= 24:
        results.append(
            QualityGateResult(
                gate="G3-DataFreshness",
                passed=True,
                severity="OK",
                message="Conditions data is live and ≤ 24h old.",
            )
        )
    elif conditions.data_mode == "DEGRADED":
        results.append(
            QualityGateResult(
                gate="G3-DataFreshness",
                passed=False,
                severity="WARNING",
                message="Plan uses DEGRADED data — verify conditions before the session.",
            )
        )
    else:
        results.append(
            QualityGateResult(
                gate="G3-DataFreshness",
                passed=False,
                severity="WARNING",
                message="Conditions data may be stale; check forecasts within 24h.",
            )
        )

    # G6 - Evidence citations (structural check)
    citations_ok = all(
        equip.npf_inputs.get("pixel_pitch_um") and equip.npf_inputs.get("focal_length_mm")
        for equip in equipment_configs
    )
    results.append(
        QualityGateResult(
            gate="G6-EvidenceCitations",
            passed=citations_ok,
            severity="OK" if citations_ok else "BLOCK",
            message="All quantitative settings cite NPF inputs." if citations_ok else "Missing NPF input citations.",
        )
    )

    # G7 - Solar safety
    if solar_targets:
        results.append(
            QualityGateResult(
                gate="G7-SolarSafety",
                passed=True,
                severity="WARNING",
                message="Solar-system target requested. Never point optics at the Sun without certified solar filters.",
            )
        )
    else:
        results.append(
            QualityGateResult(
                gate="G7-SolarSafety",
                passed=True,
                severity="OK",
                message="No solar targets in plan.",
            )
        )

    return results
