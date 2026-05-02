from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models import Plant, WateringLog, WateringType
from app.schemas import WateringLogOut
from app.services.ntfy import _sign_callback

router = APIRouter(prefix="/api/watering", tags=["watering"])


@router.post("/confirm-all")
async def confirm_all_watered(
    sig: str = Query(None), db: AsyncSession = Depends(get_db)
):
    """Mark all plants that had a reminder today as manually watered."""
    if sig:
        expected = _sign_callback("/watering/confirm-all")
        if sig != expected:
            raise HTTPException(403, "Invalid signature")

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0)
    result = await db.execute(
        select(WateringLog.plant_id)
        .where(
            WateringLog.type == WateringType.reminder,
            WateringLog.timestamp >= today_start,
        )
        .distinct()
    )
    plant_ids = [row[0] for row in result.all()]

    now = datetime.utcnow()
    for pid in plant_ids:
        log = WateringLog(plant_id=pid, type=WateringType.manual, timestamp=now)
        db.add(log)

    return {"confirmed": len(plant_ids)}


@router.post("/skip")
async def skip_today(
    sig: str = Query(None), db: AsyncSession = Depends(get_db)
):
    """Log a skip for all plants that had a reminder today."""
    if sig:
        expected = _sign_callback("/watering/skip")
        if sig != expected:
            raise HTTPException(403, "Invalid signature")

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0)
    result = await db.execute(
        select(WateringLog.plant_id)
        .where(
            WateringLog.type == WateringType.reminder,
            WateringLog.timestamp >= today_start,
        )
        .distinct()
    )
    plant_ids = [row[0] for row in result.all()]

    now = datetime.utcnow()
    for pid in plant_ids:
        log = WateringLog(plant_id=pid, type=WateringType.skipped, timestamp=now)
        db.add(log)

    return {"skipped": len(plant_ids)}


@router.get("/log", response_model=list[WateringLogOut])
async def get_watering_log(
    days: int = Query(7, ge=1, le=90),
    plant_id: int = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Get watering log entries for the past N days."""
    cutoff = datetime.utcnow() - timedelta(days=days)
    query = select(WateringLog).where(WateringLog.timestamp >= cutoff)
    if plant_id:
        query = query.where(WateringLog.plant_id == plant_id)
    query = query.order_by(WateringLog.timestamp.desc())
    result = await db.execute(query)
    return result.scalars().all()
