"""Offline Islamic prayer times calculation using AdhanPy."""
from __future__ import annotations

import datetime
import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from adhanpy.PrayerTimes import PrayerTimes
from adhanpy.calculation.CalculationMethod import CalculationMethod
from adhanpy.calculation.CalculationParameters import CalculationParameters
from adhanpy.calculation.Madhab import Madhab

PRAYER_KEYS: tuple[str, ...] = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")

CALCULATION_METHODS: list[tuple[str, str, str]] = [
    # (key, Arabic label, English label)
    ("EGYPTIAN", "الهيئة المصرية العامة للمساحة", "Egyptian General Authority"),
    ("UMM_AL_QURA", "أم القرى (مكة المكرمة)", "Umm al-Qura (Makkah)"),
    ("MUSLIM_WORLD_LEAGUE", "رابطة العالم الإسلامي", "Muslim World League"),
    ("DUBAI", "دبي", "Dubai"),
    ("KUWAIT", "الكويت", "Kuwait"),
    ("QATAR", "قطر", "Qatar"),
    ("KARACHI", "كراتشي (جامعة العلوم الإسلامية)", "Karachi"),
    ("NORTH_AMERICA", "أمريكا الشمالية (ISNA)", "North America (ISNA)"),
    ("SINGAPORE", "سنغافورة", "Singapore"),
    ("UOIF", "فرنسا (UOIF)", "France (UOIF)"),
    ("MOON_SIGHTING_COMMITTEE", "لجنة رؤية الهلال", "Moonsighting Committee"),
]

MADHAB_OPTIONS: list[tuple[str, str, str]] = [
    ("SHAFI", "شافعي / مالكي / حنبلي", "Shafi'i / Maliki / Hanbali"),
    ("HANAFI", "حنفي", "Hanafi"),
]

