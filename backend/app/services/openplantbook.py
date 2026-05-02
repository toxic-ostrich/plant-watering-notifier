import httpx
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import PlantCareCache, CareSource
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)

_token_cache: dict = {"token": None, "expires_at": None}


async def _get_token() -> str | None:
    """Authenticate with OpenPlantBook and cache the token."""
    settings = get_settings()
    if not settings.openplantbook_client_id:
        return None

    now = datetime.utcnow()
    if _token_cache["token"] and _token_cache["expires_at"] and _token_cache["expires_at"] > now:
        return _token_cache["token"]

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://open.plantbook.io/api/v1/token/",
                json={
                    "grant_type": "client_credentials",
                    "client_id": settings.openplantbook_client_id,
                    "client_secret": settings.openplantbook_client_secret,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            _token_cache["token"] = data["access_token"]
            _token_cache["expires_at"] = now
            return _token_cache["token"]
    except Exception as e:
        logger.error(f"OpenPlantBook auth failed: {e}")
        return None


async def search_species(query: str) -> list[dict]:
    """Search OpenPlantBook for species matching a query string."""
    token = await _get_token()
    if not token:
        return []

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                f"https://open.plantbook.io/api/v1/plant/search?alias={query}",
                headers={"Authorization": f"Bearer {token}"},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("results", [])
    except Exception as e:
        logger.error(f"OpenPlantBook search failed: {e}")
        return []


async def fetch_care_data(species: str, session: AsyncSession) -> PlantCareCache | None:
    """Fetch care data for a species. Returns cached version if available."""
    # Check cache first
    result = await session.execute(
        select(PlantCareCache).where(PlantCareCache.species == species)
    )
    cached = result.scalar_one_or_none()
    if cached:
        return cached

    # Fetch from API
    token = await _get_token()
    if not token:
        logger.warning(f"No OpenPlantBook token, cannot fetch care for '{species}'")
        return None

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # URL-encode the species name (spaces become %20)
            encoded = species.replace(" ", "%20")
            resp = await client.get(
                f"https://open.plantbook.io/api/v1/plant/detail/{encoded}/",
                headers={"Authorization": f"Bearer {token}"},
            )
            resp.raise_for_status()
            data = resp.json()

        care = PlantCareCache(
            species=species,
            min_watering_days=data.get("min_watering", 2),
            max_watering_days=data.get("max_watering", 7),
            sunlight=str(data.get("min_light_lux", "")),
            source=CareSource.openplantbook,
            fetched_at=datetime.utcnow(),
        )
        session.add(care)
        await session.flush()
        logger.info(f"Cached care data for '{species}' from OpenPlantBook")
        return care
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            logger.warning(f"Species '{species}' not found in OpenPlantBook")
        else:
            logger.error(f"OpenPlantBook detail fetch failed: {e}")
        return None
    except Exception as e:
        logger.error(f"OpenPlantBook detail fetch failed: {e}")
        return None


async def create_manual_care(
    species: str, min_days: int, max_days: int, sunlight: str, session: AsyncSession
) -> PlantCareCache:
    """Create manual care entry when species is not found in OpenPlantBook."""
    care = PlantCareCache(
        species=species,
        min_watering_days=min_days,
        max_watering_days=max_days,
        sunlight=sunlight,
        source=CareSource.manual,
        fetched_at=datetime.utcnow(),
    )
    session.add(care)
    await session.flush()
    return care
