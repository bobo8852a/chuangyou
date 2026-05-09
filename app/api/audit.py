from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import DBSession
from app.schemas import (
    AuditListResponse,
    AuditRecordResponse,
    AuditRequest,
    AuditResponse,
    ExportRequest,
    GradeEnum,
    KeywordSuggestRequest,
    KeywordSuggestResponse,
    RewriteRequest,
    RewriteResponse,
    RuleResult,
    StatsOverviewResponse,
)
from app.services import AuditService, RewriteService

router = APIRouter(tags=["audit"])


@router.post("/audit", response_model=AuditResponse)
async def create_audit(request: AuditRequest, db: DBSession) -> AuditResponse:
    service = AuditService(db)
    result, record = await service.audit(
        title=request.title,
        body=request.body,
        platform=request.platform.value,
        content_type=request.content_type.value,
        industry=request.industry.value if request.industry else None,
        keywords=request.keywords,
        geo_keywords=request.geo_keywords,
        extra=request.extra,
    )

    return AuditResponse(
        id=record.id,
        passed=result.passed,
        total_score=result.total_score,
        dso_score=result.dso_score,
        seo_score=result.seo_score,
        geo_score=result.geo_score,
        grade=GradeEnum(result.grade),
        results=[
            RuleResult(
                rule_id=r.rule_id,
                passed=r.passed,
                score=r.score,
                message=r.message,
                details=r.details,
                suggestions=r.suggestions,
            )
            for r in result.results
        ],
        errors=[
            RuleResult(rule_id=e.rule_id, passed=e.passed, score=e.score, message=e.message)
            for e in result.errors
        ],
        warnings=[
            RuleResult(rule_id=w.rule_id, passed=w.passed, score=w.score, message=w.message)
            for w in result.warnings
        ],
        suggestions=result.suggestions,
        created_at=record.created_at,
    )


@router.get("/audit/{audit_id}", response_model=AuditRecordResponse)
async def get_audit(audit_id: str, db: DBSession) -> AuditRecordResponse:
    service = AuditService(db)
    record = await service.get_by_id(audit_id)
    if not record:
        raise HTTPException(status_code=404, detail="Audit record not found")

    return AuditRecordResponse(
        id=record.id,
        title=record.title,
        body=record.body,
        platform=record.platform,
        content_type=record.content_type,
        industry=record.industry,
        keywords=record.keywords or [],
        total_score=record.total_score,
        grade=GradeEnum(record.grade),
        passed=record.passed,
        created_at=record.created_at or datetime.now(),
    )


@router.get("/audits", response_model=AuditListResponse)
async def list_audits(
    db: DBSession,
    platform: str | None = Query(None),
    content_type: str | None = Query(None),
    industry: str | None = Query(None),
    grade: str | None = Query(None),
    passed: bool | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> AuditListResponse:
    service = AuditService(db)
    records, total = await service.list_records(
        platform=platform,
        content_type=content_type,
        industry=industry,
        grade=grade,
        passed=passed,
        page=page,
        page_size=page_size,
    )

    return AuditListResponse(
        items=[
            AuditRecordResponse(
                id=r.id,
                title=r.title,
                body=r.body,
                platform=r.platform,
                content_type=r.content_type,
                industry=r.industry,
                keywords=r.keywords or [],
                total_score=r.total_score,
                grade=GradeEnum(r.grade),
                passed=r.passed,
                created_at=r.created_at or datetime.now(),
            )
            for r in records
        ],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.delete("/audit/{audit_id}")
async def delete_audit(audit_id: str, db: DBSession) -> dict[str, str]:
    service = AuditService(db)
    deleted = await service.delete_record(audit_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Audit record not found")
    return {"status": "deleted", "id": audit_id}


@router.get("/stats", response_model=StatsOverviewResponse)
async def get_stats(db: DBSession) -> StatsOverviewResponse:
    service = AuditService(db)
    stats = await service.get_stats()
    return StatsOverviewResponse(**stats)


@router.post("/rewrite", response_model=RewriteResponse)
async def rewrite_content(request: RewriteRequest, db: DBSession) -> RewriteResponse:
    service = RewriteService(db)
    result = await service.rewrite(
        title=request.title,
        body=request.body,
        platform=request.platform.value,
        content_type=request.content_type.value,
        industry=request.industry.value if request.industry else None,
        keywords=request.keywords,
        focus_issues=request.focus_issues,
        preserve_style=request.preserve_style,
    )

    return RewriteResponse(
        id=result["id"],
        original_title=result["original_title"],
        rewritten_title=result["rewritten_title"],
        original_body=result["original_body"],
        rewritten_body=result["rewritten_body"],
        changes=result["changes"],
        total_score=result.get("total_score", 0.0),
        dso_score=result.get("dso_score", 0.0),
        seo_score=result.get("seo_score", 0.0),
        geo_score=result.get("geo_score", 0.0),
        grade=result.get("grade", "D"),
        passed=result.get("passed", False),
        created_at=datetime.now(),
    )


@router.post("/keywords/suggest", response_model=KeywordSuggestResponse)
async def suggest_keywords(request: KeywordSuggestRequest, db: DBSession) -> KeywordSuggestResponse:
    service = RewriteService(db)
    result = await service.suggest_keywords(
        topic=request.topic,
        platform=request.platform.value,
        industry=request.industry.value if request.industry else None,
        existing_keywords=request.existing_keywords,
        count=request.count,
    )

    return KeywordSuggestResponse(
        keywords=result.get("keywords", []),
        hot_keywords=result.get("hot_keywords", []),
        long_tail_keywords=result.get("long_tail_keywords", []),
        geo_keywords=result.get("geo_keywords", []),
    )


@router.post("/export")
async def export_audits(request: ExportRequest, db: DBSession) -> dict[str, Any]:
    service = AuditService(db)
    records = []
    for record_id in request.ids:
        record = await service.get_by_id(record_id)
        if record:
            records.append(record)

    return {
        "format": request.format,
        "count": len(records),
        "records": [
            {
                "id": r.id,
                "title": r.title,
                "body": r.body if request.include_details else None,
                "platform": r.platform,
                "score": r.total_score,
                "grade": r.grade,
                "passed": r.passed,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ],
    }
