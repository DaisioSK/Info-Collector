#!/usr/bin/env python3
"""
AI新闻摘要工具 v3.0
功能：多维聚合AI新闻，分表存储，结构化摘要
成本：每天约$0.10，运行时间2-3分钟
"""

import feedparser
import openai
import sqlite3
from datetime import date
import os
from typing import List, Dict
from dotenv import load_dotenv
from enhanced_news_processor import NewsProcessor
from database_manager import DatabaseManager

# 加载环境变量
load_dotenv()

# 优化的RSS数据源配置 - v3.0
RSS_FEEDS = [
    # === 顶级官方源 ===
    "https://openai.com/blog/rss/",                    # OpenAI官方
    "https://ai.googleblog.com/feeds/posts/default",   # Google AI官方
    
    # === 权威研究机构 ===
    "https://deepmind.google/discover/blog/feed/basic/", # DeepMind官方
    "https://bair.berkeley.edu/blog/feed.xml",          # Berkeley AI Research
    "https://machinelearning.apple.com/rss/research",   # Apple ML Research
    
    # === 权威媒体 ===
    "https://www.technologyreview.com/topic/artificial-intelligence/feed/", # MIT Tech Review
    "https://blogs.nvidia.com/blog/category/ai/feed/",   # NVIDIA AI Blog
    
    # === 产业媒体 ===
    "https://venturebeat.com/category/ai/feed/",         # VentureBeat AI
    "https://techcrunch.com/category/artificial-intelligence/feed/", # TechCrunch AI
    
    # === 中文优质源 ===
    "https://www.jiqizhixin.com/rss",                   # 机器之心
    
    # === 技术社区 ===
    "https://towardsdatascience.com/feed",              # Towards Data Science
    "https://machinelearningmastery.com/blog/feed/",   # ML Mastery
    "https://kdnuggets.com/feed",                       # KDnuggets
]

