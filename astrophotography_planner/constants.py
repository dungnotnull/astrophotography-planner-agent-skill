"""Reference tables and authoritative defaults for the planner."""

from datetime import date
from typing import Any, Dict, Optional, Tuple

# Bortle dark-sky scale (Bortle 2001; Falchi et al. 2016 updates)
BORTLE_NELM: Dict[int, Tuple[float, float]] = {
    1: (7.6, 8.0),
    2: (7.1, 7.5),
    3: (6.6, 7.0),
    4: (6.1, 6.5),
    5: (5.6, 6.0),
    6: (5.1, 5.5),
    7: (4.6, 5.0),
    8: (4.1, 4.5),
    9: (3.5, 4.0),
}


def bortle_score(bortle: int):
    """Map Bortle 1-9 to a 0-10 score."""
    return max(0.0, 10.0 - (bortle - 1) * 10.0 / 8.0)


def nelm_from_bortle(bortle: int):
    """Empirical NELM midpoint for a Bortle class."""
    lo, hi = BORTLE_NELM.get(bortle, (4.0, 4.5))
    return (lo + hi) / 2.0


# Filter recommendation matrix: rows = target type, columns = Bortle 1-4 / 5-6 / 7-9
FILTER_MATRIX: Dict[str, Tuple[str, str, str]] = {
    "emission_nebula": (
        "Broadband RGB or optional narrowband",
        "Narrowband (Ha/OIII) recommended; broadband+LP acceptable",
        "Narrowband (Ha/OIII) mandatory",
    ),
    "reflection_nebula": (
        "Broadband RGB",
        "Broadband RGB + LP filter",
        "Broadband RGB + LP filter",
    ),
    "galaxy": (
        "Broadband RGB",
        "Broadband RGB + LP filter",
        "LP filter or luminance only",
    ),
    "open_cluster": ("Broadband RGB", "Broadband RGB", "Broadband RGB"),
    "globular_cluster": ("Broadband RGB", "Broadband RGB", "Broadband RGB"),
    "planetary_nebula": ("Narrowband", "Narrowband", "Narrowband"),
    "planet": (
        "Planetary RGB / IR-pass",
        "Planetary RGB / IR-pass",
        "Planetary RGB / IR-pass",
    ),
    "wide_field": ("No filter", "No filter or mild LP", "No filter or LP clip-in"),
    "meteor_shower": ("No filter", "No filter", "No filter"),
}

BORTLE_BUCKET = [(1, 4), (5, 6), (7, 9)]


def filter_bucket(bortle: int):
    for idx, (lo, hi) in enumerate(BORTLE_BUCKET):
        if lo <= bortle <= hi:
            return idx
    return 2


# Lunar interference thresholds (illumination % -> min separation deg)
MOON_THRESHOLDS_BROADBAND = [
    (75, 60.0),
    (50, 45.0),
    (25, 35.0),
    (0, 25.0),
]

MOON_THRESHOLDS_NARROWBAND = [
    (75, 25.0),
    (50, 20.0),
    (25, 15.0),
    (0, 10.0),
]


def moon_threshold(illumination_pct: float, narrowband: bool):
    table = MOON_THRESHOLDS_NARROWBAND if narrowband else MOON_THRESHOLDS_BROADBAND
    for limit, sep in table:
        if illumination_pct >= limit:
            return sep
    return table[-1][1]


# Sky background flux in e-/pixel/s for a 5 µm pixel at f/6
SKY_BACKGROUND_FLUX: Dict[int, float] = {
    1: 0.01,
    2: 0.02,
    3: 0.05,
    4: 0.10,
    5: 0.20,
    6: 0.40,
    7: 0.80,
    8: 1.50,
    9: 3.00,
}


SEEING_CLIMATOLOGY: Dict[str, Dict[str, Tuple[float, float]]] = {
    "equatorial": {"summer": (6.0, 7.0), "winter": (6.0, 7.0), "shoulder": (6.0, 7.0)},
    "tropical": {"summer": (6.0, 8.0), "winter": (7.0, 8.0), "shoulder": (6.5, 7.5)},
    "mid_latitude": {"summer": (4.0, 6.0), "winter": (5.0, 7.0), "shoulder": (4.5, 6.5)},
    "polar": {"summer": (3.0, 5.0), "winter": (4.0, 6.0), "shoulder": (3.5, 5.5)},
}


