#!/usr/bin/env python3
"""
美国大学新闻RSS抓取脚本
抓取各大学RSS feed并输出JSON格式数据
"""

import json
import sys
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape
import re

def clean_html(text):
    """移除HTML标签并清理文本"""
    if not text:
        return ""
    # 移除HTML标签
    clean = re.sub(r'<[^>]+>', '', text)
    # 解码HTML实体
    clean = unescape(clean)
    # 移除多余空白
    clean = re.sub(r'\s+', ' ', clean).strip()
    return clean

def parse_date(date_str):
    """解析RSS日期格式"""
    if not date_str:
        return None
    
    # 常见RSS日期格式
    formats = [
        '%a, %d %b %Y %H:%M:%S %z',
        '%a, %d %b %Y %H:%M:%S GMT',
        '%Y-%m-%dT%H:%M:%S%z',
        '%Y-%m-%dT%H:%M:%SZ',
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.isoformat()
        except ValueError:
            continue
    
    return date_str

def parse_rss_feed(rss_content, feed_url):
    """解析RSS feed内容"""
    items = []
    
    try:
        root = ET.fromstring(rss_content)
        
        # RSS 2.0 格式
        for item in root.findall('.//item'):
            title_elem = item.find('title')
            link_elem = item.find('link')
            desc_elem = item.find('description')
            date_elem = item.find('pubDate')
            
            item_data = {
                'title': clean_html(title_elem.text) if title_elem is not None and title_elem.text else '无标题',
                'link': link_elem.text if link_elem is not None and link_elem.text else '',
                'description': clean_html(desc_elem.text) if desc_elem is not None and desc_elem.text else '',
                'pubDate': parse_date(date_elem.text) if date_elem is not None and date_elem.text else None,
                'source': feed_url
            }
            
            if item_data['link']:  # 只添加有链接的条目
                items.append(item_data)
        
        # Atom 格式
        if not items:
            for entry in root.findall('.//{http://www.w3.org/2005/Atom}entry'):
                title_elem = entry.find('{http://www.w3.org/2005/Atom}title')
                link_elem = entry.find('{http://www.w3.org/2005/Atom}link')
                desc_elem = entry.find('{http://www.w3.org/2005/Atom}summary')
                date_elem = entry.find('{http://www.w3.org/2005/Atom}published')
                
                link = ''
                if link_elem is not None:
                    link = link_elem.get('href', '')
                
                item_data = {
                    'title': clean_html(title_elem.text) if title_elem is not None and title_elem.text else '无标题',
                    'link': link,
                    'description': clean_html(desc_elem.text) if desc_elem is not None and desc_elem.text else '',
                    'pubDate': parse_date(date_elem.text) if date_elem is not None and date_elem.text else None,
                    'source': feed_url
                }
                
                if item_data['link']:
                    items.append(item_data)
    
    except ET.ParseError as e:
        print(f"XML解析错误: {e}", file=sys.stderr)
    
    return items

def fetch_feed(url):
    """获取RSS feed"""
    try:
        req = urllib.request.Request(
            url,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/rss+xml, application/xml, text/xml, */*'
            }
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            content = response.read()
            # 尝试检测编码
            encoding = 'utf-8'
            content_type = response.headers.get('Content-Type', '')
            if 'charset=' in content_type:
                match = re.search(r'charset=([^\s;]+)', content_type)
                if match:
                    encoding = match.group(1)
            
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                # 尝试其他编码
                for enc in ['utf-8', 'latin-1', 'gbk', 'gb2312']:
                    try:
                        return content.decode(enc)
                    except UnicodeDecodeError:
                        continue
                return content.decode('utf-8', errors='ignore')
    
    except urllib.error.URLError as e:
        print(f"网络错误 {url}: {e}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"抓取错误 {url}: {e}", file=sys.stderr)
        return None

def fetch_university_feeds(university):
    """抓取单个大学所有RSS feeds"""
    all_items = []
    
    for feed in university.get('rssFeeds', []):
        url = feed.get('url', '')
        if not url:
            continue
        
        print(f"抓取: {university['shortName']} - {feed['name']} ({url})", file=sys.stderr)
        
        rss_content = fetch_feed(url)
        if rss_content:
            items = parse_rss_feed(rss_content, url)
            for item in items:
                item['university'] = university['shortName']
                item['universityId'] = university['id']
                item['feedName'] = feed['name']
                item['category'] = feed.get('category', 'general')
            all_items.extend(items)
    
    return all_items

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python fetch_rss.py <config.json>", file=sys.stderr)
        sys.exit(1)
    
    config_path = sys.argv[1]
    
    # 读取配置
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except Exception as e:
        print(f"配置文件读取错误: {e}", file=sys.stderr)
        sys.exit(1)
    
    universities = config.get('universities', [])
    settings = config.get('settings', {})
    max_items = settings.get('maxItemsPerUniversity', 10)
    
    results = {
        'fetchTime': datetime.now(timezone.utc).isoformat(),
        'universities': {}
    }
    
    total_items = 0
    
    for uni in universities:
        items = fetch_university_feeds(uni)
        
        # 按日期排序（最新的在前）
        items.sort(key=lambda x: x.get('pubDate') or '', reverse=True)
        
        # 限制数量
        items = items[:max_items]
        
        results['universities'][uni['id']] = {
            'name': uni['name'],
            'shortName': uni['shortName'],
            'items': items,
            'count': len(items)
        }
        
        total_items += len(items)
        print(f"  → 获取 {len(items)} 条", file=sys.stderr)
    
    results['totalItems'] = total_items
    
    # 输出JSON
    print(json.dumps(results, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
