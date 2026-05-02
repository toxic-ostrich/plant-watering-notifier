from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models import SunExposure, CareSource, WateringType


# --- Zone ---
class ZoneBase(BaseModel):
    name: str
    sun_exposure: SunExposure = SunExposure.full_sun
    soil_type: str = ""
    rain_coverage: float = 1.0
    watering_threshold_mm: Optional[float] = None
    notes: str = ""


class ZoneCreate(ZoneBase):
    pass


class ZoneUpdate(BaseModel):
    name: Optional[str] = None
    sun_exposure: Optional[SunExposure] = None
    soil_type: Optional[str] = None
    rain_coverage: Optional[float] = None
    watering_threshold_mm: Optional[float] = None
    notes: Optional[str] = None


class ZoneOut(ZoneBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Plant ---
class PlantBase(BaseModel):
    name: str
    species: str
    zone_id: Optional[int] = None
    date_planted: Optional[datetime] = None


class PlantCreate(PlantBase):
    pass


class PlantUpdate(BaseModel):
    name: Optional[str] = None
    species: Optional[str] = None
    zone_id: Optional[int] = None
    date_planted: Optional[datetime] = None


class PlantOut(PlantBase):
    id: int
    created_at: datetime
    zone: Optional[ZoneOut] = None

    class Config:
        from_attributes = True


# --- Plant Care ---
class PlantCareBase(BaseModel):
    species: str
    min_watering_days: int
    max_watering_days: int
    sunlight: str = ""


class PlantCareManualCreate(PlantCareBase):
    pass


class PlantCareOut(PlantCareBase):
    id: int
    source: CareSource
    fetched_at: datetime

    class Config:
        from_attributes = True


# --- Watering Log ---
class WateringLogCreate(BaseModel):
    plant_id: int
    type: WateringType = WateringType.manual
    amount_mm: Optional[float] = None


class WateringLogOut(BaseModel):
    id: int
    plant_id: int
    type: WateringType
    amount_mm: Optional[float]
    timestamp: datetime

    class Config:
        from_attributes = True


# --- Weather ---
class WeatherCurrent(BaseModel):
    timestamp: datetime
    rainfall_mm: float
    temperature_c: Optional[float]
    source: str


class WeatherHistoryOut(BaseModel):
    entries: list[WeatherCurrent]
    total_rainfall_48h: float
    forecast_next_24h_mm: float


# --- Settings ---
class SettingUpdate(BaseModel):
    key: str
    value: str


class SettingOut(BaseModel):
    key: str
    value: str

    class Config:
        from_attributes = True
