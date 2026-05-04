from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODES: Dict[int, str] = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "depositing rime fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "dense drizzle",
    56: "light freezing drizzle",
    57: "dense freezing drizzle",
    61: "slight rain",
    63: "moderate rain",
    65: "heavy rain",
    66: "light freezing rain",
    67: "heavy freezing rain",
    71: "slight snow fall",
    73: "moderate snow fall",
    75: "heavy snow fall",
    77: "snow grains",
    80: "slight rain showers",
    81: "moderate rain showers",
    82: "violent rain showers",
    85: "slight snow showers",
    86: "heavy snow showers",
    95: "thunderstorm",
    96: "thunderstorm with slight hail",
    99: "thunderstorm with heavy hail",
}


@dataclass
class Location:
    name: str
    country: str
    latitude: float
    longitude: float
    timezone: str


def geocode_city(city: str) -> Location:
    params = {"name": city.strip(), "count": 1, "language": "en", "format": "json"}
    try:
        response = requests.get(GEOCODE_URL, params=params, timeout=20)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Weather location search failed: {exc}") from exc

    data = response.json()
    results = data.get("results") or []
    if not results:
        raise RuntimeError(f"I could not find a weather location named {city!r}.")

    item = results[0]
    return Location(
        name=item.get("name", city),
        country=item.get("country", ""),
        latitude=float(item["latitude"]),
        longitude=float(item["longitude"]),
        timezone=item.get("timezone", "auto"),
    )


def get_weather_summary(city: str) -> str:
    loc = geocode_city(city)
    params = {
        "latitude": loc.latitude,
        "longitude": loc.longitude,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
        "forecast_days": 3,
        "timezone": "auto",
    }

    try:
        response = requests.get(FORECAST_URL, params=params, timeout=20)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Weather forecast failed: {exc}") from exc

    data = response.json()
    current = data.get("current", {})
    daily = data.get("daily", {})

    code = int(current.get("weather_code", -1))
    condition = WEATHER_CODES.get(code, "unknown weather")

    city_label = f"{loc.name}, {loc.country}".strip(", ")
    current_temp = current.get("temperature_2m", "?")
    feels = current.get("apparent_temperature", "?")
    humidity = current.get("relative_humidity_2m", "?")
    wind = current.get("wind_speed_10m", "?")

    dates = daily.get("time", [])
    max_t = daily.get("temperature_2m_max", [])
    min_t = daily.get("temperature_2m_min", [])
    rain = daily.get("precipitation_probability_max", [])
    daily_codes = daily.get("weather_code", [])

    forecast_lines = []
    for i, day in enumerate(dates[:3]):
        day_code = int(daily_codes[i]) if i < len(daily_codes) else -1
        forecast_lines.append(
            f"{day}: {WEATHER_CODES.get(day_code, 'weather update')}, "
            f"{min_t[i] if i < len(min_t) else '?'}°C to {max_t[i] if i < len(max_t) else '?'}°C, "
            f"rain chance {rain[i] if i < len(rain) else '?'}%."
        )

    return (
        f"Boss, weather in {city_label}: now it is {current_temp}°C, feels like {feels}°C, "
        f"with {condition}. Humidity is {humidity}% and wind speed is {wind} km/h. "
        f"Next forecast: " + " ".join(forecast_lines)
    )
