"""Shared logic for the CLI and GUI: validation, API calls, parsing, units."""
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

OWM_URL = "https://api.openweathermap.org/data/2.5"
ICON_URL = "https://openweathermap.org/img/wn/{}@2x.png"
HOURLY_URL = "https://api.open-meteo.com/v1/forecast"
IPINFO_URL = "https://ipinfo.io/json"
TIMEOUT = 10  # seconds


class WeatherError(Exception):
    """An error with a message that is safe and friendly to show the user."""


def load_api_key():
    """Read the key from OPENWEATHER_API_KEY, or api_key.txt beside this file."""
    key = os.environ.get("OPENWEATHER_API_KEY", "").strip()
    key_file = Path(__file__).with_name("api_key.txt")
    if not key and key_file.exists():
        key = key_file.read_text(encoding="utf-8-sig").strip()
    if not key:
        raise WeatherError(
            "No API key found. Set OPENWEATHER_API_KEY or put your key in api_key.txt."
        )
    return key


def parse_location(text):
    """Turn user input into OpenWeatherMap query parameters.

    Input whose first part contains a digit is treated as a ZIP/postal code.
    A ZIP without a country code is read by the API as a US ZIP.
    """
    text = (text or "").strip()
    if not text:
        raise WeatherError("Please enter a city name or ZIP code.")
    if len(text) > 100:
        raise WeatherError("That input is too long.")
    parts = [p.strip() for p in text.split(",")]
    if not re.search(r"[^\W_]", parts[0]):
        raise WeatherError("Please enter a valid city name or ZIP code.")
    cleaned = ",".join(p for p in parts if p)
    if re.search(r"\d", parts[0]):
        return {"zip": cleaned}
    return {"q": cleaned}


def _get_json(url, params=None):
    """GET a URL and return JSON, converting every failure to WeatherError.

    Exception text is never shown because it can contain the URL and API key.
    """
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
    except requests.Timeout:
        raise WeatherError("The request timed out. Check your connection and try again.") from None
    except requests.ConnectionError:
        raise WeatherError("Network error. Are you connected to the internet?") from None
    except requests.RequestException:
        raise WeatherError("The request failed. Please try again.") from None

    if response.status_code == 401:
        raise WeatherError("Invalid API key. New keys can take a few hours to activate.")
    if response.status_code == 404:
        raise WeatherError("City or ZIP code not found. For non-US ZIPs add the country, e.g. 110001,IN")
    if response.status_code == 429:
        raise WeatherError("Too many requests. Wait a minute and try again.")
    if not response.ok:
        raise WeatherError(f"The service returned an error (HTTP {response.status_code}).")
    try:
        return response.json()
    except ValueError:
        raise WeatherError("The service sent an unreadable response.") from None


def get_current(query, api_key):
    """Current weather. All values are metric; wind is in m/s."""
    data = _get_json(f"{OWM_URL}/weather", {**query, "appid": api_key, "units": "metric"})
    try:
        return {
            "city": data["name"],
            "country": data.get("sys", {}).get("country", ""),
            "temp": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "description": data["weather"][0]["description"].title(),
            "icon": data["weather"][0]["icon"],
            "wind": data["wind"]["speed"],
            "lat": data["coord"]["lat"],
            "lon": data["coord"]["lon"],
            "tz_offset": data.get("timezone", 0),
        }
    except (KeyError, IndexError, TypeError):
        raise WeatherError("Unexpected data from the weather service.") from None


def local_time(timestamp, tz_offset):
    """A datetime showing the clock time at the searched city."""
    return datetime.fromtimestamp(timestamp + tz_offset, tz=timezone.utc)


