import logging
from typing import List
import httpx
from bs4 import BeautifulSoup
from models import Vacancy

logger = logging.getLogger(__name__)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    )
}


def fetch_telegram_vacancies(cfg: dict) -> List[Vacancy]:
    if not cfg.get("enabled", False):
        return []

    vacancies: List[Vacancy] = []
    channels = cfg.get("channels", [])
    keywords = [k.lower() for k in cfg.get("keywords", [])]

    with httpx.Client(headers=HEADERS, timeout=15.0, follow_redirects=True) as client:
        for channel in channels:
            url = f"https://t.me/s/{channel}"
            try:
                resp = client.get(url)
                resp.raise_for_status()
            except Exception as e:
                logger.warning("Telegram channel @%s fetch failed: %s", channel, e)
                continue

            soup = BeautifulSoup(resp.text, "html.parser")
            messages = soup.select(".tgme_widget_message_wrap")

            # Берем последние 10 постов из каждого канала
            for msg in messages[-10:]:
                text_el = msg.select_one(".tgme_widget_message_text")
                link_el = msg.select_one("a.tgme_widget_message_date")
                if not text_el or not link_el:
                    continue

                post_url = link_el.get("href", "")
                text = text_el.get_text(separator="\n").strip()
                if len(text) < 80:
                    continue

                text_lower = text.lower()
                if keywords and not any(k in text_lower for k in keywords):
                    continue

                first_line = text.splitlines()[0][:90]
                vid = f"tg:{post_url}"
                vacancies.append(
                    Vacancy(
                        id=vid,
                        source=f"Telegram @{channel}",
                        title=first_line,
                        company=f"@{channel}",
                        url=post_url,
                        description=text,
                    )
                )

    logger.info("Telegram: собрано %d релевантных постов", len(vacancies))
    return vacancies
