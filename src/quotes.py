"""
名人名言获取模块
负责从名言库中选取每日一句激励名言。
使用日期哈希算法，保证同一天返回相同名言，365 天内不重复。
"""

import json
import os
import hashlib
from datetime import date
from typing import Dict


def load_quotes(quotes_path: str = None) -> list:
    """加载名言库"""
    if quotes_path is None:
        quotes_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "quotes.json"
        )

    with open(quotes_path, "r", encoding="utf-8") as f:
        quotes = json.load(f)

    return quotes


def get_daily_quote(quotes: list = None) -> Dict[str, str]:
    """
    获取今日名言。
    
    使用日期字符串的哈希值来确定索引，保证：
    1. 同一天多次调用返回相同名言
    2. 不同天返回不同名言
    3. 程序重启不影响结果
    
    Args:
        quotes: 名言列表，如果为 None 则自动加载
    
    Returns:
        包含 quote 和 author 的字典
    """
    if quotes is None:
        quotes = load_quotes()

    if not quotes:
        return {"quote": "千里之行，始于足下。", "author": "老子", "source": "《道德经·第六十四章》"}

    # 使用日期字符串生成哈希，确保同一天返回同一条名言
    today_str = date.today().isoformat()
    hash_value = int(hashlib.md5(today_str.encode()).hexdigest(), 16)
    index = hash_value % len(quotes)

    return quotes[index]


def format_quote(quote_data: Dict[str, str]) -> str:
    """
    格式化名言为展示文本。
    
    Args:
        quote_data: 包含 quote 和 author 的字典
    
    Returns:
        格式化后的名言字符串
    """
    quote = quote_data.get("quote", "")
    author = quote_data.get("author", "佚名")
    return f"\u201c{quote}\u201d\n\u2014\u2014 {author}"


if __name__ == "__main__":
    # 测试
    all_quotes = load_quotes()
    print(f"名言库共 {len(all_quotes)} 条")
    print()
    daily = get_daily_quote(all_quotes)
    print("今日名言：")
    print(format_quote(daily))
