from __future__ import annotations

from typing import Any


def build_rewrite_prompt(
    title: str,
    body: str,
    platform: str,
    content_type: str,
    issues: list[str],
    keywords: list[str] | None = None,
) -> tuple[str, str]:
    platform_guides: dict[str, str] = {
        "douyin": "抖音平台注重短视频内容，需要吸引人的开场、紧凑的节奏和明确的行动召唤。",
        "xiaohongshu": "小红书平台注重种草分享，需要真实体验感、emoji表情和话题标签。",
        "wechat": "微信公众号注重深度内容，需要结构清晰、专业可信和引导互动。",
        "baijiahao": "百家号注重搜索优化，需要标题吸引、关键词布局和内容质量。",
        "shipinhao": "视频号注重社交传播，需要情感共鸣、简洁表达和互动引导。",
    }

    content_type_guides: dict[str, str] = {
        "copywriting": "文案类内容需要注重文字表达的流畅性和感染力。",
        "video_script": "视频脚本类内容需要注重视觉呈现和节奏把控，包含画面描述和旁白设计。",
    }

    system_prompt = f"""你是一个专业的内容改写专家，擅长根据平台特性和审核要求优化内容。

平台指南：{platform_guides.get(platform, "根据平台特性优化内容")}
内容类型：{content_type_guides.get(content_type, "优化内容表达")}

【核心改写标准 - 必须达到90分以上】

一、标题优化（必须满足）：
1. 标题前5个字必须包含核心关键词
2. 标题必须包含价值/结果描述词（如：学会、搞定、解决、提升、掌握）
3. 标题使用情感刺激词（正面：惊喜、必备、逆袭；负面：避坑、警惕、别再）
4. 标题避免关键词堆砌，重复词密度<20%
5. 标题字数控制在15-25字

二、正文优化（必须满足）：
1. 前100字必须设置钩子句，吸引读者继续阅读
2. 正文必须包含结构化元素：分点列表、数字序号、问答形式
3. 关键词自然植入3-5次，密度控制在3%-5%
4. 正文必须包含具体数据/案例（如：提升30%、节省2小时、覆盖100万用户）
5. 结尾必须有明确的行动召唤（建议收藏、点赞关注、评论区留言）
6. 前3段内必须给出解决方案或核心价值

三、安全规范（一票否决项，必须避免）：
1. 禁止使用广告法禁用词：最、第一、绝对、唯一、顶级、极致、完美
2. 禁止使用导流词：加V、私信我、扫码加、联系方式
3. 关键词密度不得超过8%
4. 避免纯AI痕迹，需要加入个人观点、真实体验

四、GEO优化（提升AI引用率）：
1. 首段前60字必须包含核心答案
2. 使用问答式小标题（如："如何提升流量？"）
3. 每500字至少包含3个具体数据
4. 避免模糊表达（很多、大约、大概），使用精确数字

改写要求：
1. 保持原文的核心信息和意图
2. 修复以下问题：{chr(10).join(f'- {issue}' for issue in issues)}
3. 符合目标平台的内容风格
4. 语言自然流畅，避免机器感
5. 必须达到上述所有标准"""

    if keywords:
        system_prompt += f"\n6. 核心关键词：{', '.join(keywords)}（必须出现在标题前5字和正文3-5次）"

    user_prompt = f"""请根据上述要求改写以下内容，确保改写后得分达到90分以上：

标题：
{title}

正文：
{body}

请返回JSON格式：
{{
    "title": "改写后的标题（前5字含核心关键词，15-25字，含价值词和情感词）",
    "body": "改写后的正文（含钩子句、结构化元素、具体数据、行动召唤）",
    "changes": ["修改说明1：具体说明改了什么", "修改说明2：为什么这样改"]
}}"""

    return system_prompt, user_prompt


