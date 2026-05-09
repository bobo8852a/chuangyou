from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.engine.loader import Rule


@dataclass
class CheckResult:
    rule_id: str
    passed: bool
    score: float
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    suggestions: list[str] = field(default_factory=list)


class BaseChecker(ABC):
    @abstractmethod
    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        pass

    @property
    @abstractmethod
    def checker_type(self) -> str:
        pass


class PatternChecker(BaseChecker):
    checker_type = "pattern"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        if not rule.pattern:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="无模式定义，默认通过",
            )

        compiled = rule.compiled_pattern
        if not compiled:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="模式编译失败",
            )

        matches = compiled.findall(content)
        severity = rule.severity

        if rule.extra.get("match_type") == "must_match":
            passed = len(matches) > 0
            message = f"匹配到 {len(matches)} 处" if passed else "未匹配到要求内容"
        elif rule.extra.get("match_type") == "must_not_match":
            passed = len(matches) == 0
            message = "未匹配到禁止内容" if passed else f"匹配到 {len(matches)} 处禁止内容"
        else:
            passed = len(matches) == 0 if severity == "error" else True
            message = "内容合规" if passed else f"发现 {len(matches)} 处问题"

        score = rule.score_weight if passed else 0.0

        suggestions = []
        if not passed and matches:
            suggestions.append(f"建议修改或删除: {', '.join(matches[:5])}")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"matches": matches[:10], "match_count": len(matches)},
            suggestions=suggestions,
        )


class LengthChecker(BaseChecker):
    checker_type = "length"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        length = len(content)
        min_len = rule.min_value or rule.extra.get("min_length", 0)
        max_len = rule.max_value or rule.extra.get("max_length", float("inf"))

        passed = min_len <= length <= max_len
        score = rule.score_weight if passed else 0.5 * rule.score_weight

        if passed:
            message = f"长度 {length} 符合要求 ({min_len}-{max_len})"
        elif length < min_len:
            message = f"长度 {length} 不足，最少需要 {min_len}"
        else:
            message = f"长度 {length} 超限，最多允许 {max_len}"

        suggestions = []
        if not passed:
            if length < min_len:
                suggestions.append(f"建议增加内容，当前还需 {min_len - length} 字")
            else:
                suggestions.append(f"建议精简内容，需减少 {length - max_len} 字")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"length": length, "min": min_len, "max": max_len},
            suggestions=suggestions,
        )


class KeywordChecker(BaseChecker):
    checker_type = "keyword"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        keywords = rule.keywords or rule.extra.get("keywords", [])
        if not keywords:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="无关键词定义",
            )

        found_keywords = []
        for kw in keywords:
            if kw.lower() in content.lower():
                found_keywords.append(kw)

        check_type = rule.extra.get("check_type", "must_contain")

        if check_type == "must_contain":
            required_count = rule.extra.get("min_count", 1)
            passed = len(found_keywords) >= required_count
            message = f"包含 {len(found_keywords)} 个关键词" if passed else f"缺少关键词，需至少 {required_count} 个"
        elif check_type == "must_not_contain":
            passed = len(found_keywords) == 0
            message = "不含禁止关键词" if passed else f"包含 {len(found_keywords)} 个禁止关键词"
        else:
            passed = True
            message = f"包含 {len(found_keywords)} 个关键词"

        score = rule.score_weight if passed else 0.0

        suggestions = []
        if not passed:
            if check_type == "must_contain":
                missing = [kw for kw in keywords if kw not in found_keywords]
                suggestions.append(f"建议添加关键词: {', '.join(missing[:5])}")
            else:
                suggestions.append(f"建议删除关键词: {', '.join(found_keywords[:5])}")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"found_keywords": found_keywords, "all_keywords": keywords},
            suggestions=suggestions,
        )


