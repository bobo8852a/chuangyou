from __future__ import annotations

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class AuditRecord(TimestampMixin, Base):
    __tablename__ = "audit_records"

    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    platform: Mapped[str] = mapped_column(String(32), index=True)
    content_type: Mapped[str] = mapped_column(String(16))
    industry: Mapped[str | None] = mapped_column(String(32), nullable=True)
    keywords: Mapped[list | None] = mapped_column(JSON, nullable=True)
    total_score: Mapped[float] = mapped_column(Float, default=0.0)
    dso_score: Mapped[float] = mapped_column(Float, default=0.0)
    seo_score: Mapped[float] = mapped_column(Float, default=0.0)
    geo_score: Mapped[float] = mapped_column(Float, default=0.0)
    grade: Mapped[str] = mapped_column(String(4), default="D")
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    result_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    parent_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    rewrite_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
