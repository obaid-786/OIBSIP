"""OpenWeatherMap when a key is set, otherwise Open-Meteo (needs no key)."""

import os

import requests

TIMEOUT = 8
CODES = {
    0: "clear sky",
    1: "mainly clear sky",
    2: "partly cloudy sky",
    3: "overcast sky",
    45: "fog",
    48: "fog",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    80: "rain showers",
    81: "rain showers",
    82: "violent rain showers",
    95: "thunderstorms",
    96: "thunderstorms with hail",
    99: "thunderstorms with hail",
}


def _sentence(city, temp, condition, humidity, wind_kmh):
    return (
        f"It's {round(temp)}°C in {city} with {condition}, humidity {round(humidity)}%, "
        f"wind {round(wind_kmh)} kilometres per hour."
    )


def _openweather(city, key):
    r = requests.get(
        "https://api.openweathermap.org/data/2.5/weather",
        params={"q": city, "appid": key, "units": "metric"},
        timeout=TIMEOUT,
    )
    if r.status_code == 404:
        return f"I couldn't find a city called {city}."
    if r.status_code == 401:
        return "The weather API key was rejected. Please check it."
    r.raise_for_status()
    d = r.json()
    return _sentence(
        d["name"],
        d["main"]["temp"],
        d["weather"][0]["description"],
        d["main"]["humidity"],
        d["wind"]["speed"] * 3.6,
    )


def _open_meteo(city):
    r = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    places = r.json().get("results")
    if not places:
        return f"I couldn't find a city called {city}."
    place = places[0]
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        timeout=TIMEOUT,
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        },
    )
    r.raise_for_status()
    c = r.json()["current"]
    return _sentence(
        place["name"],
        c["temperature_2m"],
        CODES.get(c["weather_code"], "mixed conditions"),
        c["relative_humidity_2m"],
        c["wind_speed_10m"],
    )


def get_weather(city):
    key = os.getenv("WEATHER_API_KEY")
    try:
        return _openweather(city, key) if key else _open_meteo(city)
    except (requests.RequestException, KeyError, IndexError, ValueError):
        return "I couldn't reach the weather service. Please try again."