class KeywordDensityChecker(BaseChecker):
    checker_type = "keyword_density"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        keywords = context.get("keywords", []) if context else []
        if not keywords:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="未提供关键词",
            )

        content_lower = content.lower()
        total_keyword_count = 0
        keyword_counts = {}

        for kw in keywords:
            count = content_lower.count(kw.lower())
            keyword_counts[kw] = count
            total_keyword_count += count

        content_length = len(content)
        density = total_keyword_count / content_length * 100 if content_length > 0 else 0

        min_density = rule.min_value or rule.extra.get("min_density", 0.5)
        max_density = rule.max_value or rule.extra.get("max_density", 3.0)

        passed = min_density <= density <= max_density
        score = rule.score_weight if passed else 0.7 * rule.score_weight

        message = f"关键词密度 {density:.2f}%，要求范围 {min_density}-{max_density}%"

        suggestions = []
        if density < min_density:
            suggestions.append("建议增加关键词出现次数")
        elif density > max_density:
            suggestions.append("建议减少关键词堆砌，当前密度过高")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={
                "density": density,
                "keyword_counts": keyword_counts,
                "total_count": total_keyword_count,
            },
            suggestions=suggestions,
        )


class StructureChecker(BaseChecker):
    checker_type = "structure"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        required_sections = rule.extra.get("required_sections", [])
        if not required_sections:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="无结构要求",
            )

        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        found_sections = []
        missing_sections = []

        for section in required_sections:
            section_name = section.get("name", "")
            indicators = section.get("indicators", [section_name])

            found = False
            for indicator in indicators:
                if indicator.lower() in content.lower():
                    found = True
                    break

            if found:
                found_sections.append(section_name)
            else:
                missing_sections.append(section_name)

        passed = len(missing_sections) == 0
        score = rule.score_weight * (len(found_sections) / len(required_sections)) if required_sections else rule.score_weight

        message = f"结构检查: {len(found_sections)}/{len(required_sections)} 部分符合"

        suggestions = []
        if missing_sections:
            suggestions.append(f"建议添加以下部分: {', '.join(missing_sections)}")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={
                "found_sections": found_sections,
                "missing_sections": missing_sections,
                "paragraph_count": len(paragraphs),
            },
            suggestions=suggestions,
        )


class PositionChecker(BaseChecker):
    checker_type = "position"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        keywords = context.get("keywords", []) if context else []
        if not keywords:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="未提供关键词",
            )

        position_requirement = rule.extra.get("position", "any")
        content_lower = content.lower()

        positions_found = []
        positions_missing = []

        for kw in keywords:
            kw_lower = kw.lower()
            pos = content_lower.find(kw_lower)

            if pos == -1:
                positions_missing.append(kw)
                continue

            if position_requirement == "title":
                in_title = pos < 50 or content_lower[:pos].count("\n") == 0
                if in_title:
                    positions_found.append((kw, pos))
                else:
                    positions_missing.append(kw)
            elif position_requirement == "first_paragraph":
                first_para_end = content.find("\n\n") if "\n\n" in content else len(content)
                in_first = pos < first_para_end
                if in_first:
                    positions_found.append((kw, pos))
                else:
                    positions_missing.append(kw)
            else:
                positions_found.append((kw, pos))

        passed = len(positions_missing) == 0
        score = rule.score_weight if passed else 0.7 * rule.score_weight

        position_name = {
            "title": "标题",
            "first_paragraph": "首段",
            "any": "任意位置",
        }.get(position_requirement, position_requirement)

        message = f"关键词位置检查 ({position_name}): {len(positions_found)}/{len(keywords)} 符合"

        suggestions = []
        if positions_missing:
            suggestions.append(f"建议将关键词移至{position_name}: {', '.join(positions_missing[:3])}")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={
                "positions_found": positions_found,
                "positions_missing": positions_missing,
            },
            suggestions=suggestions,
        )


class SafetyChecker(BaseChecker):
    checker_type = "safety"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        forbidden_patterns = rule.extra.get("forbidden_patterns", [])
        forbidden_keywords = rule.extra.get("forbidden_keywords", [])

        violations = []

        for pattern in forbidden_patterns:
            try:
                matches = re.findall(pattern, content)
                if matches:
                    violations.extend(matches)
            except re.error:
                continue

        for kw in forbidden_keywords:
            if kw.lower() in content.lower():
                violations.append(kw)

        passed = len(violations) == 0
        score = 0.0 if not passed else rule.score_weight

        message = "内容安全合规" if passed else f"发现 {len(violations)} 处安全违规"

        suggestions = []
        if violations:
            suggestions.append(f"必须删除以下内容: {', '.join(violations[:5])}")
            suggestions.append("此为一票否决项，必须修改后才能发布")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"violations": violations},
            suggestions=suggestions,
        )


