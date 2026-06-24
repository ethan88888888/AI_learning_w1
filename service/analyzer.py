from loguru import logger
from core.config import get_settings


def analyze_price(product_name: str) -> str:
    settings = get_settings()

    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=settings.qwen_api_key,
            base_url="https://ws-jfbtoo9uo35lo8tc.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
        )

        logger.info("开始分析商品: {}", product_name)

        response = client.chat.completions.create(
            model="qwen-max",
            messages=[
                {
                    "role": "user",
                    "content": f"我在京东即时零售平台卖数码产品，请帮我分析「{product_name}」的定价策略，包括建议定价区间、竞争策略、注意事项，200字以内。"
                }
            ]
        )
        result = response.text
        logger.info("分析完成: {}", product_name)
        return result

    except Exception as e:
        logger.error("分析失败: {}", e)
        return f"分析失败：{e}"