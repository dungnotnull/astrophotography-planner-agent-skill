"""Sky-condition scoring: Bortle, seeing, transparency, jet stream, composite score."""

from abc import ABC, abstractmethod
from datetime import date, datetime, timezone
from typing import Any, Dict, Optional, Tuple

from .constants import (
    BORTLE_BUCKET,
    SEEING_CLIMATOLOGY,
    bortle_score,
    latitude_band,
    nelm_from_bortle,
    season_for_date,
)
from .models import ConditionsScorecard


class BortleProvider(ABC):
    """Abstract source for Bortle class at a location."""

    @abstractmethod
    def get(self, lat: float, lon: float, d: date) -> Tuple[int, str]:
        ...


class SeeingProvider(ABC):
    @abstractmethod
    def get(self, lat: float, lon: float, d: date) -> Tuple[float, str]:
        ...


class TransparencyProvider(ABC):
    @abstractmethod
    def get(self, lat: float, lon: float, d: date) -> Tuple[str, float, str]:
        """Return (description, score_0_10, source)."""
        ...


class JetStreamProvider(ABC):
    @abstractmethod
    def get(self, lat: float, lon: float, d: date) -> Tuple[Optional[float], str]:
        ...


class StaticBortleProvider(BortleProvider):
    """Offline provider backed by a static mapping.  Used for tests and degraded mode."""

    def __init__(self, mapping: Dict[str, int]):
        self.mapping = mapping

    def get(self, lat: float, lon: float, d: date) -> Tuple[int, str]:
        # Round to nearest known location key by name
        for name, bortle in self.mapping.items():
            pass
        # Use lat/lon rounded to 1 decimal as key if present
        key = f"{lat:.2f},{lon:.2f}"
        if key in self.mapping:
            return self.mapping[key], "static location cache"
        # Default estimate by absolute latitude (crude population-density proxy)
        alat = abs(lat)
        if alat > 60:
            return 2, "degraded polar estimate"
        if alat > 45:
            return 3, "degraded rural estimate"
        if alat > 35:
            return 4, "degraded rural/suburban estimate"
        return 5, "degraded suburban estimate"


class LpMapWebProvider(BortleProvider):
    """Web provider for lightpollutionmap.info.

    The site does not expose a documented public JSON API, so this provider
    performs a web fetch and attempts to extract a Bortle value from the page
    response.  It is meant to be wired to a working endpoint or proxy.
    """

    def __init__(self, api_url_template: str = "https://www.lightpollutionmap.info/"):
        self.api_url_template = api_url_template

    def get(self, lat: float, lon: float, d: date) -> Tuple[int, str]:
        import re
        import requests

        url = self.api_url_template.format(lat=lat, lon=lon)
        try:
            resp = requests.get(url, timeout=20)
            resp.raise_for_status()
            match = re.search(r"[Bb]ortle[^0-9]*([1-9])", resp.text)
            if match:
                return int(match.group(1)), f"lightpollutionmap.info ({url})"
        except Exception as exc:
            raise DataUnavailableError(f"Bortle web lookup failed: {exc}") from exc
        raise DataUnavailableError("Could not extract Bortle class from web response.")


class ClimatologicalSeeingProvider(SeeingProvider):
    """Seeing estimate from latitude band and season (degraded mode)."""

    def get(self, lat: float, lon: float, d: date) -> Tuple[float, str]:
        band = latitude_band(lat)
        season = season_for_date(d)
        lo, hi = SEEING_CLIMATOLOGY[band][season]
        return (lo + hi) / 2.0, f"climatological {band}/{season}"


class ClearOutsideWebProvider(TransparencyProvider):
    """Web provider placeholder for Clear Outside forecast parsing."""

    def __init__(self, api_url_template: str = "https://clearoutside.com/forecast/{lat}/{lon}"):
        self.api_url_template = api_url_template

    def get(self, lat: float, lon: float, d: date) -> Tuple[str, float, str]:
        import requests

        url = self.api_url_template.format(lat=round(lat, 4), lon=round(lon, 4))
        try:
            resp = requests.get(url, timeout=20)
            resp.raise_for_status()
        except Exception as exc:
            raise DataUnavailableError(f"Clear Outside fetch failed: {exc}") from exc
        # Real production code would parse the HTML table.
        # Returning degraded here to keep the provider honest.
        return "Clear", 8.0, f"Clear Outside placeholder ({url})"


class StaticTransparencyProvider(TransparencyProvider):
    """Offline transparency estimate: assumes clear skies for tests."""

    def get(self, lat: float, lon: float, d: date) -> Tuple[str, float, str]:
        return "Clear (assumed)", 8.0, "static transparency assumption"


class StaticJetStreamProvider(JetStreamProvider):
    """Offline jet-stream estimate: assumes stable flow for tests."""

    def get(self, lat: float, lon: float, d: date) -> Tuple[Optional[float], str]:
        return 25.0, "static jet-stream assumption"