def summarise_daily(entries, tz_offset, now=None):
    """Group 3-hour forecast entries into the next 5 local days (after today)."""
    today = local_time(time.time() if now is None else now, tz_offset).date()
    days = {}
    for entry in entries:
        when = local_time(entry["dt"], tz_offset)
        if when.date() > today:
            days.setdefault(when.date(), []).append((when.hour, entry))

    result = []
    for date in sorted(days)[:5]:
        items = days[date]
        # Most common condition; the icon comes from the entry nearest midday.
        common = Counter(e["weather"][0]["main"] for _, e in items).most_common(1)[0][0]
        matching = [(h, e) for h, e in items if e["weather"][0]["main"] == common]
        _, pick = min(matching, key=lambda item: abs(item[0] - 12))
        result.append({
            "date": date,
            "min": min(e["main"]["temp_min"] for _, e in items),
            "max": max(e["main"]["temp_max"] for _, e in items),
            "description": pick["weather"][0]["description"].title(),
            "icon": pick["weather"][0]["icon"].replace("n", "d"),
        })
    return result


def get_daily(current, api_key):
    data = _get_json(f"{OWM_URL}/forecast", {
        "lat": current["lat"], "lon": current["lon"],
        "appid": api_key, "units": "metric",
    })
    try:
        return summarise_daily(data["list"], current["tz_offset"])
    except (KeyError, IndexError, TypeError):
        raise WeatherError("Unexpected forecast data.") from None


def wmo_to_icon(code, is_day):
    """Map an Open-Meteo (WMO) weather code to an OpenWeatherMap icon code."""
    if code == 0:
        icon = "01"
    elif code == 1:
        icon = "02"
    elif code == 2:
        icon = "03"
    elif code == 3:
        icon = "04"
    elif code in (45, 48):
        icon = "50"
    elif code in (51, 53, 55, 80, 81, 82):
        icon = "09"
    elif code in (61, 63, 65):
        icon = "10"
    elif code in (56, 57, 66, 67, 71, 73, 75, 77, 85, 86):
        icon = "13"
    elif code in (95, 96, 99):
        icon = "11"
    else:
        icon = "03"
    return icon + ("d" if is_day else "n")


def get_hourly(current, now=None):
    """The next 6 hours, from Open-Meteo (OWM's free plan only has 3-hour steps)."""
    data = _get_json(HOURLY_URL, {
        "latitude": current["lat"], "longitude": current["lon"],
        "hourly": "temperature_2m,weather_code,is_day",
        "forecast_hours": 8, "timeformat": "unixtime",
    })
    now = time.time() if now is None else now
    try:
        h = data["hourly"]
        rows = zip(h["time"], h["temperature_2m"], h["weather_code"], h["is_day"])
        return [
            {"time": local_time(t, current["tz_offset"]), "temp": temp,
             "icon": wmo_to_icon(code, day)}
            for t, temp, code, day in rows if t > now and temp is not None
        ][:6]
    except (KeyError, TypeError):
        raise WeatherError("Unexpected hourly data.") from None


def detect_location():
    """Approximate location from the public IP address (ipinfo.io)."""
    data = _get_json(IPINFO_URL)
    try:
        lat, lon = data["loc"].split(",")
        label = ",".join(p for p in (data.get("city"), data.get("country")) if p)
        return {"lat": float(lat), "lon": float(lon)}, label
    except (KeyError, ValueError, AttributeError):
        raise WeatherError("Could not detect your location. Please type a city.") from None


def get_icon_bytes(code):
    try:
        response = requests.get(ICON_URL.format(code), timeout=TIMEOUT)
        response.raise_for_status()
        return response.content
    except requests.RequestException:
        return None  # a missing icon should never break the app


def to_fahrenheit(celsius):
    return celsius * 9 / 5 + 32


def format_temp(celsius, unit):
    value = to_fahrenheit(celsius) if unit == "F" else celsius
    return f"{round(value)}°{unit}"


def format_wind(metres_per_second, unit):
    if unit == "F":
        return f"{metres_per_second * 2.23694:.1f} mph"
    return f"{metres_per_second:.1f} m/s"
