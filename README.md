# 飞书自动倒计时机器人

每天定时在飞书群聊中推送倒计时播报 + 名人名言，助力团队保持目标感和战斗力。

## 功能特性

- **多目标倒计时**：支持同时追踪多个目标，按剩余天数排序展示
- **智能颜色提醒**：根据紧急程度自动切换卡片颜色（蓝→橙→红→绿）
- **每日名人名言**：内置 365+ 条激励奋斗主题名言，每日不重复
- **目标到达提醒**：目标当天自动切换为庆祝模式
- **自动重试**：网络异常时自动重试 3 次
- **灵活部署**：支持定时调度和 crontab 两种模式

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置

编辑 `config.yaml`，设置你的飞书 Webhook 地址和倒计时目标：

```yaml
webhook_url: "https://open.larksuite.com/open-apis/bot/v2/hook/你的webhook地址"
push_time: "08:00"
timezone: "Asia/Shanghai"

countdowns:
  - name: "高考"
    date: "2026-06-07"
    icon: "fire"
  - name: "项目上线"
    date: "2026-03-15"
    icon: "rocket"
```

**可用图标**：`fire` 🔥 | `rocket` 🚀 | `star` ⭐ | `target` 🎯 | `flag` 🚩

### 3. 运行

**方式一：定时调度模式（推荐）**

```bash
python src/main.py
```

启动后会立即推送一次，然后每天在配置的时间自动推送。

**方式二：单次执行模式**

```bash
python src/main.py --once
```

立即推送一次后退出。适合配合系统 crontab 使用：

```bash
# 每天早上 8 点执行
0 8 * * * cd /path/to/project && python src/main.py --once
```

**指定配置文件：**

```bash
python src/main.py --config /path/to/config.yaml
```

## 项目结构

```
├── docs/
│   └── PRD.md                # 产品需求文档
├── src/
│   ├── main.py               # 程序入口
│   ├── countdown.py          # 倒计时计算
│   ├── quotes.py             # 名言获取
│   └── lark_webhook.py       # 飞书消息推送
├── config.yaml               # 配置文件
├── quotes.json               # 名言数据库（365+ 条）
├── requirements.txt          # Python 依赖
└── README.md                 # 本文件
```

## 获取飞书 Webhook 地址

1. 打开飞书群聊 → 点击群设置（右上角 ···）
2. 选择「群机器人」→「添加机器人」
3. 选择「自定义机器人」→ 设置名称和头像
4. 复制生成的 Webhook 地址，粘贴到 `config.yaml` 中

## 消息卡片预览

机器人推送的消息卡片包含：
- 卡片头部：标题 + 日期（颜色随紧急程度变化）
- 各目标倒计时：图标 + 名称 + 剩余天数
- 底部名言：每日一句激励名人名言

## 常见问题

**Q: 如何添加新的倒计时目标？**
A: 编辑 `config.yaml`，在 `countdowns` 列表中添加新条目即可。

**Q: 如何修改推送时间？**
A: 编辑 `config.yaml` 中的 `push_time` 字段。

**Q: 名言重复了怎么办？**
A: 名言基于日期哈希选取，365 天内不会重复。如果名言库条目少于 365 条，可能在一年后出现重复。

**Q: 推送失败怎么办？**
A: 机器人会自动重试 3 次。请检查 Webhook 地址是否正确，网络是否通畅。
