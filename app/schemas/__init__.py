from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class PlatformEnum(StrEnum):
    douyin = "douyin"
    xiaohongshu = "xiaohongshu"
    wechat = "wechat"
    baijiahao = "baijiahao"
    shipinhao = "shipinhao"


class ContentTypeEnum(StrEnum):
    copywriting = "copywriting"
    video_script = "video_script"


class IndustryEnum(StrEnum):
    local_life = "local_life"
    beauty = "beauty"
    education = "education"
    travel = "travel"
    ecommerce = "ecommerce"


class GradeEnum(StrEnum):
    S = "S"
    A = "A"
    B = "B"
    C = "C"
    D = "D"


class SeverityEnum(StrEnum):
    error = "error"
    warning = "warning"
    info = "info"


class AuditRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="内容标题")
    body: str = Field(..., min_length=1, max_length=50000, description="内容正文")
    platform: PlatformEnum = Field(..., description="目标平台")
    content_type: ContentTypeEnum = Field(..., description="内容类型")
    industry: IndustryEnum | None = Field(None, description="行业分类")
    keywords: list[str] = Field(default_factory=list, description="目标关键词")
    geo_keywords: list[str] = Field(default_factory=list, description="地理位置关键词")
    extra: dict[str, Any] = Field(default_factory=dict, description="额外参数")


class RuleResult(BaseModel):
    rule_id: str = Field(..., description="规则ID")
    passed: bool = Field(..., description="是否通过")
    score: float = Field(..., description="得分")
    message: str = Field(..., description="检查消息")
    details: dict[str, Any] = Field(default_factory=dict, description="详细信息")
    suggestions: list[str] = Field(default_factory=list, description="改进建议")


class AuditResponse(BaseModel):
    id: str = Field(..., description="审核记录ID")
    passed: bool = Field(..., description="是否通过审核")
    total_score: float = Field(..., description="综合得分")
    dso_score: float = Field(..., description="DSO得分")
    seo_score: float = Field(..., description="SEO得分")
    geo_score: float = Field(..., description="GEO得分")
    grade: GradeEnum = Field(..., description="等级评定")
    results: list[RuleResult] = Field(default_factory=list, description="规则检查结果")
    errors: list[RuleResult] = Field(default_factory=list, description="错误项")
    warnings: list[RuleResult] = Field(default_factory=list, description="警告项")
    suggestions: list[str] = Field(default_factory=list, description="改进建议")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class RewriteRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="原标题")
    body: str = Field(..., min_length=1, max_length=50000, description="原正文")
    platform: PlatformEnum = Field(..., description="目标平台")
    content_type: ContentTypeEnum = Field(..., description="内容类型")
    industry: IndustryEnum | None = Field(None, description="行业分类")
    keywords: list[str] = Field(default_factory=list, description="目标关键词")
    focus_issues: list[str] = Field(default_factory=list, description="重点修复问题")
    preserve_style: bool = Field(True, description="保留原有风格")


class RewriteResponse(BaseModel):
    id: str = Field(..., description="改写记录ID")
    original_title: str = Field(..., description="原标题")
    rewritten_title: str = Field(..., description="改写后标题")
    original_body: str = Field(..., description="原正文")
    rewritten_body: str = Field(..., description="改写后正文")
    changes: list[str | dict[str, Any]] = Field(default_factory=list, description="修改说明")
    total_score: float = Field(0.0, description="综合得分")
    dso_score: float = Field(0.0, description="DSO得分")
    seo_score: float = Field(0.0, description="SEO得分")
    geo_score: float = Field(0.0, description="GEO得分")
    grade: str = Field("D", description="等级")
    passed: bool = Field(False, description="是否通过")
    ai_detection_score: float | None = Field(None, description="AI痕迹检测分数")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class KeywordSuggestRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=500, description="内容主题")
    platform: PlatformEnum = Field(..., description="目标平台")
    industry: IndustryEnum | None = Field(None, description="行业分类")
    existing_keywords: list[str] = Field(default_factory=list, description="已有关键词")
    count: int = Field(10, ge=1, le=50, description="建议数量")


