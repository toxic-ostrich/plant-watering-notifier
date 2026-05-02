from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import async_session
from app.models import (
    Plant, Zone, PlantCareCache, WateringLog, WateringType,
    SunExposure, Setting, CareSource,
)
from app.services.weather import (
    fetch_buienalarm,
    fetch_open_meteo,
    get_rainfall_past_48h,
    get_forecast_next_24h,
)
from app.services.openplantbook import fetch_care_data
from app.services.ntfy import send_watering_notification, send_simple_notification
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)

SUPPRESSION_KEY = "notification_suppressed"


def _now_local() -> datetime:
    """Get current time in configured timezone."""
    cfg = get_settings()
    return datetime.now(ZoneInfo(cfg.timezone))


async def _get_suppressed(session: AsyncSession) -> bool:
    """Check if notification was suppressed (persisted in settings table)."""
    result = await session.execute(
        select(Setting).where(Setting.key == SUPPRESSION_KEY)
    )
    row = result.scalar_one_or_none()
    return row is not None and row.value == "true"


async def _set_suppressed(session: AsyncSession, value: bool):
    """Persist suppression state to settings table."""
    result = await session.execute(
        select(Setting).where(Setting.key == SUPPRESSION_KEY)
    )
    row = result.scalar_one_or_none()
    str_val = "true" if value else "false"
    if row:
        row.value = str_val
    else:
        session.add(Setting(key=SUPPRESSION_KEY, value=str_val))


async def hourly_weather_poll():
    """Run every hour: fetch weather data from both sources."""
    async with async_session() as session:
        await fetch_buienalarm(session)
        await fetch_open_meteo(session)
        await session.commit()
    logger.info("Hourly weather poll complete")


async def evaluate_watering():
    """
    Run at 16:00 local time: determine which plants need watering.
    If significant rain is forecasted, suppress and let the 08:00 catchup re-evaluate.
    """
    settings = get_settings()
    now = _now_local()

    async with async_session() as session:
        past_rain = await get_rainfall_past_48h(session)
        forecast_rain = await get_forecast_next_24h(session)

        # Get all plants with their zones
        result = await session.execute(
            select(Plant).join(Zone, isouter=True)
        )
        plants = result.scalars().unique().all()

        plants_needing_water: dict[str, list[dict]] = {}

        for plant in plants:
            # Get care data
            care = await fetch_care_data(plant.species, session)
            if not care:
                logger.warning(f"No care data for '{plant.species}', skipping")
                continue

            # Get last watering event (manual or rain-based)
            last_water_result = await session.execute(
                select(WateringLog.timestamp)
                .where(
                    WateringLog.plant_id == plant.id,
                    WateringLog.type.in_([WateringType.manual, WateringType.rain]),
                )
                .order_by(WateringLog.timestamp.desc())
                .limit(1)
            )
            last_watered = last_water_result.scalar_one_or_none()

            if last_watered:
                days_since = (now.replace(tzinfo=None) - last_watered).days
            else:
                days_since = care.max_watering_days  # never watered → needs water

            # Skip if recently watered
            if days_since < care.min_watering_days:
                continue

            # Calculate effective rain for this plant's zone
            zone = plant.zone
            rain_coverage = zone.rain_coverage if zone else 1.0
            threshold = (
                zone.watering_threshold_mm
                if zone and zone.watering_threshold_mm is not None
                else settings.default_threshold_mm
            )

            # Apply sun exposure evaporation factor
            evap_factor = 1.0
            if zone:
                if zone.sun_exposure == SunExposure.full_sun:
                    evap_factor = 1.3
                elif zone.sun_exposure == SunExposure.shade:
                    evap_factor = 0.7

            effective_past_rain = past_rain * rain_coverage
            effective_forecast = forecast_rain * rain_coverage
            total_effective = effective_past_rain + effective_forecast

            # Adjust threshold by evaporation (more sun = need more rain to skip)
            adjusted_threshold = threshold * evap_factor

            if total_effective >= adjusted_threshold:
                logger.info(
                    f"Skipping {plant.name}: effective rain {total_effective:.1f}mm "
                    f">= threshold {adjusted_threshold:.1f}mm"
                )
                continue

            # Check debounce: max 1 reminder per plant per day
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
            reminder_today = await session.execute(
                select(func.count(WateringLog.id)).where(
                    WateringLog.plant_id == plant.id,
                    WateringLog.type == WateringType.reminder,
                    WateringLog.timestamp >= today_start,
                )
            )
            if reminder_today.scalar() > 0:
                continue

            # This plant needs watering
            zone_name = zone.name if zone else "Unassigned"
            if zone_name not in plants_needing_water:
                plants_needing_water[zone_name] = []
            plants_needing_water[zone_name].append({
                "id": plant.id,
                "name": plant.name,
                "days_since": days_since,
            })

        if not plants_needing_water:
            logger.info("No plants need watering today")
            await _set_suppressed(session, False)
            await session.commit()
            return

        # Check if significant rain is coming (suppress if so)
        if forecast_rain >= settings.default_threshold_mm:
            logger.info(
                f"Rain forecasted ({forecast_rain:.1f}mm), suppressing notification"
            )
            await _set_suppressed(session, True)
            await session.commit()
            return

        await _set_suppressed(session, False)

        # Send notification
        await send_watering_notification(plants_needing_water)

        # Log reminders
        for zone_plants in plants_needing_water.values():
            for p in zone_plants:
                log = WateringLog(
                    plant_id=p["id"],
                    type=WateringType.reminder,
                    timestamp=datetime.utcnow(),
                )
                session.add(log)

        await session.commit()
        logger.info(
            f"Sent watering notification for "
            f"{sum(len(v) for v in plants_needing_water.values())} plants"
        )


async def catchup_evaluation():
    """
    Run at 08:00 local time: re-evaluate if yesterday's 16:00 was suppressed
    because rain was forecasted but didn't materialize.
    """
    async with async_session() as session:
        suppressed = await _get_suppressed(session)

    if not suppressed:
        return

    logger.info("Running catchup evaluation (yesterday was suppressed)")
    await evaluate_watering()


async def refresh_care_cache():
    """Run daily at midnight: refresh OpenPlantBook cache entries older than 30 days."""
    async with async_session() as session:
        cutoff = datetime.utcnow() - timedelta(days=30)
        result = await session.execute(
            select(PlantCareCache).where(
                PlantCareCache.source == CareSource.openplantbook,
                PlantCareCache.fetched_at < cutoff,
            )
        )
        stale = result.scalars().all()

        for entry in stale:
            await session.delete(entry)

        await session.commit()
        logger.info(f"Cleared {len(stale)} stale care cache entries for refresh")