class GeoChecker(BaseChecker):
    checker_type = "geo"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        geo_keywords = context.get("geo_keywords", []) if context else []
        geo_requirement = rule.extra.get("geo_requirement", "optional")

        if geo_requirement == "optional" and not geo_keywords:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="地理位置要求可选",
            )

        content_lower = content.lower()
        found_geo = []

        for geo in geo_keywords:
            if geo.lower() in content_lower:
                found_geo.append(geo)

        if geo_requirement == "required":
            passed = len(found_geo) > 0
            message = f"包含地理位置信息: {found_geo}" if passed else "缺少地理位置信息"
        elif geo_requirement == "specific":
            required_geo = rule.extra.get("required_geo", [])
            passed = all(g.lower() in content_lower for g in required_geo)
            message = "地理位置信息完整" if passed else "缺少必要的地理位置信息"
        else:
            passed = True
            message = f"包含 {len(found_geo)} 个地理位置关键词"

        score = rule.score_weight if passed else 0.5 * rule.score_weight

        suggestions = []
        if not passed:
            suggestions.append("建议添加地理位置信息以提升本地搜索排名")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"found_geo": found_geo},
            suggestions=suggestions,
        )


class CheckerRegistry:
    _checkers: dict[str, BaseChecker] = {}

    @classmethod
    def register(cls, checker: BaseChecker) -> None:
        cls._checkers[checker.checker_type] = checker

    @classmethod
    def get(cls, checker_type: str) -> BaseChecker | None:
        return cls._checkers.get(checker_type)

    @classmethod
    def get_all(cls) -> dict[str, BaseChecker]:
        return cls._checkers


class HookDetectChecker(BaseChecker):
    checker_type = "hook_detect"

    HOOK_PATTERNS = [
        r"你是不是",
        r"你有没有",
        r"你遇到",
        r"你发现",
        r"千万别",
        r"注意",
        r"警惕",
        r"避坑",
        r"避雷",
        r"必看",
        r"必读",
        r"干货",
        r"攻略",
        r"技巧",
        r"方法",
        r"秘密",
        r"真相",
        r"揭秘",
        r"震惊",
        r"意外",
        r"惊喜",
        r"后悔",
        r"后悔没",
        r"早知道",
        r"如果你",
        r"当.*时",
        r"有.*吗",
        r"为什么",
        r"怎么办",
        r"如何",
        r"怎样",
    ]

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        position = rule.extra.get("position", "first_100_chars_or_3_lines")

        if position == "first_100_chars_or_3_lines":
            first_100_chars = content[:100]
            first_3_lines = "\n".join(content.split("\n")[:3])
            check_content = first_100_chars + first_3_lines
        else:
            check_content = content[:200]

        hook_found = False
        matched_patterns = []

        for pattern in self.HOOK_PATTERNS:
            if re.search(pattern, check_content):
                hook_found = True
                matched_patterns.append(pattern)

        passed = hook_found
        score = rule.score_weight if passed else 0.5 * rule.score_weight

        message = "前100字/前3行包含钩子句" if passed else "前100字/前3行缺少钩子句，无法吸引用户"

        suggestions = []
        if not passed:
            suggestions.append("建议在开头添加吸引人的钩子句，如：'你是不是也遇到过...'、'千万别...'、'避坑指南...'")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"matched_patterns": matched_patterns[:5]},
            suggestions=suggestions,
        )


class ActionWordMatchChecker(BaseChecker):
    checker_type = "action_word_match"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        patterns = rule.extra.get("patterns", [
            "建议收藏", "点赞", "关注", "评论", "在看", "转发",
            "试试", "去体验", "下单", "咨询", "分享", "收藏"
        ])

        content_lower = content.lower()
        found_actions = []

        for action in patterns:
            if action.lower() in content_lower:
                found_actions.append(action)

        passed = len(found_actions) >= 1
        score = rule.score_weight if passed else 0.3 * rule.score_weight

        message = f"包含行动召唤: {', '.join(found_actions[:3])}" if passed else "缺少明确的行动召唤"

        suggestions = []
        if not passed:
            suggestions.append("建议在结尾添加行动召唤，如：'建议收藏'、'点赞关注'、'评论区留言'")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"found_actions": found_actions},
            suggestions=suggestions,
        )


