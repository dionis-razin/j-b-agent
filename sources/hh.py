import logging
import re
from typing import List
import httpx
from bs4 import BeautifulSoup
from models import Vacancy

logger = logging.getLogger(__name__)
HH_API_BASE = "https://api.hh.ru"
HEADERS = {"User-Agent": "JobTailorAgent/1.0 (personal-use)"}


def _clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(separator="\n")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _format_salary(salary: dict | None) -> str | None:
    if not salary:
        return None
    s_from = salary.get("from")
    s_to = salary.get("to")
    curr = salary.get("currency", "")
    if s_from and s_to:
        return f"{s_from}–{s_to} {curr}"
    if s_from:
        return f"от {s_from} {curr}"
    if s_to:
        return f"до {s_to} {curr}"
    return None


def fetch_hh_vacancies(cfg: dict) -> List[Vacancy]:
    if not cfg.get("enabled", False):
        return []

    vacancies: List[Vacancy] = []
    seen_ids = set()
    area = cfg.get("area", 1)
    per_page = cfg.get("per_page", 10)
    experiences = cfg.get("experience", []) or [None]
    queries = cfg.get("queries", [])

    with httpx.Client(headers=HEADERS, timeout=15.0) as client:
        for query in queries:
            for exp in experiences:
                params = {
                    "text": query,
                    "area": area,
                    "per_page": per_page,
                    "order_by": "publication_time",
                }
                if exp:
                    params["experience"] = exp

                try:
                    resp = client.get(f"{HH_API_BASE}/vacancies", params=params)
                    resp.raise_for_status()
                    items = resp.json().get("items", [])
                except Exception as e:
                    logger.warning("HH search failed for '%s': %s", query, e)
                    continue

                for item in items:
                    hh_id = str(item.get("id"))
                    vid = f"hh:{hh_id}"
                    if vid in seen_ids:
                        continue
                    seen_ids.add(vid)

                    # Получаем полное описание вакансии
                    try:
                        detail_resp = client.get(f"{HH_API_BASE}/vacancies/{hh_id}")
                        detail_resp.raise_for_status()
                        detail = detail_resp.json()
                    except Exception as e:
                        logger.warning("HH detail failed for %s: %s", hh_id, e)
                        continue

                    desc = _clean_html(detail.get("description", ""))
                    key_skills = [s.get("name", "") for s in detail.get("key_skills", [])]
                    if key_skills:
                        desc += "\n\nКлючевые навыки: " + ", ".join(key_skills)

                    vacancies.append(
                        Vacancy(
                            id=vid,
                            source="hh.ru",
                            title=detail.get("name", item.get("name", "Без названия")),
                            company=(detail.get("employer") or {}).get("name", "Не указана"),
                            url=detail.get("alternate_url", item.get("alternate_url", "")),
                            description=desc,
                            salary=_format_salary(detail.get("salary")),
                            location=(detail.get("area") or {}).get("name"),
                        )
                    )

    logger.info("HH: собрано %d вакансий", len(vacancies))
    return vacancies
