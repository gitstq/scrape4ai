# scrape4ai

> 輕量級零依賴 AI 網頁爬蟲 — 為 LLM、RAG 和資料管道打造的極速網頁內容提取工具。

[English](./README_en.md) | [繁體中文](./README_zh_TW.md) | [简体中文](./README.md)

---

## 🎉 專案介紹

**scrape4ai** 是一款專為 AI 應用場景設計的輕量級網頁爬蟲工具。使用純 Python asyncio 實作，核心零外部庫依賴，開箱即用，無需 Playwright、Selenium 等重型瀏覽器依賴。

爬蟲輸出的內容乾淨、結構化，直接可用於 LLM 推理、RAG 知識庫建構、資料分析管道等場景。

**靈感來源：** 參考了 [crawl4ai](https://github.com/unclecode/crawl4ai) 的產品思路（LLM-Friendly 網頁爬蟲），但採用完全不同的技術路線——純 Python 標準庫 + asyncio，無需瀏覽器內核，追求極致的輕量化與易用性。

---

## ✨ 核心特色

- 🪶 **零外部依賴**：核心模組僅使用 Python 標準庫（asyncio、html.parser、urllib），無需 Playwright/Selenium
- ⚡ **非同步並發**：基於 asyncio 實作，支援高並發爬取，可配置並發數
- 📄 **LLM-Ready 輸出**：自動將 HTML 轉換為乾淨 Markdown，保留標題層級、表格、程式碼區塊等結構
- 🔗 **智慧連結提取**：自動提取並規範化頁面內所有外鏈，支援相對 URL 轉絕對 URL
- 🚫 **追蹤參數清理**：自動剝離 UTM、fbclid、gclid 等追蹤參數
- 🛡️ **Robots.txt 合規**：預設尊重 robots.txt，可配置關閉
- 🔄 **自動重試**：指數退避重試機制，可配置重試次數
- 🌐 **代理支援**：支援 HTTP/SOCKS 代理
- ⏱️ **網域限速**：可配置每網域請求間隔，防止被封
- ⚙️ **CLI + API 雙介面**：既有命令列工具，也有 Python API
- 📊 **Sitemap 支援**：一鍵從 sitemap.xml 提取所有 URL
- 🇨🇳 **中文編碼優化**：自動識別 GBK/UTF-8，中文編碼修復

---

## 🚀 快速開始

### 環境需求

- Python 3.8+
- 推薦安裝 `aiohttp` 以獲得最佳非同步效能

### 安裝

```bash
# 方式一：pip 安裝（推薦，需要 aiohttp）
pip install scrape4ai aiohttp

# 方式二：從原始碼安裝
git clone https://github.com/gitstq/scrape4ai.git
cd scrape4ai
pip install -e .

# 中國大陸用戶推薦使用阿里雲鏡像
pip install scrape4ai aiohttp -i https://mirrors.aliyun.com/pypi/simple/
```

### Python API 使用

```python
import asyncio
from scrape4ai import AsyncCrawler

async def main():
    async with AsyncCrawler() as crawler:
        result = await crawler.crawl("https://example.com")

        print(f"標題: {result.title}")
        print(f"狀態: {result.status_code}")
        print(f"字數: {result.metadata.get('word_count', 0)}")
        print(f"連結數: {len(result.links)}")
        print("\n內容預覽:")
        print(result.content[:500])

asyncio.run(main())
```

### CLI 快速使用

```bash
# 爬取單個 URL（輸出 Markdown）
scrape4ai crawl https://example.com

# 輸出為 JSON 格式
scrape4ai crawl https://example.com --format json

# 查看回應標頭
scrape4ai crawl https://example.com --show-headers

# 批量爬取（檔案每行一個 URL）
scrape4ai batch urls.txt --output results/

# 從 sitemap.xml 提取 URL
scrape4ai sitemap https://example.com/sitemap.xml

# 檢查安裝狀態
scrape4ai doctor
```

### 批量爬取範例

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
        max_concurrent=5,     # 最大並發數
        rate_limit=1.0,        # 每網域每秒請求間隔
        timeout=20,            # 逾時秒數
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

## 📖 詳細使用指南

### 配置選項

```python
from scrape4ai.config import CrawlConfig

config = CrawlConfig(
    timeout=30,               # 請求逾時（秒）
    max_retries=3,            # 最大重試次數
    max_concurrent=5,        # 最大並發請求數
    rate_limit=0.5,           # 每網域請求間隔（秒）
    extract_images=True,      # 提取圖片 URL
    respect_robots_txt=True,  # 尊重 robots.txt
    user_agent="MyBot/1.0",   # 自訂 User-Agent
    proxy="http://proxy:8080", # HTTP 代理
    verify_ssl=True,          # 驗證 SSL 憑證
    blocked_domains=["ads.example.com"],  # 封鎖網域
    extra_headers={"X-Custom": "value"},  # 自訂請求頭
)
```

### 環境變數配置

```bash
export SCRAPE4AI_TIMEOUT=60
export SCRAPE4AI_MAX_CONCURRENT=10
export SCRAPE4AI_RATE_LIMIT=1.0
export SCRAPE4AI_PROXY=http://proxy:8080
export SCRAPE4AI_USER_AGENT="MyBot/1.0"
export SCRAPE4AI_ROBOTS_TXT=false
```

### 回傳結果欄位

| 欄位 | 型別 | 說明 |
|------|------|------|
| `url` | str | 實際爬取的 URL |
| `status_code` | int | HTTP 狀態碼 |
| `title` | str | 頁面標題 |
| `content` | str | 清洗後的 Markdown 內容 |
| `raw_html` | str | 原始 HTML |
| `links` | List[str] | 提取的所有外鏈 |
| `images` | List[str] | 提取的所有圖片 URL |
| `error` | str | 錯誤訊息（如有） |
| `metadata` | dict | 附加資訊（字數、圖片數等）|

---

## 💡 設計思路

### 為什麼做 scrape4ai？

市面上現有的網頁爬蟲主要分兩類：

1. **重型瀏覽器爬蟲**（Playwright/Selenium/Puppeteer）
   - 優點：能處理 JS 渲染，執行任意頁面邏輯
   - 缺點：依賴重（GB+ 級別），啟動慢，資源占用大，Python 非同步支援差

2. **輕量 HTTP 爬蟲**（requests/httpx）
   - 優點：輕量、快速、易用
   - 缺點：沒有內容提取，需要自己寫解析邏輯

**scrape4ai 的定位：** 填補中間空白——輕量得像 requests，但內建內容提取能力，直接輸出 LLM-Ready 的 Markdown。

### 技術選型

- **asyncio**：原生非同步 I/O，高並發低開銷
- **標準庫優先**：僅在必要時引入 aiohttp/httpx
- **HTMLParser**：純標準庫 HTML 解析，無需 BeautifulSoup
- **Dataclass**：清晰的配置管理
- **CLI + API 雙介面**：覆蓋腳本化和程式化使用場景

### 架構設計

```
scrape4ai/
├── __init__.py        # 公共 API
├── __version__.py     # 版本資訊
├── config.py          # 配置管理（CrawlConfig dataclass）
├── crawler.py          # 非同步爬蟲引擎
│   ├── AsyncCrawler   # 核心爬蟲類別
│   ├── CrawlResult    # 結果資料類別
│   └── RobotsTxt      # Robots.txt 解析器
├── extractor.py        # HTML → Markdown 提取器
│   ├── ContentExtractor  # 主提取器
│   └── MarkdownBuilder   # HTML→Markdown 狀態機
└── cli.py              # 命令列工具
```

### 後續路線圖

- [ ] 支援 JavaScript 渲染模式（可選 Playwright 後端）
- [ ] 支援增量爬取（斷點續傳）
- [ ] 支援儲存後端（MongoDB/PostgreSQL）
- [ ] 支援更多輸出格式（JSON-Lines、Ndjson）
- [ ] 深度爬取模式（自動發現並爬取子頁面）
- [ ] 內容去重（Simhash/MinHash）
- [ ] 更智慧的表格提取
- [ ] 效能基準測試套件

---

## 📦 包裝與部署

### 建構發布包

```bash
pip install build
python -m build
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

---

## 🤝 貢獻指南

歡迎提交 Issue 和 Pull Request！

```bash
git clone https://github.com/gitstq/scrape4ai.git
cd scrape4ai
pip install -e ".[dev]"
pytest tests/ -v
```

提交規範遵循 [Conventional Commits](https://www.conventionalcommits.org/)。

---

## 📄 開源授權

本專案採用 [MIT License](./LICENSE) 開源。
