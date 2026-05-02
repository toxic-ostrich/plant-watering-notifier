import logging
from contextlib import asynccontextmanager
from zoneinfo import ZoneInfo
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from app.database import engine, Base
from app.config import get_settings
from app.routers import plants, zones, watering, weather, settings
from app.services.scheduler import (
    hourly_weather_poll,
    evaluate_watering,
    catchup_evaluation,
    refresh_care_cache,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables (alembic is preferred for prod, but this works for initial setup)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    cfg = get_settings()
    tz = ZoneInfo(cfg.timezone)

    # Hourly weather poll
    scheduler.add_job(
        hourly_weather_poll,
        trigger=IntervalTrigger(hours=1),
        id="weather_poll",
        name="Hourly weather poll",
        replace_existing=True,
    )

    # Main watering evaluation at 16:00 LOCAL time
    scheduler.add_job(
        evaluate_watering,
        trigger=CronTrigger(hour=cfg.notification_hour, minute=0, timezone=tz),
        id="watering_eval",
        name="Daily watering evaluation",
        replace_existing=True,
    )

    # Catchup at 08:00 LOCAL time (if yesterday was suppressed)
    scheduler.add_job(
        catchup_evaluation,
        trigger=CronTrigger(hour=cfg.catchup_hour, minute=0, timezone=tz),
        id="catchup_eval",
        name="Morning catchup evaluation",
        replace_existing=True,
    )

    # Nightly care cache refresh at 00:30 LOCAL time
    scheduler.add_job(
        refresh_care_cache,
        trigger=CronTrigger(hour=0, minute=30, timezone=tz),
        id="cache_refresh",
        name="Nightly care cache refresh",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Scheduler started with jobs: weather_poll, watering_eval, catchup_eval, cache_refresh")

    yield

    scheduler.shutdown()
    await engine.dispose()


app = FastAPI(
    title="Plant Watering Notifier",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Caddy handles auth; this is internal
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(zones.router)
app.include_router(plants.router)
app.include_router(watering.router)
app.include_router(weather.router)
app.include_router(settings.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
