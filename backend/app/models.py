"""SQLAlchemy models — data model per ARCHITECTURE.md §4.

All tables carry id / created_at / updated_at and a user_id so a future multi-user
extension is non-breaking, even though v1 is single-user.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)


class Profile(TimestampMixin, Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    full_name: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(32))
    city: Mapped[str | None] = mapped_column(String(128))
    current_education: Mapped[str | None] = mapped_column(String(128))
    college: Mapped[str | None] = mapped_column(String(255))
    degree: Mapped[str | None] = mapped_column(String(128))
    branch: Mapped[str | None] = mapped_column(String(128))
    graduation_year: Mapped[int | None] = mapped_column(Integer)

    skills: Mapped[list | None] = mapped_column(JSON, default=list)
    preferred_domains: Mapped[list | None] = mapped_column(JSON, default=list)
    internship_type: Mapped[str | None] = mapped_column(String(32))  # remote|in-office|any
    preferred_locations: Mapped[list | None] = mapped_column(JSON, default=list)
    expected_stipend_min: Mapped[int | None] = mapped_column(Integer)  # ₹/month
    availability: Mapped[str | None] = mapped_column(String(32))  # full-time|part-time
    start_date: Mapped[str | None] = mapped_column(String(64))
    duration_months: Mapped[int | None] = mapped_column(Integer)

    portfolio_url: Mapped[str | None] = mapped_column(String(512))
    github_url: Mapped[str | None] = mapped_column(String(512))
    linkedin_url: Mapped[str | None] = mapped_column(String(512))

    cover_letter_base: Mapped[str | None] = mapped_column(Text)
    extra_answers: Mapped[dict | None] = mapped_column(JSON, default=dict)  # question->answer


class Resume(TimestampMixin, Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    parsed_text: Mapped[str | None] = mapped_column(Text)
    parsed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SiteCredential(TimestampMixin, Base):
    __tablename__ = "site_credentials"
    __table_args__ = (UniqueConstraint("user_id", "site", name="uq_cred_user_site"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    site: Mapped[str] = mapped_column(String(32), nullable=False)  # internshala|naukri|unstop
    username: Mapped[str] = mapped_column(String(320), nullable=False)
    password_encrypted: Mapped[str] = mapped_column(Text, nullable=False)  # Fernet token
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Run(TimestampMixin, Base):
    __tablename__ = "runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # queued|logging_in|searching|reviewing|applying|waiting_user|completed|failed|cancelled
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    stats: Mapped[dict | None] = mapped_column(JSON, default=dict)  # found/applied/failed/skipped
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    events: Mapped[list["RunEvent"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class RunEvent(TimestampMixin, Base):
    __tablename__ = "run_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    level: Mapped[str] = mapped_column(String(32), nullable=False)  # info|warn|error|action_required
    site: Mapped[str | None] = mapped_column(String(32))
    message: Mapped[str] = mapped_column(Text, nullable=False)

    run: Mapped[Run] = relationship(back_populates="events")


class Internship(TimestampMixin, Base):
    __tablename__ = "internships"
    __table_args__ = (
        UniqueConstraint("site", "external_id", name="uq_internship_site_extid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_id: Mapped[int | None] = mapped_column(
        ForeignKey("runs.id", ondelete="SET NULL"), index=True
    )
    site: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str | None] = mapped_column(String(512))
    company: Mapped[str | None] = mapped_column(String(512))
    url: Mapped[str | None] = mapped_column(String(1024))
    location: Mapped[str | None] = mapped_column(String(255))
    stipend: Mapped[str | None] = mapped_column(String(128))
    duration: Mapped[str | None] = mapped_column(String(128))
    apply_by: Mapped[str | None] = mapped_column(String(128))
    # found|applying|applied|failed|skipped_external|skipped_limit
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="found")
    skip_reason: Mapped[str | None] = mapped_column(String(255))


class Application(TimestampMixin, Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    internship_id: Mapped[int] = mapped_column(
        ForeignKey("internships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_id: Mapped[int | None] = mapped_column(
        ForeignKey("runs.id", ondelete="SET NULL"), index=True
    )
    screenshot_path: Mapped[str | None] = mapped_column(String(512))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    qa_log: Mapped[list | None] = mapped_column(JSON, default=list)  # [{question,answer,source}]


class Notification(TimestampMixin, Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(32), nullable=False)  # applied|run_done|action_required|error
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    internship_id: Mapped[int | None] = mapped_column(
        ForeignKey("internships.id", ondelete="SET NULL")
    )
    read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Settings(TimestampMixin, Base):
    """Per-user run settings (apply cap, results cap, headless, dry_run)."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    max_applications_per_run: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    max_results_per_site: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    headless: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dry_run: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
