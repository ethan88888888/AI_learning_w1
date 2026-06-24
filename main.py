from utils.logger import setup_logger
from service.analyzer import analyze_price


def main():
    setup_logger()

    product_name = input("请输入商品名称：")
    result = analyze_price(product_name)
    print("\n📊 定价分析结果：")
    print(result)


if __name__ == "__main__":
    main()