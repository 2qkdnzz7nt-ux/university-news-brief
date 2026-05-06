#!/usr/bin/env python3
"""
美国大学新闻简报主运行脚本
整合抓取和生成，输出完整简报
"""

import json
import sys
import os
import subprocess
from datetime import datetime, timezone

# 获取脚本目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)

# 导入其他模块
sys.path.insert(0, SCRIPT_DIR)

from fetch_rss import fetch_university_feeds
from generate_brief import generate_brief
from send_email import send_email

def main():
    """主函数"""
    config_path = os.path.join(PROJECT_DIR, 'config', 'universities.json')
    
    # 读取配置
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except Exception as e:
        print(f"❌ 配置文件读取失败: {e}", file=sys.stderr)
        sys.exit(1)
    
    universities = config.get('universities', [])
    settings = config.get('settings', {})
    max_items = settings.get('maxItemsPerUniversity')  # None 表示不限制
    
    print(f"🔍 开始抓取 {len(universities)} 所大学的新闻...", file=sys.stderr)
    
    results = {
        'fetchTime': datetime.now(timezone.utc).isoformat(),
        'universities': {}
    }
    
    total_items = 0
    success_count = 0
    
    for uni in universities:
        short_name = uni.get('shortName', uni['id'])
        print(f"\n📡 {short_name}...", file=sys.stderr)
        
        try:
            items = fetch_university_feeds(uni)
            items.sort(key=lambda x: x.get('pubDate') or '', reverse=True)
            
            # 如果设置了最大条目数，则限制
            if max_items:
                items = items[:max_items]
            
            results['universities'][uni['id']] = {
                'name': uni['name'],
                'shortName': short_name,
                'items': items,
                'count': len(items)
            }
            
            total_items += len(items)
            success_count += 1
            print(f"   ✅ {len(items)} 条", file=sys.stderr)
            
        except Exception as e:
            print(f"   ❌ 失败: {e}", file=sys.stderr)
            results['universities'][uni['id']] = {
                'name': uni['name'],
                'shortName': short_name,
                'items': [],
                'count': 0,
                'error': str(e)
            }
    
    results['totalItems'] = total_items
    
    print(f"\n✨ 完成！成功 {success_count}/{len(universities)}，共 {total_items} 条新闻", file=sys.stderr)
    
    # 生成简报
    brief = generate_brief(results, settings)
    
    # 保存数据
    data_dir = os.path.join(PROJECT_DIR, 'data')
    os.makedirs(data_dir, exist_ok=True)
    
    today = datetime.now().strftime('%Y-%m-%d')
    
    # 保存JSON数据
    json_path = os.path.join(data_dir, f'news-{today}.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"📄 数据已保存: {json_path}", file=sys.stderr)
    
    # 保存HTML简报
    html_path = os.path.join(data_dir, f'brief-{today}.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(brief)
    print(f"📝 简报已保存: {html_path}", file=sys.stderr)
    
    # 输出简报文件路径（供其他脚本使用）
    print(f"\nBRIEF_FILE={html_path}")

    # 发送邮件（除非设置了 BRIEF_SKIP_EMAIL）
    email_config = settings.get('email', {})
    skip_email = os.environ.get('BRIEF_SKIP_EMAIL', '').lower() in ('true', '1', 'yes')
    enhance_zh = os.environ.get('BRIEF_ENHANCE_ZH', '').lower() in ('true', '1', 'yes')
    
    if email_config.get('enabled') and not skip_email:
        # 先增强中文摘要（如果启用）
        if enhance_zh:
            print(f"\n🤖 正在生成中文摘要...", file=sys.stderr)
            try:
                enhance_script = os.path.join(SCRIPT_DIR, 'enhance_brief.py')
                result = subprocess.run(
                    [sys.executable, enhance_script, html_path],
                    capture_output=True,
                    text=True,
                    timeout=600  # 10分钟超时
                )
                if result.returncode == 0:
                    # 读取增强后的文件路径
                    for line in result.stdout.strip().split('\n'):
                        if line.startswith('OUTPUT_FILE='):
                            enhanced_path = line.split('=', 1)[1]
                            html_path = enhanced_path
                            print(f"✅ 中文摘要生成完成: {enhanced_path}", file=sys.stderr)
                            break
                else:
                    print(f"⚠️ 中文摘要生成失败: {result.stderr}", file=sys.stderr)
            except Exception as e:
                print(f"⚠️ 中文摘要生成异常: {e}", file=sys.stderr)
        
        recipient = email_config.get('recipient', '')
        # 优先从 secrets.json 读取 API Key，其次从环境变量
        secrets_path = os.path.join(PROJECT_DIR, 'config', 'secrets.json')
        api_key = ''
        if os.path.exists(secrets_path):
            try:
                with open(secrets_path, 'r', encoding='utf-8') as f:
                    secrets = json.load(f)
                    api_key = secrets.get('resendApiKey', '')
            except:
                pass
        if not api_key:
            api_key = os.environ.get('RESEND_API_KEY', '')
        if recipient and api_key:
            today = datetime.now().strftime('%Y-%m-%d')
            subject = f"📰 美国大学新闻简报 | US University News Brief - {today}"
            with open(html_path, 'r', encoding='utf-8') as f:
                brief_text = f.read()
            success, msg = send_email(brief_text, subject, recipient, api_key)
            if success:
                print(f"📧 {msg}", file=sys.stderr)
            else:
                print(f"📧 邮件发送失败: {msg}", file=sys.stderr)
        else:
            print("📧 邮件未发送: 缺少 recipient 或 RESEND_API_KEY", file=sys.stderr)

if __name__ == '__main__':
    main()
