import httpx
import math
from datetime import datetime, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import WeatherHistory, WeatherSource
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)


def _buienalarm_to_mmh(raw_value: int) -> float:
    """
    Convert buienalarm raw precipitation intensity to mm/h.
    Formula: mm/h = 10^((value - 109) / 32)
    Values of 0 mean no precipitation.
    """
    if raw_value <= 0:
        return 0.0
    return 10 ** ((raw_value - 109) / 32)


async def fetch_buienalarm(session: AsyncSession) -> dict | None:
    """
    Fetch short-term precipitation from buienalarm (next ~2h, 5-min intervals).

    Response format:
    {
        "success": true, "start": 1713526800, "start_human": "13:40",
        "temp": 11, "delta": 300,
        "precip": [116, 0, 0, ...],  // 25 raw intensity values (5-min intervals)
        "levels": {"light": 0.25, "moderate": 1, "heavy": 2.5}
    }
    """
    settings = get_settings()
    url = (
        f"https://cdn.buienalarm.nl/api/3.4/forecast.php"
        f"?lat={settings.garden_lat}&lon={settings.garden_lon}&region=nl&unit=mm/u"
    )
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

        if not data.get("success", False):
            logger.warning("Buienalarm returned success=false")
            return None

        raw_precip = data.get("precip", [])
        # Convert each raw value to mm/h, then sum as 5-min fractions
        mm_per_interval = [_buienalarm_to_mmh(v) / 12 for v in raw_precip]  # 5min = 1/12 hour
        total_mm = sum(mm_per_interval)
        temp = data.get("temp")
        now = datetime.utcnow()

        entry = WeatherHistory(
            timestamp=now,
            rainfall_mm=total_mm,
            temperature_c=float(temp) if temp is not None else None,
            forecast_json=data,
            source=WeatherSource.buienalarm,
            forecast_window_start=now,
            forecast_window_end=now + timedelta(hours=2),
        )
        session.add(entry)
        await session.flush()
        logger.info(f"Buienalarm: {total_mm:.2f}mm forecast next 2h, {temp}°C")
        return {"rainfall_mm": total_mm, "data": data}
    except Exception as e:
        logger.error(f"Buienalarm fetch failed: {e}")
        return None


async def fetch_open_meteo(session: AsyncSession) -> dict | None:
    """Fetch 48h hourly precipitation forecast from Open-Meteo."""
    settings = get_settings()
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={settings.garden_lat}&longitude={settings.garden_lon}"
        f"&hourly=precipitation,temperature_2m"
        f"&forecast_days=2&timezone=auto"
    )
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

        hourly = data.get("hourly", {})
        precip_values = hourly.get("precipitation", [])
        temp_values = hourly.get("temperature_2m", [])
        times = hourly.get("time", [])

        total_mm = sum(precip_values) if precip_values else 0
        current_temp = temp_values[0] if temp_values else None

        now = datetime.utcnow()
        window_end = now + timedelta(hours=len(precip_values))

        entry = WeatherHistory(
            timestamp=now,
            rainfall_mm=total_mm,
            temperature_c=current_temp,
            forecast_json=data,
            source=WeatherSource.open_meteo,
            forecast_window_start=now,
            forecast_window_end=window_end,
        )
        session.add(entry)
        await session.flush()
        logger.info(f"Open-Meteo: {total_mm:.1f}mm forecast next 48h, {current_temp}°C")
        return {"rainfall_mm": total_mm, "temperature_c": current_temp, "data": data}
    except Exception as e:
        logger.error(f"Open-Meteo fetch failed: {e}")
        return None


async def get_rainfall_past_48h(session: AsyncSession) -> float:
    """Sum recorded rainfall from weather_history over the past 48 hours."""
    cutoff = datetime.utcnow() - timedelta(hours=48)
    result = await session.execute(
        select(func.coalesce(func.sum(WeatherHistory.rainfall_mm), 0.0)).where(
            WeatherHistory.timestamp >= cutoff,
            WeatherHistory.source == WeatherSource.buienalarm,
        )
    )
    return float(result.scalar())


async def get_forecast_next_24h(session: AsyncSession) -> float:
    """Get the most recent Open-Meteo forecast total for next 24h."""
    result = await session.execute(
        select(WeatherHistory)
        .where(WeatherHistory.source == WeatherSource.open_meteo)
        .order_by(WeatherHistory.timestamp.desc())
        .limit(1)
    )
    entry = result.scalar_one_or_none()
    if not entry or not entry.forecast_json:
        return 0.0

    hourly = entry.forecast_json.get("hourly", {})
    precip = hourly.get("precipitation", [])
    # First 24 values = next 24 hours
    return sum(precip[:24]) if precip else 0.0
