from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from app.engine.checker import CheckerRegistry, CheckResult
from app.engine.loader import Rule, RuleLoader, get_rule_loader


@dataclass
class AuditContext:
    platform: str
    content_type: str
    industry: str | None = None
    keywords: list[str] = field(default_factory=list)
    geo_keywords: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditResult:
    passed: bool
    total_score: float
    dso_score: float
    seo_score: float
    geo_score: float
    grade: str
    results: list[CheckResult] = field(default_factory=list)
    errors: list[CheckResult] = field(default_factory=list)
    warnings: list[CheckResult] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "total_score": self.total_score,
            "dso_score": self.dso_score,
            "seo_score": self.seo_score,
            "geo_score": self.geo_score,
            "grade": self.grade,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "suggestions": self.suggestions,
            "results": [
                {
                    "rule_id": r.rule_id,
                    "passed": r.passed,
                    "score": r.score,
                    "message": r.message,
                    "details": r.details,
                }
                for r in self.results
            ],
        }


class RuleExecutor:
    def __init__(self, loader: RuleLoader | None = None):
        self.loader = loader or get_rule_loader()

    def _determine_checker_type(self, rule: Rule) -> str:
        check_type = rule.extra.get("check_type")
        if check_type:
            type_mapping = {
                "keyword_position": "position",
                "keyword_density": "keyword_density",
                "semantic_value": "keyword",
                "emotion_match": "keyword",
                "keyword_match": "keyword",
                "pattern": "pattern",
                "length": "length",
                "keyword": "keyword",
                "structure": "structure",
                "position": "position",
                "safety": "safety",
                "geo": "geo",
                "hook_detect": "hook_detect",
                "action_word_match": "action_word_match",
                "forbidden_word": "forbidden_word",
                "keyword_distribution": "keyword_distribution",
                "data_case_detect": "data_case_detect",
                "structure_format": "structure_format",
                "question_answer_match": "question_answer_match",
                "keyword_stuffing": "keyword_stuffing",
                "info_density": "info_density",
                "over_marketing": "over_marketing",
            }
            return type_mapping.get(check_type, check_type)

        if rule.pattern:
            return "pattern"
        if rule.min_value is not None or rule.max_value is not None:
            if "density" in rule.id.lower():
                return "keyword_density"
            return "length"
        if rule.keywords:
            return "keyword"
        if rule.extra.get("required_sections"):
            return "structure"
        if rule.extra.get("position"):
            return "position"
        if rule.extra.get("forbidden_patterns") or rule.extra.get("forbidden_keywords"):
            return "safety"
        if rule.extra.get("geo_requirement"):
            return "geo"
        return "pattern"

    def _execute_rule(self, content: str, rule: Rule, context: AuditContext) -> CheckResult:
        checker_type = self._determine_checker_type(rule)
        checker = CheckerRegistry.get(checker_type)

        if not checker:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message=f"未找到检查器: {checker_type}",
            )

        check_context = {
            "keywords": context.keywords,
            "geo_keywords": context.geo_keywords,
            "platform": context.platform,
            "content_type": context.content_type,
            "industry": context.industry,
            **context.extra,
        }
        return checker.check(content, rule, check_context)

    def execute(self, title: str, body: str, context: AuditContext) -> AuditResult:
        rules = self.loader.get_rules_for_platform(context.platform)
        if not rules:
            all_rules = []
            for rule_set in self.loader.get_all_rule_sets().values():
                all_rules.extend(rule_set.get_enabled_rules())
            rules = all_rules

        results: list[CheckResult] = []
        errors: list[CheckResult] = []
        warnings: list[CheckResult] = []
        suggestions: list[str] = []

        for rule in rules:
            content = title if "title" in rule.id.lower() or rule.category == "common" and "title" in str(rule.extra.get("rule_file", "")) else body
            result = self._execute_rule(content, rule, context)
            results.append(result)

            if not result.passed:
                if rule.severity == "error":
                    errors.append(result)
                else:
                    warnings.append(result)
                suggestions.extend(result.suggestions)

        weighting = self.loader.get_weighting()

        dso_rules_by_source = self.loader.get_rules_by_source("dso")
        seo_rules_by_source = self.loader.get_rules_by_source("seo")
        geo_rules_by_source = self.loader.get_rules_by_source("geo")

        dso_ids = {r.id for r in dso_rules_by_source}
        seo_ids = {r.id for r in seo_rules_by_source}
        geo_ids = {r.id for r in geo_rules_by_source}

        dso_results = [r for r in results if r.rule_id in dso_ids]
        seo_results = [r for r in results if r.rule_id in seo_ids]
        geo_results = [r for r in results if r.rule_id in geo_ids]
        common_results = [r for r in results if r.rule_id not in dso_ids and r.rule_id not in seo_ids and r.rule_id not in geo_ids]

        def calculate_score(check_results: list[CheckResult]) -> float:
            if not check_results:
                return 100.0
            total_weighted_score = 0.0
            total_weight = 0.0
            for r in check_results:
                rule = next((rule for rule in rules if rule.id == r.rule_id), None)
                weight = rule.score_weight if rule else 1.0
                total_weighted_score += r.score
                total_weight += weight
            return (total_weighted_score / total_weight * 100) if total_weight > 0 else 100.0

        common_score = calculate_score(common_results)
        dso_raw = calculate_score(dso_results)
        seo_raw = calculate_score(seo_results)
        geo_raw = calculate_score(geo_results)

        dso_score = dso_raw * (common_score / 100)
        seo_score = seo_raw * (common_score / 100)
        geo_score = geo_raw * (common_score / 100)

        total_score = (
            dso_score * weighting.dso_weight +
            seo_score * weighting.seo_weight +
            geo_score * weighting.geo_weight
        )

        if errors:
            severity_mult = weighting.severity_multipliers.get("error", 0.0)
            total_score *= severity_mult

        grade = self.loader.compute_grade(total_score)
        passed = len(errors) == 0

        return AuditResult(
            passed=passed,
            total_score=round(total_score, 2),
            dso_score=round(dso_score, 2),
            seo_score=round(seo_score, 2),
            geo_score=round(geo_score, 2),
            grade=grade,
            results=results,
            errors=errors,
            warnings=warnings,
            suggestions=list(set(suggestions)),
        )

    async def execute_async(self, title: str, body: str, context: AuditContext) -> AuditResult:
        return await asyncio.to_thread(self.execute, title, body, context)


_executor: RuleExecutor | None = None


def get_executor() -> RuleExecutor:
    global _executor
    if _executor is None:
        _executor = RuleExecutor()
    return _executor
