#!/usr/bin/env python3
"""
AI新闻摘要 - Gradio Web界面版本
在CLI版本基础上添加Web界面，20行代码搞定
"""

import gradio as gr
from ai_news_digest import AINewsDigest
import os
from dotenv import load_dotenv

load_dotenv()

def generate_digest(force_regenerate=False):
    """Web界面生成摘要函数"""
    try:
        digest = AINewsDigest()
        
        # 捕获输出
        import io
        import contextlib
        
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            digest.run_daily_digest(force_regenerate=force_regenerate)
        
        output = f.getvalue()
        
        # 获取摘要内容
        if digest.digest_exists_today():
            import sqlite3
            from datetime import date
            
            conn = sqlite3.connect(digest.db.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT content FROM daily_digest WHERE digest_date = ?", (date.today(),))
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return result[0], output
        
        return "生成失败", output
        
    except Exception as e:
        return f"错误: {str(e)}", ""

def show_history(days=7):
    """显示历史摘要"""
    try:
        digest = AINewsDigest()
        
        import io
        import contextlib
        
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            digest.show_history(days=days)
        
        return f.getvalue()
    except Exception as e:
        return f"错误: {str(e)}"

def show_stats():
    """显示统计信息"""
    try:
        digest = AINewsDigest()
        
        import io
        import contextlib
        
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            digest.show_stats()
        
        return f.getvalue()
    except Exception as e:
        return f"错误: {str(e)}"

# 创建Gradio界面
with gr.Blocks(title="AI新闻摘要", theme=gr.themes.Soft()) as app:
    gr.Markdown("# AI新闻摘要工具")
    gr.Markdown("每日AI新闻自动摘要生成")
    
    with gr.Tab("今日摘要"):
        with gr.Row():
            force_btn = gr.Checkbox(label="强制重新生成", value=False)
            generate_btn = gr.Button("生成摘要", variant="primary")
        
        digest_output = gr.Textbox(
            label="今日摘要", 
            lines=20, 
            max_lines=30,
            show_copy_button=True
        )
        
        log_output = gr.Textbox(
            label="执行日志", 
            lines=5,
            show_copy_button=True
        )
        
        generate_btn.click(
            fn=generate_digest,
            inputs=[force_btn],
            outputs=[digest_output, log_output]
        )
    
    with gr.Tab("历史记录"):
        with gr.Row():
            days_input = gr.Number(label="查看天数", value=7, minimum=1, maximum=30)
            history_btn = gr.Button("查看历史")
        
        history_output = gr.Textbox(
            label="历史摘要", 
            lines=25,
            show_copy_button=True
        )
        
        history_btn.click(
            fn=show_history,
            inputs=[days_input],
            outputs=[history_output]
        )
    
    with gr.Tab("统计信息"):
        stats_btn = gr.Button("刷新统计")
        stats_output = gr.Textbox(
            label="数据统计", 
            lines=15,
            show_copy_button=True
        )
        
        stats_btn.click(
            fn=show_stats,
            inputs=[],
            outputs=[stats_output]
        )
        
        # 页面加载时自动显示统计
        app.load(fn=show_stats, outputs=[stats_output])

if __name__ == "__main__":
    # 检查API key
    if not os.getenv("OPENAI_API_KEY"):
        print("错误: 未找到OPENAI_API_KEY环境变量")
        print("请创建.env文件并设置API key")
        exit(1)
    
    app.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False  # 设为True可获得公网链接
    )