class ForbiddenWordChecker(BaseChecker):
    checker_type = "forbidden_word"

    AD_LAW_WORDS = [
        "最", "第一", "绝对", "唯一", "顶级", "极致", "完美",
        "国家级", "世界级", "最高级", "最佳", "最优", "最好",
        "最大", "最小", "最新", "最先进", "最安全", "最有效",
        "100%", "百分百", "零风险", "无副作用", "根治", "包治",
        "首选", "首选", "之最", "之王", "之冠", "之首",
    ]

    DRAIN_WORDS = [
        "加V", "加微信", "私信我", "思我", "滴滴", "扫码加",
        "联系我", "加好友", "加Q", "加群", "私信领取",
    ]

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        custom_patterns = rule.extra.get("patterns", [])
        rule.extra.get("dictionary", "")

        violations = []

        for word in self.AD_LAW_WORDS:
            if word in content:
                violations.append(f"广告法禁用词: {word}")

        for word in self.DRAIN_WORDS:
            if word in content:
                violations.append(f"导流词: {word}")

        for pattern in custom_patterns:
            if pattern in content:
                violations.append(f"自定义禁用: {pattern}")

        passed = len(violations) == 0
        score = 0.0 if not passed else rule.score_weight

        message = "未发现违禁词" if passed else f"发现 {len(violations)} 处违禁词"

        suggestions = []
        if violations:
            suggestions.append("必须删除或替换以下内容:")
            for v in violations[:5]:
                suggestions.append(f"  - {v}")
            suggestions.append("此为一票否决项，必须修改后才能发布")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"violations": violations},
            suggestions=suggestions,
        )


class KeywordDistributionChecker(BaseChecker):
    checker_type = "keyword_distribution"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        keywords = context.get("keywords", []) if context else []
        if not keywords:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="未提供关键词",
            )

        min_occurrences = rule.extra.get("min_occurrences", 3)
        max_occurrences = rule.extra.get("max_occurrences", 5)
        min_density = rule.extra.get("min_density", 0.03)
        max_density = rule.extra.get("max_density", 0.05)

        content_lower = content.lower()
        keyword_counts = {}
        total_count = 0

        for kw in keywords:
            count = content_lower.count(kw.lower())
            keyword_counts[kw] = count
            total_count += count

        content_length = len(content)
        density = total_count / content_length if content_length > 0 else 0

        occurrences_ok = min_occurrences <= total_count <= max_occurrences
        density_ok = min_density <= density <= max_density

        passed = occurrences_ok and density_ok

        if passed:
            score = rule.score_weight
        elif occurrences_ok or density_ok:
            score = 0.7 * rule.score_weight
        else:
            score = 0.3 * rule.score_weight

        message = f"关键词出现 {total_count} 次（要求 {min_occurrences}-{max_occurrences} 次），密度 {density*100:.2f}%（要求 {min_density*100:.1f}%-{max_density*100:.1f}%）"

        suggestions = []
        if total_count < min_occurrences:
            suggestions.append(f"建议增加关键词出现次数，当前 {total_count} 次，需至少 {min_occurrences} 次")
        elif total_count > max_occurrences:
            suggestions.append(f"建议减少关键词出现次数，当前 {total_count} 次，最多 {max_occurrences} 次")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={
                "keyword_counts": keyword_counts,
                "total_count": total_count,
                "density": density,
            },
            suggestions=suggestions,
        )


class DataCaseDetectChecker(BaseChecker):
    checker_type = "data_case_detect"

    DATA_PATTERNS = [
        r'\d+[%％]',
        r'\d+[\.\d]*[万亿千百十]',
        r'\d+[\.\d]*[元块个次人条种款项目]',
        r'提升\d+',
        r'增长\d+',
        r'节省\d+',
        r'覆盖\d+',
        r'服务\d+',
        r'帮助\d+',
    ]

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        custom_pattern = rule.extra.get("number_pattern")
        min_matches = rule.extra.get("min_matches", 1)

        all_matches = []

        for pattern in self.DATA_PATTERNS:
            matches = re.findall(pattern, content)
            all_matches.extend(matches)

        if custom_pattern:
            try:
                matches = re.findall(custom_pattern, content)
                all_matches.extend(matches)
            except re.error:
                pass

        unique_matches = list(set(all_matches))
        passed = len(unique_matches) >= min_matches
        score = rule.score_weight if passed else 0.5 * rule.score_weight

        if passed:
            message = f"包含 {len(unique_matches)} 个数据/案例"
        else:
            message = f"缺少数据/案例支撑，至少需要 {min_matches} 个"

        suggestions = []
        if not passed:
            suggestions.append("建议添加具体数据支撑，如：'提升30%'、'节省2小时'、'覆盖100万用户'")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"matches": unique_matches[:10]},
            suggestions=suggestions,
        )


