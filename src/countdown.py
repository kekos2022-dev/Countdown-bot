"""
倒计时计算模块
负责加载配置文件中的倒计时目标，计算剩余天数。
"""

import os
from datetime import datetime, date
from typing import List, Dict, Any

import yaml


# 图标映射
ICON_MAP = {
    "fire": "🔥",
    "rocket": "🚀",
    "star": "⭐",
    "target": "🎯",
    "flag": "🚩",
}

# 紧急程度颜色映射（飞书消息卡片颜色）
COLOR_MAP = {
    "green": "green",    # 当天达成
    "red": "red",        # < 10 天
    "orange": "orange",  # 10~30 天
    "blue": "blue",      # > 30 天
}


def load_config(config_path: str = None) -> Dict[str, Any]:
    """加载配置文件"""
    if config_path is None:
        # 默认配置文件路径：项目根目录下的 config.yaml
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config.yaml"
        )

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    return config


def calculate_countdown(target_date_str: str) -> int:
    """
    计算从今天到目标日期的剩余天数。
    
    Args:
        target_date_str: 目标日期字符串，格式 YYYY-MM-DD
    
    Returns:
        剩余天数（正数表示未来，0 表示当天，负数表示已过期）
    """
    target_date = datetime.strptime(target_date_str, "%Y-%m-%d").date()
    today = date.today()
    delta = target_date - today
    return delta.days


def get_urgency_color(days_remaining: int) -> str:
    """
    根据剩余天数返回紧急程度对应的颜色。
    
    Args:
        days_remaining: 剩余天数
    
    Returns:
        颜色字符串
    """
    if days_remaining <= 0:
        return "green"
    elif days_remaining < 10:
        return "red"
    elif days_remaining <= 30:
        return "orange"
    else:
        return "blue"


def get_icon(icon_name: str) -> str:
    """获取图标 emoji"""
    return ICON_MAP.get(icon_name, "📅")


def get_all_countdowns(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    获取所有倒计时目标的计算结果。
    
    Args:
        config: 配置字典
    
    Returns:
        倒计时结果列表，每个元素包含：
        - name: 目标名称
        - date: 目标日期
        - days_remaining: 剩余天数
        - icon: 图标 emoji
        - color: 紧急程度颜色
        - is_today: 是否是当天
        - is_expired: 是否已过期
    """
    countdowns = config.get("countdowns", [])
    results = []

    for item in countdowns:
        name = item.get("name", "未命名目标")
        target_date = item.get("date", "")
        icon_name = item.get("icon", "flag")
        total_days = item.get("total_days", 100)

        if not target_date:
            continue

        days = calculate_countdown(target_date)
        color = get_urgency_color(days)
        icon = get_icon(icon_name)

        results.append({
            "name": name,
            "date": target_date,
            "days_remaining": days,
            "total_days": total_days,
            "icon": icon,
            "color": color,
            "is_today": days == 0,
            "is_expired": days < 0,
        })

    # 按剩余天数排序（最近的在前）
    results.sort(key=lambda x: x["days_remaining"])

    return results


if __name__ == "__main__":
    # 测试
    cfg = load_config()
    for c in get_all_countdowns(cfg):
        status = "🎉 今天！" if c["is_today"] else (
            f"已过期 {abs(c['days_remaining'])} 天" if c["is_expired"] else f"还有 {c['days_remaining']} 天"
        )
        print(f"{c['icon']} {c['name']}（{c['date']}）: {status}")