def latitude_band(lat: float):
    alat = abs(lat)
    if alat < 15:
        return "equatorial"
    if alat < 30:
        return "tropical"
    if alat < 50:
        return "mid_latitude"
    return "polar"


def season_for_date(d: date):
    m = d.month
    if m in (12, 1, 2):
        return "winter"
    if m in (6, 7, 8):
        return "summer"
    return "shoulder"


CAMERA_DB: Dict[str, Dict[str, Any]] = {
    "Sony A7III": {"pixel_pitch_um": 5.92, "full_well_e": 51200, "read_noise_e": 2.3, "unity_gain": "ISO 640", "sensor_width_mm": 35.6, "sensor_height_mm": 23.8},
    "Sony A7R IV": {"pixel_pitch_um": 3.76, "full_well_e": 61440, "read_noise_e": 2.33, "unity_gain": "ISO 320", "sensor_width_mm": 35.7, "sensor_height_mm": 23.8},
    "Canon EOS Ra": {"pixel_pitch_um": 6.28, "full_well_e": 98304, "read_noise_e": 2.7, "unity_gain": "ISO 400", "sensor_width_mm": 36.0, "sensor_height_mm": 24.0},
    "Canon 6D": {"pixel_pitch_um": 6.54, "full_well_e": 79000, "read_noise_e": 3.6, "unity_gain": "ISO 1600", "sensor_width_mm": 36.0, "sensor_height_mm": 24.0},
    "Nikon D850": {"pixel_pitch_um": 4.35, "full_well_e": 80640, "read_noise_e": 2.8, "unity_gain": "ISO 64", "sensor_width_mm": 35.9, "sensor_height_mm": 23.9},
    "Nikon D3400": {"pixel_pitch_um": 3.92, "full_well_e": 22000, "read_noise_e": 3.5, "unity_gain": "ISO 400", "sensor_width_mm": 23.5, "sensor_height_mm": 15.6},
    "ZWO ASI2600MC": {"pixel_pitch_um": 3.76, "full_well_e": 50000, "read_noise_e": 1.0, "unity_gain": "Gain 100", "sensor_width_mm": 23.5, "sensor_height_mm": 15.6},
    "ZWO ASI2600MM": {"pixel_pitch_um": 3.76, "full_well_e": 50000, "read_noise_e": 1.0, "unity_gain": "Gain 100", "sensor_width_mm": 23.5, "sensor_height_mm": 15.6},
    "ZWO ASI294MC": {"pixel_pitch_um": 4.63, "full_well_e": 63700, "read_noise_e": 1.2, "unity_gain": "Gain 120", "sensor_width_mm": 19.1, "sensor_height_mm": 13.0},
    "ZWO ASI533MC": {"pixel_pitch_um": 3.76, "full_well_e": 50000, "read_noise_e": 0.8, "unity_gain": "Gain 101", "sensor_width_mm": 11.3, "sensor_height_mm": 11.3},
    "ZWO ASI071MC": {"pixel_pitch_um": 3.34, "full_well_e": 46000, "read_noise_e": 2.3, "unity_gain": "Gain 90", "sensor_width_mm": 23.6, "sensor_height_mm": 15.7},
    "ZWO ASI6200MM": {"pixel_pitch_um": 3.76, "full_well_e": 51300, "read_noise_e": 1.5, "unity_gain": "Gain 100", "sensor_width_mm": 36.0, "sensor_height_mm": 24.0},
    "ZWO ASI290MM": {"pixel_pitch_um": 2.9, "full_well_e": 14000, "read_noise_e": 1.0, "unity_gain": "Gain 400", "sensor_width_mm": 5.6, "sensor_height_mm": 3.2},
    "ZWO ASI462MC": {"pixel_pitch_um": 2.9, "full_well_e": 13500, "read_noise_e": 0.9, "unity_gain": "Gain 350", "sensor_width_mm": 5.6, "sensor_height_mm": 3.2},
    "QHY268C": {"pixel_pitch_um": 3.76, "full_well_e": 50000, "read_noise_e": 1.2, "unity_gain": "Gain 56", "sensor_width_mm": 23.5, "sensor_height_mm": 15.6},
    "Atik 383L+": {"pixel_pitch_um": 5.4, "full_well_e": 25500, "read_noise_e": 10.0, "unity_gain": "Native", "sensor_width_mm": 17.6, "sensor_height_mm": 13.2},
    "Olympus OM-1": {"pixel_pitch_um": 3.34, "full_well_e": 40000, "read_noise_e": 2.0, "unity_gain": "ISO 800", "sensor_width_mm": 17.4, "sensor_height_mm": 13.0},
    "Fuji GFX 50S": {"pixel_pitch_um": 5.3, "full_well_e": 70000, "read_noise_e": 3.0, "unity_gain": "ISO 1600", "sensor_width_mm": 43.8, "sensor_height_mm": 32.9},
    "Smartphone Generic": {"pixel_pitch_um": 1.4, "full_well_e": 10000, "read_noise_e": 3.0, "unity_gain": "ISO 3200", "sensor_width_mm": 5.6, "sensor_height_mm": 4.2},
    "Stellina Built-in": {"pixel_pitch_um": 2.4, "full_well_e": 32000, "read_noise_e": 2.2, "unity_gain": "Auto", "sensor_width_mm": 7.4, "sensor_height_mm": 5.6},
    "Dwarf II Built-in": {"pixel_pitch_um": 1.6, "full_well_e": 10000, "read_noise_e": 3.0, "unity_gain": "Auto", "sensor_width_mm": 4.6, "sensor_height_mm": 3.5},
}

