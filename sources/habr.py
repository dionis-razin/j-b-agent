import logging
import xml.etree.ElementTree as ET
from typing import List
from urllib.parse import quote_plus
import httpx
from bs4 import BeautifulSoup
from models import Vacancy

logger = logging.getLogger(__name__)
HEADERS = {"User-Agent": "JobTailorAgent/1.0"}


def _clean_html(raw: str) -> str:
    return BeautifulSoup(raw or "", "html.parser").get_text(separator="\n").strip()


def fetch_habr_vacancies(cfg: dict) -> List[Vacancy]:
    if not cfg.get("enabled", False):
        return []

    vacancies: List[Vacancy] = []
    seen_ids = set()

    with httpx.Client(headers=HEADERS, timeout=15.0, follow_redirects=True) as client:
        for query in cfg.get("queries", []):
            url = f"https://career.habr.com/vacancies/rss?q={quote_plus(query)}"
            try:
                resp = client.get(url)
                resp.raise_for_status()
                root = ET.fromstring(resp.text)
            except Exception as e:
                logger.warning("Habr RSS failed for '%s': %s", query, e)
                continue

            for item in root.findall(".//item"):
                link = (item.findtext("link") or "").strip()
                title = (item.findtext("title") or "Без названия").strip()
                desc_raw = item.findtext("description") or ""
                vid = f"habr:{link}"
                if not link or vid in seen_ids:
                    continue
                seen_ids.add(vid)

                vacancies.append(
                    Vacancy(
                        id=vid,
                        source="Habr Career",
                        title=title,
                        company="Habr Career",
                        url=link,
                        description=_clean_html(desc_raw),
                    )
                )

    logger.info("Habr Career: собрано %d вакансий", len(vacancies))
    return vacancies
