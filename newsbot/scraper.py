# newsbot/scraper.py
import json
import logging
import os
import time
from datetime import datetime
import pytz
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .config import NEWS_FILE

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# FXStreet URL
FXSTREET_NEWS_URL = "https://www.fxstreet.com/news"
FXSTREET_BASE = "https://www.fxstreet.com"

def _make_driver(headless=True):
    options = Options()
    if headless:
        # use new headless flag for modern Chrome
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--log-level=3")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def _absolute_url(href: str) -> str:
    """Convert relative FXStreet path to absolute URL if needed."""
    if not href:
        return ""
    if href.startswith("http://") or href.startswith("https://"):
        return href
    # sometimes href like '/news/12345-foo' or just 'news/123'
    if href.startswith("/"):
        return FXSTREET_BASE + href
    return FXSTREET_BASE + "/" + href.lstrip("/")

def fetch_forex_news(limit: int = 20, headless: bool = True) -> list:
    """
    Scrape news from FXStreet and save to NEWS_FILE.
    Returns list of items: {title, source_text, source_url}
    """
    driver = None
    news_list = []
    try:
        driver = _make_driver(headless=headless)
        wait = WebDriverWait(driver, 30)
        logger.info("Loading FXStreet news page...")
        driver.get(FXSTREET_NEWS_URL)

        # Wait for headlines (most reliable)
        try:
            wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "h4.fxs_headline_tiny a")
                )
            )
        except Exception:
            logger.warning("Timed out waiting for headlines - will attempt to parse anyway.")

        # Allow author & time to render
        time.sleep(2)

        now = datetime.now(pytz.timezone("Asia/Kolkata"))
        curr_date = now.strftime("%d-%m-%Y")
        curr_time = now.strftime("%H:%M:%S")

        # Find headlines directly
        headlines = driver.find_elements(
            By.CSS_SELECTOR, "h4.fxs_headline_tiny a"
        )

        count = 0
        for h in headlines:
            if count >= limit:
                break
            try:
                title = h.text.strip()
                url = h.get_attribute("href")

                # Skip malformed headlines
                if not title or not url:
                    continue

                # Ensure URL is absolute
                source_url = _absolute_url(url)

                item = {
                    "title": title,
                    "source_text": "FXStreet",
                    "source_url": source_url
                }
                news_list.append(item)
                count += 1
            except Exception as e:
                logger.exception("Skipping headline due to error: %s", e)
                continue

        payload = {
            "scraped_on_date": curr_date,
            "scraped_on_time": curr_time,
            "total_news": len(news_list),
            "news": news_list
        }

        # ensure directory exists
        dirname = os.path.dirname(NEWS_FILE)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)

        with open(NEWS_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=4)

        logger.info("Scraped %d news items.", len(news_list))
        return news_list

    except Exception as e:
        logger.exception("Fatal scrape error: %s", e)
        return []
    finally:
        if driver:
            driver.quit()