TELESCOPE_DB: Dict[str, Dict[str, Any]] = {
    "Samyang 135mm f/2": {"focal_length_mm": 135, "aperture_mm": 67, "focal_ratio": 2.0},
    "Rokinon 135mm f/2": {"focal_length_mm": 135, "aperture_mm": 67, "focal_ratio": 2.0},
    "Sigma 14mm f/1.8 Art": {"focal_length_mm": 14, "aperture_mm": 8, "focal_ratio": 1.8},
    "Nikkor 20mm f/1.8": {"focal_length_mm": 20, "aperture_mm": 11, "focal_ratio": 1.8},
    "Rokinon 24mm f/1.4": {"focal_length_mm": 24, "aperture_mm": 17, "focal_ratio": 1.4},
    "Canon 50mm f/1.8": {"focal_length_mm": 50, "aperture_mm": 27, "focal_ratio": 1.8},
    "Sigma 24-70mm f/2.8 @ 50mm": {"focal_length_mm": 50, "aperture_mm": 18, "focal_ratio": 2.8},
    "Tokina 11-20mm f/2.8 @ 14mm": {"focal_length_mm": 14, "aperture_mm": 5, "focal_ratio": 2.8},
    "Olympus 12mm f/2": {"focal_length_mm": 12, "aperture_mm": 6, "focal_ratio": 2.0},
    "Fuji GF 23mm f/4": {"focal_length_mm": 23, "aperture_mm": 6, "focal_ratio": 4.0},
    "Smartphone clip lens 24mm": {"focal_length_mm": 24, "aperture_mm": 12, "focal_ratio": 2.0},
    "William Optics RedCat 51": {"focal_length_mm": 250, "aperture_mm": 51, "focal_ratio": 4.9},
    "William Optics ZenithStar 61": {"focal_length_mm": 360, "aperture_mm": 61, "focal_ratio": 5.9},
    "William Optics Z61": {"focal_length_mm": 360, "aperture_mm": 61, "focal_ratio": 5.9},
    "Askar FRA300": {"focal_length_mm": 300, "aperture_mm": 60, "focal_ratio": 5.0},
    "Sky-Watcher Esprit 100ED": {"focal_length_mm": 550, "aperture_mm": 100, "focal_ratio": 5.5},
    "Orion 80ED": {"focal_length_mm": 480, "aperture_mm": 80, "focal_ratio": 6.0},
    "Sky-Watcher Quattro 8CF": {"focal_length_mm": 800, "aperture_mm": 200, "focal_ratio": 4.0},
    "Celestron EdgeHD 8\"": {"focal_length_mm": 2032, "aperture_mm": 203, "focal_ratio": 10.0},
    "Celestron C14 XLT": {"focal_length_mm": 3910, "aperture_mm": 356, "focal_ratio": 11.0},
    "Celestron RASA 8\"": {"focal_length_mm": 400, "aperture_mm": 203, "focal_ratio": 2.0},
    "Celestron RASA 11\"": {"focal_length_mm": 620, "aperture_mm": 279, "focal_ratio": 2.2},
    "Takahashi FSQ-85EDX": {"focal_length_mm": 450, "aperture_mm": 85, "focal_ratio": 5.3},
    "Takahashi FSQ-106EDX4": {"focal_length_mm": 530, "aperture_mm": 106, "focal_ratio": 5.0},
    "Takahashi Epsilon-180ED": {"focal_length_mm": 500, "aperture_mm": 180, "focal_ratio": 2.8},
    "Borg 55FL": {"focal_length_mm": 250, "aperture_mm": 55, "focal_ratio": 4.5},
    "Vaonis Stellina apochromat": {"focal_length_mm": 400, "aperture_mm": 50, "focal_ratio": 8.0},
    "Dwarf II dual lens": {"focal_length_mm": 100, "aperture_mm": 25, "focal_ratio": 4.0},
}

