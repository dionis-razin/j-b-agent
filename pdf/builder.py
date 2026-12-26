import logging
import re
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from models import TailoredResume

logger = logging.getLogger(__name__)
TEMPLATE_DIR = Path(__file__).parent
OUTPUT_DIR = Path("output_resumes")


def _slugify(text: str) -> str:
    clean = re.sub(r"[^a-zA-Zа-яА-Я0-9]+", "_", text).strip("_")
    return clean[:50] or "resume"


def build_resume_pdf(
    master_resume: dict,
    tailored: TailoredResume,
    vacancy_title: str,
    company: str,
) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template = env.get_template("template.html")

    filename = f"Resume_{_slugify(company)}_{_slugify(vacancy_title)}.pdf"
    pdf_path = OUTPUT_DIR / filename

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        # Сначала рендерим в обычном размере; если вылезло на 2 страницы — включаем compact-режим
        for compact in (False, True):
            html_str = template.render(
                personal=master_resume.get("personal", {}),
                education=master_resume.get("education", []),
                tailored=tailored,
                compact=compact,
            )
            page.set_content(html_str, wait_until="load")
            page.pdf(
                path=str(pdf_path),
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
            )
            pages = len(PdfReader(str(pdf_path)).pages)
            if pages == 1:
                break
            logger.info("Резюме заняло %d стр., пробую компактную верстку...", pages)

        browser.close()

    return pdf_path
