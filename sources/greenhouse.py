import logging
from typing import List
import httpx
from bs4 import BeautifulSoup
from models import Vacancy

logger = logging.getLogger(__name__)


def fetch_greenhouse_vacancies(cfg: dict) -> List[Vacancy]:
    if not cfg.get("enabled", False):
        return []

    vacancies: List[Vacancy] = []
    companies = cfg.get("companies", [])
    keywords = [k.lower() for k in cfg.get("keywords", [])]

    with httpx.Client(timeout=15.0) as client:
        for slug in companies:
            url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
            try:
                resp = client.get(url)
                resp.raise_for_status()
                jobs = resp.json().get("jobs", [])
            except Exception as e:
                logger.warning("Greenhouse failed for %s: %s", slug, e)
                continue

            for job in jobs:
                title = job.get("title", "")
                if keywords and not any(k in title.lower() for k in keywords):
                    continue

                content_html = job.get("content", "")
                desc = BeautifulSoup(content_html, "html.parser").get_text(separator="\n").strip()
                vid = f"gh:{slug}:{job.get('id')}"
                vacancies.append(
                    Vacancy(
                        id=vid,
                        source=f"Greenhouse ({slug})",
                        title=title,
                        company=slug.upper(),
                        url=job.get("absolute_url", ""),
                        description=desc,
                        location=(job.get("location") or {}).get("name"),
                    )
                )

    logger.info("Greenhouse: собрано %d вакансий", len(vacancies))
    return vacancies