PRESET_DB: Dict[str, Dict[str, Any]] = {
    "Milky-Way DSLR Starter": {"camera": "Sony A7III", "telescope": "Samyang 135mm f/2", "mount": "star_tracker"},
    "Mini-RedCat Color": {"camera": "ZWO ASI2600MC", "telescope": "William Optics RedCat 51", "mount": "equatorial_tracked"},
    "ED80 Color Workhorse": {"camera": "ZWO ASI2600MC", "telescope": "Sky-Watcher Esprit 100ED", "mount": "equatorial_tracked"},
    "Planetary C8": {"camera": "ZWO ASI290MM", "telescope": "Celestron EdgeHD 8\"", "mount": "equatorial_tracked"},
    "Planetary C14": {"camera": "ZWO ASI462MC", "telescope": "Celestron C14 XLT", "mount": "equatorial_tracked"},
    "Mono Narrowband Starter": {"camera": "ZWO ASI2600MM", "telescope": "William Optics ZenithStar 61", "mount": "equatorial_tracked"},
    "ASI533MC Refractor": {"camera": "ZWO ASI533MC", "telescope": "William Optics RedCat 51", "mount": "star_tracker"},
    "Quattro Fast Newt": {"camera": "ZWO ASI2600MC", "telescope": "Sky-Watcher Quattro 8CF", "mount": "equatorial_tracked"},
}

TARGET_DB: Dict[str, Dict[str, Any]] = {
    "M42": {"name": "Orion Nebula", "ra_hr": 5.592, "dec_deg": -5.39, "type": "emission_nebula", "angular_size_arcmin": 85.0},
    "M31": {"name": "Andromeda Galaxy", "ra_hr": 0.712, "dec_deg": 41.27, "type": "galaxy", "angular_size_arcmin": 178.0},
    "M16": {"name": "Eagle Nebula", "ra_hr": 18.313, "dec_deg": -13.78, "type": "emission_nebula", "angular_size_arcmin": 7.0},
    "M17": {"name": "Omega Nebula", "ra_hr": 18.340, "dec_deg": -16.18, "type": "emission_nebula", "angular_size_arcmin": 11.0},
    "M8": {"name": "Lagoon Nebula", "ra_hr": 18.062, "dec_deg": -24.39, "type": "emission_nebula", "angular_size_arcmin": 90.0},
    "M20": {"name": "Trifid Nebula", "ra_hr": 18.042, "dec_deg": -23.02, "type": "emission_nebula", "angular_size_arcmin": 28.0},
    "M24": {"name": "Milky Way Star Cloud", "ra_hr": 18.650, "dec_deg": -18.5, "type": "wide_field", "angular_size_arcmin": 120.0},
    "M13": {"name": "Hercules Cluster", "ra_hr": 16.692, "dec_deg": 36.46, "type": "globular_cluster", "angular_size_arcmin": 20.0},
    "M11": {"name": "Wild Duck Cluster", "ra_hr": 18.851, "dec_deg": -6.27, "type": "open_cluster", "angular_size_arcmin": 14.0},
    "M45": {"name": "Pleiades", "ra_hr": 3.790, "dec_deg": 24.12, "type": "open_cluster", "angular_size_arcmin": 110.0},
    "M51": {"name": "Whirlpool Galaxy", "ra_hr": 13.498, "dec_deg": 47.20, "type": "galaxy", "angular_size_arcmin": 11.0},
    "M81": {"name": "Bode's Galaxy", "ra_hr": 9.926, "dec_deg": 69.07, "type": "galaxy", "angular_size_arcmin": 26.0},
    "M27": {"name": "Dumbbell Nebula", "ra_hr": 19.993, "dec_deg": 22.72, "type": "planetary_nebula", "angular_size_arcmin": 8.0},
    "M57": {"name": "Ring Nebula", "ra_hr": 18.893, "dec_deg": 33.03, "type": "planetary_nebula", "angular_size_arcmin": 1.4},
    "Milky Way Galactic Core": {"name": "Milky Way Galactic Core (Sagittarius)", "ra_hr": 17.76, "dec_deg": -29.0, "type": "wide_field", "angular_size_arcmin": 600.0},
    "Sagittarius": {"name": "Milky Way Galactic Core (Sagittarius)", "ra_hr": 17.76, "dec_deg": -29.0, "type": "wide_field", "angular_size_arcmin": 600.0},
    "Perseid Meteor Shower": {"name": "Perseid Meteor Shower", "ra_hr": 3.10, "dec_deg": 57.9, "type": "meteor_shower", "angular_size_arcmin": None},
    "Saturn": {"name": "Saturn", "ra_hr": 22.30, "dec_deg": -11.0, "type": "planet", "angular_size_arcmin": 0.3},
}

