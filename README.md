# W1 学习笔记 · Python工程基础
> 项目：`price_watcher` — 输入商品名，调用 AI 分析定价策略
> 涵盖：uv / 分层目录 / pydantic-settings / loguru / 异常处理 / ruff

---

## 目录
1. [uv — 项目与依赖管理](#1-uv--项目与依赖管理)
2. [分层目录结构](#2-分层目录结构)
3. [pydantic-settings — 配置管理](#3-pydantic-settings--配置管理)
4. [loguru — 日志系统](#4-loguru--日志系统)
5. [异常处理 try/except](#5-异常处理-tryexcept)
6. [ruff — 代码质量检查](#6-ruff--代码质量检查)
7. [完整项目代码](#7-完整项目代码)
8. [核心概念速查](#8-核心概念速查)

---

## 1. uv — 项目与依赖管理

### uv 是什么
用 Rust 写的包管理器，替代 `pip + venv` 两个工具，速度快 10 倍。

### 旧方式 vs uv 对比

| 旧方式 | uv 方式 |
|---|---|
| `python -m venv .venv` | `uv init`（自动建虚拟环境） |
| `source .venv/bin/activate` | 不需要手动激活 |
| `pip install openai` | `uv add openai` |
| 手动 `pip freeze > requirements.txt` | 自动写入 `pyproject.toml` |
| `pip install -r requirements.txt` | `uv sync` |

### 常用命令

```bash
uv init price_watcher     # 初始化项目，自动建虚拟环境 + pyproject.toml
uv init .                 # 在当前目录初始化（不新建子文件夹）
uv add openai loguru      # 安装依赖（可一次装多个，空格分开）
uv add ruff --dev         # 安装开发工具（不是项目本身需要的库）
uv sync                   # 按 pyproject.toml 装好所有依赖
uv run python main.py     # 在虚拟环境里运行程序（未激活时用）
uv run ruff check .       # 在虚拟环境里运行 ruff（未激活时用）
```

### uv init 后生成的文件

```
price_watcher/
├── .venv/           ← 虚拟环境文件夹（自动建，不上传 git）
├── pyproject.toml   ← 依赖记录文件（替代 requirements.txt）
├── uv.lock          ← 锁文件，保证别人装一样的版本
└── main.py          ← 自动生成的入口文件
```

### pyproject.toml 长什么样

```toml
[project]
name = "price-watcher"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = [
    "loguru>=0.7.3",
    "openai>=2.43.0",
    "pydantic-settings>=2.14.2",
]
```

### uv run 是什么，什么时候用

**本质：** 终端命令和 Python 代码是两个不同的世界。

- **终端命令**（`ruff check .` / `python main.py`）：终端需要知道去哪里找这个程序
- **Python 代码**（`from openai import OpenAI`）：Python 启动后自己知道去 `.venv` 里找库

```
已激活 .venv（终端前面有 (.venv)）→ 直接用，不需要 uv run
没激活 .venv                      → 终端命令需要加 uv run
```

**判断方法：** 看终端前面有没有 `(.venv)`
```bash
(.venv) hanyixin@Mac %   ← 已激活，直接用
hanyixin@Mac %           ← 未激活，加 uv run
```

### uv add 和 pip install 的本质区别

`pip install openai` — 装完就装完了，**不自动记录**，别人拿到项目不知道要装什么。

`uv add openai` — 装完**自动写进 `pyproject.toml`**，别人 `uv sync` 一键复现环境。

> 类比：`pip install` 是买东西放冰箱不写购物清单；`uv add` 是买完同时更新购物清单。

---

## 2. 分层目录结构

### 为什么要分层
让每个文件只干一件事，代码清晰，出问题好找，后期好维护。

### 标准结构

```
price_watcher/
├── core/
│   └── config.py       ← 配置管理（整个项目都要用的）
├── utils/
│   └── logger.py       ← 工具函数（日志等通用工具）
├── service/
│   └── analyzer.py     ← 业务逻辑（真正干活的代码）
├── logs/               ← 日志文件存放目录
├── main.py             ← 入口，只负责启动，不写业务逻辑
├── .env                ← API Key（绝对不上传 git）
├── .venv/              ← 虚拟环境（不上传 git）
└── pyproject.toml      ← 依赖记录
```

### 各层职责

| 目录 | 职责 | 类比 |
|---|---|---|
| `core/` | 配置、基础设置 | 店铺营业执照、联系方式 |
| `utils/` | 通用工具函数 | 计算器、打印机 |
| `service/` | 具体业务逻辑 | 下单、发货、客服 |
| `main.py` | 启动入口 | 店长，只负责开门 |

### 建目录和文件的命令

```bash
mkdir core utils service logs   # 建文件夹
touch core/config.py utils/logger.py service/analyzer.py .env  # 建空文件
```

---

## 3. pydantic-settings — 配置管理

### 为什么需要它
API Key 不能硬写在代码里，推到 GitHub 几分钟内就会被扫描工具发现并滥用。

```python
# ❌ 错误做法
api_key = "sk-xxxxxxxx"   # 推到 GitHub 就泄露

# ✅ 正确做法
# 放在 .env 文件里，用 pydantic-settings 读取
```

### .env 文件

```
QWEN_API_KEY=sk-xxxxxxxx
APP_ENV=development
LOG_LEVEL=INFO
```

**.env 必须加入 .gitignore，绝对不能上传 git！**

### core/config.py 完整代码

```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    qwen_api_key: str           # 必填，没有就报错
    app_env: str = "development" # 有默认值，.env 没写就用这个
    log_level: str = "INFO"     # 有默认值

    class Config:
        env_file = ".env"       # 告诉 BaseSettings 去哪里读配置


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

### 逐行解释

**`class Settings(BaseSettings)`**
- `BaseSettings` 是 pydantic-settings 提供的类，能自动读 `.env` 文件
- `Settings` 继承它，获得这个能力

**字段定义：**
```python
qwen_api_key: str           # 变量名: 类型，必填
app_env: str = "development" # 变量名: 类型 = 默认值，选填
```
- 变量名要和 `.env` 里的 key 对应（自动大小写转换）
- `QWEN_API_KEY` → 自动匹配 `qwen_api_key`

**`class Config`（内部类）**
- 这是 pydantic 规定的写法，专门给 `Settings` 传配置参数
- `env_file = ".env"` 告诉 Settings 去哪个文件读配置
- 你不需要自己调用它，pydantic 自动读

**`@lru_cache`（装饰器）**
- `@` 是装饰器语法，给函数套上额外功能
- `lru_cache` 给函数加上缓存：第一次调用去读 `.env`，之后直接返回缓存，不重复读文件
- `LRU = Least Recently Used`，名字不重要，记住功能就行

```
第一次调用 get_settings() → 读 .env 文件 → 存起来
第二次调用 get_settings() → 直接返回上次的结果，不读文件
```

**`-> Settings`（类型提示）**
- 箭头后面写返回值类型，告诉你这个函数返回 Settings 对象
- 只是给人和编辑器看的说明书，去掉也能运行
- `-> str` = 返回字符串，`-> int` = 返回整数

**`Settings()`**
- 类名加括号 = 创建这个类的实例（对象）
- 创建时自动读 `.env` 文件，把值填进去

### 使用方法

```python
# 在任何文件里这样用
from core.config import get_settings

settings = get_settings()
print(settings.qwen_api_key)  # 拿到 API Key
print(settings.app_env)       # 拿到 "development"
```

---

## 4. loguru — 日志系统

### 为什么用 loguru，不用 logging

```python
# Python 自带 logging，非常啰嗦
import logging
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.info("终于能用了")

# loguru，两行搞定
from loguru import logger
logger.info("直接用")
```

### logging 各行解释（了解原理）

| 代码 | 作用 |
|---|---|
| `logging.getLogger(__name__)` | 创建 logger，用文件名命名 |
| `logging.StreamHandler()` | 创建输出器（出口），输出到终端 |
| `logging.Formatter('...')` | 创建格式器，定义日志长什么样 |
| `handler.setFormatter(formatter)` | 把格式器装到输出器上 |
| `logger.addHandler(handler)` | 把输出器装到 logger 上 |
| `logger.setLevel(logging.INFO)` | 设置记录级别 |

> 类比：`logger`=水源，`handler`=水管，`formatter`=水管形状。logging 要自己组装，loguru 出厂已组装好。

### 日志级别（从低到高）

```
DEBUG    ← 最详细，开发时用，什么都记
INFO     ← 正常运行信息（"开始分析"、"分析完成"）
WARNING  ← 警告，还没出错但要注意
ERROR    ← 出错了
CRITICAL ← 严重错误，程序要崩了
```

设置 `level="INFO"` = INFO 及以上都记录，DEBUG 忽略。

> 类比：DEBUG=监控摄像头每帧都录；INFO=只记"几点开门关门"；ERROR=记"收到假币"

### utils/logger.py 完整代码

```python
from loguru import logger
import sys


def setup_logger():
    logger.remove()   # 清除默认配置，自己来设置

    # 输出到终端
    logger.add(sys.stdout, level="INFO", colorize=True)

    # 输出到文件
    logger.add(
        "logs/app_{time:YYYY-MM-DD}.log",  # 文件名带日期
        rotation="1 day",                   # 每天新建一个文件
        retention="7 days",                 # 只保留最近7天
        level="DEBUG"                       # 文件里记录更详细
    )
```

> 类比：终端输出=店里大屏幕只显示重要信息；文件输出=后台录像每天一盘磁带保留7天

### setup_logger 和 logger 的分工

```
setup_logger()  →  配置（去哪里输出、保存几天）—— 只调用一次，在 main.py 最开始
logger.info()   →  使用（真正记录日志）—— 在任何文件里直接用
```

`logger` 是全局对象，`setup_logger()` 配置一次，全项目生效。就像开店时把灯打开，之后所有员工直接用灯，不需要每人再开一次。

### 使用方法

```python
from loguru import logger

logger.debug("调试信息")
logger.info("开始分析商品: {}", product_name)   # {} 占位符
logger.info(f"开始分析商品: {product_name}")    # f-string，效果一样
logger.warning("注意了")
logger.error("出错了: {}", e)
logger.critical("严重错误")
```

### 终端输出格式

```
2026-06-23 03:16:25.062 | INFO | service.analyzer:analyze_price:16 - 开始分析商品: iphone
时间                      级别   文件名:函数名:行号               你写的内容
```

---

## 5. 异常处理 try/except

### 为什么需要异常处理

```python
# 没有异常处理
response = client.chat.completions.create(...)
# 网络断了 → 程序直接崩溃，用户看到一堆红字，不知道哪里出错

# 有异常处理
try:
    response = client.chat.completions.create(...)
except Exception as e:
    logger.error("失败: {}", e)
    return "分析失败"
# 网络断了 → 记录日志 → 程序继续运行，用户看到友好提示
```

### 基本结构

```python
try:
    # 去做可能出错的事
    # 任何一行出错，立刻跳到 except，剩下的不执行
except Exception as e:
    # 出错了在这里处理
    # e 里面装着错误信息
finally:
    # 不管有没有出错，最后都执行（可选）
```

### Exception 是什么

Python 里所有错误都叫 Exception（异常）：

```
网络断了        → ConnectionError
文件找不到      → FileNotFoundError
除以零          → ZeroDivisionError
API Key 错误    → AuthenticationError
```

写 `Exception` 就是"捕获所有类型的错误"。

### `as e` 是什么

把错误对象起名叫 `e`，可以打印出来看具体是什么错：

```python
except Exception as e:
    print(type(e))  # 错误类型，比如 ConnectionError
    print(e)        # 错误原因，比如 "Connection timeout"
```

`e` 只是变量名，叫 `err` 或 `error` 也行，习惯用 `e`。

### Python 怎么知道哪里出错了

Python 执行每一行时都在"监视"，哪行出问题自动感知，把错误信息打包成 Exception 交给你，不需要你告诉它。

### try/except 执行流程

```
try:
    第1行 ✓ 执行
    第2行 ✓ 执行
    第3行 ✗ 出错！→ 立刻跳到 except，第4行不执行了
except Exception as e:
    处理错误
```

---

## 6. ruff — 代码质量检查

### ruff 是什么
代码检查工具，帮你找出代码里的问题：格式不规范、导入了没用的库、代码风格不统一。

> 类比：Word 里的拼写检查，写完帮你找错别字。

### 安装

```bash
uv add ruff --dev   # --dev 表示开发工具，上线不需要
```

### 常用命令

```bash
ruff check .    # 检查当前目录所有文件，找问题
ruff format .   # 自动格式化代码
```

---

## 7. 完整项目代码

### 目录结构

```
price_watcher/
├── core/
│   └── config.py
├── utils/
│   └── logger.py
├── service/
│   └── analyzer.py
├── logs/
├── main.py
├── .env
└── pyproject.toml
```

### .env

```
QWEN_API_KEY=你的真实Key
APP_ENV=development
LOG_LEVEL=INFO
```

### core/config.py

```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    qwen_api_key: str
    app_env: str = "development"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

### utils/logger.py

```python
from loguru import logger
import sys


def setup_logger():
    logger.remove()
    logger.add(sys.stdout, level="INFO", colorize=True)
    logger.add(
        "logs/app_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="7 days",
        level="DEBUG"
    )
```

### service/analyzer.py

```python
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
```

### main.py

```python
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
```

---

## 8. 核心概念速查

### Python 基础概念

**函数定义与调用**
```python
# 定义
def analyze_price(product_name: str) -> str:
    return "结果"

# 调用（同时接收返回值）
result = analyze_price("iphone")  # 两件事同时发生：调用 + 接收返回值
```

**类与实例**
```python
class Settings(BaseSettings):   # 类 = 设计图纸
    ...

settings = Settings()           # 实例 = 按图纸造出来的东西
settings.qwen_api_key           # . 访问实例里的属性
```

**类型提示**
```python
def func(name: str) -> int:   # 参数类型: str，返回值类型: int
    ...
# 只是给人和编辑器看的，不影响运行
```

**f-string**
```python
product_name = "iphone"
f"分析「{product_name}」"   # → "分析「iphone」"
```

**装饰器 @**
```python
@lru_cache          # 给下面的函数套上缓存功能
def get_settings():
    ...
```

**`if __name__ == "__main__"`**
```python
if __name__ == "__main__":
    main()
```
- 直接运行这个文件 → `__name__ = "__main__"` → 执行 `main()`
- 被别的文件导入 → `__name__ = 文件名` → 不执行 `main()`
- **固定写法，所有程序入口文件都这样写**

**print 多个值**
```python
print("商品名:", product_name)   # 逗号分隔，自动加空格
# 等价于
print(f"商品名: {product_name}")
```

**`__name__` 在不同文件里的值**
```bash
uv run python main.py  # 直接运行 main.py
```
```
main.py      → __name__ = "__main__"   ← 被直接运行
analyzer.py  → __name__ = "analyzer"  ← 被导入
logger.py    → __name__ = "logger"    ← 被导入
config.py    → __name__ = "config"    ← 被导入
```

### OpenAI 库调用格式

```python
from openai import OpenAI

# 创建客户端
client = OpenAI(
    api_key="你的Key",
    base_url="接口地址"   # 换成其他厂商地址就能用他们的模型
)

# 调用 AI（固定格式记住就行）
response = client.chat.completions.create(
    model="模型名",
    messages=[
        {"role": "system", "content": "系统设定"},  # 可选
        {"role": "user", "content": "你的问题"},
        {"role": "assistant", "content": "AI回复"}, # 多轮对话时用
    ]
)

# 取结果（标准 OpenAI 格式）
result = response.choices[0].message.content

# 阿里云兼容模式取结果
result = response.text
```

**role 三种类型：**
- `"system"` → 系统设定，告诉 AI 它是什么角色
- `"user"` → 你说的话
- `"assistant"` → AI 说的话（多轮对话时用）

**兼容 OpenAI 格式**：阿里云、其他厂商的接口故意做成和 OpenAI 一样的格式，换 `base_url` 就能用，代码不用改。

### 安全规则

```
✅ API Key 放在 .env 文件里
✅ .env 加入 .gitignore
✅ 代码里用 settings.qwen_api_key 读取
❌ 不能把 Key 硬写在代码里
❌ 不能把 Key 告诉任何人
❌ 不能把 .env 上传 git
```

### 项目启动流程

```bash
# 第一次搭建
uv init price_watcher
cd price_watcher
mkdir core utils service logs
touch core/config.py utils/logger.py service/analyzer.py .env
uv add openai pydantic-settings loguru
uv add ruff --dev

# 每次运行
python main.py   # 已激活 .venv
# 或
uv run python main.py  # 未激活 .venv

# 代码检查
ruff check .
ruff format .

# 别人拿到项目
uv sync   # 一键装好所有依赖
```

---

> 📌 **记住这句话：** W1 的本质是建立工程习惯——配置和代码分离、日志记录、错误处理、依赖管理。这四件事在你以后所有项目里都要做。
