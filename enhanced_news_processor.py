#!/usr/bin/env python3
"""
增强的新闻处理模块 v3.0：多维聚合 + 先聚合后排序 + 显示所有类别
"""

import re
from typing import List, Dict, Tuple
from datetime import datetime, timedelta
import hashlib
from difflib import SequenceMatcher
from collections import defaultdict

class NewsProcessor:
    def __init__(self, openai_client=None):
        self.openai_client = openai_client
        
        # 重要性关键词权重
        self.importance_keywords = {
            'high': ['breakthrough', 'launch', 'release', 'announce', 'funding', 
                    'acquisition', 'ipo', 'regulation', 'ban', 'partnership', 'collaboration'],
            'medium': ['update', 'improve', 'feature', 'research', 'study', 'analysis'],
            'low': ['opinion', 'review', 'interview', 'tutorial', 'guide']
        }
        
        # 权威源权重
        self.source_weights = {
            'openai.com': 1.0,
            'ai.googleblog.com': 1.0,
            'deepmind.google': 0.95,
            'bair.berkeley.edu': 0.9,
            'machinelearning.apple.com': 0.9,
            'technologyreview.com': 0.9,
            'blogs.nvidia.com': 0.8,
            'jiqizhixin.com': 0.85,
            'venturebeat.com': 0.7,
            'techcrunch.com': 0.7,
            'towardsdatascience.com': 0.6,
            'machinelearningmastery.com': 0.6,
            'kdnuggets.com': 0.6,
        }
        
        # 公司关键词映射
        self.company_keywords = {
            'OpenAI': ['openai', 'gpt', 'chatgpt', 'dall-e', 'sora'],
            'Meta': ['meta', 'facebook', 'llama', 'zuckerberg'],
            'Google': ['google', 'gemini', 'bard', 'deepmind', 'alphabet'],
            'Microsoft': ['microsoft', 'copilot', 'azure', 'bing'],
            'Anthropic': ['anthropic', 'claude'],
            'NVIDIA': ['nvidia', 'cuda', 'tensor'],
            'Apple': ['apple', 'siri', 'core ml'],
            'Tesla': ['tesla', 'autopilot', 'fsd'],
            'Amazon': ['amazon', 'alexa', 'aws'],
            'DeepSeek': ['deepseek']
        }
        
        # 技术话题关键词映射
        self.topic_keywords = {
            'AI安全': ['safety', 'alignment', 'harmful', 'bias', 'ethics', 'responsible', 'risk'],
            'Scaling Law': ['scaling', 'parameters', 'compute', 'size', 'performance', 'training'],
            '多模态AI': ['multimodal', 'vision', 'image', 'video', 'speech', 'audio', 'visual'],
            '推理能力': ['reasoning', 'thinking', 'logic', 'problem solving', 'chain of thought', 'cot'],
            '开源模型': ['open source', 'open weight', 'release', 'available', 'download', 'free'],
            '商业应用': ['enterprise', 'business', 'industry', 'deployment', 'customer', 'commercial'],
            '监管政策': ['regulation', 'policy', 'government', 'law', 'compliance', 'legal']
        }
    
    def calculate_importance_score(self, article: Dict) -> float:
        """计算文章重要性得分"""
        score = 0.0
        title = article.get('title', '').lower()
        summary = article.get('summary', '').lower()
        text = f"{title} {summary}"
        
        # 1. 关键词权重
        for keyword in self.importance_keywords['high']:
            if keyword in text:
                score += 3.0
        
        for keyword in self.importance_keywords['medium']:
            if keyword in text:
                score += 1.5
        
        for keyword in self.importance_keywords['low']:
            if keyword in text:
                score += 0.5
        
        # 2. 源权重
        source = article.get('source', '').lower()
        for domain, weight in self.source_weights.items():
            if domain in source:
                score *= weight
                break
        
        # 3. 标题长度惩罚
        title_len = len(article.get('title', ''))
        if title_len > 100:
            score *= 0.8
        elif title_len < 20:
            score *= 0.9
        
        # 4. 时效性加权
        try:
            if 'published' in article:
                pub_date = article['published']
                if isinstance(pub_date, str):
                    hours_old = 1
                else:
                    now = datetime.now().date()
                    hours_old = (now - pub_date).days * 24
                
                if hours_old <= 24:
                    score *= 1.2
                elif hours_old <= 72:
                    score *= 1.0
                else:
                    score *= 0.8
        except:
            pass
        
        return score
    
    def extract_content_fingerprint(self, article: Dict) -> str:
        """提取内容指纹用于去重"""
        title = article.get('title', '')
        summary = article.get('summary', '')
        
        text = f"{title} {summary}".lower()
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text)
        
        words = text.split()
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
        keywords = [w for w in words if len(w) > 3 and w not in stop_words]
        
        key_text = ' '.join(sorted(keywords[:10]))
        return hashlib.md5(key_text.encode()).hexdigest()[:12]
    
    def calculate_similarity(self, article1: Dict, article2: Dict) -> float:
        """计算两篇文章的相似度"""
        title1 = article1.get('title', '')
        title2 = article2.get('title', '')
        
        title_sim = SequenceMatcher(None, title1.lower(), title2.lower()).ratio()
        
        fp1 = self.extract_content_fingerprint(article1)
        fp2 = self.extract_content_fingerprint(article2)
        fp_sim = 1.0 if fp1 == fp2 else 0.0
        
        return max(title_sim, fp_sim)
    
    def deduplicate_articles(self, articles: List[Dict], similarity_threshold: float = 0.7) -> List[Dict]:
        """去重文章，保留最高质量的版本"""
        if not articles:
            return []
        
        articles_with_scores = []
        for article in articles:
            score = self.calculate_importance_score(article)
            articles_with_scores.append((article, score))
        
        articles_with_scores.sort(key=lambda x: x[1], reverse=True)
        
        unique_articles = []
        for current_article, current_score in articles_with_scores:
            is_duplicate = False
            
            for existing_article in unique_articles:
                similarity = self.calculate_similarity(current_article, existing_article)
                if similarity >= similarity_threshold:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_articles.append(current_article)
        
        return unique_articles
    
    def classify_article(self, article: Dict) -> Tuple[str, str]:
        """将文章分类为公司或话题，返回(类型, 分类名)"""
        title = article.get('title', '').lower()
        summary = article.get('summary', '').lower()
        text = f"{title} {summary}"
        
        # 优先按公司分类
        best_company = None
        max_company_matches = 0
        
        for company, keywords in self.company_keywords.items():
            matches = sum(1 for keyword in keywords if keyword in text)
            if matches > max_company_matches:
                max_company_matches = matches
                best_company = company
        
        if max_company_matches >= 1:  # 至少匹配1个关键词
            return "company", best_company
        
        # 其次按话题分类
        best_topic = None
        max_topic_matches = 0
        
        for topic, keywords in self.topic_keywords.items():
            matches = sum(1 for keyword in keywords if keyword in text)
            if matches > max_topic_matches:
                max_topic_matches = matches
                best_topic = topic
        
        if max_topic_matches >= 1:  # 至少匹配1个关键词
            return "topic", best_topic
        
        return "other", "其他"
    
    def group_articles_multidimensional(self, articles: List[Dict]) -> Dict[str, Dict[str, List[Dict]]]:
        """多维度分组文章：公司、话题、其他"""
        groups = {
            "company": defaultdict(list),
            "topic": defaultdict(list),
            "other": defaultdict(list)
        }
        
        for article in articles:
            article_type, category = self.classify_article(article)
            groups[article_type][category].append(article)
        
        return groups
    
    def generate_category_summary(self, category_name: str, articles: List[Dict]) -> str:
        """使用LLM为一个类别生成总体摘要"""
        if not self.openai_client or len(articles) <= 1:
            return f"{category_name}相关动态。"
        
        # 准备文章内容
        articles_content = ""
        for i, article in enumerate(articles, 1):
            title = article.get('title', '')
            summary = article.get('summary', '')[:200]
            articles_content += f"{i}. {title}\n   {summary}\n\n"
        
        # 基础token分配：2句话 + 每篇文章1句
        base_tokens = 100  # 2句话约100 tokens
        per_article_tokens = 30  # 每篇文章额外30 tokens
        max_tokens = base_tokens + len(articles) * per_article_tokens
        
        prompt = f"""请为以下{category_name}相关的{len(articles)}篇AI新闻生成一个总体摘要：

{articles_content}

要求：
1. 开头用2句话概述{category_name}的整体动态和趋势
2. 每篇额外文章给你1句话的配额来补充细节
3. 总长度约{len(articles) * 25 + 50}字
4. 专注于关键信息和趋势，避免重复

直接输出摘要，不要其他说明："""
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.1,
                seed=42
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"生成{category_name}摘要失败: {e}")
            return f"{category_name}包含{len(articles)}条相关动态。"
    
    def create_aggregated_category(self, category_type: str, category_name: str, articles: List[Dict]) -> Dict:
        """创建聚合类别"""
        if len(articles) == 1:
            # 单篇文章不聚合
            article = articles[0]
            article['_importance_score'] = self.calculate_importance_score(article)
            return article
        
        # 类别内部按重要性排序
        articles_with_scores = [(article, self.calculate_importance_score(article)) 
                               for article in articles]
        articles_with_scores.sort(key=lambda x: x[1], reverse=True)
        sorted_articles = [article for article, _ in articles_with_scores]
        
        # 生成类别总体摘要
        category_summary = self.generate_category_summary(category_name, sorted_articles)
        
        # 计算类别重要性（取最高分文章的分数）
        category_score = max(score for _, score in articles_with_scores)
        
        # 构建聚合对象
        main_article = sorted_articles[0]  # 最重要的文章
        
        aggregated = {
            'title': f"{category_name}动态汇总 ({len(articles)}条)",
            'summary': category_summary,
            'url': main_article.get('url', ''),
            'source': f"聚合自{len(articles)}个来源",
            'published': main_article.get('published', ''),
            'is_aggregated': True,
            'category_type': category_type,
            'category_name': category_name,
            'articles': sorted_articles,  # 按重要性排序的文章列表
            '_importance_score': category_score * 1.1  # 聚合加权
        }
        
        return aggregated
    
    def process_articles(self, raw_articles: List[Dict]) -> Tuple[List[Dict], Dict]:
        """主处理流程：去重 → 多维聚合 → 类别排序 → 返回所有类别"""
        if not raw_articles:
            return [], {}
        
        stats = {
            'total_fetched': len(raw_articles),
            'after_dedup': 0,
            'categories_created': 0,
            'company_categories': 0,
            'topic_categories': 0,
            'other_categories': 0,
            'duplicate_rate': 0.0
        }
        
        # 1. 去重
        unique_articles = self.deduplicate_articles(raw_articles)
        stats['after_dedup'] = len(unique_articles)
        
        # 2. 多维度分组
        grouped = self.group_articles_multidimensional(unique_articles)
        
        # 3. 创建聚合类别
        all_categories = []
        
        # 处理公司类别
        for company, articles in grouped["company"].items():
            if len(articles) >= 2:  # 至少2篇才聚合
                category = self.create_aggregated_category("company", company, articles)
                all_categories.append(category)
                stats['company_categories'] += 1
            else:
                # 单篇直接加入
                for article in articles:
                    article['_importance_score'] = self.calculate_importance_score(article)
                    all_categories.append(article)
        
        # 处理话题类别
        for topic, articles in grouped["topic"].items():
            if len(articles) >= 2:  # 至少2篇才聚合
                category = self.create_aggregated_category("topic", topic, articles)
                all_categories.append(category)
                stats['topic_categories'] += 1
            else:
                # 单篇直接加入
                for article in articles:
                    article['_importance_score'] = self.calculate_importance_score(article)
                    all_categories.append(article)
        
        # 处理其他类别（不聚合，单独展示）
        for article in grouped["other"]["其他"]:
            article['_importance_score'] = self.calculate_importance_score(article)
            all_categories.append(article)
            stats['other_categories'] += 1
        
        # 4. 按重要性排序所有类别
        all_categories.sort(key=lambda x: x.get('_importance_score', 0), reverse=True)
        
        # 5. 统计信息
        stats['categories_created'] = len(all_categories)
        if stats['total_fetched'] > 0:
            stats['duplicate_rate'] = round(
                (stats['total_fetched'] - stats['after_dedup']) / stats['total_fetched'] * 100, 1
            )
        
        return all_categories, stats