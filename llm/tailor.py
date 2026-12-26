import logging
import os
import time
import yaml
from google import genai
from google.genai import types
from models import Vacancy, VacancyScore, TailoredResume
from llm.prompts import SCORING_SYSTEM_PROMPT, TAILORING_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class GeminiTailor:
    def __init__(self, model_name: str = "gemini-3.5-flash-lite"):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Не задан GEMINI_API_KEY в файле .env")
        self.client = genai.Client(api_key=api_key)
        self.model = model_name
        self._last_call = 0.0

    def _call_api(self, prompt: str, system_instruction: str, schema, temperature: float):
        for attempt in range(3):
            # Держим паузу минимум 4.5 сек между запросами (< 15 запросов/мин)
            elapsed = time.time() - self._last_call
            if elapsed < 4.5:
                time.sleep(4.5 - elapsed)

            try:
                self._last_call = time.time()
                return self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=temperature,
                    ),
                )
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    wait = 35
                    logger.warning("Лимит Gemini (429), жду %d сек (попытка %d/3)...", wait, attempt + 1)
                    time.sleep(wait)
                else:
                    raise
        raise RuntimeError("Превышено число попыток из-за лимита 429")

    def score_vacancy(self, master_resume: dict, vacancy: Vacancy) -> VacancyScore:
        resume_yaml = yaml.dump(master_resume, allow_unicode=True, sort_keys=False)
        prompt = (
            f"### MASTER RESUME КАНДИДАТА:\n{resume_yaml}\n\n"
            f"### ВАКАНСИЯ:\n"
            f"Название: {vacancy.title}\n"
            f"Компания: {vacancy.company}\n"
            f"Зарплата: {vacancy.salary or 'не указана'}\n"
            f"Описание:\n{vacancy.description[:4000]}"
        )
        response = self._call_api(prompt, SCORING_SYSTEM_PROMPT, VacancyScore, temperature=0.1)
        return VacancyScore.model_validate_json(response.text)

    def tailor_resume(self, master_resume: dict, vacancy: Vacancy) -> TailoredResume:
        resume_yaml = yaml.dump(master_resume, allow_unicode=True, sort_keys=False)
        prompt = (
            f"### MASTER RESUME КАНДИДАТА (ИСТОЧНИК ПРАВДЫ):\n{resume_yaml}\n\n"
            f"### ЦЕЛЕВАЯ ВАКАНСИЯ:\n"
            f"Название: {vacancy.title}\n"
            f"Компания: {vacancy.company}\n"
            f"Описание:\n{vacancy.description[:5000]}"
        )
        response = self._call_api(prompt, TAILORING_SYSTEM_PROMPT, TailoredResume, temperature=0.2)
        return TailoredResume.model_validate_json(response.text)

