import argparse
import logging
import time
from pathlib import Path
import yaml
from dotenv import load_dotenv

import db
from llm.tailor import GeminiTailor
from notifier import send_vacancy_notification
from pdf.builder import build_resume_pdf
from sources.greenhouse import fetch_greenhouse_vacancies
from sources.habr import fetch_habr_vacancies
from sources.hh import fetch_hh_vacancies
from sources.telegram_channels import fetch_telegram_vacancies

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("job-agent")


def load_yaml(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_cycle(config: dict, master_resume: dict, tailor: GeminiTailor) -> None:
    sources_cfg = config.get("sources", {})
    min_score = config.get("min_relevance_score", 7)

    all_vacancies = []
    all_vacancies.extend(fetch_hh_vacancies(sources_cfg.get("hh", {})))
    all_vacancies.extend(fetch_habr_vacancies(sources_cfg.get("habr", {})))
    all_vacancies.extend(fetch_telegram_vacancies(sources_cfg.get("telegram", {})))
    all_vacancies.extend(fetch_greenhouse_vacancies(sources_cfg.get("greenhouse", {})))

    new_vacancies = [v for v in all_vacancies if not db.is_seen(v.id)]
    logger.info("Всего найдено: %d | Новых: %d", len(all_vacancies), len(new_vacancies))

    for vacancy in new_vacancies:
        try:
            score_res = tailor.score_vacancy(master_resume, vacancy)
            logger.info(
                "[%d/10] %s — %s (%s)",
                score_res.score,
                vacancy.title,
                vacancy.company,
                vacancy.source,
            )

            if score_res.score < min_score or not score_res.is_relevant:
                db.save_vacancy(
                    vacancy.id, vacancy.source, vacancy.title, vacancy.company,
                    vacancy.url, score_res.score, "skipped"
                )
                continue

            tailored = tailor.tailor_resume(master_resume, vacancy)
            pdf_path = build_resume_pdf(master_resume, tailored, vacancy.title, vacancy.company)
            send_vacancy_notification(vacancy, score_res, tailored, pdf_path)

            db.save_vacancy(
                vacancy.id, vacancy.source, vacancy.title, vacancy.company,
                vacancy.url, score_res.score, "sent"
            )
            # Небольшая пауза, чтобы не упереться в rate limits
            time.sleep(2)

        except Exception as e:
            logger.error("Ошибка при обработке %s: %s", vacancy.url, e)


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Job Hunting & Resume Tailoring Agent")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Выполнить один цикл проверки и завершиться (удобно для теста или cron)",
    )
    args = parser.parse_args()

    load_dotenv()
    db.init_db()

    config = load_yaml("config.yaml")
    master_resume = load_yaml("master_resume.yaml")
    tailor = GeminiTailor(model_name=config.get("gemini_model", "gemini-2.5-flash"))

    interval = config.get("poll_interval_minutes", 30)

    if args.once:
        run_cycle(config, master_resume, tailor)
        return

    logger.info("Агент запущен. Интервал проверки: %d мин.", interval)
    while True:
        run_cycle(config, master_resume, tailor)
        logger.info("Сплю %d мин. до следующей проверки...", interval)
        time.sleep(interval * 60)


if __name__ == "__main__":
    main()
