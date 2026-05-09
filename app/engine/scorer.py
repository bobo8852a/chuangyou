from __future__ import annotations

from dataclasses import dataclass, field

from app.engine.checker import CheckResult
from app.engine.loader import WeightingConfig


@dataclass
class ScoreBreakdown:
    category: str
    rule_id: str
    base_score: float
    weight: float
    final_score: float
    passed: bool
    severity: str


@dataclass
class DetailedScore:
    total_score: float
    dso_score: float
    seo_score: float
    geo_score: float
    breakdown: list[ScoreBreakdown] = field(default_factory=list)

    @property
    def grade(self) -> str:
        if self.total_score >= 90:
            return "A"
        elif self.total_score >= 80:
            return "B"
        elif self.total_score >= 70:
            return "C"
        elif self.total_score >= 60:
            return "D"
        else:
            return "F"

    @property
    def passed(self) -> bool:
        return not any(b.severity == "error" and not b.passed for b in self.breakdown)


class Scorer:
    def __init__(self, weighting: WeightingConfig | None = None):
        self.weighting = weighting or WeightingConfig()

    def _calculate_rule_score(
        self,
        result: CheckResult,
        weight: float,
        category: str,
        severity: str,
    ) -> ScoreBreakdown:
        base_score = result.score * 100
        final_score = base_score * weight

        return ScoreBreakdown(
            category=category,
            rule_id=result.rule_id,
            base_score=base_score,
            weight=weight,
            final_score=final_score,
            passed=result.passed,
            severity=severity,
        )

    def calculate(
        self,
        results: list[CheckResult],
        rule_categories: dict[str, str],
        rule_weights: dict[str, float],
        rule_severities: dict[str, str],
    ) -> DetailedScore:
        breakdown: list[ScoreBreakdown] = []

        dso_scores: list[ScoreBreakdown] = []
        seo_scores: list[ScoreBreakdown] = []
        geo_scores: list[ScoreBreakdown] = []
        common_scores: list[ScoreBreakdown] = []

        for result in results:
            category = rule_categories.get(result.rule_id, "common")
            weight = rule_weights.get(result.rule_id, 1.0)
            severity = rule_severities.get(result.rule_id, "warning")

            score_breakdown = self._calculate_rule_score(result, weight, category, severity)
            breakdown.append(score_breakdown)

            if category == "dso":
                dso_scores.append(score_breakdown)
            elif category == "seo":
                seo_scores.append(score_breakdown)
            elif category == "geo":
                geo_scores.append(score_breakdown)
            else:
                common_scores.append(score_breakdown)

        def aggregate_category(scores: list[ScoreBreakdown]) -> float:
            if not scores:
                return 100.0

            total_weight = sum(s.weight for s in scores)
            if total_weight == 0:
                return 100.0

            weighted_sum = sum(s.final_score for s in scores)
            return weighted_sum / total_weight

        dso_raw = aggregate_category(dso_scores)
        seo_raw = aggregate_category(seo_scores)
        geo_raw = aggregate_category(geo_scores)

        common_raw = aggregate_category(common_scores)
        dso_adjusted = dso_raw * (common_raw / 100)
        seo_adjusted = seo_raw * (common_raw / 100)
        geo_adjusted = geo_raw * (common_raw / 100)

        total_score = (
            dso_adjusted * self.weighting.dso_weight +
            seo_adjusted * self.weighting.seo_weight +
            geo_adjusted * self.weighting.geo_weight
        )

        has_errors = any(s.severity == "error" and not s.passed for s in breakdown)
        if has_errors:
            error_mult = self.weighting.severity_multipliers.get("error", 0.0)
            total_score *= error_mult

        return DetailedScore(
            total_score=round(total_score, 2),
            dso_score=round(dso_adjusted, 2),
            seo_score=round(seo_adjusted, 2),
            geo_score=round(geo_adjusted, 2),
            breakdown=breakdown,
        )

    def calculate_simple(
        self,
        results: list[CheckResult],
        rule_sources: dict[str, str],
    ) -> DetailedScore:
        rule_categories = {}
        rule_weights = {}
        rule_severities = {}

        for result in results:
            source = rule_sources.get(result.rule_id, "common")
            rule_categories[result.rule_id] = source
            rule_weights[result.rule_id] = 1.0
            rule_severities[result.rule_id] = "warning"

        return self.calculate(results, rule_categories, rule_weights, rule_severities)

    def get_improvement_suggestions(self, detailed_score: DetailedScore) -> list[str]:
        suggestions = []

        failed_items = [b for b in detailed_score.breakdown if not b.passed]
        error_items = [b for b in failed_items if b.severity == "error"]
        warning_items = [b for b in failed_items if b.severity == "warning"]

        if error_items:
            suggestions.append(f"发现 {len(error_items)} 个严重问题，必须修复：")
            for item in error_items[:3]:
                suggestions.append(f"  - {item.rule_id}: 需要立即处理")

        if warning_items:
            suggestions.append(f"发现 {len(warning_items)} 个警告，建议优化：")
            for item in warning_items[:3]:
                suggestions.append(f"  - {item.rule_id}: 建议改进")

        if detailed_score.dso_score < 70:
            suggestions.append("DSO 得分较低，建议优化内容结构和关键词布局")
        if detailed_score.seo_score < 70:
            suggestions.append("SEO 得分较低，建议增加关键词密度和优化标题")
        if detailed_score.geo_score < 70:
            suggestions.append("GEO 得分较低，建议增加地理位置和权威信息")

        return suggestions


_scorer: Scorer | None = None


def get_scorer(weighting: WeightingConfig | None = None) -> Scorer:
    global _scorer
    if _scorer is None:
        _scorer = Scorer(weighting)
    return _scorer
