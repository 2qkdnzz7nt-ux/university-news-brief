#!/usr/bin/env python3
"""
邮件发送模块 - 使用 Resend API
无需 SMTP，通过 Node.js 调用 Resend API 发送邮件
（Python urllib 被 Cloudflare 拦截，改用 Node.js）
"""

import json
import os
import sys
import subprocess
import re
import tempfile
from datetime import datetime


def is_html_content(text):
    """判断内容是否已经是 HTML 格式"""
    return text.strip().startswith('<!DOCTYPE') or text.strip().startswith('<html')


def markdown_to_html(md_text):
    """简单的 Markdown 转 HTML（已弃用，保留兼容）"""
    html = md_text

    html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
    html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
    html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
    html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
    html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
    html = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', html)
    html = re.sub(r'^---$', r'<hr>', html, flags=re.MULTILINE)

    lines = html.split('\n')
    result = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('<h') or stripped.startswith('<hr') or stripped == '':
            result.append(line)
        else:
            result.append(f'<p>{line}</p>')

    html = '\n'.join(result)

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; color: #333; }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; border-bottom: 1px solid #ecf0f1; padding-bottom: 5px; }}
        h3 {{ color: #7f8c8d; }}
        a {{ color: #3498db; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        hr {{ border: none; border-top: 1px solid #bdc3c7; margin: 20px 0; }}
        p {{ margin: 8px 0; }}
        em {{ color: #7f8c8d; }}
        strong {{ color: #2c3e50; }}
    </style>
</head>
<body>
{html}
</body>
</html>"""


def send_email(brief_content, subject, recipient, api_key=None):
    """使用 Resend API (via Node.js) 发送邮件"""
    if api_key is None:
        api_key = os.environ.get('RESEND_API_KEY', '')

    if not api_key:
        return False, "未配置 RESEND_API_KEY"

    if not recipient:
        return False, "未配置收件人邮箱"

    # 如果内容已经是 HTML，直接使用；否则转换
    if is_html_content(brief_content):
        html_content = brief_content
    else:
        html_content = markdown_to_html(brief_content)
    
    # 纯文本版本：简单去除 HTML 标签
    import re as _re
    text_content = _re.sub(r'<[^>]+>', '', brief_content)
    text_content = _re.sub(r'\s+', ' ', text_content).strip()

    # 写入临时 JSON 文件，避免命令行参数过长或特殊字符问题
    payload = {
        "from": "University News Brief <onboarding@resend.dev>",
        "to": [recipient],
        "subject": subject,
        "text": text_content,
        "html": html_content
    }

    tmp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
    try:
        json.dump(payload, tmp_file, ensure_ascii=False)
        tmp_file.close()

        # 用 Node.js 发送请求（Python urllib 被 Cloudflare 拦截）
        js_script = f"""
import {{ readFileSync }} from 'fs';
const payload = JSON.parse(readFileSync('{tmp_file.name.replace(os.sep, '/')}', 'utf-8'));
const resp = await fetch('https://api.resend.com/emails', {{
  method: 'POST',
  headers: {{
    'Content-Type': 'application/json',
    'Authorization': 'Bearer {api_key}'
  }},
  body: JSON.stringify(payload)
}});
const result = await resp.json();
if (resp.ok) {{
  console.log(JSON.stringify({{ status: 'ok', id: result.id }}));
}} else {{
  console.error(JSON.stringify({{ status: 'error', code: resp.status, message: result.message || JSON.stringify(result) }}));
  process.exit(1);
}}
"""
        js_file = tempfile.NamedTemporaryFile(mode='w', suffix='.mjs', delete=False, encoding='utf-8')
        js_file.write(js_script)
        js_file.close()

        result = subprocess.run(
            ['node', js_file.name],
            capture_output=True, text=True, timeout=30
        )

        # 清理 JS 临时文件
        try:
            os.unlink(js_file.name)
        except:
            pass

        if result.returncode == 0:
            try:
                data = json.loads(result.stdout.strip())
                return True, f"邮件已发送至 {recipient} (id: {data.get('id', 'unknown')})"
            except:
                return True, f"邮件已发送至 {recipient}"
        else:
            err_msg = result.stderr.strip() if result.stderr else result.stdout.strip()
            return False, f"Resend API 错误: {err_msg}"

    except subprocess.TimeoutExpired:
        return False, "发送超时"
    except Exception as e:
        return False, f"发送失败: {str(e)}"
    finally:
        try:
            os.unlink(tmp_file.name)
        except:
            pass


def main():
    if len(sys.argv) < 3:
        print("用法: python send_email.py <brief.md> <recipient> [api_key]", file=sys.stderr)
        sys.exit(1)

    brief_path = sys.argv[1]
    recipient = sys.argv[2]
    api_key = sys.argv[3] if len(sys.argv) > 3 else None

    try:
        with open(brief_path, 'r', encoding='utf-8') as f:
            brief_content = f.read()
    except Exception as e:
        print(f"读取简报失败: {e}", file=sys.stderr)
        sys.exit(1)

    today = datetime.now().strftime('%Y-%m-%d')
    subject = f"📰 美国大学新闻简报 | US University News Brief - {today}"

    success, message = send_email(brief_content, subject, recipient, api_key)

    if success:
        print(f"OK {message}")
    else:
        print(f"FAIL {message}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
