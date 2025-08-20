#!/usr/bin/env python3
"""
RSS源配置和质量分析
用于AI新闻摘要系统的数据源管理
Version: 2.0
"""

# RSS源质量分层分析
RSS_SOURCE_ANALYSIS = {
    "tier_1_official": {
        "sources": ["OpenAI", "Google AI", "DeepMind"],
        "characteristics": "官方发布，第一手信息，权威性最高",
        "update_frequency": "周/月级别",
        "content_type": "产品发布、研究突破、官方声明",
        "reliability": "99%",
        "bias_level": "低",
        "technical_depth": "高"
    },
    
    "tier_2_research": {
        "sources": ["Berkeley BAIR", "Apple ML", "MIT Tech Review"],
        "characteristics": "学术研究，深度分析，技术前沿",
        "update_frequency": "周级别",
        "content_type": "研究论文、技术深度解析、趋势分析",
        "reliability": "95%",
        "bias_level": "低",
        "technical_depth": "极高"
    },
    
    "tier_3_industry": {
        "sources": ["NVIDIA", "VentureBeat", "TechCrunch"],
        "characteristics": "产业动态，商业分析，投资新闻",
        "update_frequency": "日级别",
        "content_type": "产品动态、融资新闻、市场分析",
        "reliability": "85%",
        "bias_level": "中",
        "technical_depth": "中"
    },
    
    "tier_4_community": {
        "sources": ["Towards Data Science", "ML Mastery", "KDnuggets"],
        "characteristics": "技术教程，实践案例，社区讨论",
        "update_frequency": "日级别",
        "content_type": "教程、案例研究、技术讨论",
        "reliability": "75%",
        "bias_level": "中",
        "technical_depth": "中等"
    }
}

# RSS URL有效性验证记录
RSS_URL_STATUS = {
    "verified_working": [
        "https://openai.com/blog/rss/",
        "https://ai.googleblog.com/feeds/posts/default",
        "https://www.jiqizhixin.com/rss",
        "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
        "https://venturebeat.com/category/ai/feed/",
        "https://techcrunch.com/category/artificial-intelligence/feed/",
        "https://towardsdatascience.com/feed",
        "https://machinelearningmastery.com/blog/feed/",
        "https://kdnuggets.com/feed"
    ],
    
    "needs_verification": [
        "https://deepmind.google/discover/blog/feed/basic/",
        "https://bair.berkeley.edu/blog/feed.xml",
        "https://machinelearning.apple.com/rss/research",
        "https://blogs.nvidia.com/blog/category/ai/feed/"
    ],
    
    "deprecated": [
        "https://www.anthropic.com/news/rss",  # 不存在
        "https://www.leiphone.com/category/ai/feed"  # 质量问题
    ]
}

# 内容质量评估标准
CONTENT_QUALITY_METRICS = {
    "high_value_keywords": [
        # 产品发布
        "announce", "launch", "release", "introduce",
        # 技术突破  
        "breakthrough", "achieve", "advance", "improve",
        # 投资和商业
        "funding", "investment", "acquisition", "partnership",
        # 研究和学术
        "research", "study", "paper", "model", "algorithm"
    ],
    
    "low_value_indicators": [
        "tutorial", "guide", "how to", "opinion", "review",
        "listicle", "prediction", "trend", "forecast"
    ],
    
    "spam_indicators": [
        "click here", "limited time", "exclusive", "secret",
        "hack", "trick", "ultimate guide", "you won't believe"
    ]
}

# 多语言支持配置
LANGUAGE_DETECTION = {
    "chinese_sources": [
        "jiqizhixin.com",
        "leiphone.com"
    ],
    "english_sources": [
        "openai.com", "ai.googleblog.com", "deepmind.google",
        "technologyreview.com", "venturebeat.com", "techcrunch.com",
        "towardsdatascience.com", "machinelearningmastery.com"
    ]
}

def get_source_tier(url: str) -> str:
    """根据URL判断源的层级"""
    for tier, data in RSS_SOURCE_ANALYSIS.items():
        for source in data["sources"]:
            if source.lower().replace(" ", "").replace("_", "") in url.lower():
                return tier
    return "tier_unknown"

def validate_rss_url(url: str) -> bool:
    """检查RSS URL是否在已验证列表中"""
    return url in RSS_URL_STATUS["verified_working"]

def get_source_reliability(url: str) -> float:
    """获取源的可靠性评分"""
    tier = get_source_tier(url)
    if tier in RSS_SOURCE_ANALYSIS:
        reliability_str = RSS_SOURCE_ANALYSIS[tier]["reliability"]
        return float(reliability_str.rstrip('%')) / 100
    return 0.5  # 默认50%

if __name__ == "__main__":
    # 测试功能
    test_urls = [
        "https://openai.com/blog/rss/",
        "https://www.jiqizhixin.com/rss",
        "https://venturebeat.com/category/ai/feed/"
    ]
    
    for url in test_urls:
        tier = get_source_tier(url)
        reliability = get_source_reliability(url)
        print(f"URL: {url}")
        print(f"Tier: {tier}")
        print(f"Reliability: {reliability:.0%}")
        print("-" * 50)