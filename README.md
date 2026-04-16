# scrape4ai

> 轻量级零依赖 AI 网页爬虫 — 为 LLM、RAG 和数据管道打造的极速网页内容提取工具。

[English](./README_en.md) | [繁體中文](./README_zh_TW.md) | 简体中文

---

## 🎉 项目介绍

**scrape4ai** 是一款专为 AI 应用场景设计的轻量级网页爬虫工具。使用纯 Python asyncio 实现，无需 Playwright、Selenium 等重型依赖，核心零外部库依赖，开箱即用。

爬虫输出的内容干净、结构化，直接可用于 LLM 推理、RAG 知识库构建、数据分析管道等场景。

**灵感来源：** 参考了 [crawl4ai](https://github.com/unclecode/crawl4ai) 的产品思路（LLM-Friendly 网页爬虫），但采用完全不同的技术路线——纯 Python 标准库 + asyncio，无需浏览器内核，追求极致的轻量化与易用性。

---

## ✨ 核心特性

- 🪶 **零外部依赖**：核心模块仅使用 Python 标准库（asyncio、html.parser、urllib），无需安装 Playwright/Selenium
- ⚡ **异步并发**：基于 asyncio 实现，支持高并发爬取，可配置并发数
- 📄 **LLM-Ready 输出**：自动将 HTML 转换为干净 Markdown，预留标题层级、表格、代码块等结构
- 🔗 **智能链接提取**：自动提取并规范化页面内所有外链，支持相对 URL 转绝对 URL
- 🚫 **追踪参数清理**：自动剥离 UTM、fbclid、gclid 等追踪参数
- 🛡️ **Robots.txt 合规**：默认尊重 robots.txt，可配置关闭
- 🔄 **自动重试**：指数退避重试机制，可配置重试次数
- 🌐 **代理支持**：支持 HTTP/SOCKS 代理
- ⏱️ **域名限速**：可配置每域名请求间隔，防止被封
- ⚙️ **CLI + API 双接口**：既有命令行工具，也有 Python API
- 📊 **Sitemap 支持**：一键从 sitemap.xml 提取所有 URL
- 🇨🇳 **中文场景优化**：自动识别 GBK/UTF-8，中文编码修复

---

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 推荐安装 `aiohttp` 以获得最佳异步性能

### 安装

```bash
# 方式一：pip 安装（推荐，需要 aiohttp）
pip install scrape4ai aiohttp

# 方式二：从源码安装
git clone https://github.com/gitstq/scrape4ai.git
cd scrape4ai
pip install -e .

# 中国大陆用户推荐使用阿里云镜像
pip install scrape4ai aiohttp -i https://mirrors.aliyun.com/pypi/simple/
```

### 依赖说明

| 依赖 | 必要性 | 说明 |
|------|--------|------|
| aiohttp | 推荐 | 异步 HTTP 客户端，性能最佳 |
| httpx | 可选 | 同步/异步两用 HTTP 客户端 |
| Python 标准库 | 必须 | asyncio, html.parser, urllib, re |

### Python API 使用

```python
import asyncio
from scrape4ai import AsyncCrawler

async def main():
    async with AsyncCrawler() as crawler:
        result = await crawler.crawl("https://example.com")

        print(f"标题: {result.title}")
        print(f"状态: {result.status_code}")
        print(f"字数: {result.metadata.get('word_count', 0)}")
        print(f"链接数: {len(result.links)}")
        print("\n内容预览:")
        print(result.content[:500])

asyncio.run(main())
```

### CLI 快速使用

```bash
# 爬取单个 URL（输出 Markdown）
scrape4ai crawl https://example.com

# 输出为 JSON 格式
scrape4ai crawl https://example.com --format json

# 查看响应头
scrape4ai crawl https://example.com --show-headers

# 批量爬取（文件每行一个 URL）
scrape4ai batch urls.txt --output results/

# 从 sitemap.xml 提取 URL
scrape4ai sitemap https://example.com/sitemap.xml

# 检查安装状态
scrape4ai doctor
```

### 批量爬取示例

```python
import asyncio
from scrape4ai import AsyncCrawler
from scrape4ai.config import CrawlConfig

async def main():
    urls = [
        "https://example.com",
        "https://httpbin.org/html",
        "https://www.python.org/",
    ]

    config = CrawlConfig(
        max_concurrent=5,     # 最大并发数
        rate_limit=1.0,        # 每域名每秒请求间隔
        timeout=20,            # 超时秒数
    )

    async with AsyncCrawler(config) as crawler:
        results = await crawler.crawl_batch(urls, show_progress=True)

        for result in results:
            if result.status_code == 200:
                print(f"[OK] {result.title or result.url}")
            else:
                print(f"[ERR] {result.url} -> {result.error}")

asyncio.run(main())
```

---

## 📖 详细使用指南

### 配置选项

```python
from scrape4ai.config import CrawlConfig

config = CrawlConfig(
    timeout=30,               # 请求超时（秒）
    max_retries=3,            # 最大重试次数
    max_concurrent=5,        # 最大并发请求数
    rate_limit=0.5,           # 每域名请求间隔（秒）
    extract_images=True,      # 提取图片 URL
    respect_robots_txt=True,  # 尊重 robots.txt
    user_agent="MyBot/1.0",   # 自定义 User-Agent
    proxy="http://proxy:8080", # HTTP 代理
    verify_ssl=True,          # 验证 SSL 证书
    blocked_domains=["ads.example.com"],  # 屏蔽域名
    extra_headers={"X-Custom": "value"},  # 自定义请求头
)
```

### 环境变量配置

```bash
export SCRAPE4AI_TIMEOUT=60
export SCRAPE4AI_MAX_CONCURRENT=10
export SCRAPE4AI_RATE_LIMIT=1.0
export SCRAPE4AI_PROXY=http://proxy:8080
export SCRAPE4AI_USER_AGENT="MyBot/1.0"
export SCRAPE4AI_ROBOTS_TXT=false
```

### 批量爬取并保存到文件

```bash
# 创建 URL 列表文件
echo "https://example.com" > urls.txt
echo "https://httpbin.org/html" >> urls.txt
echo "https://www.python.org/" >> urls.txt

# 批量爬取，输出到 results 目录
scrape4ai batch urls.txt --output scrape4ai_output --format md --progress
```

### 从 Sitemap 爬取

```python
import asyncio
from scrape4ai import AsyncCrawler

async def main():
    async with AsyncCrawler() as crawler:
        # 提取 sitemap 中的所有 URL
        urls = await crawler.crawl_sitemap(
            "https://example.com/sitemap.xml",
            max_urls=100
        )

        print(f"发现 {len(urls)} 个 URL")
        # 批量爬取
        results = await crawler.crawl_batch(urls[:20], show_progress=True)
```

### 返回结果字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `url` | str | 实际爬取的 URL |
| `status_code` | int | HTTP 状态码 |
| `title` | str | 页面标题 |
| `content` | str | 清洗后的 Markdown 内容 |
| `raw_html` | str | 原始 HTML |
| `links` | List[str] | 提取的所有外链 |
| `images` | List[str] | 提取的所有图片 URL |
| `error` | str | 错误信息（如有） |
| `metadata` | dict | 附加信息（字数、图片数等） |

---

## 💡 设计思路

### 为什么做 scrape4ai？

市面上的网页爬虫主要分两类：

1. **重型浏览器爬虫**（Playwright/Selenium/Puppeteer）
   - 优点：能处理 JS 渲染，执行任意页面逻辑
   - 缺点：依赖重（GB+级别），启动慢，资源占用大，Python 异步支持差

2. **轻量 HTTP 爬虫**（requests/httpx）
   - 优点：轻量、快速、易用
   - 缺点：没有内容提取，需要自己写解析逻辑

**scrape4ai 的定位：** 填补中间空白——轻量得像 requests，但内置内容提取能力，直接输出 LLM-Ready 的 Markdown。

### 技术选型

- **asyncio**：原生异步 I/O，高并发低开销
- **标准库优先**：仅在必要时引入 aiohttp/httpx
- **HTMLParser**：纯标准库 HTML 解析，无需 BeautifulSoup
- **Dataclass**：清晰的配置管理
- **CLI + API 双接口**：覆盖脚本化和程序化使用场景

### 架构设计

```
scrape4ai/
├── __init__.py        # 公共 API
├── __version__.py     # 版本信息
├── config.py          # 配置管理（CrawlConfig dataclass）
├── crawler.py          # 异步爬虫引擎
│   ├── AsyncCrawler   # 核心爬虫类
│   ├── CrawlResult    # 结果数据类
│   └── RobotsTxt      # Robots.txt 解析器
├── extractor.py        # HTML → Markdown 提取器
│   ├── ContentExtractor  # 主提取器
│   └── MarkdownBuilder   # HTML→Markdown 状态机
└── cli.py              # 命令行工具
```

### 后续路线图

- [ ] 支持 JavaScript 渲染模式（可选 Playwright 后端）
- [ ] 支持增量爬取（断点续传）
- [ ] 支持存储后端（MongoDB/PostgreSQL）
- [ ] 支持更多输出格式（JSON-Lines、Ndjson）
- [ ] 深度爬取模式（自动发现并爬取子页面）
- [ ] 内容去重（Simhash/MinHash）
- [ ] 更智能的表格提取
- [ ] 性能基准测试套件

---

## 📦 打包与部署

### 构建发布包

```bash
# 构建 wheel 包
pip install build
python -m build

# 构建源码包
python -m build --sdist
```

### Docker 部署

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN pip install scrape4ai[aiohttp]
COPY urls.txt /app/
RUN scrape4ai batch urls.txt --output /app/results
CMD ["sleep", "infinity"]
```

### CI/CD 集成

```yaml
# GitHub Actions 示例
- name: Scrape URLs
  run: |
    pip install scrape4ai[aiohttp]
    scrape4ai batch urls.txt --output results/
```

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

```bash
# 克隆仓库
git clone https://github.com/gitstq/scrape4ai.git
cd scrape4ai

# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest tests/ -v

# 代码检查
ruff check .
ruff format .
```

提交规范遵循 [Conventional Commits](https://www.conventionalcommits.org/)。

---

## 📄 开源协议

本项目采用 [MIT License](./LICENSE) 开源。