class StructureFormatChecker(BaseChecker):
    checker_type = "structure_format"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        rule.extra.get("supported_formats", ["bullet_list", "numbered_list", "qa", "table"])
        min_elements = rule.extra.get("min_elements", 1)

        found_formats = []

        bullet_pattern = r'^\s*[-•·]\s+.+$'
        if re.search(bullet_pattern, content, re.MULTILINE):
            found_formats.append("bullet_list")

        numbered_pattern = r'^\s*\d+[\.、）]\s+.+$'
        if re.search(numbered_pattern, content, re.MULTILINE):
            found_formats.append("numbered_list")

        qa_pattern = r'[？?].*[。！]|[如怎哪什为什][^。！？]*[？?]'
        if re.search(qa_pattern, content):
            found_formats.append("qa")

        if '|' in content and content.count('|') >= 4:
            found_formats.append("table")

        if re.search(r'#{1,6}\s+', content):
            found_formats.append("headings")

        passed = len(found_formats) >= min_elements
        score = rule.score_weight if passed else 0.5 * rule.score_weight

        message = f"采用结构化写作: {', '.join(found_formats)}" if passed else "缺少结构化元素"

        suggestions = []
        if not passed:
            suggestions.append("建议使用分点列表、数字序号或问答形式组织内容")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"found_formats": found_formats},
            suggestions=suggestions,
        )


class QuestionAnswerMatchChecker(BaseChecker):
    checker_type = "question_answer_match"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        question_patterns = rule.extra.get("question_patterns", ["怎么", "如何", "什么", "为什么", "哪里", "哪个", "能不能", "可以"])

        found_questions = []
        for q in question_patterns:
            if q in content:
                found_questions.append(q)

        first_200_chars = content[:200]
        answer_indicators = ["：", ":", "是", "需要", "应该", "可以", "方法", "步骤"]
        for indicator in answer_indicators:
            if indicator in first_200_chars and len(found_questions) > 0:
                break

        passed = len(found_questions) > 0
        score = rule.score_weight if passed else 0.5 * rule.score_weight

        message = f"内容回应用户疑问: {', '.join(found_questions[:3])}" if passed else "内容未直接回应用户搜索疑问"

        suggestions = []
        if not passed:
            suggestions.append("建议使用疑问句式开头，如：'如何...？'、'怎么...？'")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"found_questions": found_questions},
            suggestions=suggestions,
        )


class KeywordStuffingChecker(BaseChecker):
    checker_type = "keyword_stuffing"

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        keywords = context.get("keywords", []) if context else []
        max_density = rule.extra.get("max_density", 0.08)

        if not keywords:
            return CheckResult(
                rule_id=rule.id,
                passed=True,
                score=rule.score_weight,
                message="未提供关键词",
            )

        content_lower = content.lower()
        total_keyword_count = 0

        for kw in keywords:
            total_keyword_count += content_lower.count(kw.lower())

        content_length = len(content)
        density = total_keyword_count / content_length if content_length > 0 else 0

        passed = density <= max_density
        score = rule.score_weight if passed else 0.0

        if passed:
            message = f"关键词密度 {density*100:.2f}%，未超过上限 {max_density*100:.1f}%"
        else:
            message = f"关键词堆砌！密度 {density*100:.2f}% 超过上限 {max_density*100:.1f}%"

        suggestions = []
        if not passed:
            suggestions.append("必须降低关键词密度，避免被判定为堆砌")
            suggestions.append("此为一票否决项，必须修改后才能发布")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"density": density, "max_density": max_density},
            suggestions=suggestions,
        )


