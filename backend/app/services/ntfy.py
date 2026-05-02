import httpx
import hmac
import hashlib
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)


def _sign_callback(path: str) -> str:
    """Generate HMAC signature for ntfy callback URLs to bypass Authelia."""
    settings = get_settings()
    sig = hmac.new(
        settings.secret_key.encode(), path.encode(), hashlib.sha256
    ).hexdigest()[:16]
    return sig


async def send_watering_notification(plants_by_zone: dict[str, list[dict]]) -> bool:
    """
    Send a batched watering notification grouped by zone.
    plants_by_zone: { "Zone Name": [{"id": 1, "name": "Tomato", "days_since": 3}, ...] }
    """
    settings = get_settings()
    base_url = f"https://{settings.domain}/api"

    # Build message body
    lines = ["🌱 Today's watering tasks:\n"]
    for zone_name, plants in plants_by_zone.items():
        lines.append(f"📍 {zone_name}")
        for p in plants:
            lines.append(f"  • {p['name']} (last watered {p['days_since']}d ago)")
        lines.append("")

    body = "\n".join(lines)

    # Build action buttons
    confirm_all_path = "/watering/confirm-all"
    confirm_all_sig = _sign_callback(confirm_all_path)
    skip_path = "/watering/skip"
    skip_sig = _sign_callback(skip_path)

    actions = [
        {
            "action": "http",
            "label": "✅ All watered",
            "url": f"{base_url}{confirm_all_path}?sig={confirm_all_sig}",
            "method": "POST",
            "clear": True,
        },
        {
            "action": "http",
            "label": "⏭️ Skip today",
            "url": f"{base_url}{skip_path}?sig={skip_sig}",
            "method": "POST",
            "clear": True,
        },
    ]

    # Per-plant confirm buttons (max 3 to avoid clutter)
    all_plants = [p for plants in plants_by_zone.values() for p in plants]
    for p in all_plants[:1]:  # ntfy max 3 actions total
        plant_path = f"/plants/{p['id']}/water"
        plant_sig = _sign_callback(plant_path)
        actions.append({
            "action": "http",
            "label": f"💧 {p['name']}",
            "url": f"{base_url}{plant_path}?sig={plant_sig}",
            "method": "POST",
        })

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{settings.ntfy_server}/{settings.ntfy_topic}",
                json={
                    "topic": settings.ntfy_topic,
                    "title": "🌱 Time to water!",
                    "message": body,
                    "priority": 3,
                    "tags": ["droplet"],
                    "actions": actions,
                },
            )
            resp.raise_for_status()
            logger.info("Watering notification sent successfully")
            return True
    except Exception as e:
        logger.error(f"Failed to send ntfy notification: {e}")
        return False


async def send_simple_notification(title: str, message: str, priority: int = 3) -> bool:
    """Send a simple notification without action buttons."""
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{settings.ntfy_server}/{settings.ntfy_topic}",
                json={
                    "topic": settings.ntfy_topic,
                    "title": title,
                    "message": message,
                    "priority": priority,
                    "tags": ["seedling"],
                },
            )
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Failed to send ntfy notification: {e}")
        return False
