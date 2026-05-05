#!/usr/bin/env python3
"""
生成美国大学新闻简报
从JSON数据生成HTML格式的简报（支持中英双语、锚点导航）
"""

import json
import sys
from datetime import datetime, timezone

# 大学配色
UNI_COLORS = {
    'uiuc': '#E84A27',
    'mit': '#A31F34',
    'harvard': '#A51C30',
    'stanford': '#8C1515',
    'cornell': '#B31B1B',
    'berkeley': '#FDB515'
}

def generate_brief(data, settings=None):
    """生成HTML简报（支持中英双语、锚点导航）"""
    if settings is None:
        settings = {}
    
    language = settings.get('language', 'bilingual')
    include_abstract = settings.get('includeAbstract', True)
    
    lines = []
    
    # 标题
    fetch_time = datetime.fromisoformat(data['fetchTime'].replace('Z', '+00:00'))
    
    if language == 'bilingual':
        time_str_zh = fetch_time.strftime('%Y年%m月%d日')
        time_str_en = fetch_time.strftime('%B %d, %Y')
        lines.append(f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
h1 {{ color: #333; border-bottom: 2px solid #0066cc; padding-bottom: 10px; }}
h2 {{ color: #333; margin-top: 30px; }}
.news-item {{ margin: 20px 0; padding: 15px; background: #f9f9f9; border-radius: 8px; border-left: 4px solid #0066cc; }}
.news-title {{ font-size: 16px; font-weight: bold; color: #222; margin: 0 0 8px 0; }}
.news-meta {{ font-size: 12px; color: #888; margin-bottom: 8px; }}
.news-desc {{ font-size: 14px; color: #444; line-height: 1.6; margin-bottom: 10px; }}
.news-link {{ display: inline-block; font-size: 13px; color: #0066cc; text-decoration: none; }}
.news-link:hover {{ text-decoration: underline; }}
.nav-container {{ text-align: center; margin: 25px 0; padding: 15px; background: #f0f4f8; border-radius: 8px; }}
.nav-btn {{ display: inline-block; padding: 10px 18px; margin: 5px; color: white; text-decoration: none; border-radius: 20px; font-size: 14px; font-weight: 500; }}
.footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #888; font-size: 12px; text-align: center; }}
.zh-summary {{ background: #e8f5e9; border-radius: 6px; padding: 10px 14px; margin-top: 10px; color: #2e7d32; font-size: 14px; line-height: 1.6; }}
</style>
</head>
<body>
<h1>📰 美国大学新闻简报 | US University News Brief</h1>
<p style="text-align: center; color: #666; font-size: 15px;">
<strong>{time_str_zh}</strong> | <strong>{time_str_en}</strong> | 共 {data.get('totalItems', 0)} 条更新 / {data.get('totalItems', 0)} updates
</p>
""")
    else:
        time_str = fetch_time.strftime('%B %d, %Y')
        lines.append(f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
h1 {{ color: #333; border-bottom: 2px solid #0066cc; padding-bottom: 10px; }}
h2 {{ color: #333; margin-top: 30px; }}
.news-item {{ margin: 20px 0; padding: 15px; background: #f9f9f9; border-radius: 8px; border-left: 4px solid #0066cc; }}
.news-title {{ font-size: 16px; font-weight: bold; color: #222; margin: 0 0 8px 0; }}
.news-meta {{ font-size: 12px; color: #888; margin-bottom: 8px; }}
.news-desc {{ font-size: 14px; color: #444; line-height: 1.6; margin-bottom: 10px; }}
.news-link {{ display: inline-block; font-size: 13px; color: #0066cc; text-decoration: none; }}
.news-link:hover {{ text-decoration: underline; }}
.nav-container {{ text-align: center; margin: 25px 0; padding: 15px; background: #f0f4f8; border-radius: 8px; }}
.nav-btn {{ display: inline-block; padding: 10px 18px; margin: 5px; color: white; text-decoration: none; border-radius: 20px; font-size: 14px; font-weight: 500; }}
.footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #888; font-size: 12px; text-align: center; }}
</style>
</head>
<body>
<h1>📰 US University News Brief</h1>
<p style="text-align: center; color: #666; font-size: 15px;">
<strong>{time_str}</strong> | {data.get('totalItems', 0)} updates
</p>
""")
    
    # 导航按钮（按实际有新闻的大学）
    lines.append('<div class="nav-container">')
    lines.append('<p style="margin: 0 0 10px 0; color: #666;">📍 快速导航 / Quick Navigation</p>')
    
    universities_with_news = []
    for uni_id, uni_data in data.get('universities', {}).items():
        if uni_data.get('count', 0) > 0:
            universities_with_news.append((uni_id, uni_data.get('shortName', uni_id)))
    
    for uni_id, short_name in universities_with_news:
        color = UNI_COLORS.get(uni_id, '#0066cc')
        lines.append(f'<a href="#{uni_id}" class="nav-btn" style="background: {color};">{short_name}</a>')
    
    lines.append('</div>')
    
    # 各大学新闻
    for uni_id, uni_data in data.get('universities', {}).items():
        short_name = uni_data.get('shortName', uni_id)
        items = uni_data.get('items', [])
        count = uni_data.get('count', 0)
        
        if count == 0:
            continue
        
        color = UNI_COLORS.get(uni_id, '#0066cc')
        
        # 大学标题（带锚点）
        if language == 'bilingual':
            lines.append(f'<h2 id="{uni_id}" style="border-left: 5px solid {color}; padding-left: 15px;">🏛️ {short_name} <small style="color: #888; font-weight: normal;">({count} 条更新 / {count} updates)</small></h2>')
        else:
            lines.append(f'<h2 id="{uni_id}" style="border-left: 5px solid {color}; padding-left: 15px;">🏛️ {short_name} <small style="color: #888; font-weight: normal;">({count} updates)</small></h2>')
        
        # 新闻条目
        for idx, item in enumerate(items, 1):
            title = item.get('title', 'No title')
            link = item.get('link', '')
            description = item.get('description', '')
            pub_date = item.get('pubDate', '')
            feed_name = item.get('feedName', '')
            
            # 格式化日期
            time_display = ''
            if pub_date:
                try:
                    dt = datetime.fromisoformat(pub_date.replace('Z', '+00:00'))
                    time_display = dt.strftime('%m/%d')
                except:
                    time_display = pub_date[:10] if len(pub_date) >= 10 else ''
            
            lines.append('<div class="news-item">')
            
            # 标题
            lines.append(f'<p class="news-title">{idx}. {title}</p>')
            
            # 元信息
            meta_parts = []
            if time_display:
                meta_parts.append(time_display)
            if feed_name and feed_name not in ['News', 'MIT News', 'Harvard Gazette', 'Berkeley News']:
                meta_parts.append(feed_name)
            if meta_parts:
                lines.append(f'<p class="news-meta">{" · ".join(meta_parts)}</p>')
            
            # 摘要
            if include_abstract and description:
                desc = description[:400] + ('...' if len(description) > 400 else '')
                lines.append(f'<p class="news-desc">{desc}</p>')
            
            # 中文摘要（绿色背景框，放在查看原文之前）
            zh_summary = item.get('zhSummary', '')
            if zh_summary:
                lines.append(f'<div class="zh-summary">📌 {zh_summary}</div>')
            
            # 链接（放最后，可点击的"查看原文"）
            if link:
                lines.append(f'<a href="{link}" class="news-link" target="_blank">🔗 查看原文 / Read More →</a>')
            
            lines.append('</div>')
    
    # 底部
    lines.append('<div class="footer">')
    if language == 'bilingual':
        lines.append('由 OpenClaw 自动生成 | Generated by OpenClaw')
    else:
        lines.append('Generated by OpenClaw')
    lines.append('</div>')
    
    lines.append('</body></html>')
    
    return '\n'.join(lines)

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python generate_brief.py <data.json>", file=sys.stderr)
        sys.exit(1)
    
    data_path = sys.argv[1]
    settings_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # 读取数据
    try:
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"数据文件读取错误: {e}", file=sys.stderr)
        sys.exit(1)
    
    # 读取设置
    settings = {}
    if settings_path:
        try:
            with open(settings_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                settings = config.get('settings', {})
        except:
            pass
    
    # 生成简报
    brief = generate_brief(data, settings)
    print(brief)

if __name__ == '__main__':
    main()
