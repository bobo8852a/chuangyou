from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.config import settings


@dataclass
class Rule:
    id: str
    category: str
    name: str
    description: str
    severity: str = "warning"
    enabled: bool = True
    pattern: str | None = None
    min_value: float | None = None
    max_value: float | None = None
    keywords: list[str] = field(default_factory=list)
    score_weight: float = 1.0
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def compiled_pattern(self) -> re.Pattern | None:
        if self.pattern:
            return re.compile(self.pattern)
        return None


@dataclass
class RuleSet:
    name: str
    source: str
    rules: list[Rule] = field(default_factory=list)

    def get_rules_by_severity(self, severity: str) -> list[Rule]:
        return [r for r in self.rules if r.severity == severity]

    def get_enabled_rules(self) -> list[Rule]:
        return [r for r in self.rules if r.enabled]


@dataclass
class PlatformConfig:
    name: str
    display_name: str
    rule_sets: list[str]
    content_types: list[str]
    industries: list[str]
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class WeightingConfig:
    dso_weight: float = 0.35
    seo_weight: float = 0.35
    geo_weight: float = 0.30
    severity_multipliers: dict[str, float] = field(default_factory=lambda: {
        "error": 0.0,
        "warning": 0.7,
        "info": 1.0,
    })
    grade_ranges: list[dict[str, Any]] = field(default_factory=list)


def _compute_grade(score: float, grade_ranges: list[dict[str, Any]]) -> str:
    for entry in grade_ranges:
        rng = entry.get("range", [0, 0])
        if rng[0] <= score <= rng[1]:
            return entry.get("grade", "D")
    return "D"