# Curated offline locations: country_code -> (ar_name, en_name, default_method, cities)
# Each city: (city_id, ar_name, en_name, lat, lon, timezone)
COUNTRIES_DATA: dict[str, tuple[str, str, str, list[tuple[str, str, str, float, float, str]]]] = {
    "EG": ("مصر", "Egypt", "EGYPTIAN", [
        ("cairo", "القاهرة", "Cairo", 30.0444, 31.2357, "Africa/Cairo"),
        ("alexandria", "الإسكندرية", "Alexandria", 31.2001, 29.9187, "Africa/Cairo"),
        ("giza", "الجيزة", "Giza", 30.0131, 31.2089, "Africa/Cairo"),
        ("mansoura", "المنصورة", "Mansoura", 31.0409, 31.3785, "Africa/Cairo"),
        ("tanta", "طنطا", "Tanta", 30.7865, 31.0004, "Africa/Cairo"),
        ("aswan", "أسوان", "Aswan", 24.0889, 32.8998, "Africa/Cairo"),
        ("luxor", "الأقصر", "Luxor", 25.6872, 32.6396, "Africa/Cairo"),
        ("port_said", "بورسعيد", "Port Said", 31.2653, 32.3019, "Africa/Cairo"),
        ("suez", "السويس", "Suez", 29.9668, 32.5498, "Africa/Cairo"),
        ("assiut", "أسيوط", "Asyut", 27.1809, 31.1837, "Africa/Cairo"),
    ]),
    "SA": ("السعودية", "Saudi Arabia", "UMM_AL_QURA", [
        ("makkah", "مكة المكرمة", "Makkah", 21.3891, 39.8579, "Asia/Riyadh"),
        ("madinah", "المدينة المنورة", "Madinah", 24.5247, 39.5692, "Asia/Riyadh"),
        ("riyadh", "الرياض", "Riyadh", 24.7136, 46.6753, "Asia/Riyadh"),
        ("jeddah", "جدة", "Jeddah", 21.4858, 39.1925, "Asia/Riyadh"),
        ("dammam", "الدمام", "Dammam", 26.4207, 50.0888, "Asia/Riyadh"),
    ]),
    "AE": ("الإمارات", "United Arab Emirates", "DUBAI", [
        ("dubai", "دبي", "Dubai", 25.2048, 55.2708, "Asia/Dubai"),
        ("abu_dhabi", "أبوظبي", "Abu Dhabi", 24.4539, 54.3773, "Asia/Dubai"),
        ("sharjah", "الشارقة", "Sharjah", 25.3463, 55.4209, "Asia/Dubai"),
    ]),
    "KW": ("الكويت", "Kuwait", "KUWAIT", [
        ("kuwait_city", "مدينة الكويت", "Kuwait City", 29.3759, 47.9774, "Asia/Kuwait"),
    ]),
    "QA": ("قطر", "Qatar", "QATAR", [
        ("doha", "الدوحة", "Doha", 25.2854, 51.5310, "Asia/Qatar"),
    ]),
    "JO": ("الأردن", "Jordan", "MUSLIM_WORLD_LEAGUE", [
        ("amman", "عمّان", "Amman", 31.9454, 35.9284, "Asia/Amman"),
        ("irbid", "إربد", "Irbid", 32.5568, 35.8469, "Asia/Amman"),
    ]),
    "PS": ("فلسطين", "Palestine", "EGYPTIAN", [
        ("jerusalem", "القدس", "Jerusalem", 31.7683, 35.2137, "Asia/Jerusalem"),
        ("gaza", "غزة", "Gaza", 31.5017, 34.4668, "Asia/Gaza"),
    ]),
    "MA": ("المغرب", "Morocco", "MUSLIM_WORLD_LEAGUE", [
        ("casablanca", "الدار البيضاء", "Casablanca", 33.5731, -7.5898, "Africa/Casablanca"),
        ("rabat", "الرباط", "Rabat", 34.0209, -6.8416, "Africa/Casablanca"),
        ("marrakesh", "مراكش", "Marrakesh", 31.6295, -7.9811, "Africa/Casablanca"),
    ]),
    "DZ": ("الجزائر", "Algeria", "MUSLIM_WORLD_LEAGUE", [
        ("algiers", "الجزائر", "Algiers", 36.7538, 3.0588, "Africa/Algiers"),
        ("oran", "وهران", "Oran", 35.6971, -0.6308, "Africa/Algiers"),
    ]),
    "TN": ("تونس", "Tunisia", "MUSLIM_WORLD_LEAGUE", [
        ("tunis", "تونس", "Tunis", 36.8065, 10.1815, "Africa/Tunis"),
    ]),
    "IQ": ("العراق", "Iraq", "EGYPTIAN", [
        ("baghdad", "بغداد", "Baghdad", 33.3152, 44.3661, "Asia/Baghdad"),
        ("basra", "البصرة", "Basra", 30.5085, 47.7804, "Asia/Baghdad"),
    ]),
    "LB": ("لبنان", "Lebanon", "EGYPTIAN", [
        ("beirut", "بيروت", "Beirut", 33.8938, 35.5018, "Asia/Beirut"),
    ]),
    "SY": ("سوريا", "Syria", "EGYPTIAN", [
        ("damascus", "دمشق", "Damascus", 33.5138, 36.2765, "Asia/Damascus"),
    ]),
    "SD": ("السودان", "Sudan", "EGYPTIAN", [
        ("khartoum", "الخرطوم", "Khartoum", 15.5007, 32.5599, "Africa/Khartoum"),
    ]),
    "LY": ("ليبيا", "Libya", "EGYPTIAN", [
        ("tripoli", "طرابلس", "Tripoli", 32.8872, 13.1913, "Africa/Tripoli"),
    ]),
    "YE": ("اليمن", "Yemen", "UMM_AL_QURA", [
        ("sanaa", "صنعاء", "Sana'a", 15.3694, 44.1910, "Asia/Aden"),
    ]),
    "BH": ("البحرين", "Bahrain", "QATAR", [
        ("manama", "المنامة", "Manama", 26.2285, 50.5860, "Asia/Bahrain"),
    ]),
    "OM": ("عُمان", "Oman", "DUBAI", [
        ("muscat", "مسقط", "Muscat", 23.5880, 58.3829, "Asia/Muscat"),
    ]),
    "TR": ("تركيا", "Turkey", "MUSLIM_WORLD_LEAGUE", [
        ("istanbul", "إسطنبول", "Istanbul", 41.0082, 28.9784, "Europe/Istanbul"),
        ("ankara", "أنقرة", "Ankara", 39.9334, 32.8597, "Europe/Istanbul"),
    ]),
    "GB": ("المملكة المتحدة", "United Kingdom", "MUSLIM_WORLD_LEAGUE", [
        ("london", "لندن", "London", 51.5074, -0.1278, "Europe/London"),
    ]),
    "US": ("الولايات المتحدة", "United States", "NORTH_AMERICA", [
        ("new_york", "نيويورك", "New York", 40.7128, -74.0060, "America/New_York"),
        ("chicago", "شيكاغو", "Chicago", 41.8781, -87.6298, "America/Chicago"),
        ("los_angeles", "لوس أنجلوس", "Los Angeles", 34.0522, -118.2437, "America/Los_Angeles"),
    ]),
    "CA": ("كندا", "Canada", "NORTH_AMERICA", [
        ("toronto", "تورونتو", "Toronto", 43.6532, -79.3832, "America/Toronto"),
    ]),
    "FR": ("فرنسا", "France", "UOIF", [
        ("paris", "باريس", "Paris", 48.8566, 2.3522, "Europe/Paris"),
    ]),
    "DE": ("ألمانيا", "Germany", "MUSLIM_WORLD_LEAGUE", [
        ("berlin", "برلين", "Berlin", 52.5200, 13.4050, "Europe/Berlin"),
    ]),
    "MY": ("ماليزيا", "Malaysia", "SINGAPORE", [
        ("kuala_lumpur", "كوالالمبور", "Kuala Lumpur", 3.1390, 101.6869, "Asia/Kuala_Lumpur"),
    ]),
    "ID": ("إندونيسيا", "Indonesia", "SINGAPORE", [
        ("jakarta", "جاكرتا", "Jakarta", -6.2088, 106.8456, "Asia/Jakarta"),
    ]),
    "PK": ("باكستان", "Pakistan", "KARACHI", [
        ("karachi", "كراتشي", "Karachi", 24.8607, 67.0011, "Asia/Karachi"),
        ("lahore", "لاهور", "Lahore", 31.5204, 74.3587, "Asia/Karachi"),
    ]),
}

