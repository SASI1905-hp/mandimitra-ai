import json
import os
from pathlib import Path
from typing import Optional

import requests


FALLBACK_PATH = Path(__file__).with_name("fallback_data.json")


def _load_fallback() -> dict:
    with FALLBACK_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def normalize_crop(crop: str) -> str:
    value = (crop or "").strip().lower()
    fallback = _load_fallback()
    for canonical, aliases in fallback.get("crop_aliases", {}).items():
        if value == canonical or value in [alias.lower() for alias in aliases]:
            return canonical
    return value


def get_mandi_prices(crop: str, village: Optional[str] = None) -> dict:
    crop = normalize_crop(crop)
    fallback = _load_fallback()
    local_prices = fallback["mandi_prices"].get(crop, {})
    selected_village = village.strip() if village else None

    api_key = os.getenv("DATA_GOV_API_KEY")
    resource_id = os.getenv("AGMARKNET_RESOURCE_ID")
    if api_key and resource_id:
        try:
            response = requests.get(
                "https://api.data.gov.in/resource/" + resource_id,
                params={
                    "api-key": api_key,
                    "format": "json",
                    "limit": 50,
                    "filters[Commodity]": crop,
                },
                timeout=8,
            )
            response.raise_for_status()
            records = response.json().get("records", [])
            live_prices = []
            for record in records:
                price = record.get("Modal_Price") or record.get("modal_price")
                market = record.get("Market") or record.get("market") or ""
                state = record.get("State") or record.get("state") or ""
                if price:
                    live_prices.append(
                        {
                            "market": market,
                            "state": state,
                            "price_per_quintal": float(price),
                        }
                    )
            if live_prices:
                return {
                    "crop": crop,
                    "village": selected_village,
                    "prices": live_prices,
                    "source": "Agmarknet live",
                }
        except requests.RequestException:
            pass

    prices = [
        {"market": market, "price_per_quintal": price}
        for market, price in local_prices.items()
    ]
    if not prices:
        prices = [
            {"market": "Nearest mandi", "price_per_quintal": 2500}
        ]
    return {
        "crop": crop,
        "village": selected_village,
        "prices": prices,
        "source": "Local fallback",
    }


def get_weather(location: str) -> dict:
    location = location.strip() or "Guntur"
    try:
        geo_response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": location, "count": 1, "language": "en", "format": "json"},
            timeout=8,
        )
        geo_response.raise_for_status()
        results = geo_response.json().get("results")
        if not results:
            raise ValueError("Location not found")
        place = results[0]
        weather_response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "forecast_days": 7,
                "timezone": "auto",
            },
            timeout=8,
        )
        weather_response.raise_for_status()
        daily = weather_response.json()["daily"]
        return {
            "location": place["name"],
            "source": "Open-Meteo",
            "forecast": [
                {
                    "date": daily["time"][index],
                    "temp_max": daily["temperature_2m_max"][index],
                    "temp_min": daily["temperature_2m_min"][index],
                    "rain_probability": daily["precipitation_probability_max"][index],
                }
                for index in range(len(daily["time"]))
            ],
        }
    except (requests.RequestException, KeyError, ValueError):
        return {
            "location": location,
            "source": "Local fallback",
            "forecast": [
                {
                    "date": "next-7-days",
                    "temp_max": 33,
                    "temp_min": 24,
                    "rain_probability": 20,
                }
            ],
        }


def calculate_profit(
    crop: str,
    quantity_quintals: float,
    mandi_price_per_quintal: float,
    transport_cost: float = 0,
    spoilage_percent: float = 0,
) -> dict:
    quantity = max(float(quantity_quintals), 0)
    gross = quantity * max(float(mandi_price_per_quintal), 0)
    spoilage_loss = gross * max(float(spoilage_percent), 0) / 100
    transport = max(float(transport_cost), 0)
    net = gross - spoilage_loss - transport
    return {
        "crop": normalize_crop(crop),
        "quantity_quintals": quantity,
        "gross_revenue": round(gross, 2),
        "spoilage_loss": round(spoilage_loss, 2),
        "transport_cost": round(transport, 2),
        "net_profit": round(net, 2),
    }
