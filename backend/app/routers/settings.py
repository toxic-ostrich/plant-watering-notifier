from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import Setting
from app.schemas import SettingUpdate, SettingOut

router = APIRouter(prefix="/api/settings", tags=["settings"])

ALLOWED_KEYS = {
    "garden_lat", "garden_lon", "ntfy_topic", "ntfy_server",
    "default_threshold_mm", "notification_hour", "catchup_hour",
}


@router.get("", response_model=list[SettingOut])
async def list_settings(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Setting))
    return result.scalars().all()


@router.put("", response_model=SettingOut)
async def update_setting(setting: SettingUpdate, db: AsyncSession = Depends(get_db)):
    if setting.key not in ALLOWED_KEYS:
        from fastapi import HTTPException
        raise HTTPException(400, f"Unknown setting key: {setting.key}")

    result = await db.execute(select(Setting).where(Setting.key == setting.key))
    existing = result.scalar_one_or_none()
    if existing:
        existing.value = setting.value
    else:
        db.add(Setting(key=setting.key, value=setting.value))
    await db.flush()

    result = await db.execute(select(Setting).where(Setting.key == setting.key))
    return result.scalar_one()
