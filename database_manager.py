#!/usr/bin/env python3
"""
分表数据库管理器
支持原始文章和聚合类别的分别存储
"""

import sqlite3
import json
from typing import List, Dict, Tuple, Optional
from datetime import date, datetime

class DatabaseManager:
    def __init__(self, db_path: str = "ai_news.db"):
        self.db_path = db_path
        self.setup_database()
    
    def setup_database(self):
        """创建分表数据库结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 原始文章表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS raw_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                url TEXT UNIQUE,
                summary TEXT,
                source TEXT,
                published DATE,
                importance_score FLOAT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 聚合类别表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS aggregated_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_type TEXT NOT NULL,  -- company/topic/other
                category_name TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT,
                url TEXT,  -- 主要链接
                source TEXT,
                published DATE,
                importance_score FLOAT,
                article_count INTEGER,
                is_aggregated BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 类别-文章关联表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS category_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER,
                article_id INTEGER,
                position INTEGER,  -- 在类别中的重要性排序
                FOREIGN KEY (category_id) REFERENCES aggregated_categories(id),
                FOREIGN KEY (article_id) REFERENCES raw_articles(id)
            )
        ''')
        
        # 每日摘要表（保持不变）
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_digest (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                digest_date DATE UNIQUE,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_articles_date ON raw_articles(published)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_categories_date ON aggregated_categories(published)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_categories_type ON aggregated_categories(category_type, category_name)')
        
        conn.commit()
        conn.close()
    
    def save_raw_articles(self, articles: List[Dict]) -> List[int]:
        """保存原始文章，返回文章ID列表"""
        if not articles:
            return []
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        article_ids = []
        for article in articles:
            try:
                cursor.execute('''
                    INSERT OR IGNORE INTO raw_articles 
                    (title, url, summary, source, published, importance_score)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    article.get('title', ''),
                    article.get('url', ''),
                    article.get('summary', ''),
                    article.get('source', ''),
                    article.get('published', date.today()),
                    article.get('_importance_score', 0.0)
                ))
                
                if cursor.rowcount > 0:  # 新插入的记录
                    article_ids.append(cursor.lastrowid)
                else:  # 已存在的记录，获取ID
                    cursor.execute('SELECT id FROM raw_articles WHERE url = ?', 
                                 (article.get('url', ''),))
                    result = cursor.fetchone()
                    if result:
                        article_ids.append(result[0])
                        
            except Exception as e:
                print(f"保存文章失败: {article.get('title', 'Unknown')} - {e}")
        
        conn.commit()
        conn.close()
        return article_ids
    
    def save_aggregated_category(self, category: Dict, article_ids: List[int]) -> int:
        """保存聚合类别，返回类别ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 保存类别主记录
        cursor.execute('''
            INSERT INTO aggregated_categories 
            (category_type, category_name, title, summary, url, source, 
             published, importance_score, article_count, is_aggregated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            category.get('category_type', 'other'),
            category.get('category_name', ''),
            category.get('title', ''),
            category.get('summary', ''),
            category.get('url', ''),
            category.get('source', ''),
            category.get('published', date.today()),
            category.get('_importance_score', 0.0),
            len(article_ids),
            category.get('is_aggregated', False)
        ))
        
        category_id = cursor.lastrowid
        
        # 保存类别-文章关联
        for position, article_id in enumerate(article_ids):
            cursor.execute('''
                INSERT INTO category_articles (category_id, article_id, position)
                VALUES (?, ?, ?)
            ''', (category_id, article_id, position))
        
        conn.commit()
        conn.close()
        return category_id
    
    def save_processed_data(self, categories: List[Dict]) -> Dict:
        """保存处理后的所有数据（原始文章+聚合类别）"""
        stats = {
            'raw_articles_saved': 0,
            'categories_saved': 0,
            'individual_articles_saved': 0
        }
        
        for category in categories:
            if category.get('is_aggregated'):
                # 聚合类别：先保存原始文章，再保存聚合记录
                raw_articles = category.get('articles', [])
                article_ids = self.save_raw_articles(raw_articles)
                stats['raw_articles_saved'] += len(article_ids)
                
                if article_ids:
                    self.save_aggregated_category(category, article_ids)
                    stats['categories_saved'] += 1
            else:
                # 单篇文章：直接保存为原始文章
                article_ids = self.save_raw_articles([category])
                stats['individual_articles_saved'] += len(article_ids)
        
        return stats
    
    def get_today_categories(self) -> List[Dict]:
        """获取今天的聚合类别（重构后的完整数据）"""
        today = date.today()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 获取聚合类别
        cursor.execute('''
            SELECT id, category_type, category_name, title, summary, url, 
                   source, importance_score, article_count, is_aggregated
            FROM aggregated_categories 
            WHERE published = ?
            ORDER BY importance_score DESC
        ''', (today,))
        
        categories = []
        for row in cursor.fetchall():
            category_id, cat_type, cat_name, title, summary, url, source, score, count, is_agg = row
            
            category = {
                'id': category_id,
                'category_type': cat_type,
                'category_name': cat_name,
                'title': title,
                'summary': summary,
                'url': url,
                'source': source,
                '_importance_score': score,
                'is_aggregated': bool(is_agg),
                'articles': []
            }
            
            # 获取关联的原始文章
            if is_agg:
                cursor.execute('''
                    SELECT ra.id, ra.title, ra.url, ra.summary, ra.source, ra.importance_score
                    FROM raw_articles ra
                    JOIN category_articles ca ON ra.id = ca.article_id
                    WHERE ca.category_id = ?
                    ORDER BY ca.position
                ''', (category_id,))
                
                for article_row in cursor.fetchall():
                    article = {
                        'id': article_row[0],
                        'title': article_row[1],
                        'url': article_row[2],
                        'summary': article_row[3],
                        'source': article_row[4],
                        '_importance_score': article_row[5]
                    }
                    category['articles'].append(article)
            
            categories.append(category)
        
        # 获取今天的单篇文章（不属于任何聚合类别的）
        cursor.execute('''
            SELECT ra.id, ra.title, ra.url, ra.summary, ra.source, ra.importance_score
            FROM raw_articles ra
            WHERE ra.published = ?
            AND ra.id NOT IN (
                SELECT DISTINCT ca.article_id 
                FROM category_articles ca
                JOIN aggregated_categories ac ON ca.category_id = ac.id
                WHERE ac.published = ?
            )
            ORDER BY ra.importance_score DESC
        ''', (today, today))
        
        for row in cursor.fetchall():
            individual_article = {
                'id': row[0],
                'title': row[1],
                'url': row[2],
                'summary': row[3],
                'source': row[4],
                '_importance_score': row[5],
                'is_aggregated': False
            }
            categories.append(individual_article)
        
        conn.close()
        
        # 最终按重要性排序
        categories.sort(key=lambda x: x.get('_importance_score', 0), reverse=True)
        return categories
    
    def clear_today_data(self):
        """清理今天的所有数据"""
        today = date.today()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 删除今天的类别-文章关联
        cursor.execute('''
            DELETE FROM category_articles 
            WHERE category_id IN (
                SELECT id FROM aggregated_categories WHERE published = ?
            )
        ''', (today,))
        
        # 删除今天的聚合类别
        cursor.execute("DELETE FROM aggregated_categories WHERE published = ?", (today,))
        categories_deleted = cursor.rowcount
        
        # 删除今天的原始文章
        cursor.execute("DELETE FROM raw_articles WHERE published = ?", (today,))
        articles_deleted = cursor.rowcount
        
        # 删除今天的摘要
        cursor.execute("DELETE FROM daily_digest WHERE digest_date = ?", (today,))
        digest_deleted = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        print(f"清理今日数据: 删除{articles_deleted}篇文章, {categories_deleted}个类别, {digest_deleted}份摘要")
    
    def get_stats(self) -> Dict:
        """获取数据库统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 总文章数
        cursor.execute("SELECT COUNT(*) FROM raw_articles")
        total_articles = cursor.fetchone()[0]
        
        # 总类别数
        cursor.execute("SELECT COUNT(*) FROM aggregated_categories")
        total_categories = cursor.fetchone()[0]
        
        # 总摘要数
        cursor.execute("SELECT COUNT(*) FROM daily_digest")
        total_digests = cursor.fetchone()[0]
        
        # 今天的统计
        today = date.today()
        cursor.execute("SELECT COUNT(*) FROM raw_articles WHERE published = ?", (today,))
        today_articles = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM aggregated_categories WHERE published = ?", (today,))
        today_categories = cursor.fetchone()[0]
        
        # 按类别类型统计
        cursor.execute('''
            SELECT category_type, COUNT(*) 
            FROM aggregated_categories 
            WHERE published = ?
            GROUP BY category_type
        ''', (today,))
        
        category_breakdown = dict(cursor.fetchall())
        
        conn.close()
        
        return {
            'total_articles': total_articles,
            'total_categories': total_categories,
            'total_digests': total_digests,
            'today_articles': today_articles,
            'today_categories': today_categories,
            'category_breakdown': category_breakdown
        }