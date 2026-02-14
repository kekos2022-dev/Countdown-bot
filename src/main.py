"""
飞书倒计时机器人 - 主程序入口
支持两种运行模式：
1. 定时调度模式：长期运行，每天定时推送（默认）
2. 单次执行模式：立即推送一次后退出（适配 crontab）
"""

import sys
import os
import logging
import argparse

# 将项目根目录加入 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.countdown import load_config, get_all_countdowns
from src.quotes import load_quotes, get_daily_quote
from src.lark_webhook import send_daily_countdown


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


def run_once(config_path: str = None):
    """
    执行一次倒计时推送。
    
    Args:
        config_path: 配置文件路径，None 时使用默认路径
    """
    logger.info("=" * 50)
    logger.info("开始执行每日倒计时推送")

    try:
        # 1. 加载配置
        config = load_config(config_path)
        webhook_url = config.get("webhook_url", "")
        if not webhook_url:
            logger.error("未配置 webhook_url，请检查 config.yaml")
            return False

        # 2. 计算倒计时
        countdowns = get_all_countdowns(config)
        logger.info(f"已加载 {len(countdowns)} 个倒计时目标")
        for c in countdowns:
            if c["is_today"]:
                logger.info(f"  🎉 {c['name']}: 今天就是目标日！")
            elif c["is_expired"]:
                logger.info(f"  ✅ {c['name']}: 已过期 {abs(c['days_remaining'])} 天")
            else:
                logger.info(f"  {c['icon']} {c['name']}: 还有 {c['days_remaining']} 天")

        # 3. 获取今日名言
        quotes = load_quotes()
        daily_quote = get_daily_quote(quotes)
        logger.info(f"今日名言: \"{daily_quote['quote']}\" —— {daily_quote['author']}")

        # 4. 发送消息
        success = send_daily_countdown(webhook_url, countdowns, daily_quote)

        if success:
            logger.info("✅ 每日倒计时推送成功！")
        else:
            logger.error("❌ 每日倒计时推送失败！")

        return success

    except Exception as e:
        logger.error(f"执行出错: {e}", exc_info=True)
        return False


def run_scheduler(config_path: str = None):
    """
    启动定时调度器，每天定时执行推送。
    
    Args:
        config_path: 配置文件路径
    """
    try:
        from apscheduler.schedulers.blocking import BlockingScheduler
        from apscheduler.triggers.cron import CronTrigger
        import pytz
    except ImportError:
        logger.error(
            "定时调度模式需要安装 apscheduler 和 pytz，"
            "请运行: pip install apscheduler pytz"
        )
        sys.exit(1)

    # 加载配置获取推送时间
    config = load_config(config_path)
    push_time = config.get("push_time", "08:00")
    timezone_str = config.get("timezone", "Asia/Shanghai")

    hour, minute = map(int, push_time.split(":"))
    tz = pytz.timezone(timezone_str)

    scheduler = BlockingScheduler(timezone=tz)

    # 添加定时任务
    scheduler.add_job(
        run_once,
        trigger=CronTrigger(hour=hour, minute=minute, timezone=tz),
        args=[config_path],
        id="daily_countdown",
        name="每日倒计时推送",
        misfire_grace_time=3600,  # 允许 1 小时的容错
    )

    logger.info(f"🤖 飞书倒计时机器人已启动！")
    logger.info(f"⏰ 每天 {push_time}（{timezone_str}）自动推送")
    logger.info(f"按 Ctrl+C 停止")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("机器人已停止")
        scheduler.shutdown()


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description="飞书自动倒计时机器人",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python src/main.py              # 定时调度模式（每天定时推送）
  python src/main.py --once       # 立即推送一次
  python src/main.py --config /path/to/config.yaml  # 指定配置文件
        """
    )

    parser.add_argument(
        "--once",
        action="store_true",
        help="单次执行模式：立即推送一次后退出"
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="指定配置文件路径（默认: 项目根目录下的 config.yaml）"
    )

    args = parser.parse_args()

    if args.once:
        # 单次执行模式
        success = run_once(args.config)
        sys.exit(0 if success else 1)
    else:
        # 定时调度模式
        # 启动时先推送一次（可选）
        logger.info("启动时执行首次推送...")
        run_once(args.config)
        # 然后启动定时调度
        run_scheduler(args.config)


if __name__ == "__main__":
    main()
