---
name: university-news-brief
description: 美国大学每日新闻简报系统，自动抓取多所大学的 RSS 新闻源，生成中英双语 HTML 简报并通过邮件发送。Use when: (1) 用户要求发送大学新闻简报，(2) 设置定时任务推送大学新闻，(3) 管理大学新闻订阅源，(4) "run the university news brief" 或 "发送大学简报"。
---

# University News Brief

自动抓取美国大学新闻，生成双语简报，发送邮件。

## Quick Start

```powershell
# 运行完整流程（抓取 + 生成简报 + 发送邮件）
py <skill-dir>/scripts/run.py

# 仅抓取和生成（不发邮件）
$env:BRIEF_SKIP_EMAIL="true"; py <skill-dir>/scripts/run.py
```

## Configuration

### 1. 大学配置

编辑 `assets/universities.json`：

```json
{
  "mit": {
    "name": "Massachusetts Institute of Technology",
    "shortName": "MIT",
    "feeds": [
      { "name": "MIT News", "url": "https://news.mit.edu/rss", "count": 0 },
      { "name": "MIT Tech Review", "url": "https://www.technologyreview.com/feed/", "count": 0 }
    ]
  }
}
```

添加新大学：
1. 找到 RSS 源（通常在 `/feed/` 或 `/rss/` 路径）
2. 添加配置到 `universities.json`
3. 在 `generate_brief.py` 的 `UNI_COLORS` 添加配色（可选）

### 2. 邮件配置

创建 `config/secrets.json`：

```json
{
  "resendApiKey": "re_xxxxxxxx"
}
```

获取 Resend API Key：
1. 访问 https://resend.com 注册账号
2. 创建 API Key
3. （可选）验证域名以发送到任意邮箱

### 3. 收件人配置

修改 `scripts/run.py` 中的 `recipient_email` 变量，或通过环境变量设置：

```powershell
$env:BRIEF_RECIPIENT="your@email.com"; py run.py
```

## Output

- `data/news-YYYY-MM-DD.json` - 原始新闻数据
- `data/brief-YYYY-MM-DD.html` - HTML 简报

## Scheduled Delivery

使用 OpenClaw cron 定时发送：

```json
{
  "name": "University News Brief",
  "schedule": { "kind": "cron", "expr": "0 20 * * *", "tz": "Asia/Shanghai" },
  "payload": {
    "kind": "agentTurn",
    "message": "Run the university news brief and send email..."
  }
}
```

## Scripts

| 文件 | 功能 |
|------|------|
| `run.py` | 主入口：抓取 → 生成 → 发送 |
| `fetch_rss.py` | RSS 抓取模块 |
| `generate_brief.py` | HTML 简报生成（支持双语、中文摘要） |
| `send_email.py` | 邮件发送（Resend API） |

## Customization

### 中文摘要

定时任务运行时，agent 会为每条新闻添加中文摘要。样式为绿色背景框：

```html
<div class="zh-summary">📌 中文简述...</div>
```

修改样式：编辑 `generate_brief.py` 中的 `.zh-summary` CSS。

### 简报格式

- 支持中英双语
- 顶部导航按钮
- 每条新闻：标题 → 英文摘要 → 中文摘要 → 查看原文
