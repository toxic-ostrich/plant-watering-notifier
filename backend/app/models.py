import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Enum, ForeignKey, Text, JSON
)
from sqlalchemy.orm import relationship
from app.database import Base


class SunExposure(str, enum.Enum):
    full_sun = "full_sun"
    partial = "partial"
    shade = "shade"


class CareSource(str, enum.Enum):
    openplantbook = "openplantbook"
    manual = "manual"


class WateringType(str, enum.Enum):
    rain = "rain"
    manual = "manual"
    reminder = "reminder"
    skipped = "skipped"


class WeatherSource(str, enum.Enum):
    buienalarm = "buienalarm"
    open_meteo = "open_meteo"


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    sun_exposure = Column(Enum(SunExposure), default=SunExposure.full_sun)
    soil_type = Column(String(100), default="")
    rain_coverage = Column(Float, default=1.0)  # 0.0 = fully sheltered, 1.0 = fully exposed
    watering_threshold_mm = Column(Float, nullable=True)  # NULL = use global default
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    plants = relationship("Plant", back_populates="zone", cascade="all, delete-orphan")


class Plant(Base):
    __tablename__ = "plants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    species = Column(String(200), nullable=False)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=True)
    date_planted = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    zone = relationship("Zone", back_populates="plants")
    watering_logs = relationship("WateringLog", back_populates="plant", cascade="all, delete-orphan")


class PlantCareCache(Base):
    __tablename__ = "plant_care_cache"

    id = Column(Integer, primary_key=True, index=True)
    species = Column(String(200), unique=True, nullable=False)
    min_watering_days = Column(Integer, nullable=False)
    max_watering_days = Column(Integer, nullable=False)
    sunlight = Column(String(100), default="")
    source = Column(Enum(CareSource), default=CareSource.openplantbook)
    fetched_at = Column(DateTime, default=datetime.utcnow)


class WateringLog(Base):
    __tablename__ = "watering_log"

    id = Column(Integer, primary_key=True, index=True)
    plant_id = Column(Integer, ForeignKey("plants.id"), nullable=False)
    type = Column(Enum(WateringType), nullable=False)
    amount_mm = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    plant = relationship("Plant", back_populates="watering_logs")


class WeatherHistory(Base):
    __tablename__ = "weather_history"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    rainfall_mm = Column(Float, default=0.0)
    temperature_c = Column(Float, nullable=True)
    forecast_json = Column(JSON, nullable=True)
    source = Column(Enum(WeatherSource), nullable=False)
    forecast_window_start = Column(DateTime, nullable=True)
    forecast_window_end = Column(DateTime, nullable=True)


class Setting(Base):
    __tablename__ = "settings"

    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=False)