class AINewsDigest:
    def __init__(self):
        # 从环境变量获取API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "未找到OPENAI_API_KEY环境变量。请创建.env文件并设置：\n"
                "OPENAI_API_KEY=your_api_key_here"
            )
        
        self.client = openai.OpenAI(api_key=api_key)
        self.processor = NewsProcessor(openai_client=self.client)
        self.db = DatabaseManager()  # 使用分表数据库管理器
    
    def fetch_articles(self) -> List[Dict]:
        """抓取RSS文章（每源抓取更多，后续智能筛选）"""
        articles = []
        today = date.today()
        
        for feed_url in RSS_FEEDS:
            try:
                feed = feedparser.parse(feed_url)
                source = feed.feed.get('title', feed_url)
                
                # 每个源抓取更多文章（15篇），让后续算法有足够选择空间
                for entry in feed.entries[:15]:
                    articles.append({
                        'title': entry.title,
                        'url': entry.link,
                        'summary': entry.get('summary', '')[:500],
                        'source': source,
                        'published': today
                    })
            except Exception as e:
                print(f"抓取 {feed_url} 失败: {e}")
        
        return articles
    
    def generate_digest(self, categories: List[Dict]) -> str:
        """生成多维聚合的日报摘要"""
        if not categories:
            return "今天没有新的AI新闻。"
        
        # 分离聚合类别和单篇文章
        company_categories = []
        topic_categories = []
        individual_articles = []
        
        for item in categories:
            if item.get('is_aggregated'):
                if item.get('category_type') == 'company':
                    company_categories.append(item)
                elif item.get('category_type') == 'topic':
                    topic_categories.append(item)
            else:
                individual_articles.append(item)
        
        # 构建摘要内容
        digest_content = f"# AI新闻日报 - {date.today()}\n\n"
        
        # 公司动态部分
        if company_categories:
            digest_content += "## 🏢 AI公司动态\n\n"
            for i, category in enumerate(company_categories, 1):
                digest_content += f"### {i}. {category['category_name']}\n"
                digest_content += f"{category['summary']}\n\n"
                
                # 添加具体文章列表
                if category.get('articles'):
                    digest_content += "**具体动态：**\n"
                    for j, article in enumerate(category['articles'][:5], 1):  # 最多显示5篇
                        digest_content += f"- {article.get('title', '')} [[链接]]({article.get('url', '')})\n"
                    digest_content += "\n"
        
        # 技术话题部分
        if topic_categories:
            digest_content += "## 🔬 技术前沿\n\n"
            for i, category in enumerate(topic_categories, 1):
                digest_content += f"### {i}. {category['category_name']}\n"
                digest_content += f"{category['summary']}\n\n"
                
                # 添加具体文章列表
                if category.get('articles'):
                    digest_content += "**相关研究：**\n"
                    for j, article in enumerate(category['articles'][:5], 1):
                        digest_content += f"- {article.get('title', '')} [[链接]]({article.get('url', '')})\n"
                    digest_content += "\n"
        
        # 其他重要新闻部分
        if individual_articles:
            digest_content += "## 📰 其他重要新闻\n\n"
            for i, article in enumerate(individual_articles[:5], 1):  # 最多5篇
                digest_content += f"{i}. **{article.get('title', '')}**\n"
                digest_content += f"   {article.get('summary', '')[:200]}...\n"
                digest_content += f"   [[查看详情]]({article.get('url', '')})\n\n"
        
        # 使用GPT优化格式和语言
        prompt = f"""请优化以下AI新闻日报的格式和语言，保持结构和链接不变：

{digest_content}

要求：
1. 保持原有的markdown结构和所有链接
2. 优化语言表达，使其更流畅专业
3. 确保信息完整性
4. 保持简洁明了的风格
5. 不要删除任何链接或重要信息

直接输出优化后的内容："""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000,
                temperature=0.1,
                seed=42
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"优化摘要失败: {e}")
            return digest_content  # 返回原始版本
    
    def save_digest(self, content: str):
        """保存每日摘要到数据库"""
        today = date.today()
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO daily_digest (digest_date, content)
            VALUES (?, ?)
        ''', (today, content))
        
        conn.commit()
        conn.close()
        
        print(f"摘要已保存到数据库: {today}")
    
    def digest_exists_today(self) -> bool:
        """检查今天是否已生成摘要"""
        today = date.today()
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM daily_digest WHERE digest_date = ?", (today,))
        exists = cursor.fetchone() is not None
        conn.close()
        return exists
    
    def clear_today_data(self):
        """清理今天的数据（使用新的数据库管理器）"""
        self.db.clear_today_data()
        
    def run_daily_digest(self, force_regenerate=False):
        """运行每日摘要生成"""
        today = date.today()
        
        # 强制重新生成时清理今日数据
        if force_regenerate:
            print("强制重新生成模式，清理今日所有数据...")
            self.clear_today_data()
        
        # 检查是否已生成摘要（非强制模式）
        elif self.digest_exists_today():
            print(f"今天 ({today}) 的摘要已存在")
            print("如需重新生成，请使用: digest.run_daily_digest(force_regenerate=True)")
            
            # 显示已存在的摘要
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT content FROM daily_digest WHERE digest_date = ?", (today,))
            existing_digest = cursor.fetchone()
            conn.close()
            
            if existing_digest:
                print("\n" + "="*50)
                print("今日摘要（已缓存）:")
                print(existing_digest[0])
            return
        
        print("开始抓取AI新闻...")
        
        # 1. 抓取原始文章（每源最多15篇）
        raw_articles = self.fetch_articles()
        print(f"原始抓取到 {len(raw_articles)} 篇文章")
        
        # 2. 智能处理：去重 + 多维聚合 + 类别排序
        processed_categories, stats = self.processor.process_articles(raw_articles)
        print(f"处理结果: {stats['total_fetched']}篇 -> 去重后{stats['after_dedup']}篇 -> {stats['categories_created']}个类别")
        print(f"去重率: {stats['duplicate_rate']}%")
        print(f"类别分布: 公司{stats['company_categories']}个, 话题{stats['topic_categories']}个")
        
        # 3. 保存处理后的数据到分表数据库
        save_stats = self.db.save_processed_data(processed_categories)
        print(f"数据库保存: {save_stats['raw_articles_saved']}篇原始文章, {save_stats['categories_saved']}个聚合类别, {save_stats['individual_articles_saved']}篇单独文章")
        
        # 4. 从数据库重新读取完整的类别数据
        today_categories = self.db.get_today_categories()
        print(f"数据库中今天共有 {len(today_categories)} 个类别/文章")
        
        if not today_categories:
            print("今天没有文章，跳过摘要生成")
            return
        
        # 5. 生成摘要（使用完整的类别数据）
        print("正在生成摘要...")
        digest = self.generate_digest(today_categories)
        
        # 6. 保存摘要
        self.save_digest(digest)
        
        print("完成！摘要已缓存，今日不会重复生成")
        print("\n" + "="*50)
        print(digest)
    
    def show_history(self, days: int = 7):
        """显示历史摘要"""
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT digest_date, content, created_at 
            FROM daily_digest 
            ORDER BY digest_date DESC 
            LIMIT ?
        ''', (days,))
        
        results = cursor.fetchall()
        conn.close()
        
        if not results:
            print("没有找到历史摘要")
            return
        
        print(f"最近 {days} 天的摘要:")
        print("="*60)
        
        for digest_date, content, created_at in results:
            print(f"\n日期: {digest_date}")
            print(f"生成时间: {created_at}")
            print("-" * 40)
            print(content)
            print("="*60)
    
    def show_stats(self):
        """显示统计信息（使用新的数据库管理器）"""
        stats = self.db.get_stats()
        
        print("数据库统计信息（分表架构）")
        print("=" * 40)
        print(f"总原始文章数: {stats['total_articles']}")
        print(f"总聚合类别数: {stats['total_categories']}")
        print(f"总摘要数: {stats['total_digests']}")
        
        print(f"\n今日数据:")
        print("-" * 30)
        print(f"原始文章: {stats['today_articles']} 篇")
        print(f"聚合类别: {stats['today_categories']} 个")
        
        if stats['category_breakdown']:
            print(f"\n今日类别分布:")
            print("-" * 30)
            for cat_type, count in stats['category_breakdown'].items():
                type_name = {"company": "公司", "topic": "话题", "other": "其他"}.get(cat_type, cat_type)
                print(f"{type_name}: {count} 个")

def main():
    """主函数：处理命令行参数和路由"""
    import argparse
    
    parser = argparse.ArgumentParser(description="AI新闻摘要工具 v3.0")
    parser.add_argument(
        "action", 
        choices=["digest", "history", "stats"],
        help="操作类型：digest=生成每日摘要, history=查看历史摘要, stats=查看统计信息"
    )
    parser.add_argument(
        "--force", 
        action="store_true", 
        help="强制重新生成摘要（仅用于digest）"
    )
    parser.add_argument(
        "--days", 
        type=int, 
        default=7, 
        help="查看最近几天的历史（仅用于history）"
    )
    
    args = parser.parse_args()
    
    try:
        digest = AINewsDigest()
        
        if args.action == "digest":
            digest.run_daily_digest(force_regenerate=args.force)
        elif args.action == "history":
            digest.show_history(days=args.days)
        elif args.action == "stats":
            digest.show_stats()
            
    except ValueError as e:
        print(f"配置错误: {e}")
        print("\n请确保创建.env文件并设置正确的API key")
    except Exception as e:
        print(f"运行错误: {e}")

if __name__ == "__main__":
    main()