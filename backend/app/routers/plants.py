from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models import Plant, WateringLog, WateringType, PlantCareCache
from app.schemas import (
    PlantCreate, PlantUpdate, PlantOut, PlantCareOut,
    PlantCareManualCreate, WateringLogCreate, WateringLogOut,
)
from app.services.openplantbook import fetch_care_data, create_manual_care, search_species
from app.services.ntfy import _sign_callback

router = APIRouter(prefix="/api/plants", tags=["plants"])


@router.get("", response_model=list[PlantOut])
async def list_plants(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Plant).options(selectinload(Plant.zone)).order_by(Plant.name)
    )
    return result.scalars().all()


@router.post("", response_model=PlantOut, status_code=201)
async def create_plant(plant: PlantCreate, db: AsyncSession = Depends(get_db)):
    db_plant = Plant(**plant.model_dump())
    db.add(db_plant)
    await db.flush()
    # Eagerly load zone
    result = await db.execute(
        select(Plant).options(selectinload(Plant.zone)).where(Plant.id == db_plant.id)
    )
    return result.scalar_one()


@router.get("/search-species")
async def search_plant_species(q: str = Query(..., min_length=2)):
    """Search OpenPlantBook for species autocomplete."""
    results = await search_species(q)
    return results


@router.get("/{plant_id}", response_model=PlantOut)
async def get_plant(plant_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Plant).options(selectinload(Plant.zone)).where(Plant.id == plant_id)
    )
    plant = result.scalar_one_or_none()
    if not plant:
        raise HTTPException(404, "Plant not found")
    return plant


@router.put("/{plant_id}", response_model=PlantOut)
async def update_plant(plant_id: int, updates: PlantUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Plant).options(selectinload(Plant.zone)).where(Plant.id == plant_id)
    )
    plant = result.scalar_one_or_none()
    if not plant:
        raise HTTPException(404, "Plant not found")
    for key, val in updates.model_dump(exclude_unset=True).items():
        setattr(plant, key, val)
    await db.flush()
    await db.refresh(plant)
    return plant


@router.delete("/{plant_id}", status_code=204)
async def delete_plant(plant_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Plant).where(Plant.id == plant_id))
    plant = result.scalar_one_or_none()
    if not plant:
        raise HTTPException(404, "Plant not found")
    await db.delete(plant)


@router.get("/{plant_id}/care", response_model=PlantCareOut | None)
async def get_plant_care(plant_id: int, db: AsyncSession = Depends(get_db)):
    """Get care data for a plant's species (auto-fetches from OpenPlantBook)."""
    result = await db.execute(select(Plant).where(Plant.id == plant_id))
    plant = result.scalar_one_or_none()
    if not plant:
        raise HTTPException(404, "Plant not found")
    care = await fetch_care_data(plant.species, db)
    await db.commit()
    return care


@router.post("/{plant_id}/care/manual", response_model=PlantCareOut)
async def set_manual_care(
    plant_id: int, care: PlantCareManualCreate, db: AsyncSession = Depends(get_db)
):
    """Manually set care data when species is not found in OpenPlantBook."""
    result = await db.execute(select(Plant).where(Plant.id == plant_id))
    plant = result.scalar_one_or_none()
    if not plant:
        raise HTTPException(404, "Plant not found")

    # Upsert: delete existing cache for this species
    existing = await db.execute(
        select(PlantCareCache).where(PlantCareCache.species == plant.species)
    )
    old = existing.scalar_one_or_none()
    if old:
        await db.delete(old)
        await db.flush()

    new_care = await create_manual_care(
        species=plant.species,
        min_days=care.min_watering_days,
        max_days=care.max_watering_days,
        sunlight=care.sunlight,
        session=db,
    )
    await db.commit()
    return new_care


@router.post("/{plant_id}/water", response_model=WateringLogOut)
async def log_watering(
    plant_id: int,
    sig: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Log a manual watering event. Accepts HMAC sig for ntfy callbacks."""
    # Verify HMAC if sig is provided (ntfy callback)
    if sig:
        expected = _sign_callback(f"/plants/{plant_id}/water")
        if sig != expected:
            raise HTTPException(403, "Invalid signature")

    result = await db.execute(select(Plant).where(Plant.id == plant_id))
    if not result.scalar_one_or_none():
        raise HTTPException(404, "Plant not found")

    log = WateringLog(
        plant_id=plant_id,
        type=WateringType.manual,
        timestamp=datetime.utcnow(),
    )
    db.add(log)
    await db.flush()
    await db.refresh(log)
    return log