COMMON_TIMEZONES: list[str] = [
    "Africa/Cairo", "Asia/Riyadh", "Asia/Dubai", "Asia/Kuwait", "Asia/Qatar",
    "Asia/Bahrain", "Asia/Muscat", "Asia/Amman", "Asia/Jerusalem", "Asia/Gaza",
    "Asia/Baghdad", "Asia/Beirut", "Asia/Damascus", "Asia/Aden",
    "Africa/Casablanca", "Africa/Algiers", "Africa/Tunis", "Africa/Tripoli",
    "Africa/Khartoum", "Europe/Istanbul", "Europe/London", "Europe/Paris",
    "Europe/Berlin", "America/New_York", "America/Chicago",
    "America/Los_Angeles", "America/Toronto", "Asia/Karachi",
    "Asia/Kuala_Lumpur", "Asia/Jakarta", "UTC",
]

DEFAULT_PRAYER_SETTINGS: dict[str, Any] = {
    "enabled": False,
    "setup_completed": False,
    "country": "EG",
    "city": "cairo",
    "use_manual_coords": False,
    "latitude": 30.0444,
    "longitude": 31.2357,
    "timezone": "Africa/Cairo",
    "method": "EGYPTIAN",
    "madhab": "SHAFI",
    "notify_bubble": True,
    "notify_sound": True,
    "notify_tray": True,
    "advance_enabled": False,
    "advance_minutes": 10,
    "enabled_prayers": {
        "fajr": True,
        "sunrise": False,
        "dhuhr": True,
        "asr": True,
        "maghrib": True,
        "isha": True,
    },
    "adjustments": {
        "fajr": 0,
        "sunrise": 0,
        "dhuhr": 0,
        "asr": 0,
        "maghrib": 0,
        "isha": 0,
    },
    "last_notified_keys": [],
}


