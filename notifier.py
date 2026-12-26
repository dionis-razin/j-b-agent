import logging
import os
from pathlib import Path
import httpx
from models import Vacancy, VacancyScore, TailoredResume

logger = logging.getLogger(__name__)


def send_vacancy_notification(
    vacancy: Vacancy,
    score: VacancyScore,
    tailored: TailoredResume,
    pdf_path: Path,
) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise ValueError("Не заданы TELEGRAM_BOT_TOKEN или TELEGRAM_CHAT_ID в .env")

    changes_text = "\n".join(f"• {c}" for c in tailored.changes_summary)
    salary_line = f"💰 Зарплата: {vacancy.salary}\n" if vacancy.salary else ""

    caption = (
        f"🔥 <b>Новая вакансия ({score.score}/10)</b>\n"
        f"<b>{vacancy.title}</b>\n"
        f"🏢 {vacancy.company} ({vacancy.source})\n"
        f"{salary_line}"
        f"🔗 <a href='{vacancy.url}'>Открыть вакансию</a>\n\n"
        f"💡 <b>Почему подходит:</b> {score.reason}\n\n"
        f"🛠 <b>Что адаптировано в резюме:</b>\n{changes_text}"
    )

    # Telegram ограничивает caption до 1024 символов
    if len(caption) > 1000:
        caption = caption[:997] + "..."

    url = f"https://api.telegram.org/bot{token}/sendDocument"
    with open(pdf_path, "rb") as f:
        resp = httpx.post(
            url,
            data={
                "chat_id": chat_id,
                "caption": caption,
                "parse_mode": "HTML",
            },
            files={"document": (pdf_path.name, f, "application/pdf")},
            timeout=30.0,
        )
    resp.raise_for_status()
    logger.info("Отправлено в Telegram: %s (%s)", vacancy.title, vacancy.company)
