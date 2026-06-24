from loguru import logger
import sys


def setup_logger():
    logger.remove()  # 清除默认配置

    # 输出到终端
    logger.add(sys.stdout, level="INFO", colorize=True)

    # 输出到文件
    logger.add(
        "logs/app_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="7 days",
        level="DEBUG"
    )