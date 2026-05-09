from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.executor import AuditContext, get_executor
from app.llm import BaseLLMClient, get_llm_client
from app.models.audit import AuditRecord
from app.models.llm_log import LLMCallLog

TARGET_SCORE = 90.0
MAX_ITERATIONS = 3


def _parse_llm_json(raw: str) -> dict[str, Any]:
    content = raw.strip()
    if content.startswith("```json"):
        content = content[7:]
    if content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]
    return json.loads(content.strip())


def _extract_failed_rules(audit_result: Any) -> list[str]:
    failed = []
    for r in audit_result.results:
        if not r.passed:
            failed.append(f"{r.rule_id}: {r.message}")
    return failed


class RewriteService:
    def __init__(self, db: AsyncSession, llm_client: BaseLLMClient | None = None):
        self.db = db
        self.llm_client = llm_client or get_llm_client()

    async def rewrite(
        self,
        title: str,
        body: str,
        platform: str,
        content_type: str,
        industry: str | None = None,
        keywords: list[str] | None = None,
        focus_issues: list[str] | None = None,
        preserve_style: bool = True,
        parent_id: str | None = None,
    ) -> dict[str, Any]:
        issues = list(focus_issues or [])
        if preserve_style:
            issues.append("保持原文的语言风格和表达习惯")

        current_title = title
        current_body = body
        all_changes: list[str | dict[str, Any]] = []
        best_result: dict[str, Any] | None = None
        best_score = 0.0

        context = AuditContext(
            platform=platform,
            content_type=content_type,
            industry=industry,
            keywords=keywords or [],
            geo_keywords=[],
            extra={},
        )
        executor = get_executor()

        for iteration in range(MAX_ITERATIONS):
            iteration_issues = list(issues)
            if iteration > 0 and best_result:
                failed_rules = _extract_failed_rules(best_result["audit"])
                if failed_rules:
                    iteration_issues.append(f"上一轮未通过的规则（必须修复）：{'; '.join(failed_rules[:5])}")

            response = await self.llm_client.rewrite_with_rules(
                title=current_title,
                body=current_body,
                platform=platform,
                content_type=content_type,
                issues=iteration_issues,
                keywords=keywords,
            )

            await self._log_llm_call(purpose=f"rewrite_iter_{iteration + 1}", response=response)

            try:
                result = _parse_llm_json(response.content)
            except json.JSONDecodeError:
                result = {
                    "title": current_title,
                    "body": response.content,
                    "changes": [{"field": "body", "reason": "LLM返回格式异常"}],
                }

            rewritten_title = result.get("title", current_title)
            rewritten_body = result.get("body", current_body)
            changes = result.get("changes", [])

            audit_result = await executor.execute_async(rewritten_title, rewritten_body, context)

            if audit_result.total_score > best_score:
                best_score = audit_result.total_score
                best_result = {
                    "title": rewritten_title,
                    "body": rewritten_body,
                    "changes": changes if iteration == 0 else [*all_changes, *changes],
                    "audit": audit_result,
                }

            if audit_result.total_score >= TARGET_SCORE:
                break

            if iteration < MAX_ITERATIONS - 1:
                current_title = rewritten_title
                current_body = rewritten_body
                all_changes.extend(changes)

        if not best_result:
            best_result = {
                "title": title,
                "body": body,
                "changes": [],
                "audit": await executor.execute_async(title, body, context),
            }

        final_title = best_result["title"]
        final_body = best_result["body"]
        final_audit = best_result["audit"]

        record_id = str(uuid.uuid4())
        record = AuditRecord(
            id=record_id,
            title=final_title,
            body=final_body,
            platform=platform,
            content_type=content_type,
            industry=industry,
            keywords=keywords or [],
            total_score=final_audit.total_score,
            dso_score=final_audit.dso_score,
            seo_score=final_audit.seo_score,
            geo_score=final_audit.geo_score,
            grade=final_audit.grade,
            passed=final_audit.passed,
            result_data={
                "type": "rewrite",
                "original_title": title,
                "original_body": body,
                "rewritten_title": final_title,
                "rewritten_body": final_body,
                "changes": best_result["changes"],
                "iterations": iteration + 1 if "iteration" in dir() else 1,
            },
            parent_id=parent_id,
        )

        self.db.add(record)

        if parent_id:
            parent = await self.db.get(AuditRecord, parent_id)
            if parent:
                parent.rewrite_id = record_id

        await self.db.commit()

        return {
            "id": record.id,
            "original_title": title,
            "rewritten_title": final_title,
            "original_body": body,
            "rewritten_body": final_body,
            "changes": best_result["changes"],
            "total_score": final_audit.total_score,
            "dso_score": final_audit.dso_score,
            "seo_score": final_audit.seo_score,
            "geo_score": final_audit.geo_score,
            "grade": final_audit.grade,
            "passed": final_audit.passed,
            "created_at": record.created_at.isoformat() if record.created_at else None,
        }

    async def detect_ai_content(self, content: str) -> dict[str, Any]:
        response = await self.llm_client.detect_ai_traces(content)
        await self._log_llm_call(purpose="ai_detect", response=response)

        try:
            result = _parse_llm_json(response.content)
        except json.JSONDecodeError:
            result = {"score": 50, "reasons": ["无法解析检测结果"], "suggestions": []}

        return {
            "score": result.get("score", 50),
            "reasons": result.get("reasons", []),
            "suggestions": result.get("suggestions", []),
        }

    async def suggest_keywords(
        self,
        topic: str,
        platform: str,
        industry: str | None = None,
        existing_keywords: list[str] | None = None,
        count: int = 10,
    ) -> dict[str, Any]:
        response = await self.llm_client.suggest_keywords_for_topic(
            topic=topic,
            platform=platform,
            industry=industry,
            count=count,
        )

        await self._log_llm_call(purpose="keyword_suggest", response=response)

        try:
            result = _parse_llm_json(response.content)
        except json.JSONDecodeError:
            result = {"keywords": [], "hot_keywords": [], "long_tail_keywords": [], "geo_keywords": []}

        if existing_keywords:
            existing_set = {k.lower() for k in existing_keywords}
            for key in ("keywords", "hot_keywords", "long_tail_keywords"):
                if key in result:
                    result[key] = [k for k in result[key] if k.lower() not in existing_set]

        return result

    async def _log_llm_call(self, purpose: str, response: Any) -> None:
        log = LLMCallLog(
            id=str(uuid.uuid4()),
            model=getattr(response, "model", "unknown"),
            prompt_tokens=getattr(response, "prompt_tokens", 0),
            completion_tokens=getattr(response, "completion_tokens", 0),
            total_tokens=getattr(response, "total_tokens", 0),
            purpose=purpose,
            prompt_snippet=None,
            response_snippet=str(getattr(response, "content", ""))[:1000],
        )
        self.db.add(log)
        await self.db.commit()
