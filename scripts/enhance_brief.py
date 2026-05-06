#!/usr/bin/env python3
"""
为新闻简报添加中文摘要
读取HTML简报，提取每条新闻的英文标题和摘要，调用LLM生成中文简述
"""

import json
import re
import os
import sys
import urllib.request
import urllib.error

# 配置 - 使用 OpenClaw Gateway API
LLM_API_URL = os.environ.get('LLM_API_URL', 'http://127.0.0.1:28789/v1/chat/completions')
LLM_MODEL = os.environ.get('LLM_MODEL', 'openclaw/agent-9e78493f')
GATEWAY_TOKEN = os.environ.get('GATEWAY_TOKEN', '3482c0f8f70d1a4d4fa723e9413565254f72322abd51ac6f')


def generate_zh_summary(title, desc):
    """调用LLM生成中文摘要"""
    if not desc:
        desc = title
    
    prompt = f"""请为以下英文新闻生成一段50-80字的中文简述，概括核心内容，不要翻译，要概括：

标题：{title}
内容：{desc[:500]}

直接输出中文简述，不要加任何前缀或解释。"""

    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {GATEWAY_TOKEN}',
    }
    
    payload = {
        'model': LLM_MODEL,
        'messages': [
            {'role': 'user', 'content': prompt}
        ],
        'max_tokens': 200,
        'temperature': 0.3
    }
    
    try:
        req = urllib.request.Request(
            LLM_API_URL,
            data=json.dumps(payload).encode('utf-8'),
            headers=headers,
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content'].strip()
            else:
                print(f"    ⚠️ LLM返回格式异常", file=sys.stderr)
                return ''
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else ''
        print(f"    ⚠️ LLM调用失败 HTTP {e.code}: {error_body[:200]}", file=sys.stderr)
        return ''
    except Exception as e:
        print(f"    ⚠️ LLM调用失败: {e}", file=sys.stderr)
        return ''


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python enhance_brief.py <brief.html> [max_items]", file=sys.stderr)
        sys.exit(1)
    
    html_path = sys.argv[1]
    try:
        max_items = int(sys.argv[2]) if len(sys.argv) > 2 else None
    except ValueError:
        max_items = None
    
    # 从环境变量读取 API Key
    if not GATEWAY_TOKEN:
        print("❌ 缺少 GATEWAY_TOKEN 环境变量", file=sys.stderr)
        sys.exit(1)
    
    # 读取 HTML
    try:
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
    except Exception as e:
        print(f"❌ HTML读取失败: {e}", file=sys.stderr)
        sys.exit(1)
    
    # 提取新闻条目 - 使用正则表达式
    news_pattern = r'<div class="news-item">(.*?)</div>\s*(?=<div class="news-item">|<h2|<div class="footer")'
    news_blocks = re.findall(news_pattern, html_content, re.DOTALL)
    
    total = len(news_blocks)
    if max_items:
        news_blocks = news_blocks[:max_items]
    
    print(f"📝 开始为 {len(news_blocks)}/{total} 条新闻生成中文摘要...", file=sys.stderr)
    
    enhanced_html = html_content
    
    for idx, block in enumerate(news_blocks, 1):
        # 提取标题
        title_match = re.search(r'<p class="news-title">[^>]*\.\s*([^<]+)</p>', block)
        if not title_match:
            title_match = re.search(r'<p class="news-title">([^<]+)</p>', block)
        title = title_match.group(1) if title_match else ''
        
        # 提取摘要
        desc_match = re.search(r'<p class="news-desc">([^<]+)</p>', block)
        desc = desc_match.group(1) if desc_match else ''
        
        # 提取链接
        link_match = re.search(r'href="([^"]+)"[^>]*class="news-link"', block)
        link = link_match.group(1) if link_match else ''
        
        if not title:
            continue
        
        print(f"    [{idx}/{len(news_blocks)}] {title[:50]}...", file=sys.stderr)
        
        zh_summary = generate_zh_summary(title, desc)
        
        if zh_summary and link:
            # 在 news-link 前插入中文摘要
            # 找到这个链接在 HTML 中的位置
            link_marker = f'href="{link}"'
            if link_marker in enhanced_html:
                # 找到对应的 news-item
                start_idx = enhanced_html.rfind('<div class="news-item">', 0, enhanced_html.find(link_marker))
                if start_idx != -1:
                    end_idx = enhanced_html.find('</div>', enhanced_html.find(link_marker, start_idx))
                    if end_idx != -1:
                        news_block_in_html = enhanced_html[start_idx:end_idx + 6]
                        
                        # 检查是否已有中文摘要
                        if '<div class="zh-summary">' not in news_block_in_html:
                            # 在 <a href= 前插入中文摘要
                            news_block_enhanced = news_block_in_html.replace(
                                '<a href=',
                                f'<div class="zh-summary">📌 {zh_summary}</div>\n            <a href='
                            )
                            enhanced_html = enhanced_html[:start_idx] + news_block_enhanced + enhanced_html[end_idx + 6:]
    
    # 保存增强后的 HTML
    output_path = html_path.replace('.html', '-enhanced.html')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_html)
    
    print(f"✅ 增强简报已保存: {output_path}", file=sys.stderr)
    print(f"OUTPUT_FILE={output_path}")


if __name__ == '__main__':
    main()
