from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import WeatherHistory
from app.schemas import WeatherCurrent, WeatherHistoryOut
from app.services.weather import get_rainfall_past_48h, get_forecast_next_24h

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.get("/current", response_model=list[WeatherCurrent])
async def get_current_weather(db: AsyncSession = Depends(get_db)):
    """Get the most recent weather entries (one per source)."""
    result = await db.execute(
        select(WeatherHistory).order_by(WeatherHistory.timestamp.desc()).limit(5)
    )
    entries = result.scalars().all()
    return [
        WeatherCurrent(
            timestamp=e.timestamp,
            rainfall_mm=e.rainfall_mm,
            temperature_c=e.temperature_c,
            source=e.source.value,
        )
        for e in entries
    ]


@router.get("/history", response_model=WeatherHistoryOut)
async def get_weather_history(
    hours: int = Query(48, ge=1, le=168),
    db: AsyncSession = Depends(get_db),
):
    """Get weather history for the past N hours."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(WeatherHistory)
        .where(WeatherHistory.timestamp >= cutoff)
        .order_by(WeatherHistory.timestamp.asc())
    )
    entries = result.scalars().all()

    total_48h = await get_rainfall_past_48h(db)
    forecast_24h = await get_forecast_next_24h(db)

    return WeatherHistoryOut(
        entries=[
            WeatherCurrent(
                timestamp=e.timestamp,
                rainfall_mm=e.rainfall_mm,
                temperature_c=e.temperature_c,
                source=e.source.value,
            )
            for e in entries
        ],
        total_rainfall_48h=total_48h,
        forecast_next_24h_mm=forecast_24h,
    )
