from __future__ import annotations

import time
from typing import Any

import httpx


class WeatherError(RuntimeError):
    pass


WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Heavy drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Rain showers",
    81: "Moderate rain showers",
    82: "Heavy rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherService:
    def __init__(self) -> None:
        self.cache: dict[str, tuple[float, dict[str, Any]]] = {}

    async def geocode(self, query: str) -> list[dict[str, Any]]:
        if len(query.strip()) < 2:
            return []
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://geocoding-api.open-meteo.com/v1/search",
                    params={"name": query, "count": 5, "language": "en", "format": "json"},
                )
                response.raise_for_status()
                results = response.json().get("results", [])
        except (httpx.HTTPError, ValueError) as error:
            raise WeatherError(f"Weather location service unavailable: {error}") from error
        return [
            {
                "name": item.get("name"),
                "country": item.get("country"),
                "admin1": item.get("admin1"),
                "latitude": item.get("latitude"),
                "longitude": item.get("longitude"),
            }
            for item in results
        ]

    async def current(self, location: str, unit: str = "celsius") -> dict[str, Any]:
        locations = await self.geocode(location)
        if not locations:
            raise WeatherError(f"No weather location found for '{location}'")
        place = locations[0]
        cache_key = f"{place['latitude']},{place['longitude']},{unit}"
        cached = self.cache.get(cache_key)
        if cached and time.time() - cached[0] < 600:
            return cached[1]
        wind_unit = "mph" if unit == "fahrenheit" else "kmh"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(
                    "https://api.open-meteo.com/v1/forecast",
                    params={
                        "latitude": place["latitude"],
                        "longitude": place["longitude"],
                        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
                        "hourly": "temperature_2m,weather_code",
                        "daily": "weather_code,temperature_2m_max,temperature_2m_min",
                        "temperature_unit": unit,
                        "wind_speed_unit": wind_unit,
                        "timezone": "auto",
                        "forecast_days": 7,
                    },
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError, KeyError) as error:
            raise WeatherError(f"Weather forecast unavailable: {error}") from error
        current = payload["current"]
        hourly = payload.get("hourly", {})
        daily = payload.get("daily", {})
        result = {
            "location": ", ".join(filter(None, [place.get("name"), place.get("admin1"), place.get("country")])),
            "temperature": current["temperature_2m"],
            "feels_like": current["apparent_temperature"],
            "humidity": current["relative_humidity_2m"],
            "wind_speed": current["wind_speed_10m"],
            "wind_unit": wind_unit,
            "unit": unit,
            "condition": WEATHER_CODES.get(current["weather_code"], "Unknown"),
            "hourly": [
                {"time": hourly["time"][index], "temperature": hourly["temperature_2m"][index], "condition": WEATHER_CODES.get(hourly["weather_code"][index], "Unknown")}
                for index in range(min(24, len(hourly.get("time", []))))
            ],
            "forecast": [
                {
                    "date": daily["time"][index],
                    "condition": WEATHER_CODES.get(daily["weather_code"][index], "Unknown"),
                    "maximum": daily["temperature_2m_max"][index],
                    "minimum": daily["temperature_2m_min"][index],
                }
                for index in range(len(daily.get("time", [])))
            ],
        }
        self.cache[cache_key] = (time.time(), result)
        return result
