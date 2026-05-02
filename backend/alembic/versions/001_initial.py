"""Initial schema

Revision ID: 001_initial
Revises: None
Create Date: 2026-05-02

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Settings table
    op.create_table(
        "settings",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("value", sa.Text, nullable=False),
    )

    # Zones table
    op.create_table(
        "zones",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column(
            "sun_exposure",
            sa.Enum("full_sun", "partial", "shade", name="sunexposure"),
            server_default="full_sun",
        ),
        sa.Column("soil_type", sa.String(100), server_default=""),
        sa.Column("rain_coverage", sa.Float, server_default="1.0"),
        sa.Column("watering_threshold_mm", sa.Float, nullable=True),
        sa.Column("notes", sa.Text, server_default=""),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    # Plants table
    op.create_table(
        "plants",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("species", sa.String(200), nullable=False),
        sa.Column("zone_id", sa.Integer, sa.ForeignKey("zones.id"), nullable=True),
        sa.Column("date_planted", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    # Plant care cache
    op.create_table(
        "plant_care_cache",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("species", sa.String(200), unique=True, nullable=False),
        sa.Column("min_watering_days", sa.Integer, nullable=False),
        sa.Column("max_watering_days", sa.Integer, nullable=False),
        sa.Column("sunlight", sa.String(100), server_default=""),
        sa.Column(
            "source",
            sa.Enum("openplantbook", "manual", name="caresource"),
            server_default="openplantbook",
        ),
        sa.Column("fetched_at", sa.DateTime, server_default=sa.func.now()),
    )

    # Watering log
    op.create_table(
        "watering_log",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("plant_id", sa.Integer, sa.ForeignKey("plants.id"), nullable=False),
        sa.Column(
            "type",
            sa.Enum("rain", "manual", "reminder", "skipped", name="wateringtype"),
            nullable=False,
        ),
        sa.Column("amount_mm", sa.Float, nullable=True),
        sa.Column("timestamp", sa.DateTime, server_default=sa.func.now()),
    )

    # Weather history
    op.create_table(
        "weather_history",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("timestamp", sa.DateTime, server_default=sa.func.now(), index=True),
        sa.Column("rainfall_mm", sa.Float, server_default="0.0"),
        sa.Column("temperature_c", sa.Float, nullable=True),
        sa.Column("forecast_json", sa.JSON, nullable=True),
        sa.Column(
            "source",
            sa.Enum("buienalarm", "open_meteo", name="weathersource"),
            nullable=False,
        ),
        sa.Column("forecast_window_start", sa.DateTime, nullable=True),
        sa.Column("forecast_window_end", sa.DateTime, nullable=True),
    )


def downgrade() -> None:
    op.drop_table("weather_history")
    op.drop_table("watering_log")
    op.drop_table("plant_care_cache")
    op.drop_table("plants")
    op.drop_table("zones")
    op.drop_table("settings")
    op.execute("DROP TYPE IF EXISTS sunexposure")
    op.execute("DROP TYPE IF EXISTS caresource")
    op.execute("DROP TYPE IF EXISTS wateringtype")
    op.execute("DROP TYPE IF EXISTS weathersource")