def build_keyword_prompt(
    topic: str,
    platform: str,
    industry: str | None = None,
    count: int = 10,
) -> tuple[str, str]:
    platform_keyword_tips: dict[str, str] = {
        "douyin": "抖音关键词需要简短有力、易于搜索，注重热点词和话题标签。",
        "xiaohongshu": "小红书关键词需要种草感强、话题度高，善用长尾词和场景词。",
        "wechat": "微信关键词需要精准匹配、搜索友好，注重专业词和热点词。",
        "baijiahao": "百家号关键词需要SEO优化、流量导向，注重搜索热词和行业词。",
        "shipinhao": "视频号关键词需要社交属性、传播性强，注重话题词和情感词。",
    }

    system_prompt = f"""你是一个{platform}平台的关键词专家，擅长挖掘高价值关键词。

平台关键词特点：{platform_keyword_tips.get(platform, "选择搜索量高、竞争度适中的关键词")}"""

    if industry:
        industry_keywords: dict[str, list[str]] = {
            "local_life": ["探店", "打卡", "攻略", "测评", "推荐"],
            "beauty": ["护肤", "美妆", "测评", "教程", "种草"],
            "education": ["学习", "课程", "备考", "技巧", "干货"],
            "travel": ["攻略", "景点", "旅行", "打卡", "路线"],
            "ecommerce": ["开箱", "测评", "推荐", "好物", "性价比"],
        }
        industry_examples = industry_keywords.get(industry, [])
        if industry_examples:
            system_prompt += f"\n行业常用关键词示例：{', '.join(industry_examples)}"

    user_prompt = f"""请为以下主题推荐{count}个适合{platform}平台的关键词：

主题：{topic}

请返回JSON格式：
{{
    "keywords": ["关键词1", "关键词2", ...],
    "hot_keywords": ["热门关键词1", "热门关键词2", ...],
    "long_tail_keywords": ["长尾关键词1", "长尾关键词2", ...],
    "geo_keywords": ["地理关键词1", "地理关键词2", ...]
}}"""

    return system_prompt, user_prompt


def build_ai_detect_prompt(content: str) -> tuple[str, str]:
    system_prompt = """你是一个AI内容检测专家，能够准确识别文本是否由AI生成。

分析维度：
1. 语言风格：AI生成的文本往往过于流畅、缺乏个性
2. 结构特征：AI生成的文本结构过于规整、段落长度相近
3. 用词特点：AI生成的文本可能使用重复的过渡词、缺乏口语化表达
4. 情感表达：AI生成的文本情感表达较为平淡、缺乏真实感
5. 创意程度：AI生成的文本创意有限、常见套路较多

请给出0-100的AI生成概率分数，分数越高表示越可能是AI生成。"""

    user_prompt = f"""请分析以下内容的AI生成概率：

{content[:2000]}

请返回JSON格式：
{{
    "score": <0-100的整数>,
    "reasons": ["原因1", "原因2", "原因3"],
    "suggestions": ["改进建议1", "改进建议2"]
}}"""

    return system_prompt, user_prompt


def build_audit_analysis_prompt(
    title: str,
    body: str,
    platform: str,
    content_type: str,
    audit_result: dict[str, Any],
) -> tuple[str, str]:
    system_prompt = f"""你是一个内容审核专家，能够深入分析内容问题并提供改进建议。

审核平台：{platform}
内容类型：{content_type}

请根据审核结果，分析内容的具体问题并给出针对性的改进建议。"""

    user_prompt = f"""请分析以下内容的审核结果：

标题：{title}

正文摘要：{body[:500]}...

审核结果：
- 综合得分：{audit_result.get('total_score', 0)}
- DSO得分：{audit_result.get('dso_score', 0)}
- SEO得分：{audit_result.get('seo_score', 0)}
- GEO得分：{audit_result.get('geo_score', 0)}
- 等级：{audit_result.get('grade', 'F')}

错误项：{audit_result.get('errors', [])}
警告项：{audit_result.get('warnings', [])}

请返回JSON格式：
{{
    "analysis": "整体分析",
    "priority_issues": ["优先修复问题1", "优先修复问题2"],
    "improvement_suggestions": ["改进建议1", "改进建议2"],
    "platform_tips": "平台专属建议"
}}"""

    return system_prompt, user_prompt
