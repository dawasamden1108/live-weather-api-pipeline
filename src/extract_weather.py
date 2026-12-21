import requests
import pandas as pd
from datetime import datetime

# Target cities with coordinates (latitude, longitude)
CITIES = [
    {"name": "Kathmandu", "lat": 27.7172, "lon": 85.3240},
    {"name": "Pokhara",   "lat": 28.2096, "lon": 83.9856},
    {"name": "London",    "lat": 51.5074, "lon": -0.1278},
    {"name": "New York",  "lat": 40.7128, "lon": -74.0060},
    {"name": "Tokyo",     "lat": 35.6762, "lon": 139.6503},
]

BASE_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_city_weather(city: dict) -> pd.DataFrame:
    """Calls Open-Meteo REST API for a single city and flattens hourly JSON."""
    params = {
        "latitude": city["lat"],
        "longitude": city["lon"],
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
        "past_days": 2,        # Pulls last 2 days of history + today
        "forecast_days": 1,
        "timezone": "UTC",
    }

    response = requests.get(BASE_URL, params=params, timeout=15)
    response.raise_for_status()  # Raises an error if HTTP status != 200
    data = response.json()

    hourly = data.get("hourly", {})

    # Flatten nested JSON arrays into a structured pandas DataFrame
    df = pd.DataFrame({
        "city": city["name"],
        "latitude": data["latitude"],
        "longitude": data["longitude"],
        "observation_time": pd.to_datetime(hourly["time"]),
        "temperature_c": hourly["temperature_2m"],
        "relative_humidity_pct": hourly["relative_humidity_2m"],
        "wind_speed_kmh": hourly["wind_speed_10m"],
        "precipitation_mm": hourly["precipitation"],
    })

    # Keep only observations up to the current UTC hour (no future forecasts)
    now_utc = pd.Timestamp.utcnow().tz_localize(None)
    df = df[df["observation_time"] <= now_utc].copy()
    return df


def extract_all_weather() -> pd.DataFrame:
    """Extracts and combines weather observations for all configured cities."""
    frames = []
    for city in CITIES:
        print(f"Fetching live weather for {city['name']}...")
        city_df = fetch_city_weather(city)
        frames.append(city_df)

    combined_df = pd.concat(frames, ignore_index=True)
    return combined_df


if __name__ == "__main__":
    df_weather = extract_all_weather()
    print(f"\nSUCCESS: Extracted {len(df_weather)} rows across {len(CITIES)} cities.")
    print(df_weather.head(10).to_string(index=False))