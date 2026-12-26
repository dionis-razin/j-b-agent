from dataclasses import dataclass, field
from typing import List, Optional
from pydantic import BaseModel, Field


@dataclass
class Vacancy:
    id: str
    source: str
    title: str
    company: str
    url: str
    description: str
    salary: Optional[str] = None
    location: Optional[str] = None


class VacancyScore(BaseModel):
    score: int = Field(ge=1, le=10, description="Оценка релевантности от 1 до 10")
    is_relevant: bool = Field(description="Подходит ли вакансия кандидату")
    reason: str = Field(description="Краткое объяснение оценки (1-2 предложения на русском)")


class TailoredProject(BaseModel):
    name: str
    period: str
    stack: List[str]
    link: str = ""
    bullets: List[str] = Field(description="2-3 сильных конкретных буллита на русском")


class TailoredExperience(BaseModel):
    role: str
    company: str
    period: str
    bullets: List[str]


class TailoredResume(BaseModel):
    target_title: str = Field(description="Заголовок резюме, адаптированный под вакансию")
    summary: str = Field(description="Краткое саммари (2-3 предложения) под конкретную вакансию")
    skills_highlighted: List[str] = Field(description="Отобранные и упорядоченные по важности навыки ИЗ master_resume")
    experience: List[TailoredExperience] = Field(default_factory=list)
    projects: List[TailoredProject] = Field(description="2-4 наиболее релевантных проекта из master_resume")
    achievements: List[str] = Field(description="Наиболее релевантные достижения из master_resume")
    changes_summary: List[str] = Field(
        description="Короткий список (3-5 пунктов) для пользователя: что именно было изменено и на чем сделан акцент"
    )
