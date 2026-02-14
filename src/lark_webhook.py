"""
飞书 Webhook 消息发送模块
负责构造飞书交互式消息卡片并通过 Webhook 推送到群聊。

设计理念：
- 视觉层次清晰：标题 > 倒计时数字 > 辅助信息 > 名言
- 情感化设计：时段问候语 + 进度条 + 紧急度视觉提示
- 品牌一致性：底部签名、统一色彩体系
"""

import json
import logging
import time
from datetime import date, datetime
from typing import List, Dict, Any

import requests

logger = logging.getLogger(__name__)

# 最大重试次数
MAX_RETRIES = 3
# 重试间隔（秒）
RETRY_INTERVAL = 5

# 时段问候语
GREETINGS = {
    "morning": "早安，新的一天开始了",
    "noon": "中午好，保持节奏继续前进",
    "afternoon": "下午好，离目标又近了一步",
    "evening": "晚上好，今天也辛苦了",
}

# 星期映射
WEEKDAY_MAP = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def get_greeting() -> str:
    """根据当前时间返回问候语"""
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return GREETINGS["morning"]
    elif 12 <= hour < 14:
        return GREETINGS["noon"]
    elif 14 <= hour < 18:
        return GREETINGS["afternoon"]
    else:
        return GREETINGS["evening"]


def build_progress_bar(days_remaining: int, total_days: int = 100) -> str:
    """
    构建文字进度条。
    
    Args:
        days_remaining: 剩余天数
        total_days: 总天数基准（用于计算进度）
    
    Returns:
        进度条字符串
    """
    if total_days <= 0:
        total_days = 100

    # 已过去的比例
    progress = max(0, min(1.0, 1 - days_remaining / total_days))
    percentage = int(progress * 100)

    # 构建进度条（20 格）
    filled = int(progress * 20)
    bar = "▓" * filled + "░" * (20 - filled)

    return f"{bar}  {percentage}%"


def get_urgency_label(days: int) -> str:
    """根据剩余天数返回紧急度标签（仅在紧急时显示）"""
    if days <= 0:
        return ""
    elif days <= 3:
        return "🔴 最后冲刺！"
    elif days < 10:
        return "🟠 进入倒计时冲刺"
    elif days <= 30:
        return "🟡 加紧推进中"
    elif days <= 60:
        return "🔵 稳步推进中"
    else:
        return ""


def build_countdown_elements(countdowns: List[Dict[str, Any]]) -> List[Dict]:
    """
    构建倒计时目标的消息卡片元素列表（优化版）。
    """
    elements = []

    # 过滤：只显示未过期和当天的目标
    active_countdowns = [c for c in countdowns if not c["is_expired"]]

    if not active_countdowns:
        elements.append({
            "tag": "markdown",
            "content": (
                "🎊 **所有目标均已达成！**\n\n"
                "恭喜你完成了所有挑战，\n"
                "是时候设定新的征程了。"
            )
        })
        return elements

    for i, item in enumerate(active_countdowns):
        days = item["days_remaining"]

        if item["is_today"]:
            # ===== 当天达成：庆祝模式 =====
            elements.append({
                "tag": "markdown",
                "content": (
                    f"🏆 **【{item['name']}】**\n\n"
                    f"**今天就是目标日！**\n"
                    f"所有的努力都是值得的，全力以赴！💪"
                )
            })
        else:
            # ===== 正常倒计时 =====
            urgency = get_urgency_label(days)

            # 倒计时核心区块：紧凑居中
            countdown_text = f"距离**【{item['name']}】**倒计时\n\n**✦  {days}  天  ✦**"

            # 紧急度标签（仅紧急时追加）
            if urgency:
                countdown_text += f"\n\n{urgency}"

            elements.append({
                "tag": "column_set",
                "flex_mode": "none",
                "background_style": "grey",
                "horizontal_spacing": "default",
                "columns": [
                    {
                        "tag": "column",
                        "width": "weighted",
                        "weight": 1,
                        "vertical_align": "center",
                        "elements": [
                            {
                                "tag": "markdown",
                                "text_align": "center",
                                "content": countdown_text
                            }
                        ]
                    }
                ]
            })

        # 目标之间添加分割线
        if i < len(active_countdowns) - 1:
            elements.append({"tag": "hr"})

    return elements