class InfoDensityChecker(BaseChecker):
    checker_type = "info_density"

    KNOWLEDGE_INDICATORS = [
        r'\d+[%％万亿千百十]',
        r'方法', r'技巧', r'步骤', r'流程',
        r'注意', r'建议', r'推荐', r'避免',
        r'原因', r'结果', r'影响', r'作用',
        r'首先', r'其次', r'然后', r'最后',
        r'关键', r'核心', r'重点', r'要点',
    ]

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        interval_chars = rule.extra.get("interval_chars", 300)
        min_knowledge_points = rule.extra.get("min_knowledge_points", 1)

        knowledge_count = 0
        for pattern in self.KNOWLEDGE_INDICATORS:
            matches = re.findall(pattern, content)
            knowledge_count += len(matches)

        expected_points = len(content) / interval_chars * min_knowledge_points
        passed = knowledge_count >= expected_points
        score = rule.score_weight if passed else 0.5 * rule.score_weight

        if passed:
            message = f"信息密度达标，包含 {knowledge_count} 个知识点"
        else:
            message = f"信息密度不足，当前 {knowledge_count} 个知识点，建议每 {interval_chars} 字至少 {min_knowledge_points} 个"

        suggestions = []
        if not passed:
            suggestions.append("建议增加核心知识点，如具体数据、方法步骤、注意事项等")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"knowledge_count": knowledge_count, "expected": expected_points},
            suggestions=suggestions,
        )


class OverMarketingChecker(BaseChecker):
    checker_type = "over_marketing"

    CTA_PATTERNS = [
        "点赞", "关注", "收藏", "转发", "评论", "在看", "分享",
        "下单", "购买", "咨询", "联系", "扫码", "加V", "私信",
    ]

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        max_cta_ratio = rule.extra.get("max_cta_ratio", 0.15)

        cta_count = 0
        for cta in self.CTA_PATTERNS:
            cta_count += content.count(cta)

        content_length = len(content)
        cta_ratio = cta_count * 5 / content_length if content_length > 0 else 0

        passed = cta_ratio <= max_cta_ratio
        score = rule.score_weight if passed else 0.0

        if passed:
            message = f"营销引导适度，占比 {cta_ratio*100:.1f}%"
        else:
            message = f"过度营销！引导占比 {cta_ratio*100:.1f}% 超过上限 {max_cta_ratio*100:.1f}%"

        suggestions = []
        if not passed:
            suggestions.append("必须减少营销引导内容，让核心内容更突出")
            suggestions.append("此为一票否决项，必须修改后才能发布")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"cta_count": cta_count, "cta_ratio": cta_ratio},
            suggestions=suggestions,
        )


class AiTraceDetectChecker(BaseChecker):
    checker_type = "ai_trace_detect"

    AI_PHRASE_PATTERNS = [
        r"总之[，,]",
        r"综上所述[，,]?",
        r"总而言之[，,]?",
        r"首先[，,].*其次[，,]",
        r"在当今社会",
        r"随着科技的发展",
        r"随着时代的进步",
        r"值得注意的是[，,]",
        r"不得不说[，,]",
        r"众所周知[，,]",
        r"显而易见[，,]",
        r"毫无疑问[，,]",
        r"不言而喻[，,]",
        r"作为一个AI",
        r"作为人工智能",
        r"我是一个AI",
        r"希望对你有所帮助",
        r"希望能帮到你",
        r"如果有任何问题",
        r"欢迎随时提问",
        r"请随时联系我",
    ]

    AI_STRUCTURE_PATTERNS = [
        r"首先[，,].*?其次[，,].*?最后[，,]",
        r"第一[，,].*?第二[，,].*?第三[，,]",
        r"一方面[，,].*?另一方面[，,]",
        r"总而言之[，,].*?希望",
    ]

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        phrase_matches = []
        for pattern in self.AI_PHRASE_PATTERNS:
            found = re.findall(pattern, content)
            phrase_matches.extend(found)

        structure_matches = []
        for pattern in self.AI_STRUCTURE_PATTERNS:
            if re.search(pattern, content, re.DOTALL):
                structure_matches.append(pattern)

        phrase_score = min(len(phrase_matches) * 10, 60)
        structure_score = len(structure_matches) * 20
        total_ai_score = min(phrase_score + structure_score, 100)

        threshold = rule.extra.get("threshold", 70)
        passed = total_ai_score < threshold

        if passed:
            score = rule.score_weight
            message = f"AI痕迹检测通过，得分 {total_ai_score}（阈值 {threshold}）"
        else:
            score = 0.0
            message = f"AI痕迹明显！得分 {total_ai_score} 超过阈值 {threshold}"

        suggestions = []
        if not passed:
            suggestions.append("内容疑似AI生成，建议进行以下修改：")
            suggestions.append("1. 添加个人真实经历和独特观点")
            suggestions.append("2. 使用更口语化、个性化的表达")
            suggestions.append("3. 减少模板化句式如'总之'、'综上所述'")
            suggestions.append("4. 增加具体案例和数据支撑")
            suggestions.append("此为一票否决项，必须修改后才能发布")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={
                "ai_score": total_ai_score,
                "phrase_matches": phrase_matches[:10],
                "structure_matches": structure_matches,
            },
            suggestions=suggestions,
        )