@dataclass
class NextPrayerInfo:
    key: str
    dt: datetime.datetime
    seconds_remaining: int
    is_tomorrow: bool


def safe_zoneinfo(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except Exception:
        return ZoneInfo("UTC")


def get_calculation_method(key: str) -> CalculationMethod:
    return getattr(CalculationMethod, key, CalculationMethod.EGYPTIAN)


def get_madhab(key: str) -> Madhab:
    return getattr(Madhab, key, Madhab.SHAFI)


def resolve_coordinates(settings: dict[str, Any]) -> tuple[float, float]:
    if settings.get("use_manual_coords", False):
        lat = max(-90.0, min(90.0, float(settings.get("latitude", 30.0444))))
        lon = max(-180.0, min(180.0, float(settings.get("longitude", 31.2357))))
        return lat, lon
    country = settings.get("country", "EG")
    city_id = settings.get("city", "cairo")
    entry = COUNTRIES_DATA.get(country)
    if entry:
        for cid, _, _, lat, lon, _ in entry[3]:
            if cid == city_id:
                return lat, lon
        if entry[3]:
            return entry[3][0][3], entry[3][0][4]
    return float(settings.get("latitude", 30.0444)), float(settings.get("longitude", 31.2357))


def get_location_label(settings: dict[str, Any], lang: str = "ar") -> str:
    if settings.get("use_manual_coords", False):
        lat, lon = resolve_coordinates(settings)
        return f"{lat:.4f}, {lon:.4f}"
    country = settings.get("country", "EG")
    city_id = settings.get("city", "cairo")
    entry = COUNTRIES_DATA.get(country)
    if not entry:
        lat, lon = resolve_coordinates(settings)
        return f"{lat:.4f}, {lon:.4f}"
    c_name = entry[0] if lang == "ar" else entry[1]
    for cid, ar_city, en_city, _, _, _ in entry[3]:
        if cid == city_id:
            city_name = ar_city if lang == "ar" else en_city
            return f"{city_name}، {c_name}" if lang == "ar" else f"{city_name}, {c_name}"
    return c_name


def calculate_prayer_times(
    settings: dict[str, Any],
    target_date: datetime.date | None = None,
) -> dict[str, datetime.datetime]:
    """Calculate offline prayer times using AdhanPy with timezone & DST handling."""
    tz = safe_zoneinfo(str(settings.get("timezone", "Africa/Cairo")))
    if target_date is None:
        target_date = datetime.datetime.now(tz).date()

    coords = resolve_coordinates(settings)
    params = CalculationParameters(method=get_calculation_method(str(settings.get("method", "EGYPTIAN"))))
    params.madhab = get_madhab(str(settings.get("madhab", "SHAFI")))

    adj = settings.get("adjustments", {})
    for key in PRAYER_KEYS:
        try:
            mins = max(-60, min(60, int(adj.get(key, 0))))
        except Exception:
            mins = 0
        setattr(params.adjustments, key, mins)

    pt = PrayerTimes(coords, target_date, calculation_parameters=params, time_zone=tz)
    return {key: getattr(pt, key) for key in PRAYER_KEYS}


def get_next_prayer(
    settings: dict[str, Any],
    now: datetime.datetime | None = None,
) -> NextPrayerInfo:
    """Return the upcoming prayer and exact seconds remaining (handles midnight rollover)."""
    tz = safe_zoneinfo(str(settings.get("timezone", "Africa/Cairo")))
    now_dt = now.astimezone(tz) if now else datetime.datetime.now(tz)
    today_times = calculate_prayer_times(settings, now_dt.date())
    enabled_map = settings.get("enabled_prayers", {})

    # Consider enabled prayers (default sunrise=False)
    for key in PRAYER_KEYS:
        if key == "sunrise" and not enabled_map.get("sunrise", False):
            continue
        if not enabled_map.get(key, True):
            continue
        dt = today_times[key]
        if dt > now_dt:
            return NextPrayerInfo(
                key=key,
                dt=dt,
                seconds_remaining=int((dt - now_dt).total_seconds()),
                is_tomorrow=False,
            )

    # All enabled prayers today passed -> next day's first enabled prayer (usually Fajr)
    tomorrow = now_dt.date() + datetime.timedelta(days=1)
    tomorrow_times = calculate_prayer_times(settings, tomorrow)
    for key in PRAYER_KEYS:
        if key == "sunrise" and not enabled_map.get("sunrise", False):
            continue
        if not enabled_map.get(key, True):
            continue
        dt = tomorrow_times[key]
        return NextPrayerInfo(
            key=key,
            dt=dt,
            seconds_remaining=max(0, int((dt - now_dt).total_seconds())),
            is_tomorrow=True,
        )

    # Fallback if user disabled every prayer: show tomorrow's Fajr countdown
    dt = tomorrow_times["fajr"]
    return NextPrayerInfo(
        key="fajr",
        dt=dt,
        seconds_remaining=max(0, int((dt - now_dt).total_seconds())),
        is_tomorrow=True,
    )


def format_countdown(seconds: int) -> str:
    s = max(0, int(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}"


def format_prayer_time(dt: datetime.datetime, use_12h: bool = True) -> str:
    if use_12h:
        return dt.strftime("%I:%M %p").lstrip("0")
    return dt.strftime("%H:%M")


def detect_location_ip(timeout: float = 6.0) -> tuple[bool, dict[str, Any] | str]:
    """Detect approximate location via IP (only call AFTER explicit user permission)."""
    try:
        req = urllib.request.Request(
            "https://ipwho.is/",
            headers={"User-Agent": "ZMAX-Pets/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not data.get("success", True):
            return False, str(data.get("message", "Detection failed"))
        lat = float(data["latitude"])
        lon = float(data["longitude"])
        tz_info = data.get("timezone", {})
        tz_id = tz_info.get("id") if isinstance(tz_info, dict) else str(tz_info or "UTC")
        cc = str(data.get("country_code", "")).upper()
        city = str(data.get("city", ""))
        return True, {
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "timezone": tz_id or "UTC",
            "country_code": cc,
            "city_name": city,
        }
    except Exception as exc:
        return False, str(exc)


def sync_prayer_reminders_to_conf(
    reminders_conf: Path,
    settings: dict[str, Any],
    times: dict[str, datetime.datetime],
    prayer_label_fn,
    reminder_msg_fn,
) -> None:
    """Safely update prayer reminders inside conf/reminders.properties without removing custom entries."""
    try:
        existing_lines: list[str] = []
        if reminders_conf.exists():
            existing_lines = reminders_conf.read_text(encoding="utf-8", errors="replace").splitlines()

        # Strip only previously auto-synced prayer lines
        kept = [
            line for line in existing_lines
            if not line.strip().startswith("# ZMAX_PRAYER_AUTO")
            and not line.strip().startswith("reminder.zmax_prayer_")
        ]

        if settings.get("enabled", False):
            # Remove any stale reminder.<HH_MM> lines marked with prayer emoji? No — keep user's lines untouched!
            kept.append("# ZMAX_PRAYER_AUTO")
            enabled_map = settings.get("enabled_prayers", {})
            for key in PRAYER_KEYS:
                if not enabled_map.get(key, key != "sunrise"):
                    continue
                dt = times.get(key)
                if not dt:
                    continue
                hh_mm = dt.strftime("%H_%M")
                # Java ReminderManager reads reminder.HH_mm keys
                line_val = reminder_msg_fn(key)
                kept.append(f"reminder.zmax_prayer_{key}={hh_mm}|{line_val}")

        reminders_conf.parent.mkdir(parents=True, exist_ok=True)
        reminders_conf.write_text("\n".join(kept).rstrip() + "\n", encoding="utf-8")
    except Exception:
        pass
