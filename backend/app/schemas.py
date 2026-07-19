"""Pydantic request/response schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# --- Auth ---
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Profile ---
class ProfileIn(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    city: str | None = None
    current_education: str | None = None
    college: str | None = None
    degree: str | None = None
    branch: str | None = None
    graduation_year: int | None = None
    skills: list[str] = Field(default_factory=list)
    preferred_domains: list[str] = Field(default_factory=list)
    internship_type: Literal["remote", "in-office", "any"] | None = None
    preferred_locations: list[str] = Field(default_factory=list)
    expected_stipend_min: int | None = None
    availability: Literal["full-time", "part-time"] | None = None
    start_date: str | None = None
    duration_months: int | None = None
    portfolio_url: str | None = None
    github_url: str | None = None
    linkedin_url: str | None = None
    cover_letter_base: str | None = None
    extra_answers: dict[str, str] = Field(default_factory=dict)

    @field_validator("skills", "preferred_domains", "preferred_locations", mode="before")
    @classmethod
    def _none_to_list(cls, v):
        return v or []

    @field_validator("extra_answers", mode="before")
    @classmethod
    def _none_to_dict(cls, v):
        return v or {}


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None  # None => not saved yet


# --- Resume ---
class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    parsed_text: str | None = None
    parsed_at: datetime | None = None


# --- Site credentials ---
Site = Literal["internshala", "naukri", "unstop"]


class CredentialIn(BaseModel):
    site: Site
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class CredentialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    site: str
    username: str
    is_valid: bool
    last_login_at: datetime | None = None
    # Password is never returned; a fixed mask signals one is stored.
    password_masked: str = "••••••••"


# --- Settings ---
class SettingsIn(BaseModel):
    max_applications_per_run: int = Field(ge=1, le=100)
    max_results_per_site: int = Field(ge=1, le=200)
    headless: bool
    dry_run: bool


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    max_applications_per_run: int
    max_results_per_site: int
    headless: bool
    dry_run: bool


# --- Runs & events ---
class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    stats: dict | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime


class RunEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ts: datetime
    level: str
    site: str | None = None
    message: str


class RunDetail(RunOut):
    events: list[RunEventOut] = Field(default_factory=list)


# --- Internships ---
class InternshipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: int | None = None
    site: str
    external_id: str
    title: str | None = None
    company: str | None = None
    url: str | None = None
    location: str | None = None
    stipend: str | None = None
    duration: str | None = None
    apply_by: str | None = None
    status: str
    skip_reason: str | None = None
    created_at: datetime