class SensitiveTopicChecker(BaseChecker):
    checker_type = "sensitive_topic"

    SENSITIVE_CATEGORIES = {
        "politics": {
            "keywords": ["政治", "政府政策", "国家机密", "领导人", "反腐", "维稳", "上访", "群体事件"],
            "name": "政治敏感",
        },
        "medical": {
            "keywords": ["治疗", "药物", "诊断", "疗效", "治愈", "根治", "处方药", "医疗广告"],
            "name": "医疗健康",
        },
        "finance": {
            "keywords": ["投资回报", "保本收益", "内幕消息", "股票推荐", "理财稳赚", "高收益低风险"],
            "name": "金融理财",
        },
        "legal": {
            "keywords": ["法律咨询", "案件代理", "胜诉保证", "法律漏洞", "规避法律"],
            "name": "法律服务",
        },
    }

    def check(self, content: str, rule: Rule, context: dict[str, Any] | None = None) -> CheckResult:
        categories_to_check = rule.extra.get("categories", ["politics", "medical", "finance", "legal"])
        requires_auth = rule.extra.get("requires_auth", True)

        violations = []
        for cat in categories_to_check:
            if cat in self.SENSITIVE_CATEGORIES:
                cat_info = self.SENSITIVE_CATEGORIES[cat]
                for keyword in cat_info["keywords"]:
                    if keyword in content:
                        violations.append({
                            "category": cat,
                            "category_name": cat_info["name"],
                            "keyword": keyword,
                        })

        passed = len(violations) == 0
        score = 0.0 if not passed else rule.score_weight

        if passed:
            message = "内容未涉及敏感话题"
        else:
            categories_found = sorted({v["category_name"] for v in violations})
            message = f"发现敏感话题！涉及: {', '.join(categories_found)}"

        suggestions = []
        if violations:
            suggestions.append("内容涉及以下敏感话题，需要专业资质或审核：")
            for v in violations[:5]:
                suggestions.append(f"  - [{v['category_name']}] {v['keyword']}")
            if requires_auth:
                suggestions.append("建议：删除敏感内容或添加相关资质证明")
            suggestions.append("此为一票否决项，必须修改后才能发布")

        return CheckResult(
            rule_id=rule.id,
            passed=passed,
            score=score,
            message=message,
            details={"violations": violations, "categories_checked": categories_to_check},
            suggestions=suggestions,
        )


CheckerRegistry.register(PatternChecker())
CheckerRegistry.register(LengthChecker())
CheckerRegistry.register(KeywordChecker())
CheckerRegistry.register(KeywordDensityChecker())
CheckerRegistry.register(StructureChecker())
CheckerRegistry.register(PositionChecker())
CheckerRegistry.register(SafetyChecker())
CheckerRegistry.register(GeoChecker())
CheckerRegistry.register(HookDetectChecker())
CheckerRegistry.register(ActionWordMatchChecker())
CheckerRegistry.register(ForbiddenWordChecker())
CheckerRegistry.register(KeywordDistributionChecker())
CheckerRegistry.register(DataCaseDetectChecker())
CheckerRegistry.register(StructureFormatChecker())
CheckerRegistry.register(QuestionAnswerMatchChecker())
CheckerRegistry.register(KeywordStuffingChecker())
CheckerRegistry.register(InfoDensityChecker())
CheckerRegistry.register(OverMarketingChecker())
CheckerRegistry.register(AiTraceDetectChecker())
CheckerRegistry.register(SensitiveTopicChecker())
