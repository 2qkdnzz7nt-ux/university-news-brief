---
name: university-news-brief
description: 美国大学每日新闻简报系统，自动抓取多所大学的 RSS 新闻源，生成中英双语 HTML 简报并通过邮件发送。Use when: (1) 用户要求发送大学新闻简报，(2) 设置定时任务推送大学新闻，(3) 管理大学新闻订阅源，(4) "run the university news brief" 或 "发送大学简报"。
---

# University News Brief

自动抓取美国大学新闻，生成中英双语简报，发送邮件。

## Quick Start

```powershell
# 运行完整流程（抓取 + 生成简报 + 发送邮件）
py <skill-dir>/scripts/run.py

# 仅抓取和生成（不发邮件）
$env:BRIEF_SKIP_EMAIL="true"; py <skill-dir>/scripts/run.py

# 抓取 + 生成 + 中文摘要增强 + 发送邮件
$env:BRIEF_ENHANCE_ZH="true"; py <skill-dir>/scripts/run.py
```

## Configuration

### 1. 大学配置

编辑 `assets/universities.json`（首次运行会自动复制到 `config/universities.json`）：

```json
{
  "universities": [
    {
      "id": "mit",
      "name": "Massachusetts Institute of Technology",
      "shortName": "MIT",
      "feeds": [
        { "name": "MIT Tech Review", "url": "https://www.technologyreview.com/feed/", "count": 0 },
        { "name": "MIT CSAIL", "url": "https://www.csail.mit.edu/rss.xml", "count": 0 }
      ]
    }
  ],
  "settings": {
    "language": "bilingual",
    "includeAbstract": true,
    "email": {
      "enabled": true,
      "recipient": "your@email.com"
    }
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

在 `universities.json` 的 `settings.email.recipient` 中设置，或通过环境变量：

```powershell
$env:BRIEF_RECIPIENT="your@email.com"; py run.py
```

## 中文摘要增强

通过 `enhance_brief.py` 调用 LLM 为每条新闻生成中文简述（50-80字）。

**使用方式：**
```powershell
# 方式1：通过环境变量触发
$env:BRIEF_ENHANCE_ZH="true"; py <skill-dir>/scripts/run.py

# 方式2：单独运行
py <skill-dir>/scripts/enhance_brief.py <brief.html> [max_items]
```

**依赖：**
- OpenClaw Gateway API（`http://127.0.0.1:28789/v1/chat/completions`）
- 环境变量 `GATEWAY_TOKEN` 或脚本内硬编码 token
- 环境变量 `LLM_MODEL` 默认 `openclaw/agent-9e78493f`

**输出：**
- `brief-YYYY-MM-DD-enhanced.html` — 带中文摘要的增强版简报

## Output

- `data/news-YYYY-MM-DD.json` - 原始新闻数据
- `data/brief-YYYY-MM-DD.html` - HTML 简报
- `data/brief-YYYY-MM-DD-enhanced.html` - 带中文摘要的增强版

## Scheduled Delivery

使用 OpenClaw cron 定时发送：

```json
{
  "name": "University News Brief",
  "schedule": { "kind": "cron", "expr": "0 10 * * *", "tz": "Asia/Shanghai" },
  "payload": {
    "kind": "agentTurn",
    "message": "Run the university news brief: cd to the skill directory, set BRIEF_ENHANCE_ZH=true, run `py scripts/run.py`, then send the enhanced brief email to the configured recipient."
  }
}
```

## Scripts

| 文件 | 功能 |
|------|------|
| `run.py` | 主入口：抓取 → 生成 → 增强 → 发送 |
| `fetch_rss.py` | RSS 抓取模块 |
| `generate_brief.py` | HTML 简报生成（支持双语、锚点导航） |
| `enhance_brief.py` | LLM 中文摘要增强 |
| `send_email.py` | 邮件发送（Resend API via Node.js） |

## Customization

### 中文摘要样式

绿色背景框样式，在 `generate_brief.py` 中的 `.zh-summary` CSS：

```html
<div class="zh-summary">📌 中文简述...</div>
```

### 简报格式

- 支持中英双语
- 顶部导航按钮（按大学分类）
- 每条新闻：标题 → 英文摘要 → 中文摘要 → 查看原文

## Environment Variables

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `BRIEF_SKIP_EMAIL` | 跳过邮件发送 | `false` |
| `BRIEF_ENHANCE_ZH` | 启用中文摘要增强 | `false` |
| `RESEND_API_KEY` | Resend API Key | 从 secrets.json 读取 |
| `LLM_API_URL` | LLM API 端点 | `http://127.0.0.1:28789/v1/chat/completions` |
| `LLM_MODEL` | LLM 模型名 | `openclaw/agent-9e78493f` |
| `GATEWAY_TOKEN` | Gateway 认证 token | 脚本内硬编码 |