def build_quote_elements(quote_data: Dict[str, str]) -> List[Dict]:
    """
    构建名言部分的消息卡片元素（优化版）。
    支持显示出处（source 字段）。
    """
    quote = quote_data.get("quote", "")
    author = quote_data.get("author", "佚名")
    source = quote_data.get("source", "")

    # 构建署名行：作者 + 出处
    if source:
        attribution = f"—— **{author}**  {source}"
    else:
        attribution = f"—— **{author}**"

    return [
        {"tag": "hr"},
        {
            "tag": "markdown",
            "content": (
                f"✨ **今日能量站**\n\n"
                f"*\"{quote}\"*\n\n"
                f"{attribution}"
            )
        }
    ]


def build_message_card(
    countdowns: List[Dict[str, Any]],
    quote_data: Dict[str, str]
) -> Dict:
    """
    构建完整的飞书交互式消息卡片（优化版）。
    """
    today = date.today()
    today_str = today.strftime("%Y年%m月%d日")
    weekday = WEEKDAY_MAP[today.weekday()]
    greeting = get_greeting()

    # 判断是否有当天达成的目标
    has_today_target = any(c["is_today"] for c in countdowns)

    # 确定卡片头部颜色
    active_countdowns = [c for c in countdowns if not c["is_expired"]]
    if has_today_target:
        header_color = "green"
        header_title = "🏆 目标达成日！"
    elif active_countdowns:
        min_days = min(
            (c["days_remaining"] for c in active_countdowns if c["days_remaining"] > 0),
            default=999
        )
        if min_days <= 3:
            header_color = "red"
        elif min_days < 10:
            header_color = "orange"
        elif min_days <= 30:
            header_color = "yellow"
        else:
            header_color = "purple"
        header_title = "⏳ 每日目标追踪"
    else:
        header_color = "purple"
        header_title = "⏳ 每日目标追踪"

    # ===== 构建元素列表 =====
    elements = []

    # 1. 问候语 + 日期
    elements.append({
        "tag": "markdown",
        "content": (
            f"**{greeting}！**\n"
            f"📆 {today_str}  {weekday}"
        )
    })
    elements.append({"tag": "hr"})

    # 2. 倒计时目标区块
    elements.extend(build_countdown_elements(countdowns))

    # 3. 名人名言区块
    elements.extend(build_quote_elements(quote_data))

    # 4. 底部签名
    elements.append({"tag": "hr"})
    elements.append({
        "tag": "note",
        "elements": [
            {
                "tag": "plain_text",
                "content": "🤖 倒计时助手 · 每天定时自动播报 · 坚持就是胜利"
            }
        ]
    })

    # ===== 组装消息卡片 =====
    card = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": header_title
                },
                "template": header_color
            },
            "elements": elements
        }
    }

    return card


def send_webhook(webhook_url: str, message: Dict) -> bool:
    """
    通过飞书 Webhook 发送消息，支持自动重试。
    """
    headers = {"Content-Type": "application/json; charset=utf-8"}

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.post(
                webhook_url,
                headers=headers,
                data=json.dumps(message, ensure_ascii=False).encode("utf-8"),
                timeout=10
            )

            result = response.json()

            if result.get("code") == 0:
                logger.info(f"消息推送成功 (第 {attempt} 次尝试)")
                return True
            else:
                logger.warning(
                    f"消息推送失败 (第 {attempt} 次尝试): "
                    f"code={result.get('code')}, msg={result.get('msg')}"
                )

        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求异常 (第 {attempt} 次尝试): {e}")

        if attempt < MAX_RETRIES:
            logger.info(f"等待 {RETRY_INTERVAL} 秒后重试...")
            time.sleep(RETRY_INTERVAL)

    logger.error(f"消息推送最终失败，已重试 {MAX_RETRIES} 次")
    return False


def send_daily_countdown(
    webhook_url: str,
    countdowns: List[Dict[str, Any]],
    quote_data: Dict[str, str]
) -> bool:
    """
    发送每日倒计时消息。
    """
    message = build_message_card(countdowns, quote_data)
    return send_webhook(webhook_url, message)
