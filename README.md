# Plant Watering Notifier

Smart garden watering reminder system. Polls weather APIs hourly, evaluates per-plant watering needs daily at 16:00, and sends push notifications via ntfy with action buttons to confirm watering.

## Architecture

```
Caddy (TLS) → Authelia (auth) → nginx → FastAPI backend + React SPA
                                         ├── APScheduler (hourly weather, daily evaluation)
                                         ├── PostgreSQL (plants, zones, weather, logs)
                                         └── ntfy.sh (push notifications)
```

**Weather sources:** Buienalarm (short-term NL precipitation) + Open-Meteo (48h forecast)
**Plant care:** OpenPlantBook API with manual fallback

## Prerequisites

- VPS with Docker & Docker Compose installed
- Domain pointing to VPS (e.g., `garden.toxic-ostrich.nl`)
- ntfy app on your phone
- (Optional) OpenPlantBook account for auto care data

## Setup

### 1. DNS

Add an A record in your domain registrar (for toxic-ostrich.nl):

```
Type: A
Name: garden
Value: <your VPS IP>
TTL: 300
```

Wait for propagation (check with `dig garden.toxic-ostrich.nl`).

### 2. Clone & Configure

```bash
git clone <repo-url> plant-watering-notifier
cd plant-watering-notifier
cp .env.example .env
```

Edit `.env`:
- Set `POSTGRES_PASSWORD` to something secure
- Set `GARDEN_LAT` / `GARDEN_LON` to your garden coordinates
- Set `NTFY_TOPIC` to a unique topic name
- Set `SECRET_KEY` to a random string (used for HMAC signing ntfy callbacks)
- Set `OPENPLANTBOOK_CLIENT_ID` / `OPENPLANTBOOK_CLIENT_SECRET` (register at https://open.plantbook.io)
- Set all `AUTHELIA_*` secrets to unique random strings (min 20 chars for encryption key)

### 3. Set Authelia Password

Generate a bcrypt hash for your login password:

```bash
docker run --rm authelia/authelia:latest authelia crypto hash generate bcrypt --password 'YOUR_SECURE_PASSWORD'
```

Paste the output into `authelia/users_database.yml` replacing the default hash.

### 4. Deploy

```bash
docker compose up -d --build
```

Caddy will auto-provision a Let's Encrypt TLS certificate for `garden.toxic-ostrich.nl`.

### 5. Phone Setup

1. Install **ntfy** app (Android/iOS)
2. Subscribe to your topic (e.g., `plant-watering-notifier`)
3. You'll receive daily notifications at 16:00 when plants need watering

## Usage

### Web UI

- **Dashboard** — weather overview, quick water/skip actions
- **Plants** — add/edit plants, assign to zones, search species, set manual care
- **History** — watering log with rainfall overlay chart
- **Settings** — coordinates, ntfy config, thresholds

### Ntfy Actions

Notifications include action buttons:
- **✅ All watered** — marks all reminded plants as watered
- **⏭️ Skip today** — logs a skip for today
- **💧 [Plant]** — mark individual plant as watered

### Decision Logic

At 16:00 daily:
1. Sum rainfall from past 48h (buienalarm) + forecast next 24h (open-meteo)
2. Per plant: apply zone's `rain_coverage` factor and `sun_exposure` evaporation multiplier
3. If `effective_rain >= zone_threshold` → skip
4. If `days_since_last_water < min_watering_days` → skip
5. Otherwise → include in notification
6. If overall forecast shows heavy rain → suppress notification, re-evaluate at 08:00 next day

### Zones

- `rain_coverage`: 0.0 (greenhouse, fully sheltered) to 1.0 (open garden)
- `watering_threshold_mm`: per-zone override, or NULL for global default
- `sun_exposure`: affects evaporation factor (full_sun ×1.3, shade ×0.7)

## Development

```bash
# Backend only
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend only
cd frontend
npm install
npm run dev
```

## License

MIT