KNOWN_LOCATIONS: Dict[str, Dict[str, Any]] = {
    "Chaco Culture National Historical Park, NM": {"lat": 36.06, "lon": -107.88, "elevation_m": 1938, "bortle": 2, "timezone": "US/Mountain"},
    "Flagstaff, AZ": {"lat": 35.20, "lon": -111.65, "elevation_m": 2100, "bortle": 3, "timezone": "US/Arizona"},
    "Naperville, IL": {"lat": 41.77, "lon": -88.15, "elevation_m": 210, "bortle": 6, "timezone": "US/Central"},
    "London, UK": {"lat": 51.51, "lon": -0.13, "elevation_m": 11, "bortle": 8, "timezone": "Europe/London"},
    "Rural Vermont, USA": {"lat": 44.0, "lon": -72.5, "elevation_m": 450, "bortle": 3, "timezone": "US/Eastern"},
}

MOUNT_TYPE_MAP: Dict[str, str] = {
    "untracked tripod": "untracked_tripod",
    "tripod": "untracked_tripod",
    "untracked": "untracked_tripod",
    "star tracker": "star_tracker",
    "star_tracker": "star_tracker",
    "star adventurer": "star_tracker",
    "equatorial tracked": "equatorial_tracked",
    "eq tracked": "equatorial_tracked",
    "eq": "equatorial_tracked",
    "alt-az": "alt_az",
    "altaz": "alt_az",
    "integrated": "integrated",
}

TARGET_TYPE_ALIASES: Dict[str, str] = {
    "emission": "emission_nebula",
    "reflection": "reflection_nebula",
    "planetary": "planetary_nebula",
    "globular": "globular_cluster",
    "open cluster": "open_cluster",
    "cluster": "open_cluster",
    "galaxy": "galaxy",
    "planet": "planet",
    "moon": "moon",
    "meteor": "meteor_shower",
    "meteor shower": "meteor_shower",
    "comet": "comet",
    "wide field": "wide_field",
    "milky way": "wide_field",
}

CONDITIONS_WEIGHTS = {
    "sky_darkness": 0.25,
    "seeing": 0.25,
    "transparency": 0.20,
    "moon": 0.20,
    "altitude": 0.10,
}

BASE_INTEGRATION_HOURS: Dict[str, float] = {
    "emission_nebula": 4.0,
    "reflection_nebula": 5.0,
    "galaxy": 12.0,
    "planetary_nebula": 5.0,
    "open_cluster": 2.0,
    "globular_cluster": 3.0,
    "planet": 0.05,
    "wide_field": 0.5,
    "meteor_shower": 0.0,
    "unknown": 6.0,
}

DSLR_ISO_TABLE: Dict[str, Tuple[int, int, int]] = {
    "full_frame": ((1600, 3200), (800, 1600), (400, 800)),
    "aps_c": ((800, 1600), (400, 800), (200, 400)),
}