class KeywordSuggestResponse(BaseModel):
    keywords: list[str] = Field(..., description="建议关键词列表")
    hot_keywords: list[str] = Field(default_factory=list, description="热门关键词")
    long_tail_keywords: list[str] = Field(default_factory=list, description="长尾关键词")
    geo_keywords: list[str] = Field(default_factory=list, description="地理位置关键词")


class AuditRecordResponse(BaseModel):
    id: str = Field(..., description="记录ID")
    title: str = Field(..., description="标题")
    body: str = Field(..., description="正文")
    platform: PlatformEnum = Field(..., description="平台")
    content_type: ContentTypeEnum = Field(..., description="内容类型")
    industry: IndustryEnum | None = Field(None, description="行业")
    keywords: list[str] = Field(default_factory=list, description="关键词")
    total_score: float = Field(..., description="综合得分")
    grade: GradeEnum = Field(..., description="等级")
    passed: bool = Field(..., description="是否通过")
    created_at: datetime = Field(..., description="创建时间")


class AuditListResponse(BaseModel):
    items: list[AuditRecordResponse] = Field(default_factory=list, description="记录列表")
    total: int = Field(..., description="总数")
    page: int = Field(1, description="当前页")
    page_size: int = Field(20, description="每页数量")
    pages: int = Field(1, description="总页数")


class HealthResponse(BaseModel):
    status: str = Field("ok", description="服务状态")
    version: str = Field("1.0.0", description="版本号")
    rules_loaded: int = Field(0, description="已加载规则数")
    platforms: int = Field(0, description="平台数量")


class ErrorResponse(BaseModel):
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    details: dict[str, Any] | None = Field(None, description="错误详情")


class StatsOverviewResponse(BaseModel):
    total_audits: int = Field(0, description="总审核数")
    total_rewrites: int = Field(0, description="总改写数")
    avg_score: float = Field(0.0, description="平均得分")
    pass_rate: float = Field(0.0, description="通过率")
    grade_distribution: dict[str, int] = Field(default_factory=dict, description="等级分布")
    platform_distribution: dict[str, int] = Field(default_factory=dict, description="平台分布")


class ExportRequest(BaseModel):
    ids: list[str] = Field(default_factory=list, description="记录ID列表")
    format: str = Field("json", pattern="^(json|csv|markdown)$", description="导出格式")
    include_details: bool = Field(True, description="包含详细信息")


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="密钥名称")
    rate_limit: int = Field(60, ge=1, le=10000, description="每分钟请求限制")
    expires_days: int | None = Field(None, ge=1, le=365, description="有效期天数")


class ApiKeyResponse(BaseModel):
    id: str = Field(..., description="密钥ID")
    name: str = Field(..., description="密钥名称")
    key: str = Field(..., description="密钥值")
    rate_limit: int = Field(..., description="请求限制")
    is_active: bool = Field(True, description="是否启用")
    created_at: datetime = Field(..., description="创建时间")
    expires_at: datetime | None = Field(None, description="过期时间")


class LLMConfigRequest(BaseModel):
    provider: str = Field("deepseek", description="LLM提供商")
    model: str | None = Field(None, description="模型名称")
    api_key: str | None = Field(None, description="API密钥")
    base_url: str | None = Field(None, description="API基础URL")
    max_tokens: int | None = Field(None, description="最大token数")


class LLMConfigResponse(BaseModel):
    provider: str = Field(..., description="LLM提供商")
    model: str = Field(..., description="模型名称")
    base_url: str = Field(..., description="API基础URL")
    has_api_key: bool = Field(..., description="是否已配置API密钥")
    max_tokens: int = Field(..., description="最大token数")


class LLMTestRequest(BaseModel):
    api_key: str | None = Field(None, description="测试用的API密钥")
    test_prompt: str | None = Field(None, description="测试提示词")


class LLMTestResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="结果消息")
    model: str = Field(..., description="使用的模型")
    response_preview: str = Field(..., description="响应预览")
    tokens_used: int = Field(0, description="使用的token数")
