# newsbot/config.py
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Files
NEWS_FILE = os.path.join(BASE_DIR, "news.json")
OLD_NEWS_FILE = os.path.join(BASE_DIR, "old_news.json")
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# ForexFactory
FOREXFACTORY_BASE = "https://www.forexfactory.com"
FOREXFACTORY_NEWS_URL = f"{FOREXFACTORY_BASE}/news"

# DeepSeek (hardcoded as requested)
DEEPSEEK_API_KEY = "sk-2073e40be19b4848a6c94310d8259069"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-reasoner"
DEEPSEEK_URL = f"{DEEPSEEK_BASE_URL}/v1/chat/completions"

# Telegram config (hardcoded)
TELEGRAM_TOKEN = "7656058871:AAHeUONJQFHUAXPKSViz2OYJSjQeb5qc9So"
UNBIASED_GROUP_ID = -1003014580565
BIASED_GROUP_ID = -1002600232801

# Asset topics mapping
ASSET_TOPICS = {
    "CHF": 83,
    "AUD": 84,
    "CAD": 85,
    "NZD": 86,
    "EUR": 3,
    "GBP": 4,
    "DXY": 2,
    "JYP": 1066,
}

# Target assets
TARGET_ASSETS = [
    "CHF", "AUD", "CAD", "NZD", "EUR", "GBP", "DXY", "JYP",
]
