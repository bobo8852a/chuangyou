from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.executor import AuditContext, AuditResult, RuleExecutor, get_executor
from app.models.audit import AuditRecord


class AuditService:
    def __init__(self, db: AsyncSession, executor: RuleExecutor | None = None):
        self.db = db
        self.executor = executor or get_executor()

    async def audit(
        self,
        title: str,
        body: str,
        platform: str,
        content_type: str,
        industry: str | None = None,
        keywords: list[str] | None = None,
        geo_keywords: list[str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> tuple[AuditResult, AuditRecord]:
        context = AuditContext(
            platform=platform,
            content_type=content_type,
            industry=industry,
            keywords=keywords or [],
            geo_keywords=geo_keywords or [],
            extra=extra or {},
        )

        result = await self.executor.execute_async(title, body, context)

        record = AuditRecord(
            id=str(uuid.uuid4()),
            title=title,
            body=body,
            platform=platform,
            content_type=content_type,
            industry=industry,
            keywords=keywords or [],
            total_score=result.total_score,
            dso_score=result.dso_score,
            seo_score=result.seo_score,
            geo_score=result.geo_score,
            grade=result.grade,
            passed=result.passed,
            result_data=result.to_dict(),
        )

        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)

        return result, record

    async def get_by_id(self, record_id: str) -> AuditRecord | None:
        result = await self.db.execute(select(AuditRecord).where(AuditRecord.id == record_id))
        return result.scalar_one_or_none()

    async def list_records(
        self,
        platform: str | None = None,
        content_type: str | None = None,
        industry: str | None = None,
        grade: str | None = None,
        passed: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditRecord], int]:
        query = select(AuditRecord)
        count_base = select(func.count(AuditRecord.id))

        if platform:
            query = query.where(AuditRecord.platform == platform)
            count_base = count_base.where(AuditRecord.platform == platform)
        if content_type:
            query = query.where(AuditRecord.content_type == content_type)
            count_base = count_base.where(AuditRecord.content_type == content_type)
        if industry:
            query = query.where(AuditRecord.industry == industry)
            count_base = count_base.where(AuditRecord.industry == industry)
        if grade:
            query = query.where(AuditRecord.grade == grade)
            count_base = count_base.where(AuditRecord.grade == grade)
        if passed is not None:
            query = query.where(AuditRecord.passed.is_(passed))
            count_base = count_base.where(AuditRecord.passed.is_(passed))

        total_result = await self.db.execute(count_base)
        total = total_result.scalar() or 0

        query = query.order_by(AuditRecord.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        records = list(result.scalars().all())

        return records, total

    async def delete_record(self, record_id: str) -> bool:
        record = await self.get_by_id(record_id)
        if not record:
            return False
        await self.db.delete(record)
        await self.db.commit()
        return True

    async def get_stats(self) -> dict[str, Any]:
        total_result = await self.db.execute(select(func.count(AuditRecord.id)))
        total = total_result.scalar() or 0

        avg_result = await self.db.execute(select(func.avg(AuditRecord.total_score)))
        avg_score = avg_result.scalar() or 0.0

        pass_result = await self.db.execute(
            select(func.count(AuditRecord.id)).where(AuditRecord.passed.is_(True))
        )
        passed_count = pass_result.scalar() or 0

        grade_result = await self.db.execute(
            select(AuditRecord.grade, func.count(AuditRecord.id)).group_by(AuditRecord.grade)
        )
        grade_distribution = {row[0]: row[1] for row in grade_result.all()}

        platform_result = await self.db.execute(
            select(AuditRecord.platform, func.count(AuditRecord.id)).group_by(AuditRecord.platform)
        )
        platform_distribution = {row[0]: row[1] for row in platform_result.all()}

        rewrite_result = await self.db.execute(
            select(func.count(AuditRecord.id)).where(AuditRecord.rewrite_id.isnot(None))
        )
        total_rewrites = rewrite_result.scalar() or 0

        return {
            "total_audits": total,
            "total_rewrites": total_rewrites,
            "avg_score": round(avg_score, 2),
            "pass_rate": round(passed_count / total * 100, 2) if total > 0 else 0.0,
            "grade_distribution": grade_distribution,
            "platform_distribution": platform_distribution,
        }