class RuleLoader:
    def __init__(self, rules_dir: Path | None = None):
        self.rules_dir = rules_dir or Path(settings.rules_dir)
        self._rules_cache: dict[str, RuleSet] = {}
        self._platforms_cache: dict[str, PlatformConfig] = {}
        self._weighting_cache: WeightingConfig | None = None
        self._dictionaries_cache: dict[str, list[str]] = {}
        self._templates_cache: dict[str, dict[str, Any]] = {}

    def load_all(self) -> None:
        self._load_common_rules()
        self._load_dso_rules()
        self._load_seo_rules()
        self._load_geo_rules()
        self._load_platforms()
        self._load_weighting()
        self._load_dictionaries()
        self._load_templates()

    def _parse_rule_yaml(self, yaml_path: Path, category: str, source: str) -> list[Rule]:
        if not yaml_path.exists():
            return []

        with open(yaml_path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        rule_items = data.get("rules", [])
        if not isinstance(rule_items, list):
            return []

        rules = []
        for item in rule_items:
            if not isinstance(item, dict):
                continue

            standard_keys = {"id", "description", "severity", "enabled", "pattern", "min", "max", "keywords", "score_weight", "name", "weight"}
            extra = {k: v for k, v in item.items() if k not in standard_keys}

            weight = item.get("weight", item.get("score_weight", 1.0))

            severity = item.get("severity")
            if item.get("veto") and not severity:
                severity = "error"
            elif not severity:
                severity = "warning"

            rules.append(Rule(
                id=str(item.get("id", "")),
                category=category,
                name=item.get("name", item.get("id", "")),
                description=item.get("description", ""),
                severity=severity,
                enabled=item.get("enabled", True),
                pattern=item.get("pattern"),
                min_value=item.get("min"),
                max_value=item.get("max"),
                keywords=item.get("keywords", []),
                score_weight=float(weight) if weight else 1.0,
                extra=extra,
            ))

        return rules

    def _load_common_rules(self) -> None:
        common_dir = self.rules_dir / "common"
        if not common_dir.exists():
            return
        for yaml_file in common_dir.glob("*.yaml"):
            name = f"common_{yaml_file.stem}"
            self._rules_cache[name] = RuleSet(name=name, source="common", rules=self._parse_rule_yaml(yaml_file, "common", "common"))

    def _load_dso_rules(self) -> None:
        dso_dir = self.rules_dir / "dso"
        if not dso_dir.exists():
            return
        for yaml_file in dso_dir.glob("*.yaml"):
            name = f"dso_{yaml_file.stem}"
            self._rules_cache[name] = RuleSet(name=name, source="dso", rules=self._parse_rule_yaml(yaml_file, "dso", "dso"))

    def _load_seo_rules(self) -> None:
        seo_dir = self.rules_dir / "seo"
        if not seo_dir.exists():
            return
        for yaml_file in seo_dir.glob("*.yaml"):
            name = f"seo_{yaml_file.stem}"
            self._rules_cache[name] = RuleSet(name=name, source="seo", rules=self._parse_rule_yaml(yaml_file, "seo", "seo"))

    def _load_geo_rules(self) -> None:
        geo_dir = self.rules_dir / "geo"
        if not geo_dir.exists():
            return
        for yaml_file in geo_dir.glob("*.yaml"):
            name = f"geo_{yaml_file.stem}"
            self._rules_cache[name] = RuleSet(name=name, source="geo", rules=self._parse_rule_yaml(yaml_file, "geo", "geo"))

    def _load_platforms(self) -> None:
        pf = self.rules_dir / "platforms.yaml"
        if not pf.exists():
            return
        with open(pf, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        for pid, pdata in data.get("platforms", {}).items():
            if not isinstance(pdata, dict):
                continue
            self._platforms_cache[pid] = PlatformConfig(
                name=pid,
                display_name=pdata.get("display_name", pid),
                rule_sets=pdata.get("rule_sets", []),
                content_types=pdata.get("content_types", ["copywriting", "video_script"]),
                industries=pdata.get("industries", []),
                extra={k: v for k, v in pdata.items() if k not in {"display_name", "rule_sets", "content_types", "industries"}},
            )

    def _load_weighting(self) -> None:
        wf = self.rules_dir / "weighting.yaml"
        if not wf.exists():
            self._weighting_cache = WeightingConfig()
            return
        with open(wf, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        weights = data.get("weights", {})
        self._weighting_cache = WeightingConfig(
            dso_weight=weights.get("dso", 0.35),
            seo_weight=weights.get("seo", 0.35),
            geo_weight=weights.get("geo", 0.30),
            severity_multipliers=data.get("severity_multipliers", {"error": 0.0, "warning": 0.7, "info": 1.0}),
            grade_ranges=data.get("grades", []),
        )

    def _load_dictionaries(self) -> None:
        dd = self.rules_dir / "dictionaries"
        if not dd.exists():
            return
        for df in dd.glob("*.txt"):
            with open(df, encoding="utf-8") as f:
                self._dictionaries_cache[df.stem] = [line.strip() for line in f if line.strip()]

    def _load_templates(self) -> None:
        td = self.rules_dir / "templates"
        if not td.exists():
            return
        for tf in td.glob("*.yaml"):
            with open(tf, encoding="utf-8") as f:
                self._templates_cache[tf.stem] = yaml.safe_load(f) or {}

    def get_rule_set(self, name: str) -> RuleSet | None:
        return self._rules_cache.get(name)

    def get_all_rule_sets(self) -> dict[str, RuleSet]:
        return self._rules_cache

    def get_rules_for_platform(self, platform: str) -> list[Rule]:
        pc = self._platforms_cache.get(platform)
        if not pc:
            return []
        rules = []
        for rsn in pc.rule_sets:
            rs = self._rules_cache.get(rsn)
            if rs:
                rules.extend(rs.get_enabled_rules())
        return rules

    def get_rules_by_source(self, source: str) -> list[Rule]:
        rules = []
        for rs in self._rules_cache.values():
            if rs.source == source:
                rules.extend(rs.get_enabled_rules())
        return rules

    def get_platform_config(self, platform: str) -> PlatformConfig | None:
        return self._platforms_cache.get(platform)

    def get_all_platforms(self) -> dict[str, PlatformConfig]:
        return self._platforms_cache

    def get_weighting(self) -> WeightingConfig:
        if self._weighting_cache is None:
            self._load_weighting()
        return self._weighting_cache or WeightingConfig()

    def get_dictionary(self, name: str) -> list[str]:
        return self._dictionaries_cache.get(name, [])

    def get_template(self, industry: str) -> dict[str, Any] | None:
        return self._templates_cache.get(industry)

    def get_all_templates(self) -> dict[str, dict[str, Any]]:
        return self._templates_cache

    def compute_grade(self, score: float) -> str:
        return _compute_grade(score, (self.get_weighting()).grade_ranges)

    def reload(self) -> None:
        self._rules_cache.clear()
        self._platforms_cache.clear()
        self._weighting_cache = None
        self._dictionaries_cache.clear()
        self._templates_cache.clear()
        self.load_all()


@lru_cache(maxsize=1)
def get_rule_loader() -> RuleLoader:
    loader = RuleLoader()
    loader.load_all()
    return loader