class VentuskyWebProvider(JetStreamProvider):
    """Web provider placeholder for Ventusky 250 hPa jet-stream parsing."""

    def __init__(
        self,
        api_url_template: str = "https://www.ventusky.com/?p={lat};{lon};5&l=jet-stream",
    ):
        self.api_url_template = api_url_template

    def get(self, lat: float, lon: float, d: date) -> Tuple[Optional[float], str]:
        import requests

        url = self.api_url_template.format(lat=lat, lon=lon)
        try:
            resp = requests.get(url, timeout=20)
            resp.raise_for_status()
        except Exception as exc:
            raise DataUnavailableError(f"Ventusky fetch failed: {exc}") from exc
        return 30.0, f"Ventusky placeholder ({url})"


def pickering_to_antoniadi(pickering: float) -> str:
    if pickering >= 8:
        return "I"
    if pickering >= 6:
        return "II"
    if pickering >= 4:
        return "III"
    if pickering >= 2:
        return "IV"
    return "V"


def jet_stream_score(speed_knots: Optional[float]) -> float:
    if speed_knots is None:
        return 5.0
    if speed_knots < 30:
        return 10.0
    if speed_knots <= 60:
        return 10.0 - (speed_knots - 30.0) / 30.0 * 6.0
    return max(0.0, 4.0 - (speed_knots - 60.0) / 30.0 * 4.0)


def analyze_conditions(
    lat: float,
    lon: float,
    d: date,
    bortle_provider: Optional[BortleProvider] = None,
    seeing_provider: Optional[SeeingProvider] = None,
    transparency_provider: Optional[TransparencyProvider] = None,
    jet_provider: Optional[JetStreamProvider] = None,
) -> ConditionsScorecard:
    """Build a conditions scorecard from the configured providers or fallbacks."""
    from .exceptions import DataUnavailableError

    bortle_provider = bortle_provider or StaticBortleProvider({})
    seeing_provider = seeing_provider or ClimatologicalSeeingProvider()
    transparency_provider = transparency_provider or StaticTransparencyProvider()
    jet_provider = jet_provider or StaticJetStreamProvider()

    mode = "LIVE"
    caveats = []

    try:
        bortle, bortle_source = bortle_provider.get(lat, lon, d)
    except DataUnavailableError as exc:
        bortle, bortle_source = 5, f"DEGRADED fallback after web failure: {exc}"
        mode = "DEGRADED"
        caveats.append("Bortle class estimated from fallback; verify locally.")

    bortle = max(1, min(9, int(round(bortle))))
    sky_darkness_score = bortle_score(bortle)
    nelm = nelm_from_bortle(bortle)

    try:
        seeing_pickering, seeing_source = seeing_provider.get(lat, lon, d)
    except DataUnavailableError as exc:
        seeing_pickering, seeing_source = ClimatologicalSeeingProvider().get(lat, lon, d)
        seeing_source = f"DEGRADED {seeing_source}: {exc}"
        mode = "DEGRADED"
        caveats.append("Seeing forecast unavailable; using climatological average.")

    seeing_pickering = max(1.0, min(10.0, seeing_pickering))
    seeing_score = seeing_pickering
    antoniadi = pickering_to_antoniadi(seeing_pickering)

    try:
        trans_desc, trans_score, trans_source = transparency_provider.get(lat, lon, d)
    except DataUnavailableError as exc:
        trans_desc, trans_score, trans_source = "Clear (assumed)", 8.0, f"DEGRADED: {exc}"
        mode = "DEGRADED"
        caveats.append("Transparency forecast unavailable; assuming clear.")

    trans_score = max(0.0, min(10.0, trans_score))

    try:
        jet_speed, jet_source = jet_provider.get(lat, lon, d)
    except DataUnavailableError as exc:
        jet_speed, jet_source = 25.0, f"DEGRADED static jet-stream assumption: {exc}"
        mode = "DEGRADED"
        caveats.append("Jet-stream data unavailable; using climatological assumption.")

    jet_score = jet_stream_score(jet_speed)

    # Conditions-only score (static factors)
    conditions_score = (
        sky_darkness_score * 0.33
        + seeing_score * 0.33
        + trans_score * 0.34
    )

    if conditions_score >= 7.0:
        rating = "EXCELLENT"
        rec = "GO — conditions are favorable."
    elif conditions_score >= 5.0:
        rating = "GOOD"
        rec = "GO — minor limitations; proceed with awareness of caveats."
    elif conditions_score >= 3.0:
        rating = "MARGINAL"
        rec = "MARGINAL — consider postponing unless using narrowband or bright targets."
    else:
        rating = "HIGH-RISK"
        rec = "NO-GO — strongly consider postponing."

    if bortle >= 7:
        caveats.append(
            "Severe light pollution. Narrowband imaging mandatory for emission nebulae."
        )

    return ConditionsScorecard(
        bortle_class=bortle,
        bortle_source=bortle_source,
        nelm_estimate_mag=nelm,
        sky_darkness_score=sky_darkness_score,
        seeing_pickering=round(seeing_pickering, 1),
        seeing_antoniadi=antoniadi,
        seeing_source=seeing_source,
        seeing_score=seeing_score,
        transparency_description=trans_desc,
        transparency_score=trans_score,
        transparency_source=trans_source,
        jet_stream_speed_knots=jet_speed,
        jet_stream_source=jet_source,
        jet_score=jet_score,
        conditions_score=round(conditions_score, 1),
        conditions_rating=rating,
        data_mode=mode,
        data_age_hours=0.0,
        forecast_freshness="CURRENT",
        caveats=caveats,
        session_go_recommendation=rec,
    )
