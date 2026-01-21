# FXStreet Python News Bot - Complete Project Documentation

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Project Structure](#project-structure)
4. [Components & Modules](#components--modules)
5. [Configuration](#configuration)
6. [Workflow & Data Flow](#workflow--data-flow)
7. [Dependencies](#dependencies)
8. [Setup & Installation](#setup--installation)
9. [Usage](#usage)
10. [API Integrations](#api-integrations)
11. [Data Storage](#data-storage)
12. [Error Handling & Logging](#error-handling--logging)
13. [Telegram Integration](#telegram-integration)
14. [Future Improvements](#future-improvements)

---

## Project Overview

**FXStreet Python News Bot** is an automated financial news monitoring and analysis system that:

- **Scrapes** high/medium impact forex news from ForexFactory.com
- **Detects** new news items by comparing current scrapes with previous ones
- **Analyzes** news using DeepSeek AI (deepseek-reasoner model) to generate:
  - Unbiased summaries
  - Biased analysis with forecasts
  - Asset-specific impact predictions
- **Distributes** analyzed content to Telegram groups via topic-based messaging
- **Runs continuously** on a 10-minute interval schedule

### Key Features
- Automated web scraping using Selenium
- AI-powered news analysis with DeepSeek API
- Dual-channel Telegram distribution (unbiased & biased groups)
- Topic-based messaging for specific assets (CHF, AUD, CAD, NZD, EUR, GBP, DXY, JPY)
- Case-insensitive duplicate detection
- Comprehensive error handling and logging

---

## Architecture

The project follows a **modular, scheduler-driven architecture**:

```
┌─────────────────┐
│   run.py        │  Entry Point
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  scheduler.py   │  APScheduler (10-min intervals)
└────────┬────────┘
         │
         ├──► scraper.py ────────► news.json
         │
         ├──► compare.py ────────► old_news.json
         │
         ├──► deepseek.py ───────► DeepSeek API
         │
         └──► telegram_sender.py ─► Telegram API
```

### Design Patterns
- **Scheduler Pattern**: APScheduler manages periodic execution
- **Pipeline Pattern**: Sequential processing (scrape → compare → analyze → send)
- **Modular Design**: Each component is independent and testable
- **Configuration Centralization**: All config in `config.py`

---

## Project Structure

```
fxstreet_python/
│
├── run.py                          # Main entry point
├── requirements.txt                # Python dependencies
├── PROJECT_DOCUMENTATION.md        # This file
│
├── newsbot/                        # Main package
│   ├── __init__.py                 # Package marker
│   ├── config.py                   # Configuration & constants
│   ├── scraper.py                  # Web scraping logic
│   ├── compare.py                  # News comparison & deduplication
│   ├── deepseek.py                 # DeepSeek API integration
│   ├── scheduler.py                # APScheduler setup & workflow
│   ├── telegram_sender.py          # Telegram messaging functions
│   │
│   ├── news.json                   # Current scraped news (JSON)
│   ├── old_news.json               # Previous scraped news (JSON)
│   │
│   └── logs/                       # Log directory
│       └── deepseek_errors.log     # DeepSeek API error logs
│
└── venv/                           # Virtual environment (not in repo)
```

---

## Components & Modules

### 1. `run.py` - Entry Point
**Purpose**: Application entry point that initializes logging and starts the scheduler.

**Key Functions**:
- Sets up logging configuration (INFO level, timestamped format)
- Calls `start_scheduler()` from `scheduler.py`

**Code Flow**:
```python
logging.basicConfig(...)
if __name__ == "__main__":
    start_scheduler()
```

---

### 2. `config.py` - Configuration Management
**Purpose**: Centralized configuration for all components.

**Configuration Sections**:

#### File Paths
- `BASE_DIR`: Base directory for the newsbot package
- `NEWS_FILE`: Path to `news.json` (current scraped news)
- `OLD_NEWS_FILE`: Path to `old_news.json` (previous scraped news)
- `LOG_DIR`: Directory for log files

#### ForexFactory Settings
- `FOREXFACTORY_BASE`: Base URL (`https://www.forexfactory.com`)
- `FOREXFACTORY_NEWS_URL`: News page URL

#### DeepSeek API Configuration
- `DEEPSEEK_API_KEY`: API key (hardcoded)
- `DEEPSEEK_BASE_URL`: Base API URL (`https://api.deepseek.com`)
- `DEEPSEEK_MODEL`: Model name (`deepseek-reasoner`)
- `DEEPSEEK_URL`: Full endpoint URL

#### Telegram Configuration
- `TELEGRAM_TOKEN`: Bot token (hardcoded)
- `UNBIASED_GROUP_ID`: Group ID for unbiased news (-1003014580565)
- `BIASED_GROUP_ID`: Group ID for biased analysis (-1002600232801)

#### Asset-Topic Mapping
- `ASSET_TOPICS`: Dictionary mapping asset symbols to Telegram topic IDs
  ```python
  {
      "CHF": 83,
      "AUD": 84,
      "CAD": 85,
      "NZD": 86,
      "EUR": 3,
      "GBP": 4,
      "DXY": 2,
      "JYP": 1066,
  }
  ```

#### Target Assets
- `TARGET_ASSETS`: List of assets to analyze: `["CHF", "AUD", "CAD", "NZD", "EUR", "GBP", "DXY", "JYP"]`

---

### 3. `scraper.py` - Web Scraping Module
**Purpose**: Scrapes medium/high impact news from ForexFactory using Selenium.

**Key Functions**:

#### `_make_driver(headless=True)`
- Creates and configures Chrome WebDriver
- Uses `webdriver-manager` for automatic driver management
- Options:
  - Headless mode (`--headless=new`)
  - Disable GPU, sandbox, dev-shm
  - Custom user agent
  - Log level 3 (minimal logging)

#### `_absolute_url(href: str) -> str`
- Converts relative ForexFactory URLs to absolute URLs
- Handles various URL formats (relative, absolute, partial)

#### `fetch_forex_news(limit: int = 20, headless: bool = True) -> list`
- Main scraping function
- **Process**:
  1. Initializes Chrome driver
  2. Loads ForexFactory news page
  3. Waits for stories to load (20s timeout)
  4. Parses HTML with BeautifulSoup
  5. Filters for medium/high impact stories (`flexposts__story--medium`, `flexposts__story--high`)
  6. Extracts:
     - Title (from `.flexposts__story-title a`)
     - Source text (from `.flexposts__caption a` or `data-source` attribute)
     - Source URL (from caption link or story link)
  7. Saves to `news.json` with metadata:
     - `scraped_on_date`: Date in DD-MM-YYYY format (Asia/Kolkata timezone)
     - `scraped_on_time`: Time in HH:MM:SS format
     - `total_news`: Count of scraped items
     - `news`: Array of news items
  8. Returns list of news items

**Data Structure**:
```json
{
  "scraped_on_date": "12-01-2026",
  "scraped_on_time": "15:00:52",
  "total_news": 5,
  "news": [
    {
      "title": "News Headline",
      "source_text": "Source Name",
      "source_url": "https://..."
    }
  ]
}
```

**Error Handling**:
- Logs exceptions but continues processing
- Returns empty list on fatal errors
- Always closes driver in `finally` block

---

### 4. `compare.py` - News Comparison Module
**Purpose**: Detects new news items by comparing current and previous scrapes.

**Key Functions**:

#### `_safe_load(path: str) -> dict`
- Safely loads JSON file
- Returns `{"news": []}` if file doesn't exist or parsing fails
- Handles encoding issues

#### `_safe_write(path: str, data: dict)`
- Safely writes JSON file
- Creates parent directories if needed
- Handles encoding (UTF-8)

#### `get_new_items() -> List[Dict]`
- **Comparison Logic**:
  1. Loads `news.json` (current) and `old_news.json` (previous)
  2. Builds case-insensitive title set from old news (using `casefold()`)
  3. Iterates through current news items
  4. Checks if title (casefolded) exists in old titles
  5. Returns list of new items (not in old news)
  6. **Rotates files**: Saves current `news.json` to `old_news.json` after comparison

**Deduplication Method**:
- Case-insensitive title matching
- Strips whitespace before comparison
- Skips items with empty titles

**Return Value**:
- List of dictionaries with structure: `{"title": str, "source_text": str, "source_url": str}`

---

### 5. `deepseek.py` - AI Analysis Module
**Purpose**: Integrates with DeepSeek API to generate structured news analysis.

**Key Functions**:

#### `_coerce_json(text: str)`
- Extracts JSON from model output, even if wrapped in markdown code fences
- **Strategies**:
  1. Direct JSON parsing
  2. Regex extraction of first `{...}` block
  3. Remove markdown code fences (```json ... ```)
  4. Final parsing attempt
- Returns `None` if all attempts fail

#### `get_structured_analysis(headline: str, assets: list, link: str) -> dict`
- Makes API request to DeepSeek
- **Request Structure**:
  - Model: `deepseek-reasoner`
  - System message: Instructions for JSON-only output
  - User messages:
    1. Prompt template with analysis requirements
    2. JSON payload with headline, assets, news_source
- **Response Parsing**:
  - Extracts content from `choices[0].message.content`
  - Falls back to `choices[0].text` if needed
  - Uses `_coerce_json()` to parse
- **Fallback**: Returns empty structure if parsing fails

**Prompt Template**:
The system prompts DeepSeek to:
1. Summarize news in 3-5 lines
2. Generate biased version with forecast + reasoning
3. Provide impact forecast for each asset (Positive/Negative/Neutral)
4. Justify forecasts using fundamentals, sentiment, supply-demand, historical patterns
5. Conclude with assertive short-term market reaction statement

**Expected JSON Response**:
```json
{
  "headline": "News Title",
  "news_source": "https://...",
  "summary": "3-5 line summary",
  "biased_analysis": {
    "article": "Biased forecast article with reasoning",
    "conclusion": "Assertive short-term impact statement"
  },
  "forecasted_impact": [
    {
      "asset": "EUR",
      "impact": "Positive",
      "reasoning": "Detailed explanation"
    }
  ]
}
```

**Error Handling**:
- Logs status codes and errors
- Returns fallback structure on failure
- No retries (single attempt)

**Timeout**: 120 seconds

---

### 6. `scheduler.py` - Workflow Orchestration
**Purpose**: Manages the main processing cycle using APScheduler.

**Key Functions**:

#### `process_cycle()`
- **Main Workflow** (executed every 10 minutes):
  1. **Scrape**: Calls `fetch_forex_news(limit=20, headless=True)`
  2. **Compare**: Calls `get_new_items()` to detect new news
  3. **Process Each New Item**:
     - Calls `get_structured_analysis()` with headline, assets, and link
     - Extracts: `summary`, `article`, `conclusion`, `forecasted_impact`
     - Sends messages:
       - **Unbiased group**: Summary only (`send_to_unbiased_group`)
       - **Biased group summary**: (Currently commented out)
       - **Biased group article**: (Currently commented out)
       - **Topic messages**: Asset-specific messages (`send_biased_analysis_to_topics`)

**Error Handling**:
- Each step wrapped in try-except
- Continues processing even if one step fails
- Logs exceptions but doesn't stop the cycle

#### `start_scheduler()`
- Initializes `BlockingScheduler` with timezone `Asia/Kolkata`
- Adds job with `IntervalTrigger(minutes=10)`
- Runs initial cycle immediately
- Starts scheduler (blocks until interrupted)

**Scheduler Configuration**:
- Type: `BlockingScheduler`
- Timezone: `Asia/Kolkata`
- Interval: 10 minutes
- Job ID: `forex_news_cycle`
- Replace existing: `True`

---

### 7. `telegram_sender.py` - Telegram Integration
**Purpose**: Handles all Telegram messaging functionality.

**Key Functions**:

#### `escape_md_v2(text: str) -> str`
- Escapes special MarkdownV2 characters for Telegram
- **Special characters**: `_*[]()~`>#+\-=|{}.!`
- **Note**: URLs are NOT escaped (handled separately)

#### `_send_message(chat_id: int, text: str, topic_id: Optional[int] = None) -> bool`
- Core messaging function
- **Parameters**:
  - `chat_id`: Telegram group/channel ID
  - `text`: Message text (MarkdownV2 formatted)
  - `topic_id`: Optional topic/thread ID for forum groups
- **Request**:
  - Endpoint: `https://api.telegram.org/bot{TOKEN}/sendMessage`
  - Method: POST
  - Payload: `chat_id`, `text`, `parse_mode`, `disable_web_page_preview`, `message_thread_id` (if topic_id)
- **Returns**: `True` on success, `False` on failure
- **Timeout**: 15 seconds

#### `_make_clickable_source(source_text: str, source_url: str) -> str`
- Creates MarkdownV2 clickable link: `[SourceText](https://...)`
- Escapes display text but not URL
- Falls back to escaped text if URL is empty

#### `send_to_unbiased_group(title, source_text, source_url, summary)`
- Sends unbiased summary to unbiased group
- **Message Format**:
  ```
  📰 *Title*
  🔗 [Source](URL)
  
  📌 Summary
  ```
- Uses `UNBIASED_GROUP_ID` from config

#### `send_to_biased_group_summary(title, source_text, source_url, summary)`
- Sends summary to biased group (currently commented out in scheduler)
- Same format as unbiased group
- Uses `BIASED_GROUP_ID` from config

#### `send_to_biased_group_article(title, source_text, source_url, article, conclusion)`
- Sends full biased article + conclusion to biased group (currently commented out)
- **Message Format**:
  ```
  📰 *Title*
  🔗 [Source](URL)
  
  📊 Article
  
  👉 Conclusion
  ```

#### `send_biased_analysis_to_topics(analysis: dict)`
- Sends detailed messages to asset-specific topics
- **Process**:
  1. Extracts: `headline`, `news_source`, `summary`, `biased_article`, `conclusion`, `forecasted_impact`
  2. Iterates through `forecasted_impact` array
  3. Filters for `Positive` or `Negative` impacts only (skips `Neutral`)
  4. Looks up topic ID from `ASSET_TOPICS` mapping
  5. Sends message to topic if mapping exists
- **Message Format** (long, detailed):
  ```
  *Title*
  🔗 [Source](URL)
  
  📌 Summary
  
  📊 Biased Article
  
  👉 Conclusion
  
  Impact on *Asset*: *Positive/Negative*
  Reasoning: Detailed reasoning
  ```
- Uses `BIASED_GROUP_ID` with `topic_id` parameter

**Error Handling**:
- Logs warnings on send failures
- Continues processing other assets if one fails
- Returns silently on errors

---

## Configuration

### Environment Variables
Currently, all configuration is **hardcoded** in `config.py`. No `.env` file is used.

### Sensitive Data
⚠️ **Security Note**: The following are hardcoded in `config.py`:
- `DEEPSEEK_API_KEY`: `"sk-2073e40be19b4848a6c94310d8259069"`
- `TELEGRAM_TOKEN`: `"7656058871:AAHeUONJQFHUAXPKSViz2OYJSjQeb5qc9So"`
- Group IDs: `-1003014580565`, `-1002600232801`

**Recommendation**: Move to environment variables for production use.

### Timezone
- All timestamps use: `Asia/Kolkata` (IST)
- Scheduler timezone: `Asia/Kolkata`

---

## Workflow & Data Flow

### Complete Processing Cycle

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Scheduler Triggers (Every 10 minutes)                    │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Scrape ForexFactory News                                  │
│    - Load page with Selenium                                 │
│    - Parse HTML with BeautifulSoup                           │
│    - Filter medium/high impact stories                       │
│    - Save to news.json                                       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Compare with Previous Scrape                              │
│    - Load news.json (current)                                │
│    - Load old_news.json (previous)                           │
│    - Case-insensitive title comparison                       │
│    - Identify new items                                      │
│    - Rotate: news.json → old_news.json                       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. For Each New Item:                                        │
│    ┌─────────────────────────────────────────────┐          │
│    │ 4a. DeepSeek Analysis                        │          │
│    │     - Send headline + assets + link          │          │
│    │     - Receive structured JSON                │          │
│    │     - Extract: summary, article, conclusion, │          │
│    │       forecasted_impact                      │          │
│    └──────────────────┬──────────────────────────┘          │
│                       │                                      │
│    ┌──────────────────▼──────────────────────────┐          │
│    │ 4b. Send to Unbiased Group                   │          │
│    │     - Title + Source Link + Summary          │          │
│    └──────────────────────────────────────────────┘          │
│                       │                                      │
│    ┌──────────────────▼──────────────────────────┐          │
│    │ 4c. Send to Biased Topics                    │          │
│    │     - For each Positive/Negative impact:     │          │
│    │       * Find topic ID from ASSET_TOPICS      │          │
│    │       * Send detailed message to topic       │          │
│    └──────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────┘
```

### Data Transformation Pipeline

```
ForexFactory HTML
    ↓
BeautifulSoup Parsing
    ↓
News Items (title, source_text, source_url)
    ↓
JSON Storage (news.json)
    ↓
Comparison (get_new_items)
    ↓
New Items Only
    ↓
DeepSeek API
    ↓
Structured Analysis JSON
    ↓
Telegram Messages (MarkdownV2)
```

---

## Dependencies

### Python Packages (requirements.txt)

| Package | Version | Purpose |
|---------|---------|---------|
| `selenium` | >=4.10.0 | Web scraping with browser automation |
| `webdriver-manager` | >=4.0.0 | Automatic ChromeDriver management |
| `requests` | >=2.28.0 | HTTP requests (DeepSeek API, Telegram API) |
| `APScheduler` | >=3.10.0 | Task scheduling (10-minute intervals) |
| `pytz` | - | Timezone handling |
| `python-dateutil` | - | Date parsing utilities |
| `beautifulsoup4` | - | HTML parsing |
| `lxml` | - | XML/HTML parser backend for BeautifulSoup |

### System Requirements
- **Python**: 3.x (tested with 3.12)
- **Chrome/Chromium**: Required for Selenium (managed by webdriver-manager)
- **Internet Connection**: Required for scraping, API calls, Telegram

### Optional Dependencies
- `python-dotenv`: Not currently used (config is hardcoded)

---

## Setup & Installation

### Prerequisites
1. Python 3.x installed
2. Chrome/Chromium browser installed
3. Internet connection
4. DeepSeek API key (currently hardcoded)
5. Telegram bot token and group IDs (currently hardcoded)

### Installation Steps

1. **Clone/Navigate to Project Directory**
   ```bash
   cd fxstreet_python
   ```

2. **Create Virtual Environment** (if not exists)
   ```bash
   python -m venv venv
   ```

3. **Activate Virtual Environment**
   - **Windows**:
     ```bash
     venv\Scripts\activate
     ```
   - **Linux/Mac**:
     ```bash
     source venv/bin/activate
     ```

4. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Verify Installation**
   ```bash
   python -c "import selenium; import requests; import apscheduler; print('OK')"
   ```

6. **Configure** (if needed)
   - Edit `newsbot/config.py` to update:
     - API keys
     - Telegram tokens/IDs
     - Asset-topic mappings
     - Target assets

7. **Run Application**
   ```bash
   python run.py
   ```

### First Run
- Creates `news.json` and `old_news.json` if they don't exist
- Creates `logs/` directory
- Downloads ChromeDriver automatically (via webdriver-manager)
- Runs initial scrape cycle immediately
- Starts 10-minute interval scheduler

---

## Usage

### Starting the Bot
```bash
python run.py
```

### Expected Behavior
1. **Initial Cycle**: Runs immediately on startup
2. **Scheduled Cycles**: Every 10 minutes thereafter
3. **Console Output**: Logs INFO level messages with timestamps
4. **Continuous Operation**: Runs until interrupted (Ctrl+C)

### Stopping the Bot
- Press `Ctrl+C` (KeyboardInterrupt)
- Scheduler stops gracefully
- Logs "Scheduler stopped." message

### Monitoring
- **Console Logs**: Real-time INFO level logs
- **Log Files**: `newsbot/logs/deepseek_errors.log` (DeepSeek-specific errors)
- **Data Files**: 
  - `newsbot/news.json`: Current scraped news
  - `newsbot/old_news.json`: Previous scraped news (for comparison)

### Log Format
```
2025-01-12 15:00:52,123 [INFO] ==== Starting scrape cycle ====
2025-01-12 15:00:53,456 [INFO] Loading ForexFactory news page...
2025-01-12 15:01:10,789 [INFO] Scraped 5 news items.
2025-01-12 15:01:11,012 [INFO] Found 2 new items
2025-01-12 15:01:11,234 [INFO] Processing 2 new items...
2025-01-12 15:01:15,567 [INFO] DeepSeek Status: 200
2025-01-12 15:01:20,890 [INFO] ==== Cycle complete. Processed 2 items ====
```

---

## API Integrations

### 1. ForexFactory (Web Scraping)
- **Type**: Web scraping (no official API)
- **URL**: `https://www.forexfactory.com/news`
- **Method**: Selenium + BeautifulSoup
- **Rate Limiting**: None (respectful scraping with 10-minute intervals)
- **Data Extracted**:
  - News headlines
  - Source information
  - Source URLs
  - Impact levels (medium/high)

### 2. DeepSeek API
- **Base URL**: `https://api.deepseek.com`
- **Endpoint**: `/v1/chat/completions`
- **Method**: POST
- **Authentication**: Bearer token (API key in header)
- **Model**: `deepseek-reasoner`
- **Request Format**:
  ```json
  {
    "model": "deepseek-reasoner",
    "messages": [
      {"role": "system", "content": "..."},
      {"role": "user", "content": "..."}
    ]
  }
  ```
- **Response Format**:
  ```json
  {
    "choices": [{
      "message": {
        "content": "{...JSON...}"
      }
    }]
  }
  ```
- **Timeout**: 120 seconds
- **Error Handling**: Returns fallback structure on failure

### 3. Telegram Bot API
- **Base URL**: `https://api.telegram.org/bot{TOKEN}`
- **Endpoint**: `/sendMessage`
- **Method**: POST
- **Authentication**: Bot token in URL
- **Request Format**:
  ```json
  {
    "chat_id": -1003014580565,
    "text": "Message text",
    "parse_mode": "MarkdownV2",
    "disable_web_page_preview": false,
    "message_thread_id": 83  // Optional, for topics
  }
  ```
- **Response**: HTTP 200 on success
- **Timeout**: 15 seconds
- **Error Handling**: Logs warnings, continues processing

---

## Data Storage

### JSON Files

#### `news.json` (Current News)
```json
{
  "scraped_on_date": "12-01-2026",
  "scraped_on_time": "15:00:52",
  "total_news": 5,
  "news": [
    {
      "title": "News Headline",
      "source_text": "Source Name",
      "source_url": "https://example.com/article"
    }
  ]
}
```

#### `old_news.json` (Previous News)
- Same structure as `news.json`
- Used for comparison to detect new items
- Updated after each comparison cycle

### File Rotation
- After `get_new_items()` completes:
  1. Current `news.json` is copied to `old_news.json`
  2. Next scrape overwrites `news.json`
  3. Comparison uses both files to find new items

### Log Files
- **Location**: `newsbot/logs/`
- **File**: `deepseek_errors.log`
- **Format**: Timestamped error entries with status codes and metadata

---

## Error Handling & Logging

### Logging Configuration
- **Level**: INFO (default)
- **Format**: `%(asctime)s [%(levelname)s] %(message)s`
- **Location**: Console (stdout)
- **Module-Specific**: Each module sets its own logger

### Error Handling Strategy

#### Scraper (`scraper.py`)
- **Fatal Errors**: Logs exception, returns empty list
- **Individual Story Errors**: Logs and skips, continues processing
- **Driver Cleanup**: Always closes in `finally` block

#### Comparison (`compare.py`)
- **File Read Errors**: Returns empty dict, continues
- **File Write Errors**: Logs exception, continues
- **JSON Parse Errors**: Returns default structure

#### DeepSeek (`deepseek.py`)
- **API Errors**: Logs status code and response
- **JSON Parse Errors**: Logs warning, returns fallback structure
- **Network Errors**: Logs exception, returns fallback
- **No Retries**: Single attempt only

#### Scheduler (`scheduler.py`)
- **Scrape Failures**: Logs exception, continues to comparison
- **Comparison Failures**: Logs exception, uses empty list
- **DeepSeek Failures**: Logs exception, uses fallback structure
- **Telegram Failures**: Logs warning, continues to next item

#### Telegram (`telegram_sender.py`)
- **Send Failures**: Logs warning with status code
- **Network Errors**: Logs exception, returns False
- **Topic Mapping Errors**: Skips silently (logs debug if enabled)

### Fallback Behaviors
- **Empty News List**: Cycle completes, no messages sent
- **DeepSeek Failure**: Uses empty analysis structure, sends basic messages
- **Telegram Failure**: Logs warning, continues processing

---

## Telegram Integration

### Group Configuration

#### Unbiased Group
- **ID**: `-1003014580565`
- **Purpose**: Receive unbiased summaries only
- **Message Format**: Title + Source Link + Summary
- **No Topics**: Messages sent to main group

#### Biased Group
- **ID**: `-1002600232801`
- **Purpose**: Receive biased analysis and asset-specific messages
- **Message Types**:
  1. Summary (currently disabled)
  2. Full Article (currently disabled)
  3. Topic Messages (enabled) - Asset-specific detailed analysis

### Topic-Based Messaging

Topics are used for asset-specific messages in the biased group:

| Asset | Topic ID | Description |
|-------|----------|-------------|
| CHF | 83 | Swiss Franc |
| AUD | 84 | Australian Dollar |
| CAD | 85 | Canadian Dollar |
| NZD | 86 | New Zealand Dollar |
| EUR | 3 | Euro |
| GBP | 4 | British Pound |
| DXY | 2 | US Dollar Index |
| JYP | 1066 | Japanese Yen |

**Topic Message Criteria**:
- Only sent for `Positive` or `Negative` impacts
- `Neutral` impacts are skipped
- Asset must exist in `ASSET_TOPICS` mapping
- Message includes full analysis: summary, article, conclusion, impact, reasoning

### Message Formatting

#### MarkdownV2
- All messages use Telegram's MarkdownV2 format
- Special characters are escaped (except URLs)
- Emojis used for visual organization:
  - 📰 News headline
  - 🔗 Source link
  - 📌 Summary
  - 📊 Analysis article
  - 👉 Conclusion

#### URL Handling
- URLs are NOT escaped in MarkdownV2
- Format: `[Display Text](https://url.com)`
- Display text is escaped, URL is raw

---

## Future Improvements

### Security Enhancements
1. **Environment Variables**: Move API keys and tokens to `.env` file
2. **Secrets Management**: Use proper secrets management service
3. **API Key Rotation**: Implement key rotation mechanism

### Functionality Enhancements
1. **Retry Logic**: Add retries for DeepSeek API calls
2. **Rate Limiting**: Implement rate limiting for API calls
3. **Caching**: Cache DeepSeek responses to reduce API calls
4. **Database**: Replace JSON files with database (SQLite/PostgreSQL)
5. **Webhook Support**: Add Telegram webhook support for better reliability
6. **Multiple Sources**: Support additional news sources beyond ForexFactory
7. **Sentiment Analysis**: Add sentiment scoring to analysis
8. **Historical Tracking**: Track news impact over time

### Code Quality
1. **Type Hints**: Add comprehensive type hints
2. **Unit Tests**: Add unit tests for each module
3. **Integration Tests**: Add end-to-end tests
4. **Documentation**: Add docstrings to all functions
5. **Error Recovery**: Improve error recovery mechanisms
6. **Configuration Validation**: Validate config on startup

### Performance
1. **Async/Await**: Convert to async/await for better concurrency
2. **Parallel Processing**: Process multiple news items in parallel
3. **Caching**: Cache web scraping results
4. **Connection Pooling**: Use connection pooling for HTTP requests

### Monitoring & Observability
1. **Metrics**: Add metrics collection (success rates, API latency)
2. **Health Checks**: Add health check endpoint
3. **Alerting**: Add alerting for critical failures
4. **Dashboard**: Create monitoring dashboard

### User Experience
1. **Commands**: Add Telegram bot commands for manual triggers
2. **Filters**: Allow users to filter by asset or impact type
3. **Preferences**: User preferences for notification frequency
4. **Archive**: Archive old news with search functionality

---

## Troubleshooting

### Common Issues

#### 1. ChromeDriver Not Found
**Error**: `selenium.common.exceptions.WebDriverException`
**Solution**: 
- `webdriver-manager` should auto-download
- Ensure Chrome/Chromium is installed
- Check internet connection

#### 2. DeepSeek API Errors
**Error**: Status code != 200
**Solution**:
- Check API key validity
- Check API quota/limits
- Review `logs/deepseek_errors.log`

#### 3. Telegram Send Failures
**Error**: `Telegram send failed: 400/403/404`
**Solution**:
- Verify bot token
- Verify group IDs
- Check bot permissions in groups
- Verify topic IDs exist

#### 4. No New News Detected
**Possible Causes**:
- All news already processed (check `old_news.json`)
- Scraper not finding stories (check HTML structure)
- Comparison logic issue

#### 5. JSON Parse Errors
**Error**: `Failed to parse DeepSeek response`
**Solution**:
- Check `_coerce_json()` function
- Review DeepSeek response format
- Check prompt template

---

## License & Credits

### Dependencies
- **Selenium**: Browser automation
- **BeautifulSoup**: HTML parsing
- **APScheduler**: Task scheduling
- **Requests**: HTTP library
- **DeepSeek**: AI analysis API
- **Telegram Bot API**: Messaging platform

### Data Sources
- **ForexFactory**: News source (https://www.forexfactory.com)

---

## Contact & Support

For issues, questions, or contributions:
- Review logs in `newsbot/logs/`
- Check console output for error messages
- Verify configuration in `newsbot/config.py`

---

**Last Updated**: January 2026
**Version**: 1.0
**Status**: Production

