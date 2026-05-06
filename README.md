# 📰 University News Brief

> 美国大学每日新闻简报系统 — 自动抓取 RSS，生成中英双语 HTML 简报，邮件推送。

## 🏛️ 默认监控大学

| 大学 | 简称 | 新闻源 |
|------|------|--------|
| University of Illinois Urbana-Champaign | UIUC | Illinois News, News Bureau |
| Massachusetts Institute of Technology | MIT | MIT Tech Review, CSAIL |
| Harvard University | Harvard | Harvard Gazette |
| Stanford University | Stanford | Stanford Daily |
| Cornell University | Cornell | Engineering, Tech, Business |
| University of California, Berkeley | Berkeley | Berkeley News, EECS |

## 🚀 Quick Start

### 1. 安装依赖

- Python 3.8+
- Node.js 18+（邮件发送需要）

### 2. 配置

```bash
# 复制配置模板
cp assets/universities.json config/universities.json

# 创建邮件密钥配置
mkdir config
cat > config/secrets.json << 'EOF'
{
  "resendApiKey": "re_your_api_key_here"
}
EOF
```

获取 Resend API Key：https://resend.com（免费额度 100 封/天）

### 3. 运行

```bash
# 完整流程（抓取 + 生成 + 发送邮件）
python scripts/run.py

# 仅抓取和生成，不发邮件
BRIEF_SKIP_EMAIL=true python scripts/run.py
```

## 📁 项目结构

```
university-news-brief/
├── assets/
│   └── universities.json     # 大学配置模板
├── config/
│   ├── universities.json     # 用户配置（首次运行自动从 assets/ 复制）
│   └── secrets.json          # API 密钥（需自行创建）
├── scripts/
│   ├── run.py                # 主入口
│   ├── fetch_rss.py          # RSS 抓取
│   ├── generate_brief.py     # HTML 简报生成
│   └── send_email.py         # 邮件发送（Resend API）
├── data/                     # 输出目录（自动创建）
├── SKILL.md                  # OpenClaw Skill 定义
└── README.md
```

## ⚙️ 配置说明

### 添加大学

编辑 `config/universities.json`，在 `universities` 数组中添加：

```json
{
  "id": "princeton",
  "name": "Princeton University",
  "shortName": "Princeton",
  "feeds": [
    { "name": "Princeton News", "url": "https://www.princeton.edu/news/feed", "count": 0 }
  ]
}
```

> 💡 找不到 RSS？试试 `/feed/`、`/rss/`、`/feed` 路径

### 邮件设置

在 `config/secrets.json` 中配置：

```json
{
  "resendApiKey": "re_xxxxxxxx"
}
```

修改 `scripts/run.py` 中的 `email.recipient` 为收件人邮箱。

### 设置选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `language` | `bilingual` / `en` | `bilingual` |
| `includeAbstract` | 包含英文摘要 | `true` |
| `includeLinks` | 包含原文链接 | `true` |
| `maxItemsPerUniversity` | 每校最大条目数 | 不限制 |

## 📧 简报样式

生成的 HTML 简报包含：

- 🏛️ 顶部大学导航按钮
- 📰 每条新闻：标题 → 英文摘要 → 📌 中文简述（绿色背景框）→ 🔗 查看原文
- 🎨 每所大学独立配色

## ⏰ 定时推送

配合 [OpenClaw](https://github.com/nicepkg/openclaw) 的 cron 功能实现每日自动推送：

```json
{
  "name": "University News Brief",
  "schedule": { "kind": "cron", "expr": "0 20 * * *", "tz": "Asia/Shanghai" },
  "sessionTarget": "isolated",
  "payload": {
    "kind": "agentTurn",
    "message": "Run university news brief and send email..."
  }
}
```

## 📌 注意事项

- 部分大学 RSS 源可能被 Cloudflare 拦截（如 Stanford Engineering）
- Resend 免费版只能发送到已验证邮箱，验证域名后可发送到任意邮箱
- 建议定期检查 RSS 源有效性

## 🔗 参考项目

- [follow-builders](https://github.com/zarazhangrui/follow-builders) - 灵感来源

## License

MIT
