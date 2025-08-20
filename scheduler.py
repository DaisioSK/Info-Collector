#!/usr/bin/env python3
"""
AI新闻摘要 - 定时任务服务
每天SGT 09:00自动运行，生成摘要存入数据库
"""

import schedule
import time
import logging
from datetime import datetime
from ai_news_digest import AINewsDigest
from dotenv import load_dotenv
import os

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scheduler.log'),
        logging.StreamHandler()
    ]
)

load_dotenv()

def run_daily_digest():
    """定时执行的任务函数"""
    try:
        logging.info("开始执行每日AI新闻摘要任务")
        
        digest = AINewsDigest()
        
        # 检查今天是否已经生成过摘要
        if digest.digest_exists_today():
            logging.info("今日摘要已存在，跳过执行")
            return
        
        # 生成摘要
        digest.run_daily_digest()
        
        logging.info("每日摘要任务执行完成")
        
    except Exception as e:
        logging.error(f"执行任务时发生错误: {str(e)}")

def start_scheduler():
    """启动定时任务调度器"""
    
    # 检查环境变量
    if not os.getenv("OPENAI_API_KEY"):
        logging.error("未找到OPENAI_API_KEY环境变量，请检查.env文件")
        return
    
    # 设置定时任务 - 每天SGT 09:00执行
    schedule.every().day.at("09:00").do(run_daily_digest)
    
    logging.info("定时任务调度器已启动")
    logging.info("任务计划: 每天 09:00 (SGT) 执行AI新闻摘要")
    
    # 显示下次执行时间
    next_run = schedule.next_run()
    if next_run:
        logging.info(f"下次执行时间: {next_run}")
    
    # 保持运行状态
    while True:
        schedule.run_pending()
        time.sleep(60)  # 每分钟检查一次

if __name__ == "__main__":
    try:
        start_scheduler()
    except KeyboardInterrupt:
        logging.info("定时任务调度器已停止")
    except Exception as e:
        logging.error(f"调度器启动失败: {str(e)}")